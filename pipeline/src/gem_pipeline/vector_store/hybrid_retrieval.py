"""
GEM Full Hybrid Retrieval, ONNX Cross-Encoder Reranker & CRAG Gate
Dự án GEM (LUSTRA_GEM) - UIT AISC'26

Cung cấp 3 thành phần truy xuất hiện đại (2024-2026):
1. TechAwareSparseEncoder (Vector thưa chuyên biệt CNTT):
   - Bảo toàn nguyên vẹn token công nghệ đặc thù: C#, C++, .NET, ASP.NET, Node.js, CI/CD, k8s, gRPC, dbt, Go, R, OLAP.
   - Kết hợp với Qdrant SparseVectorParams(modifier=Modifier.IDF) để tính trọng số BM25/IDF toàn kho tức thì.
2. BgeM3OnnxReranker (Cross-Encoder Reranker đọc chéo):
   - Dùng trực tiếp BAAI/bge-reranker-v2-m3-int8 (ONNX lượng tử hóa nhẹ qua fastembed, không cần PyTorch).
   - Tinh lọc Top-20 ứng viên từ Hybrid RRF xuống Top-5 bằng Cross-Attention đa ngữ Việt–Anh.
3. CRAG Gate (Corrective RAG — Cổng kiểm duyệt độ tin cậy 3 mức hiệu chuẩn Youden's J):
   - HIGH (>= 0.50): Dùng trực tiếp kết quả truy xuất.
   - AMBIGUOUS (0.44 - 0.50): Tự động kích hoạt Query Expansion từ Hồ sơ kỹ năng vị trí để tìm lại vòng 2.
   - LOW (< 0.44): Cảnh báo đề tài ngách / ít JD tương ứng, tránh ép khớp JD rác.
"""

import math
import re
import zlib
from collections import Counter
from typing import Dict, List, Optional, Tuple, Any

# Các từ dừng phổ thông (Việt & Anh) không mang nghĩa kỹ thuật
STOPWORDS = {
    "và", "của", "cho", "với", "các", "những", "trong", "trên", "dưới", "từ", "đến",
    "là", "có", "được", "để", "về", "theo", "tại", "khi", "như", "hoặc", "hay", "nhưng",
    "một", "nhiều", "cần", "phải", "này", "đó", "tôi", "em", "bạn", "mình", "chúng",
    "làm", "xây", "dựng", "phát", "triển", "hệ", "thống", "ứng", "dụng", "dự", "án", "đồ",
    "the", "and", "for", "with", "from", "that", "this", "are", "was", "were", "will",
    "have", "has", "had", "into", "about", "your", "our", "their", "using", "based",
}

# Các token kỹ thuật cực ngắn (1-2 ký tự) vẫn phải giữ nguyên tuyệt đối
SHORT_TECH_WHITELIST = {
    "c", "r", "go", "ai", "ml", "dl", "cv", "qa", "qc", "ba", "pm", "ui", "ux",
    "db", "os", "bi", "it", "io", "js", "ts", "py", "c#", "c++", "f#", "v8", "s3",
    "k8s", "dbt", "sql", "api", "aws", "gcp", "etl", "nlp", "llm", "rag", "iot",
    "erp", "crm", "seo", "sdk", "cli", "ssh", "tcp", "udp", "dns", "ssl", "tls",
    "jwt", "orm", "mvc", "tdd", "bdd", "ddd", "gpu", "cpu", "php", "css", "vue",
}

# Mẫu trích xuất bảo toàn dấu kỹ thuật (#, +, ., /, -) trong tên công nghệ
TECH_TOKEN_RE = re.compile(
    r"(?:asp\.net|\.net|c\+\+|c#|f#|ci/cd|ui/ux|tcp/ip|pl/sql|node\.js|vue\.js|next\.js|nuxt\.js|react\.js|express\.js|nest\.js)"
    r"|[a-zA-Z0-9\u00C0-\u1EF9]+(?:[.\-+#/][a-zA-Z0-9\u00C0-\u1EF9]+)*",
    re.IGNORECASE,
)

# Không gian băm 2^20 (~1 triệu chỉ mục) an toàn gần như 0 va chạm cho kho từ vựng IT
HASH_SPACE = 1_048_576


class TechAwareSparseEncoder:
    """
    Bộ mã hóa Sparse Lexical Vector chuyên biệt cho ngôn ngữ CNTT Việt–Anh.
    Dùng trọng số Sublinear TF (1 + ln(tf)) + boost nhẹ cho thuật ngữ công nghệ ngắn/đặc thù,
    phối hợp trực tiếp với Qdrant Modifier.IDF.
    """

    @staticmethod
    def tokenize(text: str) -> List[str]:
        if not text:
            return []
        raw_tokens = TECH_TOKEN_RE.findall(text.lower())
        cleaned: List[str] = []
        for tok in raw_tokens:
            t = tok.strip(".-/").lower()
            if not t:
                continue
            if t in STOPWORDS:
                continue
            if len(t) >= 3 or t in SHORT_TECH_WHITELIST:
                cleaned.append(t)
                # Tách thêm phần tử con cho cụm nối dấu gạch ngang/chấm (vd: "spring-boot" -> "spring", "boot")
                if ("-" in t or "." in t) and t not in {".net", "asp.net", "node.js", "vue.js", "next.js", "nuxt.js"}:
                    for sub in re.split(r"[\-.]", t):
                        if (len(sub) >= 3 or sub in SHORT_TECH_WHITELIST) and sub not in STOPWORDS:
                            cleaned.append(sub)
        return cleaned

    @staticmethod
    def _token_to_index(token: str) -> int:
        return zlib.crc32(token.encode("utf-8")) % HASH_SPACE

    def encode(self, text: str) -> Tuple[List[int], List[float]]:
        """
        Trả về cặp (indices, values) chuẩn Qdrant SparseVector.
        """
        tokens = self.tokenize(text)
        if not tokens:
            return [], []

        counts = Counter(tokens)
        idx_weights: Dict[int, float] = {}
        for tok, freq in counts.items():
            # Sublinear TF: 1 + ln(freq); ưu tiên nhẹ 1.25x cho short/exact tech tokens
            w = 1.0 + math.log(freq)
            if tok in SHORT_TECH_WHITELIST or any(ch in tok for ch in ("#", "+", ".", "/")):
                w *= 1.25
            idx = self._token_to_index(tok)
            idx_weights[idx] = max(idx_weights.get(idx, 0.0), round(w, 4))

        sorted_items = sorted(idx_weights.items())
        indices = [k for k, _ in sorted_items]
        values = [v for _, v in sorted_items]
        return indices, values


class BgeM3OnnxReranker:
    """
    Cross-Encoder Reranker đọc chéo đa ngữ dùng ONNX lượng tử hóa nhẹ (fastembed):
    Ưu tiên `BAAI/bge-reranker-v2-m3-int8` (cùng họ với BGE-M3), fallback an toàn nếu chưa tải được.
    """

    DEFAULT_MODEL = "BAAI/bge-reranker-v2-m3-int8"

    def __init__(self, model_name: Optional[str] = None, cache_dir: Optional[str] = None):
        import os
        self.model_name = model_name or self.DEFAULT_MODEL
        if cache_dir is None:
            project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
            cache_dir = os.path.join(project_root, "data", "cache", "fastembed_reranker")
        os.makedirs(cache_dir, exist_ok=True)
        self.cache_dir = cache_dir
        self._model = None
        self._load_failed = False

    def _ensure_loaded(self) -> bool:
        if self._model is not None:
            return True
        if self._load_failed:
            return False
        try:
            from fastembed.rerank.cross_encoder import TextCrossEncoder
            self._model = TextCrossEncoder(model_name=self.model_name, cache_dir=self.cache_dir)
            return True
        except Exception as e:
            print(f"[Reranker] CANH BAO: Khong the tai ONNX reranker ({self.model_name}): {e}")
            self._load_failed = True
            return False

    @staticmethod
    def _sigmoid(x: float) -> float:
        try:
            if x >= 0:
                z = math.exp(-x)
                return 1.0 / (1.0 + z)
            z = math.exp(x)
            return z / (1.0 + z)
        except OverflowError:
            return 1.0 if x > 0 else 0.0

    def rerank(
        self,
        query: str,
        candidates: List[Dict[str, Any]],
        text_builder,
        top_k: int = 5,
    ) -> Tuple[List[Dict[str, Any]], bool]:
        """
        Tái xếp hạng danh sách ứng viên bằng Cross-Encoder đọc chéo.
        Trả về (reranked_candidates[:top_k], used_reranker_bool).
        """
        if not candidates:
            return [], False
        if not self._ensure_loaded():
            return candidates[:top_k], False

        docs = [text_builder(c)[:380] for c in candidates]
        try:
            raw_scores = list(self._model.rerank(query, docs))
            enriched = []
            for item, logit in zip(candidates, raw_scores):
                c_copy = dict(item)
                prob = round(self._sigmoid(float(logit)), 4)
                c_copy["rerank_logit"] = round(float(logit), 4)
                c_copy["rerank_score"] = prob
                # Giữ lại dense_cosine gốc cho công thức S_semantic (hoặc dùng rerank_score làm tín hiệu phụ)
                c_copy["retrieval_method"] = "hybrid_bge_m3_rrf_reranked"
                enriched.append(c_copy)

            enriched.sort(key=lambda x: x["rerank_score"], reverse=True)
            return enriched[:top_k], True
        except Exception as e:
            print(f"[Reranker] CANH BAO: Loi khi chay rerank: {e}")
            return candidates[:top_k], False


def evaluate_crag_confidence(
    hits: List[Dict[str, Any]],
    high_threshold: float = 0.50,
    low_threshold: float = 0.44,
) -> Dict[str, Any]:
    """
    Cổng đánh giá độ tin cậy CRAG 3 mức (HIGH / AMBIGUOUS / LOW) hiệu chuẩn bằng Youden's J
    trên 45 truy vấn thực tế (J_low = 0.7667 tại 0.44, J_high = 0.8000 tại 0.50, Acc = 82.2%).
    """
    if not hits:
        return {
            "tier": "LOW",
            "top_score": 0.0,
            "action": "fallback_skill_cluster",
            "warning": "Chưa tìm thấy tin tuyển dụng tương ứng trực tiếp trên TopCV — hệ thống đối chiếu theo cụm kỹ năng nền tảng của vị trí.",
        }

    scores = [
        float(h.get("dense_cosine", h.get("similarity_score", 0.0)))
        for h in hits[:3]
    ]
    top_score = max(scores) if scores else 0.0
    avg_top3 = sum(scores) / len(scores) if scores else 0.0

    if top_score >= high_threshold:
        return {
            "tier": "HIGH",
            "top_score": round(top_score, 4),
            "avg_top3": round(avg_top3, 4),
            "action": "direct_use",
            "warning": None,
        }
    if top_score >= low_threshold:
        return {
            "tier": "AMBIGUOUS",
            "top_score": round(top_score, 4),
            "avg_top3": round(avg_top3, 4),
            "action": "query_expansion_round2",
            "warning": None,
        }
    return {
        "tier": "LOW",
        "top_score": round(top_score, 4),
        "avg_top3": round(avg_top3, 4),
        "action": "fallback_skill_cluster",
        "warning": "Đề tài mang tính nghiên cứu đặc thù / ít tin tuyển dụng trực tiếp tại Việt Nam — kết quả ưu tiên đối chiếu theo cụm kỹ năng kỹ thuật nền tảng.",
    }


def build_role_expanded_query(
    original_query: str,
    target_role: Optional[str],
    role_profile: Optional[Dict[str, Any]] = None,
) -> str:
    """
    Mở rộng câu truy vấn ở nhánh AMBIGUOUS của CRAG bằng Top-5 kỹ năng đặc thù (RD-IDF cao) của ngành mục tiêu.
    """
    extra_skills: List[str] = []
    if role_profile:
        core = role_profile.get("core_skills", [])
        # Sắp xếp ưu tiên RD-IDF cao nhất để tránh bơm từ chung chung
        ranked = sorted(core, key=lambda s: float(s.get("rd_idf", s.get("demand_pct", 0.0) / 100.0)), reverse=True)
        extra_skills = [str(s.get("canonical_name", "")) for s in ranked[:5] if s.get("canonical_name")]

    role_part = f" Vị trí: {target_role}." if target_role else ""
    skill_part = f" Công nghệ cốt lõi: {', '.join(extra_skills)}." if extra_skills else ""
    return f"{original_query.strip()}.{role_part}{skill_part}".strip()


# Singleton dùng chung để tránh khởi tạo lại encoder/reranker nhiều lần
sparse_encoder = TechAwareSparseEncoder()
onnx_reranker = BgeM3OnnxReranker()
