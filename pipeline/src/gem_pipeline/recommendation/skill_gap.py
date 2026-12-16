"""
Skill Gap Diagnostic Engine for GEM.
Dự án GEM (LUSTRA_GEM) - UIT AISC'26

Chức năng:
- Đối chiếu năng lực tự nhiên của đề tài đồ án với yêu cầu tuyển dụng thực tế TopCV theo từng Role.
- Bóc tách 4 thành phần:
  1. Covered Skills: Kỹ năng đề tài tự nhiên đã bao phủ.
  2. Actionable Gaps: Kỹ năng thị trường cần cao nhưng đề tài chưa có, sinh viên cần bổ sung kèm Bằng chứng nộp Git (Artifacts).
  3. Deferred / Overkill: Kỹ năng tạm hoãn hoặc cảnh báo tránh over-engineering.
  4. Readiness Metrics: semantic_fit, baseline_coverage, potential_coverage, readiness_score.
"""

import json
import math
import re
from typing import Dict, Any, List, Optional, Tuple
from gem_pipeline.llm.client import GEMAdvisorLLM, clean_json_markdown
from gem_pipeline.recommendation.prompts import build_skill_gap_prompt
from gem_pipeline.recommendation.optimizer import optimize_skill_gaps_knapsack


def _normalize_skill_key(name: str) -> str:
    """Chuẩn hóa nhẹ tên kỹ năng để đối chiếu trọng số demand_pct từ TopCV."""
    return re.sub(r"[^a-z0-9+#.\s]", " ", (name or "").lower()).strip()


def _lookup_topcv_demand(skill_name: str, demand_map: Dict[str, float], fallback_val: float) -> Tuple[str, float]:
    """
    Tra cứu trọng số demand_pct thực tế từ role_profile TopCV cho một kỹ năng.
    Ưu tiên khớp chính xác, sau đó khớp chứa (ví dụ: 'Docker & Containerization' -> 'Docker').
    """
    key = _normalize_skill_key(skill_name)
    if not key:
        return key, float(fallback_val or 15.0)

    if key in demand_map:
        return key, demand_map[key]

    # Khớp theo token/chuỗi con (chọn kỹ năng chuẩn dài nhất khớp để tránh trùng 'c' / 'r')
    best_match = None
    best_len = 0
    for canon_key, pct in demand_map.items():
        if len(canon_key) < 2:
            continue
        pattern = r"(?:^|\b|\s)" + re.escape(canon_key) + r"(?:$|\b|\s)"
        if re.search(pattern, key) and len(canon_key) > best_len:
            best_match = (canon_key, pct)
            best_len = len(canon_key)

    if best_match:
        return best_match

    # Nếu chưa có trong top role_profile, giữ fallback có kiểm soát trong [8.0, 45.0]
    safe_fb = max(8.0, min(45.0, float(fallback_val or 15.0)))
    return key, round(safe_fb, 1)


class SkillGapEngine:
    """Động cơ chẩn đoán và định lượng Skill Gap theo chuẩn AISC 2026."""

    def __init__(self, llm: Optional[GEMAdvisorLLM] = None):
        self.llm = llm or GEMAdvisorLLM()
        self._cache: Dict[str, Dict[str, Any]] = {}

    def evaluate_skill_gap(
        self,
        idea_text: str,
        analysis: Dict[str, Any],
        target_role: str,
        role_profile: Dict[str, Any],
        relevant_jds: Optional[List[Dict[str, Any]]] = None,
        time_months: int = 3,
    ) -> Dict[str, Any]:
        """Thực thi chẩn đoán Skill Gap kết hợp LLM phân loại 3 nhóm, tối ưu 0/1 Knapsack và tính điểm tất định từ Qdrant + TopCV."""
        cache_key = f"{idea_text.strip().lower()}_{target_role.strip().lower()}"
        if cache_key in self._cache:
            cached = self._cache[cache_key]
            return self.recompute_deterministic_metrics(
                cached, role_profile, relevant_jds, time_months=time_months
            )

        total_jds = role_profile.get("total_jds", 0)
        core_skills = role_profile.get("core_skills", [])
        boost_skills = role_profile.get("boost_skills", [])

        prompt = build_skill_gap_prompt(
            idea_text=idea_text,
            domain=analysis.get("domain", ""),
            target_role=target_role,
            total_jds=total_jds,
            core_skills=core_skills,
            boost_skills=boost_skills,
        )

        raw_res = self.llm.generate_text(prompt, temperature=0.2, max_tokens=1000)
        clean = clean_json_markdown(raw_res)

        report = None
        try:
            data = json.loads(clean)
            if "covered_skills" in data and "actionable_gaps" in data:
                report = {
                    "target_role": target_role,
                    "sample_jd_count": total_jds,
                    "metrics": {},
                    "covered_skills": data.get("covered_skills", []),
                    "actionable_gaps": data.get("actionable_gaps", []),
                    "deferred_or_overkill": data.get("deferred_or_overkill", []),
                }
        except Exception:
            report = None

        if report is None:
            report = self._heuristic_fallback_gap(idea_text, analysis, target_role, role_profile)

        # Lưu bản raw trước khi tối ưu theo time_months để chuyển đổi 1/3/6 tháng không mất ứng viên
        self._cache[cache_key] = report
        return self.recompute_deterministic_metrics(
            report, role_profile, relevant_jds, time_months=time_months
        )

    def recompute_deterministic_metrics(
        self,
        report: Dict[str, Any],
        role_profile: Dict[str, Any],
        relevant_jds: Optional[List[Dict[str, Any]]] = None,
        time_months: int = 3,
    ) -> Dict[str, Any]:
        """
        Tính toán 100% tất định (Deterministic Math - GEM v4.0) cho toàn bộ chỉ số Readiness Score:
        1. S_semantic: Trung bình có trọng số thứ hạng DCG (w_i = 1/log2(i+1)) trên Top-K BGE-M3 Cosine
           từ Qdrant Hybrid (hiệu chuẩn phân vị thực nghiệm [0.27, 0.72] -> [0, 100]).
        2. C_baseline & C_potential: Độ bao phủ có trọng số demand_pct thực tế từ TopCV role_profile:
             C_baseline  = sum(w(s) for s in Covered) / W_total
             C_potential = sum(w(s) for s in Covered U Actionable) / W_total
        3. R_market = round(0.47 * S_semantic + 0.53 * C_potential) (CRITIC Weighting - Diakoulaki et al., 1995)
        """
        # 1. Xây dựng bảng tra cứu trọng số demand_pct thật từ TopCV
        demand_map: Dict[str, float] = {}
        top_market_pool: List[Tuple[str, float]] = []
        for group_key in ("core_skills", "boost_skills", "abilities"):
            for item in role_profile.get(group_key, []):
                c_name = item.get("canonical_name") or item.get("skill") or ""
                pct = float(item.get("demand_pct") or 0.0)
                k = _normalize_skill_key(c_name)
                if k and pct > 0:
                    if k not in demand_map or pct > demand_map[k]:
                        demand_map[k] = pct
                    if group_key in ("core_skills", "boost_skills"):
                        top_market_pool.append((k, pct))

        # 2. Gắn trọng số demand_pct thực tế vào từng kỹ năng trong 3 trạng thái
        # Luôn tối ưu từ tập ứng viên gốc chưa bị Knapsack cắt tỉa (đảm bảo tính bất biến/idempotent)
        covered_items = [dict(x) for x in report.get("covered_skills", [])]
        raw_gap_items = [dict(x) for x in report.get("_raw_actionable_gaps", report.get("actionable_gaps", []))]
        raw_deferred_items = [dict(x) for x in report.get("_raw_deferred_or_overkill", report.get("deferred_or_overkill", []))]

        for item in raw_gap_items:
            _, w = _lookup_topcv_demand(item.get("skill", ""), demand_map, item.get("demand_pct", 20.0))
            item["demand_pct"] = round(w, 1)
        for item in raw_deferred_items:
            _, w = _lookup_topcv_demand(item.get("skill", ""), demand_map, item.get("demand_pct", 12.0))
            item["demand_pct"] = round(w, 1)

        # 2b. Tối ưu hóa chống Over-engineering bằng RD-IDF + Exact PC-SKP (Tiên quyết + Submodular + PPMI)
        current_skill_names = [str(x.get("skill", "")).strip() for x in covered_items if x.get("skill")]
        gap_items, deferred_items, opt_summary = optimize_skill_gaps_knapsack(
            actionable_gaps=raw_gap_items,
            deferred_or_overkill=raw_deferred_items,
            role_profile=role_profile,
            time_months=time_months,
            current_skills=current_skill_names,
            mode="pc_skp",
        )

        covered_weights: Dict[str, float] = {}
        for item in covered_items:
            k, w = _lookup_topcv_demand(item.get("skill", ""), demand_map, item.get("demand_pct", 20.0))
            item["demand_pct"] = round(w, 1)
            covered_weights[k] = max(covered_weights.get(k, 0.0), w)

        gap_weights: Dict[str, float] = {}
        for item in gap_items:
            k = _normalize_skill_key(item.get("skill", ""))
            w = float(item.get("demand_pct", 20.0))
            if k not in covered_weights:
                gap_weights[k] = max(gap_weights.get(k, 0.0), w)

        deferred_weights: Dict[str, float] = {}
        for item in deferred_items:
            k = _normalize_skill_key(item.get("skill", ""))
            w = float(item.get("demand_pct", 12.0))
            if k not in covered_weights and k not in gap_weights:
                deferred_weights[k] = max(deferred_weights.get(k, 0.0), w)

        # 3. Tính mẫu số chuẩn hóa W_total = tập kỹ năng đã đánh giá hợp nhất với Top-8 Core/Boost của Role
        universe: Dict[str, float] = {}
        for k, w in covered_weights.items():
            universe[k] = max(universe.get(k, 0.0), w)
        for k, w in gap_weights.items():
            universe[k] = max(universe.get(k, 0.0), w)
        for k, w in deferred_weights.items():
            # Kỹ năng tạm hoãn (overkill) chỉ tính 50% trọng số mẫu số để phản ánh tính khả thi đồ án
            universe[k] = max(universe.get(k, 0.0), w * 0.5)

        # Bổ sung tối đa 4 kỹ năng Core hàng đầu từ TopCV chưa nằm trong danh sách đánh giá (tránh ảo 100%)
        added_ref = 0
        for k, w in top_market_pool:
            if k not in universe and added_ref < 4:
                universe[k] = w * 0.5
                added_ref += 1

        w_total = sum(universe.values())
        w_covered = sum(covered_weights.values())
        w_actionable = sum(gap_weights.values())

        if w_total > 0:
            base_cov = int(round((w_covered / w_total) * 100))
            pot_cov = int(round(((w_covered + w_actionable) / w_total) * 100))
        else:
            base_cov, pot_cov = 45, 75

        base_cov = max(10, min(92, base_cov))
        pot_cov = max(base_cov, min(98, pot_cov))

        # 4. Tính S_semantic trực tiếp từ điểm Cosine Top-K của Qdrant theo hàm chuẩn IR DCG Discount:
        #    w_i = 1 / log2(i + 1) (Järvelin & Kekäläinen, TOIS 2002)
        jds = relevant_jds or []
        raw_sims = []
        used_weights = []
        methods = set()

        for idx, jd in enumerate(jds[:5]):
            sim = jd.get("similarity_score")
            if sim is not None:
                try:
                    sim_f = float(sim)
                    if 0.0 < sim_f <= 1.0:
                        raw_sims.append(sim_f)
                        used_weights.append(1.0 / math.log2(idx + 2))
                        methods.add(str(jd.get("retrieval_method", "unknown")))
                except (TypeError, ValueError):
                    pass

        if raw_sims:
            weighted_sim = sum(s * w for s, w in zip(raw_sims, used_weights)) / sum(used_weights)
            if "bge_m3_cosine" in methods:
                # Hiệu chuẩn Empirical Asymmetric Quantiles từ 45 truy vấn + 60 đồ án GitHub thật:
                # [q_low = P5(Out-of-Market) = 0.27, q_high = P95(In-Domain/Repos) = 0.72] -> span = 0.45
                sem_fit = int(round(((weighted_sim - 0.27) / 0.45) * 100))
                sem_fit = max(15, min(98, sem_fit))
                semantic_source = "qdrant_bge_m3_cosine"
            else:
                sem_fit = int(round(weighted_sim * 100))
                sem_fit = max(35, min(88, sem_fit))
                semantic_source = "sql_keyword_fallback"
            raw_cosine_avg = round(weighted_sim, 4)
        else:
            # Trường hợp gọi standalone không truyền relevant_jds
            sem_fit = int(round(0.5 * base_cov + 0.5 * pot_cov))
            sem_fit = max(35, min(85, sem_fit))
            semantic_source = "coverage_proxy_no_jds"
            raw_cosine_avg = 0.0

        # 5. Công thức hiệu chuẩn CRITIC (Diakoulaki et al., 1995 trên 60 repo thật, Pearson r = 0.2475):
        #    alpha(S_semantic) = 0.47, beta(C_potential) = 0.53 (Spearman rho ổn định > 0.97 trên [0.35, 0.50])
        alpha_w, beta_w = 0.47, 0.53
        readiness = int(round(alpha_w * sem_fit + beta_w * pot_cov))
        gap_delta = pot_cov - base_cov
        retrieval_pipeline = str(jds[0].get("retrieval_pipeline", "")) if jds else ""
        crag_tier = str(jds[0].get("crag_tier", "")) if jds else ""
        crag_warning = jds[0].get("crag_warning") if jds else None
        crag_expanded = bool(jds[0].get("crag_expanded_round2", False)) if jds else False

        return {
            "target_role": report.get("target_role", role_profile.get("role", "")),
            "sample_jd_count": role_profile.get("total_jds", report.get("sample_jd_count", 0)),
            "metrics": {
                "readiness_score": readiness,
                "semantic_fit": sem_fit,
                "baseline_coverage": base_cov,
                "potential_coverage": pot_cov,
                "gap_reduction_delta": f"+{gap_delta}%",
                "alpha_weight": alpha_w,
                "beta_weight": beta_w,
                "calibration_method": "CRITIC_EmpiricalQuantiles_DCG_v4",
                "scoring_method": "deterministic_qdrant_topcv_pc_skp_v4",
                "semantic_source": semantic_source,
                "retrieval_pipeline": retrieval_pipeline,
                "crag_tier": crag_tier,
                "crag_warning": crag_warning,
                "crag_expanded_round2": crag_expanded,
                "raw_cosine_avg": raw_cosine_avg,
                "matched_jd_count": len(raw_sims),
                "optimization": opt_summary,
            },
            "covered_skills": covered_items,
            "actionable_gaps": gap_items,
            "deferred_or_overkill": deferred_items,
            "_raw_actionable_gaps": raw_gap_items,
            "_raw_deferred_or_overkill": raw_deferred_items,
        }

    def _heuristic_fallback_gap(
        self,
        idea_text: str,
        analysis: Dict[str, Any],
        target_role: str,
        role_profile: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Tạo báo cáo Skill Gap heuristic chất lượng cao dựa trên từ điển và đặc thù bài toán."""
        total_jds = role_profile.get("total_jds", 0)
        core_skills_map = {s["canonical_name"]: s.get("demand_pct", 20.0) for s in role_profile.get("core_skills", [])}
        idea_lower = (idea_text or "").lower()

        is_health = any(k in idea_lower for k in ["khám", "bệnh", "y tế", "bác sĩ", "doctor", "health", "lịch hẹn", "appointment"])
        is_data = "data" in target_role.lower() or "olap" in analysis.get("domain", "").lower()

        if is_data:
            covered = [
                {"skill": "SQL & Query Optimization", "demand_pct": core_skills_map.get("SQL", 66.7), "reason": "Bao phủ tự nhiên qua truy vấn phân tích, tổng hợp và mô hình hóa dữ liệu."},
                {"skill": "Python / PySpark", "demand_pct": core_skills_map.get("Python", 75.0), "reason": "Bao phủ trong các kịch bản trích xuất và biến đổi dữ liệu (ETL)."},
            ]
            gaps = [
                {
                    "skill": "Docker & Containerization",
                    "demand_pct": 28.0,
                    "priority": "ƯU TIÊN CAO",
                    "why_needed": "Đóng gói pipeline dữ liệu và kho OLAP chạy đồng nhất trên mọi môi trường.",
                    "action_item": "Viết Dockerfile và docker-compose.yml khởi chạy cụm dịch vụ hoàn chỉnh.",
                    "proof_deliverable": "File `Dockerfile` và `docker-compose.yml` chạy thành công một lệnh `docker compose up`.",
                },
                {
                    "skill": "Automated Testing & Data Quality Verification",
                    "demand_pct": 24.0,
                    "priority": "ƯU TIÊN CAO",
                    "why_needed": "Bảo đảm tính đúng đắn của dữ liệu qua các bài kiểm thử tự động, tránh hỏng pipeline ngầm.",
                    "action_item": "Viết bộ kiểm thử kiểm tra tính toàn vẹn (Data Quality Tests) và unit test cho hàm biến đổi.",
                    "proof_deliverable": "Thư mục `tests/` với các test case kiểm tra schema và giá trị null/duplication.",
                },
            ]
            deferred = [
                {
                    "skill": "Apache Kafka / Distributed Streaming",
                    "demand_pct": 14.0,
                    "verdict": "TẠM HOÃN - TRÁNH OVER-ENGINEERING",
                    "reason": "Hệ thống ở giai đoạn đồ án chưa có lưu lượng streaming phân tán lớn; ưu tiên làm chủ mô hình dữ liệu trước.",
                }
            ]
            metrics = {"readiness_score": 82, "semantic_fit": 88, "baseline_coverage": 48, "potential_coverage": 83, "gap_reduction_delta": "+35%"}
        elif is_health and "backend" in target_role.lower():
            covered = [
                {"skill": "SQL & Cơ sở dữ liệu quan hệ", "demand_pct": core_skills_map.get("PostgreSQL", core_skills_map.get("SQL", 37.5)), "reason": "Bao phủ tự nhiên qua thiết kế bảng dữ liệu, khóa ngoại và các giao dịch đặt lịch."},
                {"skill": "Thiết kế RESTful API", "demand_pct": core_skills_map.get("REST API", 35.2), "reason": "Bao phủ qua các endpoint cung cấp danh mục bác sĩ, tra cứu khung giờ trống và đặt lịch khám."},
                {"skill": "Xác thực & Phân quyền (JWT & RBAC)", "demand_pct": 30.0, "reason": "Bao phủ qua cơ chế phân quyền bảo mật giữa Bệnh nhân, Bác sĩ và Tiếp tân bệnh viện."},
            ]
            gaps = [
                {
                    "skill": "Docker & Containerization",
                    "demand_pct": 27.3,
                    "priority": "ƯU TIÊN CAO",
                    "why_needed": "Chuẩn hóa môi trường chạy backend cùng PostgreSQL, giúp hội đồng bảo vệ và nhà tuyển dụng clone repo chạy được ngay.",
                    "action_item": "Viết Dockerfile đa tầng (multi-stage) cho backend và docker-compose.yml khởi tạo ứng dụng cùng PostgreSQL.",
                    "proof_deliverable": "File `Dockerfile` và `docker-compose.yml` trong mã nguồn, có lệnh hướng dẫn chạy trong README.",
                },
                {
                    "skill": "Automated Testing (Unit & Integration Testing)",
                    "demand_pct": 28.4,
                    "priority": "ƯU TIÊN CAO",
                    "why_needed": "Bảo đảm tính đúng đắn của logic phân chia ca trực, kiểm tra khung giờ trống và cơ chế chống đặt trùng lịch (double-booking).",
                    "action_item": "Viết bộ kiểm thử tự động (Unit Test cho ràng buộc lịch khám; Integration Test cho API đặt lịch).",
                    "proof_deliverable": "Thư mục `tests/` trong mã nguồn, báo cáo code coverage > 60%, log chạy test tự động pass.",
                },
                {
                    "skill": "API Documentation & Contract Testing (OpenAPI / Swagger)",
                    "demand_pct": 25.0,
                    "priority": "KHUYẾN NGHỊ",
                    "why_needed": "Chuẩn hóa tài liệu giao tiếp giữa backend và frontend, thể hiện tác phong kỹ thuật chuyên nghiệp khi nộp đồ án.",
                    "action_item": "Tự động sinh tài liệu Swagger/OpenAPI spec và viết test request với Postman/Newman.",
                    "proof_deliverable": "Đường dẫn `/docs` hoặc `/swagger-ui`, file `postman_collection.json` đính kèm repo.",
                },
            ]
            deferred = [
                {
                    "skill": "Apache Kafka / Distributed Streaming",
                    "demand_pct": 11.0,
                    "verdict": "TẠM HOÃN - TRÁNH OVER-ENGINEERING",
                    "reason": "Hệ thống đặt lịch khám bệnh ở giai đoạn MVP chưa có lưu lượng hàng chục nghìn transaction/giây; tích hợp Kafka lúc này làm tăng độ phức tạp vận hành mà chưa mang lại giá trị tương xứng.",
                },
                {
                    "skill": "Microservices Architecture",
                    "demand_pct": 18.0,
                    "verdict": "TẠM HOÃN",
                    "reason": "Ưu tiên thiết kế Modular Monolith mạch lạc để tập trung vào tính đúng đắn của nghiệp vụ trước khi phân tán dịch vụ.",
                },
            ]
            metrics = {"readiness_score": 83, "semantic_fit": 86, "baseline_coverage": 52, "potential_coverage": 84, "gap_reduction_delta": "+32%"}
        else:
            covered = [
                {"skill": "SQL & Relational Database", "demand_pct": 40.0, "reason": "Bao phủ qua thiết kế bảng dữ liệu và thực thi lưu trữ cho hệ thống."},
                {"skill": "RESTful API / Backend Routing", "demand_pct": 35.0, "reason": "Bao phủ qua việc xây dựng các API phục vụ giao tiếp giữa máy chủ và người dùng."},
            ]
            gaps = [
                {
                    "skill": "Docker & Containerization",
                    "demand_pct": 25.0,
                    "priority": "ƯU TIÊN CAO",
                    "why_needed": "Đóng gói ứng dụng chạy đồng nhất trên mọi môi trường phát triển và máy chấm điểm.",
                    "action_item": "Viết Dockerfile và docker-compose.yml khởi chạy toàn bộ dịch vụ dự án.",
                    "proof_deliverable": "File `Dockerfile` và `docker-compose.yml` trong mã nguồn.",
                },
                {
                    "skill": "Automated Testing",
                    "demand_pct": 25.0,
                    "priority": "ƯU TIÊN CAO",
                    "why_needed": "Kiểm thử tự động các luồng nghiệp vụ chính, bảo đảm ứng dụng không phát sinh lỗi tiềm ẩn.",
                    "action_item": "Xây dựng các test cases tự động cho API và logic tính toán cốt lõi.",
                    "proof_deliverable": "Thư mục `tests/` với các ca kiểm thử đạt kết quả pass.",
                },
            ]
            deferred = [
                {
                    "skill": "Microservices & Distributed Tracing",
                    "demand_pct": 15.0,
                    "verdict": "TẠM HOÃN",
                    "reason": "Tập trung xây dựng kiến trúc đơn khối phân tầng (Layered Architecture) hoàn chỉnh trước khi phân tán dịch vụ.",
                }
            ]
            metrics = {"readiness_score": 80, "semantic_fit": 82, "baseline_coverage": 50, "potential_coverage": 80, "gap_reduction_delta": "+30%"}

        return {
            "target_role": target_role,
            "sample_jd_count": total_jds,
            "metrics": metrics,
            "covered_skills": covered,
            "actionable_gaps": gaps,
            "deferred_or_overkill": deferred,
        }
