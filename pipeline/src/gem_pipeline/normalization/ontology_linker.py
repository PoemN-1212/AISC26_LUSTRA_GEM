"""
GEM Hybrid RAG-Assisted Ontology Linker (Tầng 4 của SkillNormalizer)
Dự án GEM (LUSTRA_GEM) - UIT AISC'26

Lấy cảm hứng từ hướng Agentic RAG + Taxonomy/SFIA Linking (2026):
Khi một kỹ năng thô trượt khỏi 3 tầng từ điển tĩnh (Out-of-Dictionary - OOD):
  1. Nhúng bằng BGE-M3 (Ollama local) để truy xuất Top-5 Canonical Skills gần nhất.
  2. Áp dụng 3 vùng quyết định (3-Zone Decision Policy):
     - Auto-Merge (cos >= 0.89 & vượt qua Confusable Sibling Guard)
     - LLM-as-Disambiguator (0.76 <= cos < 0.89 -> qwen2.5:3b quyết định MERGE hay NEW_CONCEPT)
     - Novel Concept Discovery (cos < 0.76 -> đăng ký kỹ năng mới NEW_CONCEPT)
  3. Lưu cache bền vững để lần sau tra cứu O(1) không tốn độ trễ API.
"""

import os
import json
import urllib.request
from typing import Dict, List, Optional, Tuple, Any
import numpy as np

from gem_pipeline.normalization.aliases import CANONICAL_ALIASES_MAP


# Các nhóm kỹ năng anh em dễ có Cosine cao nhưng bản chất KHÁC NHAU (tuyệt đối không Auto-Merge)
CONFUSABLE_SIBLING_GROUPS = [
    {"java", "javascript", "typescript"},
    {"c", "c++", "c#", "objective-c"},
    {"react", "react native"},
    {"vue.js", "nuxt.js"},
    {"react", "next.js"},
    {"angular", "angularjs"},
    {"sql", "nosql", "mysql", "postgresql", "sql server", "oracle", "sqlite", "pl/sql"},
    {"aws", "azure", "microsoft azure", "gcp", "google cloud platform"},
    {"docker", "kubernetes"},
    {"git", "github", "gitlab", "github actions", "gitlab ci"},
    {"python", "pytorch", "pyspark"},
    {"tensorflow", "pytorch", "scikit-learn"},
    {"html", "css", "sass"},
    {"mongodb", "redis", "elasticsearch", "cassandra"},
    {"kafka", "apache kafka", "rabbitmq"},
    {"spark", "apache spark", "hadoop", "airflow", "apache airflow"},
    {"rest api", "graphql", "grpc"},
]


def _are_confusable_siblings(a: str, b: str) -> bool:
    al = a.strip().lower()
    bl = b.strip().lower()
    if al == bl:
        return False
    for grp in CONFUSABLE_SIBLING_GROUPS:
        if al in grp and bl in grp:
            return True
    return False


class SemanticOntologyLinker:
    """
    Bộ liên kết thực thể kỹ năng ngoài từ điển (OOD) vào Canonical Ontology
    bằng BGE-M3 Retrieval + Qwen2.5-3B Disambiguator.
    """

    def __init__(
        self,
        cache_dir: Optional[str] = None,
        embed_model: str = "bge-m3",
        disambig_model: str = "qwen2.5:7b",
        auto_merge_threshold: float = 0.91,
        ambiguous_threshold: float = 0.74,
    ):
        if cache_dir is None:
            project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
            cache_dir = os.path.join(project_root, "data", "cache")
        self.cache_dir = cache_dir
        os.makedirs(self.cache_dir, exist_ok=True)

        self.embed_model = embed_model
        self.disambig_model = disambig_model
        self.auto_merge_threshold = auto_merge_threshold
        self.ambiguous_threshold = ambiguous_threshold
        self.ollama_host = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")

        self.ontology_vec_path = os.path.join(self.cache_dir, "canonical_ontology_bge_m3.npz")
        self.ontology_meta_path = os.path.join(self.cache_dir, "canonical_ontology_meta.json")
        self.links_cache_path = os.path.join(self.cache_dir, "ontology_links_cache.json")

        self._canonical_entries: List[Tuple[str, str]] = []  # [(canonical_name, category)]
        self._canonical_matrix: Optional[np.ndarray] = None  # shape (N, D), L2-normalized
        self._links_cache: Dict[str, Dict[str, Any]] = self._load_links_cache()

    def _load_links_cache(self) -> Dict[str, Dict[str, Any]]:
        if os.path.exists(self.links_cache_path):
            try:
                with open(self.links_cache_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    return data
            except Exception:
                pass
        return {}

    def save_links_cache(self) -> None:
        try:
            with open(self.links_cache_path, "w", encoding="utf-8") as f:
                json.dump(self._links_cache, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def lookup_cached(self, raw_skill: str) -> Optional[Dict[str, Any]]:
        key = raw_skill.strip().lower()
        return self._links_cache.get(key)

    def _embed_text(self, text: str) -> Optional[np.ndarray]:
        payload = {"model": self.embed_model, "prompt": text}
        try:
            req = urllib.request.Request(
                f"{self.ollama_host}/api/embeddings",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            vec = data.get("embedding")
            if not vec:
                return None
            arr = np.asarray(vec, dtype=np.float32)
            norm = float(np.linalg.norm(arr))
            return arr / norm if norm > 1e-8 else arr
        except Exception:
            return None

    def _build_unique_canonical_entries(self) -> List[Tuple[str, str, List[str]]]:
        """Gom mỗi Canonical Skill kèm danh sách các bí danh (aliases) đã biết để nhúng giàu ngữ nghĩa."""
        seen: Dict[str, Tuple[str, List[str]]] = {}
        for alias, (cname, cat) in CANONICAL_ALIASES_MAP.items():
            if cname not in seen:
                seen[cname] = (cat, [])
            if alias.lower() != cname.lower() and alias not in seen[cname][1]:
                seen[cname][1].append(alias)
        return sorted(
            [(cname, cat, aliases[:6]) for cname, (cat, aliases) in seen.items()],
            key=lambda x: x[0].lower(),
        )

    def ensure_ontology_index(self, force_rebuild: bool = False) -> bool:
        """Tải hoặc xây dựng bảng vector BGE-M3 chuẩn hóa (giàu bí danh) cho toàn bộ Canonical Skills."""
        if self._canonical_matrix is not None and not force_rebuild:
            return True

        current_entries = self._build_unique_canonical_entries()
        index_version = "v2_alias_enriched"

        if not force_rebuild and os.path.exists(self.ontology_vec_path) and os.path.exists(self.ontology_meta_path):
            try:
                with open(self.ontology_meta_path, "r", encoding="utf-8") as f:
                    meta = json.load(f)
                saved_entries = [tuple(x) for x in meta.get("entries", [])]
                if meta.get("version") == index_version and len(saved_entries) == len(current_entries):
                    npz = np.load(self.ontology_vec_path)
                    self._canonical_entries = saved_entries
                    self._canonical_matrix = npz["vectors"]
                    return True
            except Exception:
                pass

        # Xây dựng chỉ mục vector từ Ollama bge-m3 (kèm bí danh như k8s, postgres, gcp...)
        vectors: List[np.ndarray] = []
        valid_entries: List[Tuple[str, str]] = []
        for cname, cat, aliases in current_entries:
            alias_str = f", aliases: {', '.join(aliases)}" if aliases else ""
            prompt_text = f"IT technology skill: {cname}{alias_str} ({cat.replace('_', ' ').lower()})"
            vec = self._embed_text(prompt_text)
            if vec is not None:
                vectors.append(vec)
                valid_entries.append((cname, cat))

        if not vectors:
            return False

        self._canonical_entries = valid_entries
        self._canonical_matrix = np.vstack(vectors).astype(np.float32)

        try:
            np.savez_compressed(self.ontology_vec_path, vectors=self._canonical_matrix)
            with open(self.ontology_meta_path, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "version": index_version,
                        "embed_model": self.embed_model,
                        "count": len(valid_entries),
                        "entries": [list(x) for x in valid_entries],
                    },
                    f,
                    ensure_ascii=False,
                    indent=2,
                )
        except Exception:
            pass
        return True

    def retrieve_top_k(self, raw_skill: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Truy xuất Top-K Canonical Skills gần nhất với kỹ năng OOD bằng BGE-M3 Cosine."""
        if not self.ensure_ontology_index() or self._canonical_matrix is None:
            return []
        q_vec = self._embed_text(f"IT technology skill: {raw_skill.strip()}")
        if q_vec is None:
            return []

        sims = self._canonical_matrix @ q_vec
        top_idx = np.argsort(-sims)[:top_k]
        results = []
        for idx in top_idx:
            cname, cat = self._canonical_entries[int(idx)]
            results.append({
                "canonical_name": cname,
                "category": cat,
                "cosine": round(float(sims[int(idx)]), 4),
            })
        return results

    def _llm_disambiguate(self, raw_skill: str, candidates: List[Dict[str, Any]]) -> Tuple[str, Optional[str]]:
        """
        Gọi LLM-as-Disambiguator (qwen2.5:3b) quyết định:
        - MERGE vào 1 trong Top-5 ứng viên chuẩn (nếu thật sự là đồng nghĩa/biến thể cùng 1 công nghệ)
        - NEW_CONCEPT (nếu là công nghệ/framework khác biệt hoặc công nghệ mới chưa có trong danh sách)
        """
        cand_lines = "\n".join(
            [f"- {c['canonical_name']} ({c['category']}, sim={c['cosine']})" for c in candidates]
        )
        prompt = (
            "You are an IT skill taxonomy normalizer. Decide if 'Extracted Skill' refers to the EXACT SAME "
            "technology as one of the Top Candidates (MERGE), OR is a different/new technology (NEW_CONCEPT).\n"
            "Examples of MERGE (same technology, extra descriptive words or alias):\n"
            '- "Docker Containerization" + candidate "Docker" -> {"decision": "MERGE", "target": "Docker"}\n'
            '- "Amazon Web Services Cloud" + candidate "AWS" -> {"decision": "MERGE", "target": "AWS"}\n'
            '- "K8s Orchestration" + candidate "Kubernetes" -> {"decision": "MERGE", "target": "Kubernetes"}\n'
            '- "ReactJS Frontend" + candidate "React" -> {"decision": "MERGE", "target": "React"}\n'
            '- "Git Version Control" + candidate "Git" -> {"decision": "MERGE", "target": "Git"}\n'
            "Examples of NEW_CONCEPT (different technology, NEVER merge):\n"
            '- "DuckDB" + candidate "MongoDB" -> {"decision": "NEW_CONCEPT", "target": null}\n'
            '- "LangGraph" + candidate "GraphQL" -> {"decision": "NEW_CONCEPT", "target": null}\n'
            '- "dbt" + candidate "Dart" -> {"decision": "NEW_CONCEPT", "target": null}\n'
            '- "React Native" + candidate "React" -> {"decision": "NEW_CONCEPT", "target": null}\n\n'
            f"Extracted Skill: {raw_skill}\n"
            f"Top Candidates:\n{cand_lines}\n\n"
            'Respond ONLY with JSON: {"decision": "MERGE" or "NEW_CONCEPT", "target": "<exact canonical_name or null>"}'
        )
        payload = {
            "model": self.disambig_model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.0, "num_predict": 64},
        }
        try:
            req = urllib.request.Request(
                f"{self.ollama_host}/api/generate",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            parsed = json.loads(body.get("response", "{}"))
            dec = str(parsed.get("decision", "NEW_CONCEPT")).strip().upper()
            target = parsed.get("target")
            if dec == "MERGE" and target:
                valid_names = {c["canonical_name"].lower(): c["canonical_name"] for c in candidates}
                if str(target).strip().lower() in valid_names:
                    return "MERGE", valid_names[str(target).strip().lower()]
        except Exception:
            pass
        return "NEW_CONCEPT", None

    def link_ood_skill(
        self,
        raw_skill: str,
        use_llm_disambiguator: bool = True,
        save_cache: bool = True,
    ) -> Dict[str, Any]:
        """
        Ánh xạ một kỹ năng OOD (Out-of-Dictionary) vào Canonical Ontology hoặc tạo NEW_CONCEPT.
        """
        cleaned = raw_skill.strip()
        key = cleaned.lower()

        if key in self._links_cache:
            return self._links_cache[key]

        candidates = self.retrieve_top_k(cleaned, top_k=5)
        if not candidates:
            fallback_name = cleaned.upper() if (cleaned.isupper() or len(cleaned) <= 4) else cleaned.title()
            return {
                "raw_skill": cleaned,
                "canonical_name": fallback_name,
                "category": "TECHNOLOGY_GENERAL",
                "confidence": 0.7,
                "decision": "FALLBACK_OFFLINE",
                "top_cosine": 0.0,
            }

        top1 = candidates[0]
        top_cos = top1["cosine"]
        is_sibling = _are_confusable_siblings(cleaned, top1["canonical_name"])

        decision = "NEW_CONCEPT"
        final_name = cleaned.upper() if (cleaned.isupper() or len(cleaned) <= 4) else cleaned
        final_cat = "EMERGING_TECHNOLOGY"
        final_conf = round(max(0.72, min(0.95, 1.0 - top_cos * 0.2)), 3)

        # Vùng 1: Auto-Merge độ tin cậy cực cao (cos >= 0.91 & không phải anh em dễ nhầm)
        if top_cos >= self.auto_merge_threshold and not is_sibling:
            decision = "RAG_AUTO_MERGE"
            final_name = top1["canonical_name"]
            final_cat = top1["category"]
            final_conf = round(float(top_cos), 3)

        # Vùng 2: Vùng nhập nhằng (0.74 <= cos < 0.91) -> LLM-as-Disambiguator (qwen2.5:7b) quyết định
        elif top_cos >= self.ambiguous_threshold and use_llm_disambiguator:
            llm_dec, llm_target = self._llm_disambiguate(cleaned, candidates)
            if llm_dec == "MERGE" and llm_target and not _are_confusable_siblings(cleaned, llm_target):
                matched = next(c for c in candidates if c["canonical_name"] == llm_target)
                decision = "RAG_LLM_MERGE"
                final_name = matched["canonical_name"]
                final_cat = matched["category"]
                final_conf = round(float(matched["cosine"]), 3)
            else:
                decision = "NEW_CONCEPT"
                final_name = cleaned if any(ch.isupper() for ch in cleaned[1:]) else (cleaned.upper() if len(cleaned) <= 4 else cleaned.title())
                final_cat = "EMERGING_TECHNOLOGY"
                final_conf = 0.82
        else:
            # Vùng 3: Dưới ngưỡng -> công nghệ mới / chuyên biệt -> NEW_CONCEPT
            decision = "NEW_CONCEPT"
            final_name = cleaned if any(ch.isupper() for ch in cleaned[1:]) else (cleaned.upper() if len(cleaned) <= 4 else cleaned.title())
            final_cat = "EMERGING_TECHNOLOGY"
            final_conf = 0.85

        result = {
            "raw_skill": cleaned,
            "canonical_name": final_name,
            "category": final_cat,
            "confidence": final_conf,
            "decision": decision,
            "top_cosine": top_cos,
            "top_candidate": top1["canonical_name"],
        }
        self._links_cache[key] = result
        if save_cache:
            self.save_links_cache()
        return result
