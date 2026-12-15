"""
GEM Statistical Calibration & Sensitivity Analysis (Xóa bỏ Magic Numbers)
Dự án GEM (LUSTRA_GEM) - UIT AISC'26

Tính toán và chứng minh khoa học TOÀN BỘ siêu tham số của hệ thống GEM trực tiếp từ dữ liệu thật
(1.732 JDs TopCV + 529 GitHub Repos + Vector BGE-M3 trong Qdrant):

  A. Empirical Quantile Calibration cho dải chuẩn hóa S_semantic ([q_low, q_high]):
     - P5 của cặp JD khác ngành ngẫu nhiên (sàn nhiễu) và P95 của cặp cùng ngành Top-1 (trần khớp).
  B. Youden's J / Macro-F1 Threshold Calibration cho CRAG Gate (tau_low, tau_high):
     - Trên 45 truy vấn thực tế chia 3 nhóm: 15 In-Domain rõ ràng, 15 Ambiguous ngắn/mơ hồ, 15 Out-of-Market.
  C. CRITIC Objective Weighting (Diakoulaki et al., 1995) + Sensitivity Analysis (Spearman rho)
     cho trọng số (alpha, 1 - alpha) trong R_market = alpha * S_sem + (1 - alpha) * C_pot trên 60 repo GitHub thật.
  D. Pareto Knee Point Analysis cho (w1, w2) trong v(s) = w1 * RD-IDF + w2 * Demand trên 180 ca thật.
  E. 2D Grid Sensitivity Sweep cho (lambda_1 Redundancy, lambda_2 PPMI Synergy) trong Exact PC-SKP trên 180 ca thật.
"""

import os
import sys
import json
import math
import random
import numpy as np
import pandas as pd
from sqlalchemy import create_engine
from qdrant_client import QdrantClient
from typing import Dict, List, Any, Tuple

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline", "src"))

from gem_pipeline.market.role_profiler import RoleSkillProfiler
from gem_pipeline.vector_store.qdrant_service import QdrantVectorService
from gem_pipeline.recommendation.optimizer import (
    estimate_skill_effort_hours,
    load_topcv_ppmi_matrix,
    solve_pc_skp_exact,
    evaluate_pc_skp_subset,
    _canonical_token,
)


def get_db_uri() -> str:
    pg_user = os.getenv("POSTGRES_USER", "gem_admin")
    pg_pass = os.getenv("POSTGRES_PASSWORD", "gem_secret_password")
    pg_host = os.getenv("POSTGRES_HOST", "localhost")
    pg_port = os.getenv("POSTGRES_PORT", "5432")
    pg_name = os.getenv("POSTGRES_DB", "gem_database")
    return f"postgresql+psycopg2://{pg_user}:{pg_pass}@{pg_host}:{pg_port}/{pg_name}"


def spearman_corr(x: List[float], y: List[float]) -> float:
    """Tính hệ số tương quan hạng Spearman không cần scipy."""
    s1 = pd.Series(x).rank(method="average").to_numpy(dtype=np.float64)
    s2 = pd.Series(y).rank(method="average").to_numpy(dtype=np.float64)
    if np.std(s1) < 1e-12 or np.std(s2) < 1e-12:
        return 1.0
    return float(np.corrcoef(s1, s2)[0, 1])


# =============================================================================
# A. EMPIRICAL QUANTILE CALIBRATION CHO BGE-M3 COSINE (S_semantic)
# =============================================================================
def calibrate_bge_m3_quantiles(qdrant_url: str = "http://localhost:6333") -> Dict[str, Any]:
    print("\n=== [A] EMPIRICAL QUANTILE CALIBRATION FOR BGE-M3 COSINE (1,732 JDs) ===")
    client = QdrantClient(url=qdrant_url, timeout=30.0)
    pts = []
    offset = None
    while True:
        batch, offset = client.scroll("market_jds", limit=250, offset=offset, with_payload=True, with_vectors=True)
        pts.extend(batch)
        if offset is None:
            break

    vecs = []
    roles = []
    for p in pts:
        v = p.vector.get("dense") if isinstance(p.vector, dict) else p.vector
        if v and len(v) == 1024:
            arr = np.asarray(v, dtype=np.float32)
            n = float(np.linalg.norm(arr))
            if n > 1e-8:
                vecs.append(arr / n)
                roles.append(str((p.payload or {}).get("role", "")))

    mat = np.vstack(vecs)  # (N, 1024)
    n_pts = mat.shape[0]
    rng = random.Random(42)

    # 1. Phân phối Cross-Role ngẫu nhiên (3.000 cặp khác vị trí)
    cross_sims = []
    for _ in range(3000):
        i = rng.randrange(n_pts)
        j = rng.randrange(n_pts)
        if i != j and roles[i] != roles[j]:
            cross_sims.append(float(np.dot(mat[i], mat[j])))

    # 2. Phân phối Top-1 Nearest Neighbor cùng vị trí trên 400 JD mẫu
    sample_idxs = rng.sample(range(n_pts), min(400, n_pts))
    same_role_top1 = []
    sim_sub = mat[sample_idxs] @ mat.T  # (400, N)
    for row_i, orig_i in enumerate(sample_idxs):
        row = sim_sub[row_i].copy()
        row[orig_i] = -1.0
        # Mask sang cùng role nếu có >= 2 JD cùng role
        r_target = roles[orig_i]
        same_mask = np.array([roles[k] == r_target and k != orig_i for k in range(n_pts)])
        if same_mask.sum() >= 1:
            same_role_top1.append(float(row[same_mask].max()))

    p5_cross = float(np.percentile(cross_sims, 5))
    p50_cross = float(np.percentile(cross_sims, 50))
    p95_cross = float(np.percentile(cross_sims, 95))
    p50_top1 = float(np.percentile(same_role_top1, 50))
    p95_top1 = float(np.percentile(same_role_top1, 95))

    q_low = round(p5_cross, 2)
    q_high = round(p95_top1, 2)
    print(f"  Cross-Role Random Pairs (n={len(cross_sims)}): P5={p5_cross:.4f}, Median={p50_cross:.4f}, P95={p95_cross:.4f}")
    print(f"  Same-Role Top-1 Match  (n={len(same_role_top1)}): Median={p50_top1:.4f}, P95={p95_top1:.4f}")
    print(f"  => Calibrated S_semantic Linear Scale: [q_low={q_low:.2f}, q_high={q_high:.2f}] (span={round(q_high - q_low, 2):.2f})")

    return {
        "n_jds_analyzed": n_pts,
        "cross_role_pairs": len(cross_sims),
        "cross_role_p5": round(p5_cross, 4),
        "cross_role_median": round(p50_cross, 4),
        "cross_role_p95": round(p95_cross, 4),
        "same_role_top1_median": round(p50_top1, 4),
        "same_role_top1_p95": round(p95_top1, 4),
        "recommended_q_low": q_low,
        "recommended_q_high": q_high,
        "recommended_span": round(q_high - q_low, 2),
    }


# =============================================================================
# B. YOUDEN'S J / MACRO-F1 THRESHOLD CALIBRATION CHO CRAG GATE (45 QUERIES)
# =============================================================================
CRAG_CALIBRATION_QUERIES = {
    "HIGH": [
        ("Xây dựng hệ thống phân tích dữ liệu OLAP phát hiện gian lận ngân hàng bằng Python, SQL, Airflow và Spark", "Data Engineer"),
        ("Thiết kế Data Warehouse và ETL pipeline với Kafka, SQL, Python cho thương mại điện tử", "Data Engineer"),
        ("Xây dựng hệ thống Backend thương mại điện tử hiệu năng cao dùng Go, gRPC, PostgreSQL và Redis", "Backend Developer"),
        ("Phát triển API đặt lịch khám bệnh trực tuyến bằng Java Spring Boot, MySQL và Docker", "Backend Developer"),
        ("Xây dựng hệ thống backend quản lý kho vận bằng C#, .NET Core, SQL Server và RabbitMQ", "Backend Developer"),
        ("Phát triển hệ thống chẩn đoán ảnh X-quang y tế bằng Deep Learning, PyTorch, Computer Vision và FastAPI", "AI / Machine Learning Engineer"),
        ("Xây dựng chatbot hỏi đáp tài liệu nội bộ bằng LLM, RAG, Python và Vector Database", "AI / Machine Learning Engineer"),
        ("Thiết kế giao diện dashboard quản trị bằng ReactJS, TypeScript, Next.js và TailwindCSS", "Frontend Developer"),
        ("Phát triển ứng dụng web bán hàng SPA bằng Vue.js, TypeScript và REST API", "Frontend Developer"),
        ("Tự động hóa triển khai hạ tầng bằng Docker, Kubernetes, CI/CD GitLab và Terraform trên AWS", "DevOps / Cloud Engineer"),
        ("Phát triển ứng dụng di động đặt đồ ăn đa nền tảng bằng Flutter, Dart và Firebase", "Mobile Developer"),
        ("Xây dựng ứng dụng Android gốc bằng Kotlin, Jetpack Compose và RESTful API", "Mobile Developer"),
        ("Xây dựng framework kiểm thử tự động web và API bằng Selenium, Postman, JMeter và SQL", "QA / QC Engineer"),
        ("Phân tích nghiệp vụ hệ thống ERP, viết tài liệu SRS, vẽ sơ đồ BPMN, UML và Figma", "Business Analyst (BA)"),
        ("Xây dựng hệ thống báo cáo kinh doanh BI Dashboard tương tác bằng Power BI, Tableau và SQL", "Data Analyst"),
    ],
    "AMBIGUOUS": [
        ("Làm app quản lý tiệm cắt tóc", "Backend Developer"),
        ("Làm web bán quần áo online", "Backend Developer"),
        ("Ứng dụng đặt bàn nhà hàng", "Frontend Developer"),
        ("Hệ thống quản lý thư viện trường học", "Backend Developer"),
        ("App theo dõi chi tiêu cá nhân", "Mobile Developer"),
        ("Web quản lý phòng trọ sinh viên", "Fullstack Developer"),
        ("Hệ thống điểm danh sinh viên", "AI / Machine Learning Engineer"),
        ("Phân tích doanh thu cửa hàng tạp hóa", "Data Analyst"),
        ("Website đặt vé xem phim", "Backend Developer"),
        ("App nhắc uống nước mỗi ngày", "Mobile Developer"),
        ("Hệ thống quản lý bãi giữ xe", "Backend Developer"),
        ("Web chia sẻ công thức nấu ăn", "Frontend Developer"),
        ("Hệ thống thu thập dữ liệu bán hàng", "Data Engineer"),
        ("Kiểm thử website bán sách", "QA / QC Engineer"),
        ("Quản lý lịch trực nhân viên", "Business Analyst (BA)"),
    ],
    "LOW": [
        ("Điều khiển tàu ngầm tự hành dưới đáy đại dương bằng sóng thủy âm sonar lượng tử", None),
        ("Mô phỏng động lực học khí nén cánh tên lửa đẩy đa tầng ngoài khí quyển", None),
        ("Nghiên cứu biến đổi gen giống lúa chịu mặn vùng đồng bằng sông Cửu Long", None),
        ("Thiết kế mạch tổng hợp phản ứng hạt nhân nhiệt hạch trong lò Tokamak", None),
        ("Phân tích phổ bức xạ tia gamma từ các hố đen siêu khối lượng", None),
        ("Quy trình chế tạo hợp kim titan siêu nhẹ cho khung thân máy bay chiến đấu", None),
        ("Khảo cổ học giải mã chữ viết tượng hình Ai Cập cổ đại trên bia đá", None),
        ("Nuôi trồng tảo xoắn công nghiệp kết hợp xử lý nước thải ao tôm sinh học", None),
        ("Nghiên cứu cơ chế gấp cuộn protein màng tế bào bằng mô phỏng động lực học phân tử", None),
        ("Tối ưu hóa phối trộn bê tông chịu lực cho cầu dây văng vượt biển", None),
        ("Nghiên cứu kỹ thuật lai tạo giống hoa lan đột biến trong phòng thí nghiệm mô", None),
        ("Phân tích cấu trúc địa chất tầng đá trầm tích thăm dò mỏ dầu khí ngoài khơi", None),
        ("Thiết kế hệ thống tưới nhỏ giọt tự chảy bằng trọng lực cho đồi chè cao nguyên", None),
        ("Nghiên cứu kỹ thuật bảo quản hạt cà phê bằng lên men kỵ khí tự nhiên", None),
        ("Đánh giá tác động của dòng hải lưu lên sự di cư của cá ngừ đại dương", None),
    ],
}


def calibrate_crag_thresholds(qsvc: QdrantVectorService, profiler: RoleSkillProfiler) -> Dict[str, Any]:
    print("\n=== [B] YOUDEN'S J / MACRO-F1 CALIBRATION FOR CRAG GATE (45 QUERIES) ===")
    scores_by_cls: Dict[str, List[float]] = {"HIGH": [], "AMBIGUOUS": [], "LOW": []}
    r2_gains: List[float] = []

    for cls_name, q_list in CRAG_CALIBRATION_QUERIES.items():
        for q_text, role in q_list:
            hits = qsvc.search_relevant_jds(
                q_text,
                role_filter=role if role else None,
                limit=3,
                mode="hybrid_rrf",
                enable_crag=False,
            )
            top1 = float(hits[0]["dense_cosine"]) if hits else 0.0
            scores_by_cls[cls_name].append(top1)

            # Đo mức tăng của Round-2 Query Expansion trên nhóm AMBIGUOUS
            if cls_name == "AMBIGUOUS" and role:
                rp = profiler.get_role_skill_profile(role)
                hits_r2 = qsvc.search_relevant_jds(
                    q_text,
                    role_filter=role,
                    limit=3,
                    mode="hybrid_rrf",
                    role_profile=rp,
                    enable_crag=True,
                )
                top1_r2 = float(hits_r2[0]["dense_cosine"]) if hits_r2 else top1
                r2_gains.append(top1_r2 - top1)

    for k in ("LOW", "AMBIGUOUS", "HIGH"):
        arr = np.array(scores_by_cls[k])
        print(f"  Class {k:9s} (n={len(arr)}): mean={arr.mean():.4f}, std={arr.std():.4f}, min={arr.min():.4f}, median={np.median(arr):.4f}, max={arr.max():.4f}")

    # 1. Tìm tau_low tối đa hóa Youden's J tách LOW (Out-of-Market) vs (AMBIGUOUS + HIGH)
    in_market = scores_by_cls["AMBIGUOUS"] + scores_by_cls["HIGH"]
    out_market = scores_by_cls["LOW"]
    best_j, best_tau_low = -1.0, 0.45
    for cand in np.arange(0.35, 0.65, 0.005):
        tpr = sum(1 for s in in_market if s >= cand) / len(in_market)
        tnr = sum(1 for s in out_market if s < cand) / len(out_market)
        j = tpr + tnr - 1.0
        if j > best_j:
            best_j = j
            best_tau_low = round(float(cand), 3)

    # 2. Tìm tau_high tối đa hóa Youden's J tách HIGH vs AMBIGUOUS
    best_j_hi, best_tau_high = -1.0, 0.65
    for cand in np.arange(best_tau_low + 0.04, 0.80, 0.005):
        tpr = sum(1 for s in scores_by_cls["HIGH"] if s >= cand) / len(scores_by_cls["HIGH"])
        tnr = sum(1 for s in scores_by_cls["AMBIGUOUS"] if s < cand) / len(scores_by_cls["AMBIGUOUS"])
        j = tpr + tnr - 1.0
        if j > best_j_hi:
            best_j_hi = j
            best_tau_high = round(float(cand), 3)

    # Tính 3-class accuracy với cặp (best_tau_low, best_tau_high)
    correct = 0
    for cls_name, vals in scores_by_cls.items():
        for s in vals:
            pred = "LOW" if s < best_tau_low else ("HIGH" if s >= best_tau_high else "AMBIGUOUS")
            correct += int(pred == cls_name)
    acc_3cls = correct / 45.0
    avg_r2_gain = float(np.mean(r2_gains)) if r2_gains else 0.0
    pos_r2_pct = sum(1 for g in r2_gains if g > 0.01) * 100.0 / max(len(r2_gains), 1)

    print(f"  => Optimal CRAG tau_low  = {best_tau_low:.3f} (Youden's J = {best_j:.4f} separating Out-of-Market vs In-Market)")
    print(f"  => Optimal CRAG tau_high = {best_tau_high:.3f} (Youden's J = {best_j_hi:.4f} separating HIGH vs AMBIGUOUS)")
    print(f"  => 3-Tier Classification Accuracy = {correct}/45 ({acc_3cls*100:.1f}%)")
    print(f"  => Ambiguous R2 Query Expansion Avg Cosine Gain = +{avg_r2_gain:.4f} ({pos_r2_pct:.1f}% improved)")

    # Sử dụng cặp [q_low, q_high] từ phân phối bất đối xứng Query <-> JD (Out-of-Market P5 -> In-Domain P95)
    # để khớp chính xác bản chất truy vấn ý tưởng sinh viên <-> tin tuyển dụng TopCV!
    q_low_asym = round(float(np.percentile(scores_by_cls["LOW"], 5)), 2)
    q_high_asym = round(float(np.percentile(scores_by_cls["HIGH"], 95)), 2)
    print(f"  => Calibrated Asymmetric Query-JD S_semantic Scale: [q_low={q_low_asym:.2f}, q_high={q_high_asym:.2f}] (span={round(q_high_asym - q_low_asym, 2):.2f})")

    return {
        "n_queries": 45,
        "distributions": {
            k: {
                "mean": round(float(np.mean(v)), 4),
                "std": round(float(np.std(v)), 4),
                "min": round(float(np.min(v)), 4),
                "median": round(float(np.median(v)), 4),
                "max": round(float(np.max(v)), 4),
            }
            for k, v in scores_by_cls.items()
        },
        "asymmetric_q_low_p5": q_low_asym,
        "asymmetric_q_high_p95": q_high_asym,
        "asymmetric_span": round(q_high_asym - q_low_asym, 2),
        "optimal_tau_low": round(best_tau_low, 2),
        "youden_j_low": round(best_j, 4),
        "optimal_tau_high": round(best_tau_high, 2),
        "youden_j_high": round(best_j_hi, 4),
        "three_tier_accuracy_pct": round(acc_3cls * 100.0, 1),
        "ambiguous_r2_avg_cosine_gain": round(avg_r2_gain, 4),
        "ambiguous_r2_improved_pct": round(pos_r2_pct, 1),
    }


# =============================================================================
# HELPER: LOAD 60 REAL GITHUB STUDENT PROJECTS
# =============================================================================
def load_60_real_projects(engine, profiler: RoleSkillProfiler):
    df_projs = pd.read_sql(
        "SELECT id, repo_name, language, combined_clean_text FROM cleaned_github_projects ORDER BY id ASC LIMIT 90;",
        engine,
    )
    df_pskills = pd.read_sql(
        "SELECT doc_id, skill FROM extracted_skills WHERE source_type = 'project' AND verifier_status = 'ACCEPT';",
        engine,
    )
    pskills_map: Dict[str, List[str]] = {}
    for _, r in df_pskills.iterrows():
        did = str(r["doc_id"]).replace("GH_", "").strip()
        pskills_map.setdefault(did, []).append(str(r["skill"]).strip())

    def infer_role(repo_name: str, text: str, skills: List[str]) -> str:
        blob = f"{repo_name} {text[:500]} {' '.join(skills)}".lower()
        if any(k in blob for k in ["pytorch", "tensorflow", "machine learning", "deep learning", "nlp", "yolo", "opencv", "llm", "rag"]):
            return "AI / Machine Learning Engineer"
        if any(k in blob for k in ["airflow", "spark", "kafka", "etl", "warehouse", "olap", "hadoop", "bigquery"]):
            return "Data Engineer"
        if any(k in blob for k in ["flutter", "react native", "android", "kotlin", "swift", "ios"]):
            return "Mobile Developer"
        if any(k in blob for k in ["react", "vue", "angular", "next.js", "tailwind", "frontend"]):
            return "Frontend Developer"
        if any(k in blob for k in ["docker", "kubernetes", "terraform", "ansible", "jenkins", "devops"]):
            return "DevOps / Cloud Engineer"
        return "Backend Developer"

    projects = []
    for _, r in df_projs.iterrows():
        pid = str(r["id"])
        sk = pskills_map.get(pid, [])
        if len(sk) >= 2:
            role = infer_role(str(r["repo_name"] or ""), str(r["combined_clean_text"] or ""), sk)
            projects.append({
                "id": pid,
                "repo_name": str(r["repo_name"] or ""),
                "text": str(r["combined_clean_text"] or "")[:600],
                "role": role,
                "skills": sk,
            })
        if len(projects) >= 60:
            break

    role_profiles = {role: profiler.get_role_skill_profile(role, top_k=22) for role in set(p["role"] for p in projects)}
    return projects, role_profiles


def build_candidates_for_project(proj: Dict[str, Any], rp: Dict[str, Any]):
    cur_norm = {s.strip().lower() for s in proj["skills"]}
    covered, candidates = [], []
    for s in (rp.get("core_skills", []) + rp.get("boost_skills", []))[:14]:
        cname = str(s.get("canonical_name", "")).strip()
        if not cname:
            continue
        clow = cname.lower()
        item = {
            "skill": cname,
            "demand_pct": float(s.get("demand_pct", 15.0)),
            "rd_idf": float(s.get("rd_idf", 0.25)),
            "effort_hours": estimate_skill_effort_hours(cname),
        }
        if clow in cur_norm or any(clow in c or c in clow for c in cur_norm if len(c) >= 3):
            covered.append(item)
        else:
            candidates.append(item)
    return covered, candidates[:10]


# =============================================================================
# C. CRITIC OBJECTIVE WEIGHTING + SENSITIVITY ANALYSIS CHO R_market (alpha)
# =============================================================================
def calibrate_rmarket_critic(
    projects: List[Dict[str, Any]],
    role_profiles: Dict[str, Any],
    qsvc: QdrantVectorService,
    q_low: float,
    q_high: float,
) -> Dict[str, Any]:
    print("\n=== [C] CRITIC OBJECTIVE WEIGHTING & SENSITIVITY ANALYSIS FOR R_market (60 REAL REPOS) ===")
    s_sem_list, c_pot_list = [], []
    span = max(0.10, q_high - q_low)

    for proj in projects:
        rp = role_profiles[proj["role"]]
        covered, cands = build_candidates_for_project(proj, rp)
        if not cands:
            continue
        # Lấy điểm BGE-M3 Cosine thật từ Qdrant (DCG-weighted Top-5)
        q_text = f"{proj['repo_name']}. Vị trí: {proj['role']}. Kỹ năng: {', '.join(proj['skills'][:8])}. {proj['text'][:300]}"
        hits = qsvc.search_relevant_jds(q_text, role_filter=proj["role"], limit=5, mode="hybrid_rrf", enable_crag=False)
        raw_sims = [float(h.get("dense_cosine", 0.0)) for h in hits if float(h.get("dense_cosine", 0.0)) > 0]
        if not raw_sims:
            continue

        # DCG Discount Weight: w_i = 1 / log2(i + 1)
        dcg_w = [1.0 / math.log2(i + 2) for i in range(len(raw_sims))]
        c_bar = sum(s * w for s, w in zip(raw_sims, dcg_w)) / sum(dcg_w)
        s_sem = max(0.0, min(100.0, ((c_bar - q_low) / span) * 100.0))

        # Tính C_potential sau PC-SKP (3 tháng = 36h)
        for c in cands:
            c["opt_value"] = round(0.6 * c["rd_idf"] + 0.4 * (c["demand_pct"] / 100.0), 4)
        cur_names = [x["skill"] for x in covered] + proj["skills"]
        sel_idx, _, _ = solve_pc_skp_exact(cands, budget=36, current_skills=cur_names)
        w_cov = sum(x["demand_pct"] for x in covered)
        w_act = sum(cands[i]["demand_pct"] for i in sel_idx)
        w_tot = max(1.0, w_cov + sum(x["demand_pct"] for x in cands[:8]))
        c_pot = max(10.0, min(98.0, ((w_cov + w_act) / w_tot) * 100.0))

        s_sem_list.append(s_sem)
        c_pot_list.append(c_pot)

    X = np.column_stack([s_sem_list, c_pot_list])  # (N, 2)
    # Chuẩn hóa Min-Max về [0, 1] theo đúng công thức CRITIC (Diakoulaki et al., 1995)
    X_min = X.min(axis=0)
    X_max = X.max(axis=0)
    X_norm = (X - X_min) / np.where(X_max - X_min > 1e-8, X_max - X_min, 1.0)

    stds = X_norm.std(axis=0, ddof=1)
    corr_mat = np.corrcoef(X_norm, rowvar=False)
    r_12 = float(corr_mat[0, 1])
    # CRITIC Information Content: C_j = sigma_j * sum_k (1 - r_jk)
    c_info = stds * (1.0 - r_12)
    weights = c_info / c_info.sum()
    alpha_critic = round(float(weights[0]), 2)
    beta_critic = round(1.0 - alpha_critic, 2)

    print(f"  Evaluated n={len(s_sem_list)} real repos | S_sem mean={np.mean(s_sem_list):.1f} (sd={np.std(s_sem_list):.1f}) | C_pot mean={np.mean(c_pot_list):.1f} (sd={np.std(c_pot_list):.1f})")
    print(f"  Pearson r(S_sem, C_pot) = {r_12:.4f} | Normalized stds = [{stds[0]:.4f}, {stds[1]:.4f}]")
    print(f"  => CRITIC Objective Weights: alpha(S_sem) = {alpha_critic:.2f}, beta(C_pot) = {beta_critic:.2f}")

    # Sensitivity Analysis: quét alpha từ 0.20 -> 0.55 đo Spearman rho so với alpha_critic
    ref_scores = [alpha_critic * s + beta_critic * c for s, c in zip(s_sem_list, c_pot_list)]
    sweep = []
    for a in [0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50]:
        sc = [a * s + (1.0 - a) * c for s, c in zip(s_sem_list, c_pot_list)]
        rho = spearman_corr(ref_scores, sc)
        sweep.append({"alpha": a, "beta": round(1.0 - a, 2), "spearman_rho_vs_critic": round(rho, 4), "mean_rmarket": round(float(np.mean(sc)), 2)})
        print(f"    alpha={a:.2f} / beta={1-a:.2f} -> mean R_market={np.mean(sc):.2f} | Spearman rho vs CRITIC = {rho:.4f}")

    return {
        "n_projects": len(s_sem_list),
        "s_sem_mean": round(float(np.mean(s_sem_list)), 2),
        "s_sem_std": round(float(np.std(s_sem_list)), 2),
        "c_pot_mean": round(float(np.mean(c_pot_list)), 2),
        "c_pot_std": round(float(np.std(c_pot_list)), 2),
        "pearson_r_sem_pot": round(r_12, 4),
        "normalized_stds": [round(float(stds[0]), 4), round(float(stds[1]), 4)],
        "critic_alpha": alpha_critic,
        "critic_beta": beta_critic,
        "sensitivity_sweep": sweep,
    }


# =============================================================================
# D. PARETO KNEE POINT CHO (w1, w2) TRONG v(s) = w1 * RD-IDF + w2 * Demand
# =============================================================================
def calibrate_rdidf_demand_pareto(projects, role_profiles) -> Dict[str, Any]:
    print("\n=== [D] PARETO KNEE POINT SWEEP FOR v(s) = w1*RD-IDF + w2*Demand (180 REAL CASES) ===")
    ppmi = load_topcv_ppmi_matrix()
    budgets = [16, 36, 66]  # B(T) = 6 + 10*T cho T = 1, 3, 6 tháng

    raw_rows = []
    for w1 in [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]:
        w2 = round(1.0 - w1, 2)
        tot_rd, tot_dem, cases = 0.0, 0.0, 0
        for proj in projects:
            rp = role_profiles[proj["role"]]
            covered, cands = build_candidates_for_project(proj, rp)
            if len(cands) < 3:
                continue
            cur_names = [x["skill"] for x in covered] + proj["skills"]
            for c in cands:
                c["opt_value"] = round(w1 * c["rd_idf"] + w2 * (c["demand_pct"] / 100.0), 4)
            for B in budgets:
                sel_idx, _, _ = solve_pc_skp_exact(cands, budget=B, current_skills=cur_names, ppmi_map=ppmi)
                tot_rd += sum(cands[i]["rd_idf"] for i in sel_idx)
                tot_dem += sum(cands[i]["demand_pct"] for i in sel_idx)
                cases += 1
        raw_rows.append({
            "w1_rd_idf": w1,
            "w2_demand": w2,
            "avg_rd_idf": round(tot_rd / max(cases, 1), 4),
            "avg_demand_sum": round(tot_dem / max(cases, 1), 2),
        })

    # Chuẩn hóa về [0, 1] và tìm Pareto Knee Point (khoảng cách Euclid nhỏ nhất tới Utopia (1, 1))
    rds = [r["avg_rd_idf"] for r in raw_rows]
    dems = [r["avg_demand_sum"] for r in raw_rows]
    rd_min, rd_max = min(rds), max(rds)
    dm_min, dm_max = min(dems), max(dems)

    best_dist, best_w1 = 999.0, 0.6
    for r in raw_rows:
        n_rd = (r["avg_rd_idf"] - rd_min) / max(rd_max - rd_min, 1e-9)
        n_dm = (r["avg_demand_sum"] - dm_min) / max(dm_max - dm_min, 1e-9)
        dist = math.sqrt((1.0 - n_rd) ** 2 + (1.0 - n_dm) ** 2)
        r["norm_rd_idf"] = round(n_rd, 4)
        r["norm_demand"] = round(n_dm, 4)
        r["utopia_distance"] = round(dist, 4)
        if dist < best_dist:
            best_dist = dist
            best_w1 = r["w1_rd_idf"]
        print(f"  w1={r['w1_rd_idf']:.1f} / w2={r['w2_demand']:.1f} -> avg_RD-IDF={r['avg_rd_idf']:.4f} (norm={n_rd:.3f}) | avg_Demand={r['avg_demand_sum']:5.2f} (norm={n_dm:.3f}) | UtopiaDist={dist:.4f}")

    print(f"  => Pareto Knee Point Optimal: w1(RD-IDF) = {best_w1:.1f}, w2(Demand) = {round(1.0 - best_w1, 1):.1f} (min Utopia dist = {best_dist:.4f})")
    return {
        "optimal_w1_rd_idf": best_w1,
        "optimal_w2_demand": round(1.0 - best_w1, 2),
        "min_utopia_distance": round(best_dist, 4),
        "pareto_sweep": raw_rows,
    }


# =============================================================================
# E. 2D GRID SENSITIVITY SWEEP CHO (lambda_1 Redundancy, lambda_2 PPMI)
# =============================================================================
def calibrate_pcskp_lambdas(projects, role_profiles, w1: float, w2: float) -> Dict[str, Any]:
    print(f"\n=== [E] 2D GRID SENSITIVITY SWEEP FOR (lambda_1, lambda_2) IN PC-SKP (w1={w1}, w2={w2}) ===")
    ppmi = load_topcv_ppmi_matrix()
    budgets = [16, 36, 66]

    # Đo baseline tại (lambda_1 = 0.0, lambda_2 = 0.0)
    grid_rows = []
    for l1 in [0.0, 0.10, 0.20, 0.25, 0.35, 0.50]:
        for l2 in [0.0, 0.04, 0.08, 0.12]:
            tot_rd, tot_ppmi, red_cases, cases = 0.0, 0.0, 0, 0
            for proj in projects:
                rp = role_profiles[proj["role"]]
                covered, cands = build_candidates_for_project(proj, rp)
                if len(cands) < 3:
                    continue
                cur_names = [x["skill"] for x in covered] + proj["skills"]
                cur_tokens = {_canonical_token(s) for s in cur_names if s}
                for c in cands:
                    c["opt_value"] = round(w1 * c["rd_idf"] + w2 * (c["demand_pct"] / 100.0), 4)
                for B in budgets:
                    sel_idx, _, _ = solve_pc_skp_exact(
                        cands, budget=B, current_skills=cur_names, ppmi_map=ppmi,
                        lambda_redundancy=l1, lambda_synergy=l2,
                    )
                    ev = evaluate_pc_skp_subset(sel_idx, cands, cur_tokens, ppmi, lambda_redundancy=l1, lambda_synergy=l2)
                    tot_rd += sum(cands[i]["rd_idf"] for i in sel_idx)
                    tot_ppmi += ev["ppmi_sum"]
                    red_cases += int(ev["redundant_pairs"] > 0)
                    cases += 1
            grid_rows.append({
                "lambda_1": l1,
                "lambda_2": l2,
                "redundancy_rate_pct": round(red_cases * 100.0 / max(cases, 1), 1),
                "avg_rd_idf": round(tot_rd / max(cases, 1), 4),
                "avg_ppmi": round(tot_ppmi / max(cases, 1), 4),
            })

    base_rd = grid_rows[0]["avg_rd_idf"]
    base_ppmi = grid_rows[0]["avg_ppmi"]
    base_red = grid_rows[0]["redundancy_rate_pct"]

    # Điểm cân bằng khoa học: giữ >= 97% RD-IDF gốc, cực tiểu hóa Redundancy, và tối đa hóa PPMI gain
    best_score, best_pair = -999.0, (0.25, 0.08)
    for r in grid_rows:
        rd_ret = (r["avg_rd_idf"] / max(base_rd, 1e-9)) * 100.0
        red_drop = (base_red - r["redundancy_rate_pct"]) / max(base_red, 1.0)
        ppmi_gain = (r["avg_ppmi"] - base_ppmi) / max(base_ppmi, 1e-9)
        r["rd_idf_retention_pct"] = round(rd_ret, 2)
        r["ppmi_gain_pct"] = round(ppmi_gain * 100.0, 2)
        # Chỉ xét các cặp giữ >= 97.5% RD-IDF gốc để không bóp méo mục tiêu chính
        if rd_ret >= 97.5:
            comp = red_drop + 0.5 * ppmi_gain + 0.01 * (rd_ret - 97.5)
            if comp > best_score:
                best_score = comp
                best_pair = (r["lambda_1"], r["lambda_2"])
        if r["lambda_2"] in (0.0, 0.08):
            print(f"  l1={r['lambda_1']:.2f}, l2={r['lambda_2']:.2f} -> Redund={r['redundancy_rate_pct']:5.1f}% | RD-IDF={r['avg_rd_idf']:.4f} ({rd_ret:5.1f}% ret) | PPMI={r['avg_ppmi']:.3f} ({ppmi_gain*100:+5.2f}%)")

    print(f"  => Calibrated PC-SKP Optimal Pair (subject to >=97.5% RD-IDF retention): lambda_1 = {best_pair[0]:.2f}, lambda_2 = {best_pair[1]:.2f}")
    return {
        "baseline_0_0": grid_rows[0],
        "optimal_lambda_1": best_pair[0],
        "optimal_lambda_2": best_pair[1],
        "grid_sweep": grid_rows,
    }


def main():
    engine = create_engine(get_db_uri())
    profiler = RoleSkillProfiler()
    qsvc = QdrantVectorService()

    res_a = calibrate_bge_m3_quantiles()
    res_b = calibrate_crag_thresholds(qsvc, profiler)
    projects, role_profiles = load_60_real_projects(engine, profiler)
    res_c = calibrate_rmarket_critic(projects, role_profiles, qsvc, res_b["asymmetric_q_low_p5"], res_b["asymmetric_q_high_p95"])
    res_d = calibrate_rdidf_demand_pareto(projects, role_profiles)
    res_e = calibrate_pcskp_lambdas(projects, role_profiles, res_d["optimal_w1_rd_idf"], res_d["optimal_w2_demand"])

    summary = {
        "A_bge_m3_quantiles": res_a,
        "B_crag_youden_j": res_b,
        "C_rmarket_critic_and_sensitivity": res_c,
        "D_rdidf_demand_pareto_knee": res_d,
        "E_pcskp_lambda_grid_sweep": res_e,
        "F_analytic_formulas": {
            "rrf_k": 60,
            "rrf_source": "Cormack, Clarke & Buettcher (SIGIR 2009)",
            "rank_discount": "DCG Discount w_i = 1 / log2(i + 1) (Järvelin & Kekäläinen, TOIS 2002)",
            "budget_model": "B(T) = 6 + 10 * T hours (University Credit-Hour Model: ~25% of 40h/mo project load + 6h setup)",
        },
    }

    out_path = "data/gold/statistical_calibration_report.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(f"\nSAVED FULL STATISTICAL CALIBRATION REPORT TO: {out_path}")


if __name__ == "__main__":
    main()
