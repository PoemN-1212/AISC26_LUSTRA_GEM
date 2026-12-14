"""
GEM Extraction Verifier (Bộ thẩm định kỹ năng trích xuất)
Dự án GEM (LUSTRA_GEM) - UIT AISC'26

Cài đặt 6 lớp kiểm định logic tất định (Deterministic Verification) + tùy chọn LLM Context Judge:
1. Evidence exists? (Bằng chứng có tồn tại nguyên văn trong văn bản gốc không)
2. Valid boundary? (Ranh giới tối thiểu có nghĩa, loại bỏ filler words như 'thành thạo', 'kinh nghiệm')
3. Valid type? (Bắt buộc thuộc taxonomy: TECHNOLOGY hoặc ABILITY)
4. Negative Rules & Hallucination? (Phát hiện ảo giác, loại bỏ chức danh, tên cty, phúc lợi, soft skills)
5. Duplicate? (Khử trùng lặp kỹ năng trong cùng một tài liệu)
6. Context & Negation Guard? (Kiểm định ngữ cảnh câu trích dẫn: lọc kỹ năng nằm hoàn toàn trong mục
   Quyền lợi/Phúc lợi/Ứng tuyển, lọc kỹ năng bị phủ định trực tiếp "không yêu cầu X", và lọc câu dài phi kỹ năng)
"""

import os
import re
import json
import urllib.request
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field, asdict


# 1. Danh sách các từ đệm/filler cần cắt tỉa (Boundary Triggers)
FILLER_PATTERNS = [
    # Tiếng Việt
    r"^có\s+(?:trên\s+)?(?:\d+\s+năm\s+)?kinh\s+nghiệm\s+(?:với|về|trong)?\s*",
    r"^(?:thành\s+thạo|nắm\s+vững|nắm\s+chắc|hiểu\s+biết\s+(?:sâu\s+)?về|quen\s+thuộc\s+với)\s*",
    r"^(?:ưu\s+tiên|yêu\s+cầu|bắt\s+buộc|có\s+khả\s+năng|biết\s+sử\s+dụng|sử\s+dụng\s+tốt)\s*",
    r"^(?:nhiệt\s+huyết|tự\s+giác|có\s+tinh\s+thần|chủ\s+động)\s*",
    # Tiếng Anh
    r"^(?:have\s+)?(?:proven\s+)?(?:strong\s+)?(?:hands-on\s+)?experience\s+(?:with|in|of)\s*",
    r"^(?:proficient\s+in|familiar\s+with|knowledge\s+of|strong\s+understanding\s+of)\s*",
    r"^(?:skilled\s+in|ability\s+to|good\s+command\s+of|deep\s+understanding\s+of)\s*",
    r"^(?:required\s+to|preferred\s+to)\s*",
]

# 2. Danh sách Negative Rules: Chức danh, tên công ty, chế độ phúc lợi, soft skills mơ hồ
NEGATIVE_KEYWORDS = [
    # Chức danh công việc (Job Roles)
    "software engineer", "developer", "backend developer", "frontend developer", "fullstack developer",
    "mobile developer", "devops engineer", "data engineer", "data scientist", "ai engineer",
    "qa engineer", "qc engineer", "tester", "product owner", "project manager", "scrum master",
    "tech lead", "team lead", "solution architect", "lập trình viên", "kỹ sư phần mềm",
    "chuyên viên", "nhân viên", "thực tập sinh", "intern", "fresher", "junior", "senior",
    # Tên công ty / nền tảng tuyển dụng
    "topcv", "vietnamworks", "itviec", "linkedin", "fpt", "viettel", "vnpt", "vng",
    "shopee", "tiki", "lazada", "momo", "vnpay", "grab", "tập đoàn", "công ty",
    # Chế độ, phúc lợi & hành chính
    "bhxh", "bhyt", "lương tháng 13", "thưởng tết", "phụ cấp", "cơm trưa", "du lịch hàng năm",
    "khám sức khỏe", "teambuilding", "macbook", "laptop", "gửi xe miễn phí", "thời gian làm việc",
    # Kỹ năng mềm ngoài phạm vi kỹ thuật (Tiếng Việt & Tiếng Anh) & hành chính
    "chăm chỉ", "trung thực", "nhiệt tình", "hòa đồng", "chịu được áp lực", "ham học hỏi",
    "tinh thần trách nhiệm", "giao tiếp tốt", "kỹ năng thuyết trình", "làm việc độc lập",
    "phối hợp", "hướng dẫn", "hướng dẫn nhân viên", "quản lý nhân sự", "chăm sóc khách hàng",
    "cơ sở vật chất", "văn phòng phẩm", "thiết bị văn phòng", "tài sản công ty",
    "communication", "team player", "teamwork", "hardworking", "problem solving",
    "logical thinking", "learning ability", "responsibility", "smart", "agile", "honest", "careful",
    "service-oriented", "sense of responsibility", "analytical thinking",
    "guide new employees", "administrative", "facilities", "solving problems", "customer service"
]

# 3. Chuẩn hóa Type hợp lệ
VALID_TYPES = {"TECHNOLOGY", "ABILITY"}
TYPE_SYNONYMS = {
    "TECH": "TECHNOLOGY",
    "TOOL": "TECHNOLOGY",
    "FRAMEWORK": "TECHNOLOGY",
    "LANGUAGE": "TECHNOLOGY",
    "DATABASE": "TECHNOLOGY",
    "CLOUD": "TECHNOLOGY",
    "SKILL": "ABILITY",
    "ACTION": "ABILITY",
    "COMPETENCE": "ABILITY"
}


# 4. Luật kiểm định ngữ cảnh Lớp 6 (Context, Section Scope & Negation Guard)
BENEFITS_SECTION_RE = re.compile(
    r"(?:quyền\s+lợi\s+được\s+hưởng|chế\s+độ\s+phúc\s+lợi|phúc\s+lợi\s+nhân\s+viên"
    r"|cách\s+thức\s+ứng\s+tuyển|hồ\s+sơ\s+ứng\s+tuyển"
    r"|\bbenefits\s*:|\bwhat\s+we\s+offer\b|\bperks\s+and\s+benefits\b|\bhow\s+to\s+apply\b)",
    re.IGNORECASE,
)

REQUIREMENTS_SECTION_RE = re.compile(
    r"(?:yêu\s+cầu\s+ứng\s+viên|yêu\s+cầu\s+công\s+việc|mô\s+tả\s+công\s+việc|nhiệm\s+vụ\s+chính"
    r"|\brequirements\b|\bqualifications\b|\bjob\s+description\b|\bresponsibilities\b|\bkey\s+skills\b)",
    re.IGNORECASE,
)

NEGATION_PRE_CLAUSE_RE = re.compile(
    r"(?:không\s+yêu\s+cầu|không\s+cần(?:\s+phải)?|chưa\s+cần|miễn\s+(?:yêu\s+cầu\s+)?kinh\s+nghiệm"
    r"|not\s+(?:required|mandatory|necessary)\s+(?:to\s+(?:know|have|use))?"
    r"|(?:do|does)\s+not\s+require|no\s+(?:prior\s+)?(?:experience|knowledge)\s+(?:in|with|of))"
    r"\s+[^.\n;()]{0,42}$",
    re.IGNORECASE,
)

NEGATION_POST_CLAUSE_RE = re.compile(
    r"^\s*(?:là\s+không\s+(?:bắt\s+buộc|cần\s+thiết|yêu\s+cầu)"
    r"|is\s+not\s+(?:required|mandatory|needed)"
    r"|\(\s*(?:không\s+yêu\s+cầu|not\s+required)\s*\))",
    re.IGNORECASE,
)

NON_SKILL_DEMOGRAPHIC_OR_BENEFIT_RE = re.compile(
    r"(?:^\d+\s*[–\-+]\s*\d*\s*(?:năm|years?)\b"
    r"|\b\d+%\s*(?:targeted\s+)?(?:income|salary|lương)\b"
    r"|\b(?:annual\s+leaves?|13(?:th|-month)\s+salary|probation(?:ary)?\s+period|performance\s+checkpoint)\b"
    r"|\b(?:tốt\s+nghiệp\s+(?:đại\s+học|cao\s+đẳng)|bằng\s+cấp|độ\s+tuổi|giới\s+tính\s+nam|thử\s+việc)\b)",
    re.IGNORECASE,
)


@dataclass
class VerificationResult:
    is_valid: bool
    status: str                         # ACCEPTED | MODIFIED | REJECTED
    skill: str
    evidence: str
    type: str                           # TECHNOLOGY | ABILITY
    context: str                        # required | preferred | mentioned
    start_char: Optional[int] = None
    end_char: Optional[int] = None
    issues: List[str] = field(default_factory=list)
    rejection_reason: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class SkillExtractionVerifier:
    """
    Bộ thẩm định kỹ năng trích xuất 6 bước độc lập và tất định (kèm cờ Ablation từng lớp).
    """

    def __init__(
        self,
        case_sensitive_evidence: bool = False,
        enable_evidence_check: bool = True,
        enable_boundary_check: bool = True,
        enable_type_check: bool = True,
        enable_negative_rules: bool = True,
        enable_dedup: bool = True,
        enable_context_guard: bool = True,
        use_llm_context_judge: bool = False,
        ollama_model: str = "qwen2.5:3b",
    ):
        self.case_sensitive = case_sensitive_evidence
        self.enable_evidence_check = enable_evidence_check
        self.enable_boundary_check = enable_boundary_check
        self.enable_type_check = enable_type_check
        self.enable_negative_rules = enable_negative_rules
        self.enable_dedup = enable_dedup
        self.enable_context_guard = enable_context_guard
        self.use_llm_context_judge = use_llm_context_judge
        self.ollama_model = ollama_model

    def _find_all_occurrences(self, source_text: str, needle: str) -> List[int]:
        """Tìm tất cả vị trí xuất hiện của span trong văn bản gốc để tránh bắt nhầm 1 chỗ phủ định."""
        if not needle:
            return []
        hay = source_text if self.case_sensitive else source_text.lower()
        sub = needle if self.case_sensitive else needle.lower()
        positions: List[int] = []
        start = 0
        while True:
            pos = hay.find(sub, start)
            if pos == -1:
                break
            positions.append(pos)
            start = pos + max(1, len(sub))
            if len(positions) >= 8:
                break
        return positions

    def _llm_judge_context_entailment(self, skill: str, snippet: str) -> Optional[bool]:
        """
        Tùy chọn nâng cao (Layer 6b): Gọi LLM cục bộ (qwen2.5:3b) kiểm định kéo theo ngữ cảnh
        cho các ca biên giới (borderline): True nếu thực sự là yêu cầu/năng lực, False nếu phủ định/phúc lợi.
        """
        ollama_host = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
        prompt = (
            "You are a strict HR skill verifier. Given a job/project text snippet and a candidate skill, "
            "determine if the snippet genuinely REQUIRES or DESCRIBES the skill as a technical/job competency "
            "(return true), OR if the skill is NEGATED ('not required', 'không yêu cầu') or merely a company "
            "benefit/perk/demographic rule (return false).\n"
            f"Candidate Skill: {skill}\n"
            f"Snippet: {snippet}\n"
            'Respond ONLY with JSON: {"valid_requirement": true} or {"valid_requirement": false}'
        )
        payload = {
            "model": self.ollama_model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.0, "num_predict": 32},
        }
        try:
            req = urllib.request.Request(
                f"{ollama_host}/api/generate",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            parsed = json.loads(body.get("response", "{}"))
            if "valid_requirement" in parsed:
                return bool(parsed["valid_requirement"])
        except Exception:
            return None
        return None

    def check_context_and_negation(
        self,
        skill: str,
        evidence: str,
        source_text: str,
        start_char: Optional[int],
    ) -> Optional[tuple]:
        """
        [LỚP 6]: Kiểm định Ngữ cảnh, Phạm vi Mục (Section Scope) & Phủ định (Negation Guard).
        Trả về (issue_code, reason_text) nếu cần loại bỏ; trả về None nếu hợp lệ.
        """
        # 6.1 Kiểm tra span quá dài dạng nguyên câu hành chính hoặc phúc lợi/nhân khẩu học
        word_count = len(skill.split())
        if NON_SKILL_DEMOGRAPHIC_OR_BENEFIT_RE.search(skill):
            return (
                "CONTEXT_NON_SKILL_BENEFIT_OR_DEMOGRAPHIC",
                f"Lớp 6 (Context): '{skill}' là thông tin phúc lợi/kinh nghiệm/nhân khẩu học, không phải kỹ năng",
            )
        if word_count > 8:
            return (
                "CONTEXT_OVERLONG_SENTENCE_SPAN",
                f"Lớp 6 (Context): '{skill}' dài {word_count} từ (nguyên câu mô tả hành vi/nhiệm vụ thay vì kỹ năng nguyên tử)",
            )

        if not source_text or start_char is None or start_char < 0:
            return None

        # Tìm toàn bộ vị trí xuất hiện: chỉ loại nếu MỌI lần xuất hiện đều rơi vào mục Phúc lợi hoặc bị phủ định
        positions = self._find_all_occurrences(source_text, evidence)
        if not positions:
            positions = self._find_all_occurrences(source_text, skill)
        if not positions:
            positions = [start_char]

        all_in_benefits = True
        all_negated = True
        sample_snippet = ""

        for pos in positions:
            before_text = source_text[:pos]
            last_ben = list(BENEFITS_SECTION_RE.finditer(before_text))
            last_req = list(REQUIREMENTS_SECTION_RE.finditer(before_text))
            in_ben = bool(last_ben and (not last_req or last_ben[-1].start() > last_req[-1].start()))
            if not in_ben:
                all_in_benefits = False

            pre_clause = source_text[max(0, pos - 75):pos]
            # Chặn ngược về dấu chấm/xuống dòng gần nhất để chỉ xét cùng mệnh đề
            pre_clause = re.split(r"[\n.!?;]", pre_clause)[-1]
            post_clause = source_text[pos + len(evidence):min(len(source_text), pos + len(evidence) + 50)]
            post_clause = re.split(r"[\n.!?;]", post_clause)[0]

            is_neg = bool(NEGATION_PRE_CLAUSE_RE.search(pre_clause) or NEGATION_POST_CLAUSE_RE.search(post_clause))
            if not is_neg:
                all_negated = False
            if not sample_snippet:
                sample_snippet = source_text[max(0, pos - 80):min(len(source_text), pos + len(evidence) + 60)].replace("\n", " ")

        if all_in_benefits:
            return (
                "CONTEXT_BENEFITS_OR_APPLY_SECTION",
                f"Lớp 6 (Context): '{skill}' chỉ xuất hiện trong mục Quyền lợi/Phúc lợi/Cách thức ứng tuyển",
            )

        if all_negated:
            return (
                "CONTEXT_NEGATED_SKILL",
                f"Lớp 6 (Negation): '{skill}' bị phủ định trực tiếp trong ngữ cảnh ('không yêu cầu / not required')",
            )

        # 6.2 Tùy chọn LLM Context Judge cho ca biên giới (cụm từ 6-8 từ hoặc gần dấu hiệu phủ định mềm)
        if self.use_llm_context_judge and (
            word_count >= 6
            or re.search(r"(?:không\s+bắt\s+buộc|ưu\s+tiên\s+nhưng|môi\s+trường|lương|thưởng)", sample_snippet, re.I)
        ):
            verdict = self._llm_judge_context_entailment(skill, sample_snippet)
            if verdict is False:
                return (
                    "CONTEXT_LLM_ENTAILMENT_REJECT",
                    f"Lớp 6b (LLM Context Judge): Ngữ cảnh không xác nhận '{skill}' là yêu cầu kỹ năng thực sự",
                )

        return None

    def clean_boundary(self, text: str) -> str:
        """Cắt bỏ filler words / từ đệm đầu câu để thu về Minimal Meaningful Span."""
        cleaned = text.strip()
        for pattern in FILLER_PATTERNS:
            cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE).strip()
        # Loại bỏ dấu câu thừa đầu và cuối span (bảo vệ .NET, .NET Core)
        if not cleaned.lower().startswith(".net"):
            cleaned = re.sub(r"^[\s,;:.\-–—]+", "", cleaned)
        cleaned = re.sub(r"[\s,;:.\-–—]+$", "", cleaned)
        return cleaned

    def check_negative_rules(self, skill: str, evidence: str) -> Optional[str]:
        """Kiểm tra vi phạm Negative Rules (chức danh, phúc lợi, cty, soft skills)."""
        lower_skill = skill.lower().strip()
        lower_evidence = evidence.lower().strip()

        for neg in NEGATIVE_KEYWORDS:
            # So sánh chính xác hoặc là cụm từ chính
            if lower_skill == neg or lower_evidence == neg:
                return f"Vi phạm Negative Rule: trùng với từ cấm/chức danh/phúc lợi '{neg}'"
            if lower_skill.startswith(neg + " ") or lower_skill.endswith(" " + neg):
                return f"Vi phạm Negative Rule: chứa chức danh/từ cấm '{neg}'"
            if len(neg.split()) >= 2 and (neg in lower_skill or neg in lower_evidence):
                return f"Vi phạm Negative Rule: chứa cụm từ cấm/kỹ năng mềm '{neg}'"

        return None

    def verify_single(self, candidate: Dict[str, Any], source_text: str) -> VerificationResult:
        """
        Thực hiện kiểm định chi tiết cho một candidate skill.
        """
        issues: List[str] = []
        raw_evidence = (candidate.get("evidence") or "").strip()
        raw_skill = (candidate.get("skill") or "").strip()
        raw_type = (candidate.get("type") or "TECHNOLOGY").strip().upper()
        raw_context = (candidate.get("context") or "required").strip().lower()

        # [BƯỚC 1]: Kiểm tra Evidence tồn tại (Evidence exists?)
        start_char: Optional[int] = None
        end_char: Optional[int] = None
        if self.enable_evidence_check:
            if not raw_evidence:
                return VerificationResult(
                    is_valid=False,
                    status="REJECTED",
                    skill=raw_skill,
                    evidence=raw_evidence,
                    type=raw_type,
                    context=raw_context,
                    issues=["EMPTY_EVIDENCE"],
                    rejection_reason="Evidence rỗng"
                )

            # 1.1 Tìm vị trí xuất hiện trực tiếp của evidence trong source_text
            if self.case_sensitive:
                idx = source_text.find(raw_evidence)
            else:
                idx = source_text.lower().find(raw_evidence.lower())

            # 1.2 Nếu không thấy do khác biệt ngắt dòng/dấu cách, chuẩn hóa khoảng trắng để tìm
            if idx == -1:
                norm_source = re.sub(r"\s+", " ", source_text).lower()
                norm_ev = re.sub(r"\s+", " ", raw_evidence).lower()
                idx_norm = norm_source.find(norm_ev)
                if idx_norm != -1:
                    idx = idx_norm
                else:
                    # 1.3 Dự phòng: nếu evidence bị LLM cắt lệch nhưng tên kỹ năng cốt lõi có trong văn bản
                    norm_sk = re.sub(r"\s+", " ", raw_skill).lower()
                    clean_sk = self.clean_boundary(raw_skill).lower()
                    if (len(norm_sk) >= 2 or norm_sk.upper() in {"C", "R"}) and norm_source.find(norm_sk) != -1:
                        idx = norm_source.find(norm_sk)
                        raw_evidence = raw_skill
                    elif len(clean_sk) >= 2 and norm_source.find(clean_sk) != -1:
                        idx = norm_source.find(clean_sk)
                        raw_evidence = clean_sk

            if idx == -1:
                return VerificationResult(
                    is_valid=False,
                    status="REJECTED",
                    skill=raw_skill,
                    evidence=raw_evidence,
                    type=raw_type,
                    context=raw_context,
                    issues=["HALLUCINATION_EVIDENCE_NOT_FOUND"],
                    rejection_reason=f"Ảo giác (Hallucination): evidence '{raw_evidence}' không tồn tại trong văn bản gốc"
                )

            start_char = idx
            end_char = idx + len(raw_evidence)
        else:
            idx_raw = source_text.lower().find((raw_evidence or raw_skill).lower()) if (raw_evidence or raw_skill) else -1
            if idx_raw != -1:
                start_char = idx_raw
                end_char = idx_raw + len(raw_evidence or raw_skill)

        # [BƯỚC 2]: Kiểm tra và cắt tỉa ranh giới (Valid boundary / Minimal span)
        is_modified = False
        if self.enable_boundary_check:
            cleaned_evidence = self.clean_boundary(raw_evidence)
            cleaned_skill = self.clean_boundary(raw_skill)

            if cleaned_evidence != raw_evidence or cleaned_skill != raw_skill:
                issues.append("TRIMMED_FILLER_WORDS")
                is_modified = True

            if len(cleaned_skill) < 2 and cleaned_skill.upper() not in {"C", "R"}:
                return VerificationResult(
                    is_valid=False,
                    status="REJECTED",
                    skill=cleaned_skill,
                    evidence=cleaned_evidence,
                    type=raw_type,
                    context=raw_context,
                    issues=["BOUNDARY_TOO_SHORT"],
                    rejection_reason="Sau khi cắt tỉa từ đệm, độ dài kỹ năng quá ngắn (< 2 ký tự)"
                )
        else:
            cleaned_evidence = raw_evidence
            cleaned_skill = raw_skill

        # [BƯỚC 3]: Kiểm tra Type hợp lệ (Valid type?)
        final_type = TYPE_SYNONYMS.get(raw_type, raw_type)
        if self.enable_type_check and final_type not in VALID_TYPES:
            return VerificationResult(
                is_valid=False,
                status="REJECTED",
                skill=cleaned_skill,
                evidence=cleaned_evidence,
                type=raw_type,
                context=raw_context,
                issues=["INVALID_TAXONOMY_TYPE"],
                rejection_reason=f"Type '{raw_type}' không thuộc taxonomy chuẩn (chỉ chấp nhận TECHNOLOGY hoặc ABILITY)"
            )

        # [BƯỚC 4]: Kiểm tra Negative Rules & Hallucination
        if self.enable_negative_rules:
            neg_reason = self.check_negative_rules(cleaned_skill, cleaned_evidence)
            if neg_reason:
                return VerificationResult(
                    is_valid=False,
                    status="REJECTED",
                    skill=cleaned_skill,
                    evidence=cleaned_evidence,
                    type=final_type,
                    context=raw_context,
                    issues=["VIOLATE_NEGATIVE_RULES"],
                    rejection_reason=neg_reason
                )

        # [BƯỚC 6]: Kiểm định Ngữ cảnh, Phạm vi Mục & Phủ định (Context & Negation Guard)
        if self.enable_context_guard:
            ctx_hit = self.check_context_and_negation(
                skill=cleaned_skill,
                evidence=cleaned_evidence,
                source_text=source_text,
                start_char=start_char,
            )
            if ctx_hit is not None:
                ctx_issue, ctx_reason = ctx_hit
                return VerificationResult(
                    is_valid=False,
                    status="REJECTED",
                    skill=cleaned_skill,
                    evidence=cleaned_evidence,
                    type=final_type,
                    context=raw_context,
                    start_char=start_char,
                    end_char=end_char,
                    issues=[ctx_issue],
                    rejection_reason=ctx_reason
                )

        # Hợp lệ
        return VerificationResult(
            is_valid=True,
            status="MODIFIED" if is_modified else "ACCEPTED",
            skill=cleaned_skill,
            evidence=cleaned_evidence,
            type=final_type,
            context=raw_context,
            start_char=start_char,
            end_char=end_char,
            issues=issues,
            rejection_reason=None
        )

    def verify_document_skills(
        self,
        candidates: List[Dict[str, Any]],
        source_text: str
    ) -> List[VerificationResult]:
        """
        Kiểm định toàn bộ danh sách candidate skills của một tài liệu,
        bao gồm tách chuỗi gộp (Compound splitting) và khử trùng lặp (Deduplication).
        """
        # 0. Tách nhỏ các candidate gộp (Compound entities split: '/', ',', ';')
        expanded_candidates: List[Dict[str, Any]] = []
        PROTECTED_COMPOUNDS = {"CI/CD", "TCP/IP", "I/O", "OS/2", "PL/SQL", ".NET", "ASPNET", "ASP.NET"}

        def split_compound_technology(skill_str: str) -> List[str]:
            if skill_str.upper() in PROTECTED_COMPOUNDS or skill_str.upper() == "R&D":
                return [skill_str]
            # Tách dấu phẩy, chấm phẩy, hoặc liên từ "và", "and", "&"
            level1 = re.split(r"[,;]|\s+(?:và|and|&)\s+", skill_str, flags=re.IGNORECASE)
            results = []
            for item in level1:
                item = re.sub(r"^[(\[{]+|[)\]}]+$", "", item.strip()).strip()
                if not item or len(item) < 2 or item.lower() in {"etc", "v.v", "vv"}:
                    continue
                # Tách gạch chéo '/' nếu không phải chuỗi bảo vệ
                if "/" in item and item.upper() not in PROTECTED_COMPOUNDS:
                    sl_parts = [re.sub(r"^[(\[{]+|[)\]}]+$", "", p.strip()).strip() for p in item.split("/")]
                    results.extend([p for p in sl_parts if len(p) >= 2])
                else:
                    results.append(item)
            return results or [skill_str]

        for cand in candidates:
            sk = (cand.get("skill") or "").strip()
            c_type = (cand.get("type") or "TECHNOLOGY").strip().upper()

            # Tách gộp cho thực thể công nghệ
            if c_type != "ABILITY" and ("," in sk or ";" in sk or "/" in sk or re.search(r"\s+(?:và|and|&)\s+", sk, re.IGNORECASE)):
                sub_parts = split_compound_technology(sk)
                if len(sub_parts) > 1:
                    for p in sub_parts:
                        new_c = dict(cand)
                        new_c["skill"] = p
                        new_c["evidence"] = p if p.lower() in source_text.lower() else cand.get("evidence", p)
                        expanded_candidates.append(new_c)
                    continue

            expanded_candidates.append(cand)


        verified_list: List[VerificationResult] = []
        seen_skills: Dict[str, VerificationResult] = {}

        # Mức độ ưu tiên của context khi gộp trùng lặp
        context_priority = {"required": 3, "preferred": 2, "mentioned": 1}

        for cand in expanded_candidates:
            res = self.verify_single(cand, source_text)
            if not res.is_valid:
                verified_list.append(res)
                continue

            # [BƯỚC 5]: Kiểm tra trùng lặp (Duplicate Check) theo chuẩn hóa chữ thường + type
            key = f"{res.skill.lower()}::{res.type}"
            if self.enable_dedup and key in seen_skills:
                # Trùng lặp! Cập nhật context nếu candidate mới có độ ưu tiên cao hơn
                existing = seen_skills[key]
                existing.issues.append(f"DUPLICATE_MERGED_FROM_{res.evidence}")
                if context_priority.get(res.context, 1) > context_priority.get(existing.context, 1):
                    existing.context = res.context
                # Bản ghi hiện tại bị đánh dấu là trùng lặp đã gộp
                res.is_valid = False
                res.status = "REJECTED"
                res.issues.append("DUPLICATE_SKILL_REMOVED")
                res.rejection_reason = f"Trùng lặp với kỹ năng đã duyệt trước đó '{existing.skill}'"
                verified_list.append(res)
            else:
                seen_skills[key] = res
                verified_list.append(res)

        return verified_list
