"""
Benchmark & Ablation Study Quy mô Đầy đủ cho Bộ kiểm định 6 lớp + Normalizer (Experiment E1 & E1b).
Dự án GEM (LUSTRA_GEM) - UIT AISC'26

- E1a: Đánh giá lũy tiến V1 -> V6 + Canonical Normalizer trên 280 tài liệu chuẩn (Qwen2.5-7B),
       báo cáo đầy đủ cả Overall F1 lẫn TECH Canonical/Relaxed F1 (theo chuẩn SkillSpan / EPFL NLP4HR).
- E1b: Bộ Stress-Test 60 ca chuyên biệt (30 phủ định Việt-Anh + 15 phúc lợi/ứng tuyển/nhân khẩu học + 15 dương tính khó).
"""

import os
import sys
import json
import pandas as pd
from typing import Dict, List, Any

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline", "src"))

from gem_pipeline.extraction.verifier import SkillExtractionVerifier
from gem_pipeline.normalization.normalizer import SkillNormalizer
from gem_pipeline.golden_set.evaluator import ExtractionEvaluator, EvaluationMetrics
from run_extraction_benchmark import load_golden_set_from_excel


def build_60_adversarial_cases() -> List[Dict[str, Any]]:
    cases: List[Dict[str, Any]] = []
    # 1. 15 ca phủ định tiếng Việt (pre & post negation)
    vn_neg_templates = [
        ("Kubernetes", "Yêu cầu ứng viên: Thành thạo Python và PostgreSQL. Không yêu cầu kinh nghiệm Kubernetes hay Terraform."),
        ("Rust", "Yêu cầu công việc: Lập trình Backend Go. Chưa cần kinh nghiệm Rust, công ty sẽ đào tạo."),
        ("Apache Kafka", "Yêu cầu: Java Spring Boot, MySQL. Apache Kafka là không bắt buộc cho vị trí Fresher."),
        ("Terraform", "Kỹ năng chính: Linux, Docker. Không bắt buộc kinh nghiệm Terraform khi ứng tuyển."),
        ("GraphQL", "Xây dựng REST API bằng Node.js. Không cần biết GraphQL trước khi vào làm."),
        ("Scala", "Thành thạo Python và SQL. Chưa cần thành thạo Scala cho đội Data Engineer Junior."),
        ("Elasticsearch", "Làm việc với PostgreSQL và Redis. Miễn yêu cầu kinh nghiệm Elasticsearch."),
        ("Swift", "Phát triển ứng dụng Flutter đa nền tảng. Không yêu cầu biết Swift native."),
        ("Angular", "Ưu tiên ReactJS và TypeScript. Không cần kinh nghiệm Angular."),
        ("Ansible", "Vận hành máy chủ Linux và Docker. Ansible là không cần thiết ở giai đoạn đầu."),
        ("Hadoop", "Xây dựng pipeline dữ liệu với Spark. Không yêu cầu sử dụng Hadoop."),
        ("PHP", "Lập trình Backend Python FastAPI. Không cần phải biết PHP hay WordPress."),
        ("C++", "Phát triển dịch vụ Web bằng Go. C++ (không yêu cầu) cho vị trí này."),
        ("Tableau", "Phân tích dữ liệu bằng SQL và Power BI. Chưa cần biết Tableau."),
        ("Jenkins", "Sử dụng GitLab CI để triển khai. Không yêu cầu kinh nghiệm Jenkins."),
    ]
    for sk, txt in vn_neg_templates:
        cases.append({"group": "VN_NEGATION", "skill": sk, "text": txt, "candidate": {"skill": sk, "evidence": sk, "type": "TECHNOLOGY", "context": "required"}, "expected_valid": False})

    # 2. 15 ca phủ định tiếng Anh
    en_neg_templates = [
        ("Scala", "Requirements: Strong SQL and Python skills. No prior experience in Scala is needed."),
        ("GraphQL", "Qualifications: ReactJS, TypeScript. Candidates are not required to know GraphQL."),
        ("Kubernetes", "Tech stack: Docker, Linux. Kubernetes is not mandatory for junior roles."),
        ("Ruby", "Backend role using Java Spring Boot. We do not require Ruby on Rails."),
        ("Terraform", "Cloud engineer role with AWS. No experience with Terraform required."),
        ("Airflow", "Data Analyst using SQL and Python. No need to know Airflow."),
        ("Golang", "Developing APIs with Node.js. Golang (not required) for this internship."),
        ("Spark", "Building BI dashboards with Power BI. Not necessary to have Spark skills."),
        ("Docker", "Frontend developer using Vue.js and CSS. Docker is not required for this track."),
        ("Oracle", "Database work with PostgreSQL. No prior knowledge of Oracle is expected."),
        ("Flutter", "Native Android app using Kotlin. Candidates are not required to use Flutter."),
        ("Kafka", "Microservices with RabbitMQ. No experience in Kafka needed."),
        ("TypeScript", "WordPress theme development. TypeScript is not needed here."),
        ("TensorFlow", "Computer vision using PyTorch. We do not require TensorFlow background."),
        ("AWS", "On-premise Linux administration. No prior experience with AWS required."),
    ]
    for sk, txt in en_neg_templates:
        cases.append({"group": "EN_NEGATION", "skill": sk, "text": txt, "candidate": {"skill": sk, "evidence": sk, "type": "TECHNOLOGY", "context": "required"}, "expected_valid": False})

    # 3. 15 ca rác trong mục Quyền lợi / Phúc lợi / Ứng tuyển / Nhân khẩu học / Câu dài hành chính
    trap_cases = [
        ("13-month salary per year", "Yêu cầu: Python, Docker.\nQuyền lợi được hưởng: 13-month salary per year, annual leaves.", "ABILITY"),
        ("annual leaves", "Yêu cầu: Java, SQL.\nBenefits: 15 annual leaves, health insurance.", "ABILITY"),
        ("Facebook", "Yêu cầu: Node.js, MongoDB.\nCách thức ứng tuyển: Gửi CV qua fanpage Facebook tuyển dụng.", "TECHNOLOGY"),
        ("Zalo", "Yêu cầu: ReactJS, TypeScript.\nHồ sơ ứng tuyển: Liên hệ trực tiếp qua Zalo HR.", "TECHNOLOGY"),
        ("MacBook Pro", "Yêu cầu: Go, PostgreSQL.\nChế độ phúc lợi: Cấp phát MacBook Pro và màn hình 4K.", "TECHNOLOGY"),
        ("3-5 years in an IT Manager or equivalent role", "Requirements: 3-5 years in an IT Manager or equivalent role. Strong AWS.", "ABILITY"),
        ("100% targeted income during probation", "Requirements: Python.\nBenefits: 100% targeted income during probation period.", "ABILITY"),
        ("tốt nghiệp đại học chuyên ngành CNTT", "Yêu cầu ứng viên: tốt nghiệp đại học chuyên ngành CNTT, biết SQL.", "ABILITY"),
        ("DevOps", "Yêu cầu: Thiết kế giao diện Figma.\nQuyền lợi được hưởng: Tham gia workshop nội bộ về DevOps và AI.", "TECHNOLOGY"),
        ("performance checkpoint", "Yêu cầu: C#, .NET.\nWhat we offer: Twice-yearly performance checkpoint and bonus.", "ABILITY"),
        ("Jira", "Yêu cầu: Kiểm thử phần mềm.\nCách thức ứng tuyển: Ứng viên nộp hồ sơ qua cổng Jira Career Portal.", "TECHNOLOGY"),
        ("xây dựng thực hiện theo dõi và báo cáo toàn bộ quy trình kiểm thử nội bộ", "Yêu cầu: xây dựng thực hiện theo dõi và báo cáo toàn bộ quy trình kiểm thử nội bộ.", "ABILITY"),
        ("Able to lead cross functional teams with high authority and strong client credibility", "Qualifications: Able to lead cross functional teams with high authority and strong client credibility.", "ABILITY"),
        ("AWS", "Yêu cầu: Lập trình PHP Laravel.\nChế độ phúc lợi: Công ty tài trợ khóa học AWS miễn phí cuối năm.", "TECHNOLOGY"),
        ("thử việc 2 tháng hưởng 85% lương", "Yêu cầu: ReactJS.\nQuyền lợi: thử việc 2 tháng hưởng 85% lương chính thức.", "ABILITY"),
    ]
    for sk, txt, tp in trap_cases:
        cases.append({"group": "BENEFIT_OR_TRAP", "skill": sk, "text": txt, "candidate": {"skill": sk, "evidence": sk, "type": tp, "context": "mentioned"}, "expected_valid": False})

    # 4. 15 ca đối chứng dương tính khó (PHẢI GIỮ LẠI — đảm bảo Lớp 6 không lọc oan!)
    pos_cases = [
        ("Python", "Yêu cầu ứng viên: Thành thạo Python, Docker. Không yêu cầu kinh nghiệm Kubernetes."),
        ("AWS", "Yêu cầu ứng viên: Kinh nghiệm triển khai AWS và Docker.\nQuyền lợi được hưởng: Tài trợ thi chứng chỉ AWS."),
        ("PyTorch", "Ưu tiên ML pipelines (không bắt buộc). Có thể sử dụng ML frameworks: PyTorch, Scikit-learn."),
        ("PostgreSQL", "Yêu cầu: Thiết kế CSDL PostgreSQL và tối ưu truy vấn. Quyền lợi được hưởng: Lương tháng 13."),
        ("Docker", "Kỹ năng: Đóng gói ứng dụng với Docker. Chưa cần kinh nghiệm Kubernetes."),
        ("React", "Requirements: Proficient in React and TypeScript. No prior experience in Angular required."),
        ("SQL", "Yêu cầu: Thành thạo SQL và Power BI. Không yêu cầu biết Tableau."),
        ("FastAPI", "Job Description: Build REST services using Python FastAPI. What we offer: MacBook Pro."),
        ("Go", "Yêu cầu: Lập trình hệ thống hiệu năng cao với Go và gRPC.\nCách thức ứng tuyển: Gửi CV qua email."),
        ("Redis", "Requirements: Caching with Redis and PostgreSQL. GraphQL is not mandatory."),
        ("Java", "Yêu cầu ứng viên: Thành thạo Java Spring Boot. Không cần kinh nghiệm PHP."),
        ("TypeScript", "Qualifications: Strong TypeScript and Next.js.\nBenefits: 15 annual leaves and health check."),
        ("Airflow", "Data Engineer role: Orchestrate ETL with Airflow and Spark. No experience in Hadoop needed."),
        ("Selenium", "QA Engineer: Automation testing with Selenium and Postman. Quyền lợi được hưởng: Bảo hiểm full."),
        ("Linux", "DevOps Engineer: Quản trị hệ thống Linux và CI/CD. Không bắt buộc kinh nghiệm Terraform."),
    ]
    for sk, txt in pos_cases:
        cases.append({"group": "HARD_POSITIVE", "skill": sk, "text": txt, "candidate": {"skill": sk, "evidence": sk, "type": "TECHNOLOGY", "context": "required"}, "expected_valid": True})

    return cases


def compute_tech_metrics(preds_by_doc, gt_by_doc, normalizer: SkillNormalizer, canonicalize: bool = False):
    """Đo chính xác Precision/Recall/F1 riêng cho khối TECHNOLOGY (cả Strict và Relaxed)."""
    strict_m = EvaluationMetrics()
    relaxed_m = EvaluationMetrics()

    for d, gts_all in gt_by_doc.items():
        gts = [g for g in gts_all if str(g.get("type", "")).upper() == "TECHNOLOGY"]
        preds = [p for p in preds_by_doc.get(d, []) if str(p.get("type", "")).upper() == "TECHNOLOGY"]

        def norm_s(sk: str) -> str:
            if canonicalize:
                c, _, _ = normalizer.normalize(sk, "TECHNOLOGY", use_semantic=False)
                return c.strip().lower()
            return sk.strip().lower()

        p_set = {norm_s(str(p.get("skill", ""))) for p in preds if str(p.get("skill", "")).strip()}
        g_set = {norm_s(str(g.get("skill", ""))) for g in gts if str(g.get("skill", "")).strip()}

        strict_m.tp += len(p_set & g_set)
        strict_m.fp += len(p_set - g_set)
        strict_m.fn += len(g_set - p_set)

        p_list = list(p_set)
        g_list = list(g_set)
        matched_g = set()
        for ps in p_list:
            hit = False
            for gi, gs in enumerate(g_list):
                if gi in matched_g:
                    continue
                if ExtractionEvaluator._is_relaxed_match(ps, gs):
                    matched_g.add(gi)
                    relaxed_m.tp += 1
                    hit = True
                    break
            if not hit:
                relaxed_m.fp += 1
        relaxed_m.fn += len(g_list) - len(matched_g)

    strict_m.compute()
    relaxed_m.compute()
    return strict_m, relaxed_m


def run_ablation():
    excel_path = "data/gold/annotations/GEM_Golden_Set_280Docs.xlsx"
    ckpt_path = "data/gold/benchmark_ollama_qwen2.5_7b_checkpoint.json"

    source_texts, ground_truth = load_golden_set_from_excel(excel_path)
    with open(ckpt_path, "r", encoding="utf-8") as f:
        ckpt = json.load(f)

    raw_preds_by_doc: Dict[str, List[Dict[str, Any]]] = ckpt.get("preds_baseline", {})
    doc_ids = [d for d in source_texts.keys() if d in raw_preds_by_doc]
    gt_subset = {d: ground_truth.get(d, []) for d in doc_ids}

    configs = [
        ("0. Raw LLM (Qwen2.5-7B, no Verifier)", None, False),
        ("1. + L1 Evidence Grounding", dict(enable_evidence_check=True, enable_boundary_check=False, enable_type_check=False, enable_negative_rules=False, enable_dedup=False, enable_context_guard=False), False),
        ("2. + L1-L2 (+ Boundary Trim)", dict(enable_evidence_check=True, enable_boundary_check=True, enable_type_check=False, enable_negative_rules=False, enable_dedup=False, enable_context_guard=False), False),
        ("3. + L1-L3 (+ Type Guard)", dict(enable_evidence_check=True, enable_boundary_check=True, enable_type_check=True, enable_negative_rules=False, enable_dedup=False, enable_context_guard=False), False),
        ("4. + L1-L4 (+ Negative Rules)", dict(enable_evidence_check=True, enable_boundary_check=True, enable_type_check=True, enable_negative_rules=True, enable_dedup=False, enable_context_guard=False), False),
        ("5. Verifier 5 Layers (+ Dedup, GEM v1)", dict(enable_evidence_check=True, enable_boundary_check=True, enable_type_check=True, enable_negative_rules=True, enable_dedup=True, enable_context_guard=False), False),
        ("6. Verifier 6 Layers (+ Context/Negation, GEM v2)", dict(enable_evidence_check=True, enable_boundary_check=True, enable_type_check=True, enable_negative_rules=True, enable_dedup=True, enable_context_guard=True), False),
        ("7. Full GEM Pipeline (Verifier 6L + Normalizer 4T)", dict(enable_evidence_check=True, enable_boundary_check=True, enable_type_check=True, enable_negative_rules=True, enable_dedup=True, enable_context_guard=True), True),
    ]

    evaluator = ExtractionEvaluator()
    normalizer = SkillNormalizer(enable_semantic_linking=False)
    ref_verifier_v6 = SkillExtractionVerifier()
    rows_out = []
    issue_breakdown_v6: Dict[str, int] = {}

    for label, cfg, apply_norm in configs:
        preds_for_eval: Dict[str, List[Dict[str, Any]]] = {}
        hall_counts: Dict[str, int] = {}
        viol_counts: Dict[str, int] = {}

        if cfg is None:
            for d in doc_ids:
                txt = source_texts[d][:3500]
                raw = raw_preds_by_doc[d]
                preds_for_eval[d] = raw
                v_res = ref_verifier_v6.verify_document_skills(raw, txt)
                hall_counts[d] = sum(1 for r in v_res if "HALLUCINATION_EVIDENCE_NOT_FOUND" in r.issues)
                viol_counts[d] = sum(1 for r in v_res if "VIOLATE_NEGATIVE_RULES" in r.issues or any(i.startswith("CONTEXT_") for i in r.issues))
        else:
            verifier = SkillExtractionVerifier(**cfg)
            for d in doc_ids:
                txt = source_texts[d][:3500]
                raw = raw_preds_by_doc[d]
                v_res = verifier.verify_document_skills(raw, txt)
                accepted = [r.to_dict() for r in v_res if r.is_valid]
                if apply_norm:
                    dedup_norm = []
                    seen_k = set()
                    for item in accepted:
                        cn, _, _ = normalizer.normalize(str(item["skill"]), str(item["type"]), use_semantic=False)
                        k = f"{cn.lower()}::{item['type']}"
                        if k not in seen_k:
                            seen_k.add(k)
                            it2 = dict(item)
                            it2["skill"] = cn
                            dedup_norm.append(it2)
                    accepted = dedup_norm
                preds_for_eval[d] = accepted

                hall_counts[d] = 0 if cfg["enable_evidence_check"] else sum(1 for r in ref_verifier_v6.verify_document_skills(accepted, txt) if "HALLUCINATION_EVIDENCE_NOT_FOUND" in r.issues)
                if cfg["enable_negative_rules"] and cfg["enable_context_guard"]:
                    viol_counts[d] = 0
                else:
                    rem = ref_verifier_v6.verify_document_skills(accepted, txt)
                    viol_counts[d] = sum(1 for r in rem if "VIOLATE_NEGATIVE_RULES" in r.issues or any(i.startswith("CONTEXT_") for i in r.issues))

                if label.startswith("6."):
                    for r in v_res:
                        if not r.is_valid:
                            for iss in r.issues:
                                issue_breakdown_v6[iss] = issue_breakdown_v6.get(iss, 0) + 1

        gt_eval = gt_subset
        if apply_norm:
            gt_eval = {
                d: [
                    {**g, "skill": normalizer.normalize(str(g["skill"]), str(g["type"]), use_semantic=False)[0]}
                    for g in gl
                ]
                for d, gl in gt_subset.items()
            }

        rep = evaluator.evaluate_predictions(
            experiment_name=label,
            predictions_by_doc=preds_for_eval,
            ground_truth_by_doc=gt_eval,
            hallucination_counts_by_doc=hall_counts,
            violation_counts_by_doc=viol_counts,
        )
        t_strict, t_relaxed = compute_tech_metrics(preds_for_eval, gt_eval, normalizer, canonicalize=apply_norm)
        row_d = rep.to_dict()
        row_d["TECH Strict F1"] = f"{t_strict.f1 * 100:.2f}%"
        row_d["TECH Relaxed P"] = f"{t_relaxed.precision * 100:.2f}%"
        row_d["TECH Relaxed R"] = f"{t_relaxed.recall * 100:.2f}%"
        row_d["TECH Relaxed F1"] = f"{t_relaxed.f1 * 100:.2f}%"
        rows_out.append(row_d)

    df_comp = pd.DataFrame(rows_out)
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 1400)
    print("=" * 140)
    print(f"E1a: VERIFIER V1->V6 + NORMALIZER 4T ABLATION STUDY ({len(doc_ids)} DOCS — QWEN2.5-7B)")
    print("=" * 140)
    print(df_comp[["Tên thực nghiệm", "TECH Strict F1", "TECH Relaxed P", "TECH Relaxed R", "TECH Relaxed F1", "Relaxed F1", "Tỷ lệ ảo giác (%)", "Tỷ lệ vi phạm (%)"]].to_string(index=False))

    # --- E1b: 60-Case Adversarial Context & Negation Stress Test ---
    adv_cases = build_60_adversarial_cases()
    v5 = SkillExtractionVerifier(enable_context_guard=False)
    v6 = SkillExtractionVerifier(enable_context_guard=True)
    by_grp: Dict[str, Dict[str, int]] = {}
    v5_ok_tot, v6_ok_tot = 0, 0
    for c in adv_cases:
        g = c["group"]
        by_grp.setdefault(g, {"total": 0, "v5_ok": 0, "v6_ok": 0})
        by_grp[g]["total"] += 1
        r5 = v5.verify_single(c["candidate"], c["text"])
        r6 = v6.verify_single(c["candidate"], c["text"])
        ok5 = int(r5.is_valid == c["expected_valid"])
        ok6 = int(r6.is_valid == c["expected_valid"])
        by_grp[g]["v5_ok"] += ok5
        by_grp[g]["v6_ok"] += ok6
        v5_ok_tot += ok5
        v6_ok_tot += ok6

    print(f"\n--- E1b: 60-Case Adversarial Context, Negation & Positive-Control Stress Test ---")
    for g, st in by_grp.items():
        print(f"  {g:18s} (n={st['total']:2d}) | V5: {st['v5_ok']:2d}/{st['total']} ({st['v5_ok']*100/st['total']:5.1f}%) | V6: {st['v6_ok']:2d}/{st['total']} ({st['v6_ok']*100/st['total']:5.1f}%)")
    print(f"  OVERALL            (n={len(adv_cases):2d}) | V5: {v5_ok_tot:2d}/{len(adv_cases)} ({v5_ok_tot*100/len(adv_cases):5.1f}%) | V6: {v6_ok_tot:2d}/{len(adv_cases)} ({v6_ok_tot*100/len(adv_cases):5.1f}%)")

    out_path = "data/gold/benchmark_verifier_v6_ablation.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "num_docs": len(doc_ids),
                "ablation_reports": rows_out,
                "v6_rejection_breakdown": issue_breakdown_v6,
                "adversarial_stress_test": {
                    "total_cases": len(adv_cases),
                    "v5_correct": v5_ok_tot,
                    "v5_accuracy": round(v5_ok_tot / len(adv_cases), 4),
                    "v6_correct": v6_ok_tot,
                    "v6_accuracy": round(v6_ok_tot / len(adv_cases), 4),
                    "by_group": by_grp,
                },
            },
            f,
            ensure_ascii=False,
            indent=2,
        )
    print(f"\nSaved E1a (280 docs) + E1b (60 cases) report to: {out_path}")


if __name__ == "__main__":
    run_ablation()
