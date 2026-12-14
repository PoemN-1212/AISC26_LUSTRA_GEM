"""
Role-Skill Profiler Module for GEM.
Dự án GEM (LUSTRA_GEM) - UIT AISC'26

Xây dựng Hồ sơ Kỹ năng theo từng vị trí nghề nghiệp chuyên môn (Role-Skill Profiles)
từ dữ liệu tuyển dụng TopCV đã được chuẩn hóa.

Tái cấu trúc:
- Đảm bảo tính toàn vẹn dữ liệu: loại bỏ hoàn toàn fallback lấy toàn bộ kỹ năng thị trường.
- Chuẩn hóa đối sánh ID giữa cleaned_job_postings và extracted_skills.
- Thống kê tỷ lệ nhu cầu (demand_pct) chuẩn mực toán học và ngữ nghĩa.
- Phân định Core vs Booster dựa trên tần suất nhu cầu và tham số top_k.
"""

import math
import os
import re
from typing import Dict, List, Optional, Tuple, Any
import pandas as pd
from sqlalchemy import create_engine
from gem_pipeline.normalization.normalizer import SkillNormalizer
from gem_pipeline.market.role_taxonomy import ROLE_TAXONOMY


class RoleSkillProfiler:
    """
    Quản lý phân loại JD theo Hệ thống Nghề & Vị trí Chuyên môn TopCV,
    tổng hợp hồ sơ kỹ năng (Core Must-Have vs Differentiating Boosters)
    dựa trên dữ liệu thực tế.
    """

    def __init__(self, db_uri: Optional[str] = None):
        self.db_uri = db_uri or self._get_default_db_uri()
        self.engine = create_engine(self.db_uri)
        self.normalizer = SkillNormalizer()
        self.taxonomy = ROLE_TAXONOMY
        self._profiles_cache: Dict[str, Dict[str, Any]] = {}
        self._skill_role_idf_cache: Optional[Dict[str, float]] = None

    def get_skill_role_idf_map(self) -> Dict[str, float]:
        """
        Tính Inverse Role Frequency cho từng kỹ năng chuẩn hóa trên toàn bộ tập vị trí (N_roles):
            IDF_role(s) = ln(N_roles / df_roles(s) + 1)
        Kỹ năng phổ thông xuất hiện ở hầu hết mọi ngành (vd: Git, SQL, English) có IDF thấp;
        kỹ năng đặc thù tạo năng lực cạnh tranh cho ngành (vd: Airflow, ClickHouse, dbt) có IDF cao.
        """
        if self._skill_role_idf_cache is not None:
            return self._skill_role_idf_cache

        try:
            df_jds = pd.read_sql(
                "SELECT id, title, content_clean FROM cleaned_job_postings;",
                self.engine,
            )
            df_skills = pd.read_sql(
                "SELECT doc_id, skill, type FROM extracted_skills WHERE source_type = 'job' AND verifier_status = 'ACCEPT';",
                self.engine,
            )
            if df_jds.empty or df_skills.empty:
                self._skill_role_idf_cache = {}
                return self._skill_role_idf_cache

            classified = df_jds.apply(
                lambda r: self.classify_role(r["title"], r["content_clean"]), axis=1
            )
            df_jds["specific_role"] = [c[1] for c in classified]
            df_jds["doc_id_str"] = df_jds["id"].astype(str).str.strip()
            df_skills["doc_id_str"] = (
                df_skills["doc_id"].astype(str).str.strip().str.replace(r"^JD_", "", regex=True)
            )

            merged = df_skills.merge(
                df_jds[["doc_id_str", "specific_role"]], on="doc_id_str", how="inner"
            )
            if merged.empty:
                self._skill_role_idf_cache = {}
                return self._skill_role_idf_cache

            merged["canonical_lower"] = merged.apply(
                lambda r: self.normalizer.normalize(str(r["skill"]), str(r["type"]))[0].strip().lower(),
                axis=1,
            )
            n_roles = max(int(merged["specific_role"].nunique()), 1)
            role_df = merged.groupby("canonical_lower")["specific_role"].nunique()

            self._skill_role_idf_cache = {
                skill_key: round(math.log((n_roles / max(int(cnt), 1)) + 1.0), 3)
                for skill_key, cnt in role_df.items()
            }
        except Exception:
            self._skill_role_idf_cache = {}

        return self._skill_role_idf_cache

    @staticmethod
    def _get_default_db_uri() -> str:
        pg_user = os.getenv("POSTGRES_USER", "gem_admin")
        pg_pass = os.getenv("POSTGRES_PASSWORD", "gem_secret_password")
        pg_host = os.getenv("POSTGRES_HOST", "localhost")
        pg_port = os.getenv("POSTGRES_PORT", "5432")
        pg_name = os.getenv("POSTGRES_DB", "gem_database")
        return f"postgresql+psycopg2://{pg_user}:{pg_pass}@{pg_host}:{pg_port}/{pg_name}"

    def classify_role(self, title: str, content: str = "") -> Tuple[str, str]:
        """
        Phân loại một JD vào cặp (Domain, Specific Role).
        Ưu tiên đối sánh Tiêu đề trước, sau đó đối sánh nội dung tóm tắt.
        
        Returns:
            Tuple[domain, specific_role] (ví dụ: ("Software Engineering", "Backend Developer"))
        """
        title_lower = (title or "").lower()
        content_lower = (content or "").lower()[:600]

        # Vòng 1: Kiểm tra đối sánh trên Title
        for domain, roles in self.taxonomy.items():
            for role_name, patterns in roles.items():
                for pat in patterns:
                    if re.search(pat, title_lower, re.IGNORECASE):
                        return domain, role_name

        # Vòng 2: Kiểm tra đối sánh trên Content nếu Title chung chung
        for domain, roles in self.taxonomy.items():
            for role_name, patterns in roles.items():
                for pat in patterns:
                    if re.search(pat, content_lower, re.IGNORECASE):
                        return domain, role_name

        return "Software Engineering", "Software Engineer (General)"

    def get_role_skill_profile(self, target_role: str, top_k: int = 25) -> Dict[str, Any]:
        """
        Tổng hợp hồ sơ kỹ năng cho một vị trí nghề nghiệp chuyên môn (hoặc domain) từ PostgreSQL:
        - Tổng số JD thuộc vị trí này
        - Top Core Must-Have Skills (Tần suất xuất hiện cao nhất)
        - Top Differentiating Skills (Kỹ năng tạo lợi thế cạnh tranh)
        - Phân nhóm TECHNOLOGY vs ABILITY
        """
        cache_key = f"{target_role}_{top_k}"
        if cache_key in self._profiles_cache:
            return self._profiles_cache[cache_key]

        # 1. Lấy tất cả JDs đã làm sạch
        query_jds = "SELECT id, title, content_clean FROM cleaned_job_postings;"
        df_jds = pd.read_sql(query_jds, self.engine)

        if df_jds.empty:
            return {
                "role": target_role,
                "domain": "",
                "total_jds": 0,
                "core_skills": [],
                "boost_skills": [],
                "abilities": [],
                "summary": "Không tìm thấy dữ liệu tuyển dụng trong hệ thống."
            }

        # Gán domain và specific_role cho từng JD
        classified = df_jds.apply(
            lambda r: self.classify_role(r["title"], r["content_clean"]), axis=1
        )
        df_jds["domain"] = [c[0] for c in classified]
        df_jds["specific_role"] = [c[1] for c in classified]

        # Lọc theo target_role (khớp specific_role hoặc domain)
        role_jds = df_jds[
            (df_jds["specific_role"].str.lower() == target_role.lower())
            | (df_jds["domain"].str.lower() == target_role.lower())
        ]

        if role_jds.empty:
            # Fallback nếu tên có chứa từ khóa chính
            kw = target_role.lower().split()[0]
            role_jds = df_jds[
                df_jds["specific_role"].str.lower().str.contains(kw, na=False)
                | df_jds["domain"].str.lower().str.contains(kw, na=False)
            ]

        total_role_jds = len(role_jds)
        domain_name = role_jds["domain"].iloc[0] if not role_jds.empty else "Software Engineering"

        if total_role_jds == 0:
            profile_empty = {
                "role": target_role,
                "domain": domain_name,
                "total_jds": 0,
                "core_skills": [],
                "boost_skills": [],
                "abilities": [],
                "summary": f"Chưa có đủ số lượng JD tuyển dụng đặc thù cho vị trí '{target_role}'.",
            }
            self._profiles_cache[cache_key] = profile_empty
            return profile_empty

        # Tạo tập ID hợp lệ chuẩn tắc (hỗ trợ cả id số và định dạng 'JD_{id}')
        valid_jd_ids = set()
        for j_id in role_jds["id"]:
            s_id = str(j_id).strip()
            valid_jd_ids.add(s_id)
            valid_jd_ids.add(f"JD_{s_id}")

        # 2. Lấy các kỹ năng đã trích xuất ACCEPT từ các JD
        query_skills = """
        SELECT doc_id, skill, type, evidence
        FROM extracted_skills
        WHERE source_type = 'job' AND verifier_status = 'ACCEPT';
        """
        df_skills = pd.read_sql(query_skills, self.engine)

        if df_skills.empty:
            profile_no_skills = {
                "role": target_role,
                "domain": domain_name,
                "total_jds": total_role_jds,
                "core_skills": [],
                "boost_skills": [],
                "abilities": [],
                "summary": "Chưa có kỹ năng nào được trích xuất cho nhóm JD này."
            }
            self._profiles_cache[cache_key] = profile_no_skills
            return profile_no_skills

        # 3. Lọc chính xác theo khóa ID hợp lệ của role (Tuyệt đối KHÔNG fallback sang df_skills toàn bộ)
        role_skills_df = df_skills[df_skills["doc_id"].astype(str).isin(valid_jd_ids)].copy()

        if role_skills_df.empty:
            profile_no_match = {
                "role": target_role,
                "domain": domain_name,
                "total_jds": total_role_jds,
                "core_skills": [],
                "boost_skills": [],
                "abilities": [],
                "summary": f"Tìm thấy {total_role_jds} JD cho '{target_role}' nhưng dữ liệu kỹ năng đang trong tiến trình trích xuất."
            }
            self._profiles_cache[cache_key] = profile_no_match
            return profile_no_match

        # Chuẩn hóa Canonical (truyền đúng skill_type để giữ định dạng chuẩn cho cả TECHNOLOGY và ABILITY)
        role_skills_df["canonical_name"] = role_skills_df.apply(
            lambda r: self.normalizer.normalize(str(r["skill"]), str(r["type"]))[0],
            axis=1,
        )

        # Đếm số lượng distinct JD cho mỗi kỹ năng trong role này
        distinct_counts = (
            role_skills_df.groupby(["canonical_name", "type"])["doc_id"]
            .nunique()
            .reset_index(name="jd_count")
        )
        # Tỷ lệ nhu cầu chính xác (không vượt quá 100%)
        distinct_counts["demand_pct"] = (
            distinct_counts["jd_count"] / max(total_role_jds, 1)
        ) * 100
        distinct_counts["demand_pct"] = distinct_counts["demand_pct"].clip(upper=100.0).round(1)

        # Tính trọng số đặc thù vị trí RD-IDF = (demand_pct / 100) * IDF_role(skill)
        role_idf_map = self.get_skill_role_idf_map()
        distinct_counts["role_idf"] = (
            distinct_counts["canonical_name"]
            .astype(str)
            .str.strip()
            .str.lower()
            .map(lambda s: role_idf_map.get(s, 1.0))
        )
        distinct_counts["rd_idf"] = (
            (distinct_counts["demand_pct"] / 100.0) * distinct_counts["role_idf"]
        ).round(4)

        distinct_counts = distinct_counts.sort_values(by="demand_pct", ascending=False)

        # Tách nhóm TECHNOLOGY vs ABILITY
        tech_skills = distinct_counts[distinct_counts["type"] == "TECHNOLOGY"].to_dict("records")
        ability_skills = distinct_counts[distinct_counts["type"] == "ABILITY"].to_dict("records")

        # Xác định Core vs Booster dựa trên tham số top_k và ngưỡng nhu cầu
        # Core: Kỹ năng có demand cao (>= 30% hoặc tối thiểu top 6-8 kỹ năng đầu)
        core_cutoff = min(8, max(5, int(top_k * 0.35)))
        core_tech = tech_skills[:core_cutoff]
        boost_tech = tech_skills[core_cutoff:top_k]

        profile_result = {
            "role": target_role,
            "domain": domain_name,
            "total_jds": total_role_jds,
            "core_skills": core_tech,
            "boost_skills": boost_tech,
            "abilities": ability_skills[:10],
        }
        self._profiles_cache[cache_key] = profile_result
        return profile_result

    def get_all_role_summaries(self) -> Dict[str, Any]:
        """
        Thống kê tổng quan số lượng JD phân bổ trên từng Lĩnh vực (Domain)
        và từng Vị trí chuyên môn (Specific Role).
        """
        query_jds = "SELECT id, title, content_clean FROM cleaned_job_postings;"
        df_jds = pd.read_sql(query_jds, self.engine)

        if df_jds.empty:
            return {"domains": [], "roles": [], "total_jds": 0}

        classified = df_jds.apply(
            lambda r: self.classify_role(r["title"], r["content_clean"]), axis=1
        )
        df_jds["domain"] = [c[0] for c in classified]
        df_jds["specific_role"] = [c[1] for c in classified]

        # Thống kê theo Domain
        domain_counts = df_jds["domain"].value_counts().reset_index()
        domain_counts.columns = ["domain", "jd_count"]
        domain_counts["share_pct"] = ((domain_counts["jd_count"] / len(df_jds)) * 100).round(1)

        # Thống kê theo Specific Role
        role_counts = df_jds.groupby(["domain", "specific_role"]).size().reset_index(name="jd_count")
        role_counts["share_pct"] = ((role_counts["jd_count"] / len(df_jds)) * 100).round(1)
        role_counts = role_counts.sort_values(by="jd_count", ascending=False)

        # Thống kê tổng kỹ năng đã qua kiểm định ACCEPT (phục vụ KPI Dashboard live)
        total_accepted_skills = 0
        try:
            df_acc = pd.read_sql(
                "SELECT COUNT(*) AS cnt FROM extracted_skills WHERE verifier_status = 'ACCEPT';",
                self.engine,
            )
            if not df_acc.empty:
                total_accepted_skills = int(df_acc["cnt"].iloc[0])
        except Exception:
            total_accepted_skills = 0

        return {
            "total_jds": len(df_jds),
            "total_accepted_skills": total_accepted_skills,
            "total_domains": len(domain_counts),
            "total_roles": len(role_counts),
            "domains": domain_counts.to_dict("records"),
            "roles": role_counts.to_dict("records"),
        }

    def get_market_analytics(self) -> Dict[str, Any]:
        """
        Tổng hợp phân tích đa chiều toàn hệ sinh thái (100% dữ liệu thật từ PostgreSQL):
        1. Phân bổ JD theo 13 Lĩnh vực (Domain Distribution)
        2. Mức lương Trung vị & phân vị theo Lĩnh vực (Salary by Domain - triệu VNĐ)
        3. Độ lệch Cung - Cầu: Thị trường TopCV vs. 527 Đồ án Sinh viên GitHub (Supply vs. Demand Gap)
        4. Động lượng Xu hướng Kỹ năng theo tháng (Skill Momentum Δ_MoM)
        5. Top Kỹ năng có Mức lương Trung vị cao nhất (Skill Salary Premium)
        """
        if hasattr(self, "_analytics_cache") and self._analytics_cache is not None:
            return self._analytics_cache

        df_jds = pd.read_sql(
            """
            SELECT id, title, content_clean, salary_min, salary_max, posted_year, posted_month
            FROM cleaned_job_postings;
            """,
            self.engine,
        )
        df_proj = pd.read_sql("SELECT id FROM cleaned_github_projects;", self.engine)
        df_skills = pd.read_sql(
            """
            SELECT source_type, doc_id, skill, type
            FROM extracted_skills
            WHERE verifier_status = 'ACCEPT' AND type = 'TECHNOLOGY';
            """,
            self.engine,
        )

        total_jds = len(df_jds)
        total_projects = len(df_proj)
        if total_jds == 0:
            return {"total_jds": 0, "total_projects": total_projects}

        # 1. Phân loại Domain & tính midpoint salary (triệu VNĐ)
        classified = df_jds.apply(
            lambda r: self.classify_role(r["title"], r["content_clean"]), axis=1
        )
        df_jds["domain"] = [c[0] for c in classified]
        df_jds["specific_role"] = [c[1] for c in classified]

        def _calc_salary_m(row) -> Optional[float]:
            try:
                mn = float(row["salary_min"] or 0)
                mx = float(row["salary_max"] or 0)
            except (TypeError, ValueError):
                return None
            if mn <= 0 and mx <= 0:
                return None
            mid = (mn + mx) / 2.0 if (mn > 0 and mx > 0) else max(mn, mx)
            mid_m = mid / 1_000_000.0
            if mid_m < 2.0 or mid_m > 150.0:
                return None
            return round(mid_m, 2)

        df_jds["salary_m"] = df_jds.apply(_calc_salary_m, axis=1)
        valid_sal_df = df_jds[df_jds["salary_m"].notna()]

        # Chart 1: Domain distribution (Top 10 + Khác)
        dom_counts = df_jds["domain"].value_counts()
        domain_distribution = []
        other_cnt = 0
        for idx, (dom, cnt) in enumerate(dom_counts.items()):
            if idx < 9:
                domain_distribution.append({
                    "domain": dom,
                    "jd_count": int(cnt),
                    "share_pct": round(int(cnt) / total_jds * 100, 1),
                })
            else:
                other_cnt += int(cnt)
        if other_cnt > 0:
            domain_distribution.append({
                "domain": "Lĩnh vực khác",
                "jd_count": other_cnt,
                "share_pct": round(other_cnt / total_jds * 100, 1),
            })

        # Chart 2: Salary by Domain (chỉ lấy lĩnh vực có >= 8 JD có lương)
        salary_by_domain = []
        for dom, grp in valid_sal_df.groupby("domain"):
            if len(grp) >= 8:
                salary_by_domain.append({
                    "domain": dom,
                    "median_m": round(float(grp["salary_m"].median()), 1),
                    "p25_m": round(float(grp["salary_m"].quantile(0.25)), 1),
                    "p75_m": round(float(grp["salary_m"].quantile(0.75)), 1),
                    "jd_count": int(len(grp)),
                })
        salary_by_domain.sort(key=lambda x: x["median_m"], reverse=True)

        # Chuẩn hóa canonical_name cho toàn bộ kỹ năng TECHNOLOGY
        if not df_skills.empty:
            df_skills["canonical"] = df_skills["skill"].apply(
                lambda s: self.normalizer.normalize(str(s), "TECHNOLOGY")[0]
            )
            # Chuẩn hóa doc_id dạng số nguyên cho job để nối với cleaned_job_postings.id
            df_skills["clean_id"] = df_skills["doc_id"].astype(str).str.replace(r"^(JD_|GH_)", "", regex=True)

        job_skills = df_skills[df_skills["source_type"] == "job"].drop_duplicates(subset=["clean_id", "canonical"])
        proj_skills = df_skills[df_skills["source_type"] == "project"].drop_duplicates(subset=["doc_id", "canonical"])

        # Chart 3: Supply vs Demand Gap (TopCV JDs vs 527 GitHub Projects)
        jd_skill_counts = job_skills.groupby("canonical")["clean_id"].nunique() if not job_skills.empty else pd.Series(dtype=int)
        proj_skill_counts = proj_skills.groupby("canonical")["doc_id"].nunique() if not proj_skills.empty else pd.Series(dtype=int)

        # Chọn top 12 kỹ năng kỹ thuật CNTT có nhu cầu cao nhất trên TopCV (lọc bỏ công cụ văn phòng/đồ họa phi lập trình)
        non_dev_tools = {
            "photoshop", "adobe photoshop", "illustrator", "adobe illustrator",
            "coreldraw", "indesign", "premiere", "after effects", "canva",
            "excel", "word", "powerpoint", "microsoft office", "ms office", "office",
            "autocad", "3ds max", "sketchup",
        }
        filtered_jd_skills = jd_skill_counts[
            ~jd_skill_counts.index.str.lower().isin(non_dev_tools)
        ] if not jd_skill_counts.empty else jd_skill_counts
        top_market_skills = filtered_jd_skills.sort_values(ascending=False).head(12) if not filtered_jd_skills.empty else filtered_jd_skills

        supply_vs_demand = []
        for sk, jd_cnt in top_market_skills.items():
            p_cnt = int(proj_skill_counts.get(sk, 0))
            m_pct = round(int(jd_cnt) / total_jds * 100, 1)
            s_pct = round(p_cnt / total_projects * 100, 1) if total_projects > 0 else 0.0
            supply_vs_demand.append({
                "skill": sk,
                "market_pct": m_pct,
                "student_pct": s_pct,
                "gap_pct": round(m_pct - s_pct, 1),
                "jd_count": int(jd_cnt),
                "project_count": p_cnt,
            })
        supply_vs_demand.sort(key=lambda x: x["market_pct"], reverse=True)
        supply_vs_demand = supply_vs_demand[:12]

        # Chart 4: Skill Momentum (so sánh 2 tháng đầy đủ gần nhất có >= 100 JD)
        df_jds["ym"] = df_jds.apply(
            lambda r: f"{int(r['posted_year'])}-{int(r['posted_month']):02d}"
            if pd.notna(r["posted_year"]) and pd.notna(r["posted_month"]) else None,
            axis=1,
        )
        ym_counts = df_jds["ym"].value_counts()
        full_months = sorted([m for m, c in ym_counts.items() if m and c >= 100])
        skill_momentum = []
        prev_month_label, curr_month_label = "", ""
        if len(full_months) >= 2 and not job_skills.empty:
            prev_m, curr_m = full_months[-2], full_months[-1]
            prev_month_label, curr_month_label = prev_m, curr_m
            prev_ids = set(df_jds[df_jds["ym"] == prev_m]["id"].astype(str))
            curr_ids = set(df_jds[df_jds["ym"] == curr_m]["id"].astype(str))

            prev_sk = job_skills[job_skills["clean_id"].isin(prev_ids)].groupby("canonical")["clean_id"].nunique()
            curr_sk = job_skills[job_skills["clean_id"].isin(curr_ids)].groupby("canonical")["clean_id"].nunique()

            all_cand = set(prev_sk.index) | set(curr_sk.index)
            mom_rows = []
            for sk in all_cand:
                p_c = int(prev_sk.get(sk, 0))
                c_c = int(curr_sk.get(sk, 0))
                if (p_c + c_c) < 15:
                    continue
                p_pct = round(p_c / len(prev_ids) * 100, 2)
                c_pct = round(c_c / len(curr_ids) * 100, 2)
                delta = round(c_pct - p_pct, 2)
                mom_rows.append({
                    "skill": sk,
                    "prev_pct": p_pct,
                    "curr_pct": c_pct,
                    "delta_pct": delta,
                    "prev_count": p_c,
                    "curr_count": c_c,
                })
            rising = sorted([r for r in mom_rows if r["delta_pct"] > 0], key=lambda x: x["delta_pct"], reverse=True)[:6]
            cooling = sorted([r for r in mom_rows if r["delta_pct"] < 0], key=lambda x: x["delta_pct"])[:6]
            skill_momentum = rising + list(reversed(cooling))

        # Chart 5: Top Skills by Median Salary (chỉ lấy kỹ năng xuất hiện >= 15 JD có lương)
        salary_by_skill = []
        if not job_skills.empty and not valid_sal_df.empty:
            sal_map = dict(zip(valid_sal_df["id"].astype(str), valid_sal_df["salary_m"]))
            js_sal = job_skills[job_skills["clean_id"].isin(sal_map)].copy()
            js_sal["salary_m"] = js_sal["clean_id"].map(sal_map)
            for sk, grp in js_sal.groupby("canonical"):
                if len(grp) >= 15:
                    salary_by_skill.append({
                        "skill": sk,
                        "median_m": round(float(grp["salary_m"].median()), 1),
                        "p75_m": round(float(grp["salary_m"].quantile(0.75)), 1),
                        "jd_count": int(len(grp)),
                    })
            salary_by_skill.sort(key=lambda x: x["median_m"], reverse=True)
            salary_by_skill = salary_by_skill[:12]

        # Tóm tắt Insight nổi bật
        top_deficit = max(supply_vs_demand, key=lambda x: x["gap_pct"], default=None)
        top_rising = max(skill_momentum, key=lambda x: x["delta_pct"], default=None)
        top_paid = salary_by_skill[0] if salary_by_skill else None

        result = {
            "total_jds": total_jds,
            "total_projects": total_projects,
            "salary_jd_count": int(len(valid_sal_df)),
            "overall_median_salary_m": round(float(valid_sal_df["salary_m"].median()), 1) if not valid_sal_df.empty else 0.0,
            "momentum_window": {"prev_month": prev_month_label, "curr_month": curr_month_label},
            "domain_distribution": domain_distribution,
            "salary_by_domain": salary_by_domain,
            "supply_vs_demand": supply_vs_demand,
            "skill_momentum": skill_momentum,
            "salary_by_skill": salary_by_skill,
            "highlights": {
                "top_deficit": top_deficit,
                "top_rising": top_rising,
                "top_paid": top_paid,
            },
        }
        self._analytics_cache = result
        return result
