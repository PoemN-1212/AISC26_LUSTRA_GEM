"""
GEM Skill Normalizer (Module Chuẩn hóa thực thể kỹ năng)
Dự án GEM (LUSTRA_GEM) - UIT AISC'26
Chức năng: Ánh xạ thực thể thô (extracted skill) về Canonical Skill chuẩn và phân loại danh mục.
"""

import re
from typing import Tuple, Optional, Dict, Any
from gem_pipeline.normalization.aliases import CANONICAL_ALIASES_MAP


class SkillNormalizer:
    """
    Chuẩn hóa các cách viết khác nhau của cùng một kỹ năng về tên chuẩn (Canonical Skill).
    Áp dụng 4 tầng kiểm tra (Hybrid RAG-Assisted Ontology Linking):
    1. Exact Alias Lookup (Tra cứu từ điển chuẩn hóa O(1))
    2. Version Stripping & Regex Heuristics (Gọt số phiên bản: Python 3.10 -> Python)
    3. Cached & Semantic RAG Ontology Linking (BGE-M3 Top-5 Retrieval + LLM Disambiguator cho OOD)
    4. Title-casing & Formatting Fallback (Tạo nút NEW_CONCEPT an toàn khi offline)
    """

    def __init__(self, enable_semantic_linking: bool = False):
        self.aliases_map = CANONICAL_ALIASES_MAP
        self.enable_semantic_linking = enable_semantic_linking
        self._linker = None

    def _get_linker(self):
        if self._linker is None:
            from gem_pipeline.normalization.ontology_linker import SemanticOntologyLinker
            self._linker = SemanticOntologyLinker()
        return self._linker

    def normalize(
        self,
        raw_skill: str,
        skill_type: str = "TECHNOLOGY",
        use_semantic: Optional[bool] = None,
    ) -> Tuple[str, str, float]:
        """
        Chuẩn hóa một kỹ năng thô.
        
        Args:
            raw_skill: Chuỗi kỹ năng thô (ví dụ: 'reactjs', 'Postgres', 'Python 3.11')
            skill_type: 'TECHNOLOGY' hoặc 'ABILITY'
            
        Returns:
            Tuple[canonical_name, category, confidence]
        """
        if not raw_skill or not raw_skill.strip():
            return "", "OTHER", 0.0

        cleaned = raw_skill.strip()
        cleaned_lower = cleaned.lower()

        # Đối với nhóm ABILITY (Năng lực / Hành động kỹ thuật)
        if skill_type.upper() == "ABILITY":
            # Chuẩn hóa khoảng trắng và viết thường
            norm_ability = " ".join(cleaned.split()).lower()
            return norm_ability, "ABILITY", 1.0

        # TẦNG 1: Tra cứu từ điển trực tiếp
        if cleaned_lower in self.aliases_map:
            canonical_name, category = self.aliases_map[cleaned_lower]
            return canonical_name, category, 1.0

        # TẦNG 2: Gọt số phiên bản và ký tự thừa
        # Ví dụ: "Python 3.x", "React 18", "Java 17", "Vue 3", "Bootstrap v5"
        version_stripped = re.sub(r"\s+(?:v|version\s*)?(\d+(?:\.\d+)*(?:\.x)?)$", "", cleaned_lower, flags=re.IGNORECASE).strip()
        if version_stripped in self.aliases_map:
            canonical_name, category = self.aliases_map[version_stripped]
            return canonical_name, category, 0.95

        # Tách gạch chéo hoặc dấu phẩy nếu còn sót (lấy phần đầu)
        if "/" in cleaned_lower:
            parts = [p.strip() for p in cleaned_lower.split("/") if p.strip()]
            if parts and parts[0] in self.aliases_map:
                canonical_name, category = self.aliases_map[parts[0]]
                return canonical_name, category, 0.9

        # TẦNG 3: Hybrid RAG-Assisted Ontology Linking (Tra cứu cache O(1) trước, gọi BGE-M3 + LLM nếu bật)
        linker = self._get_linker()
        cached_link = linker.lookup_cached(cleaned_lower)
        if cached_link is not None:
            return (
                cached_link["canonical_name"],
                cached_link["category"],
                float(cached_link.get("confidence", 0.85)),
            )

        run_semantic = self.enable_semantic_linking if use_semantic is None else use_semantic
        if run_semantic:
            linked = linker.link_ood_skill(cleaned, use_llm_disambiguator=True, save_cache=True)
            return (
                linked["canonical_name"],
                linked["category"],
                float(linked.get("confidence", 0.82)),
            )

        # TẦNG 4: Fallback định dạng chuẩn hóa (khi offline hoặc không bật semantic online)
        # Bảo toàn CamelCase kỹ thuật (vd: LangGraph, DuckDB, FastAPI, vLLM)
        if any(ch.isupper() for ch in cleaned[1:]) and " " not in cleaned:
            fallback_name = cleaned
        elif cleaned.isupper() or len(cleaned) <= 4:
            fallback_name = cleaned.upper()
        else:
            fallback_name = cleaned.title()

        return fallback_name, "TECHNOLOGY_GENERAL", 0.7

    def normalize_detailed(self, raw_skill: str, skill_type: str = "TECHNOLOGY") -> Dict[str, Any]:
        """Trả về thông tin chi tiết kèm tầng khớp (tier) phục vụ audit & benchmark khoa học."""
        cleaned = (raw_skill or "").strip()
        if not cleaned:
            return {"canonical_name": "", "category": "OTHER", "confidence": 0.0, "tier": "EMPTY"}
        if skill_type.upper() == "ABILITY":
            return {"canonical_name": " ".join(cleaned.split()).lower(), "category": "ABILITY", "confidence": 1.0, "tier": "ABILITY"}

        low = cleaned.lower()
        if low in self.aliases_map:
            c, cat = self.aliases_map[low]
            return {"canonical_name": c, "category": cat, "confidence": 1.0, "tier": "T1_EXACT_ALIAS"}

        vs = re.sub(r"\s+(?:v|version\s*)?(\d+(?:\.\d+)*(?:\.x)?)$", "", low, flags=re.IGNORECASE).strip()
        if vs in self.aliases_map:
            c, cat = self.aliases_map[vs]
            return {"canonical_name": c, "category": cat, "confidence": 0.95, "tier": "T2_VERSION_STRIP"}

        if "/" in low:
            parts = [p.strip() for p in low.split("/") if p.strip()]
            if parts and parts[0] in self.aliases_map:
                c, cat = self.aliases_map[parts[0]]
                return {"canonical_name": c, "category": cat, "confidence": 0.9, "tier": "T2_SLASH_SPLIT"}

        linked = self._get_linker().link_ood_skill(cleaned, use_llm_disambiguator=True, save_cache=True)
        return {
            "canonical_name": linked["canonical_name"],
            "category": linked["category"],
            "confidence": linked["confidence"],
            "tier": f"T3_{linked['decision']}",
            "top_cosine": linked.get("top_cosine", 0.0),
            "top_candidate": linked.get("top_candidate"),
        }


# Khởi tạo singleton instance
normalizer = SkillNormalizer()
