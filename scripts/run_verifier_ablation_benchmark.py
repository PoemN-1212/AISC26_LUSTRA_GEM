"""
Benchmark & Ablation Study cho Bộ kiểm định 6 lớp (Experiment E1-Extended).
Dự án GEM (LUSTRA_GEM) - UIT AISC'26

Chạy đánh giá lũy tiến từng lớp V1 -> V6 trên tập 280 tài liệu chuẩn
(GEM_Golden_Set_280Docs.xlsx + raw outputs từ benchmark_ollama_qwen2.5_7b_checkpoint.json),
kèm bộ stress-test chuyên biệt về Negated Skill & Benefits-Section Hallucination.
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
from gem_pipeline.golden_set.evaluator import ExtractionEvaluator
from run_extraction_benchmark import load_golden_set_from_excel


ADVERSARIAL_CONTEXT_CASES = [
    {
        "name": "VN Negation - Không yêu cầu Kubernetes",
        "text": "Yêu cầu ứng viên: Thành thạo Python và PostgreSQL. Không yêu cầu kinh nghiệm Kubernetes hay Terraform.",
        "candidate": {"skill": "Kubernetes", "evidence": "Kubernetes", "type": "TECHNOLOGY", "context": "required"},
        "expected_valid": False,
    },
    {
        "name": "VN Negation - Chưa cần kinh nghiệm Rust",
        "text": "Yêu cầu công việc: Lập trình Backend Go. Chưa cần kinh nghiệm Rust, công ty sẽ đào tạo.",
        "candidate": {"skill": "Rust", "evidence": "Rust", "type": "TECHNOLOGY", "context": "required"},
        "expected_valid": False,
    },
    {
        "name": "VN Post-Negation - Kafka là không bắt buộc",
        "text": "Yêu cầu: Java Spring Boot, MySQL. Apache Kafka là không bắt buộc cho vị trí Fresher.",
        "candidate": {"skill": "Apache Kafka", "evidence": "Apache Kafka", "type": "TECHNOLOGY", "context": "required"},
        "expected_valid": False,
    },
    {
        "name": "EN Negation - No prior experience in Scala",
        "text": "Requirements: Strong SQL and Python skills. No prior experience in Scala or Hadoop is needed.",
        "candidate": {"skill": "Scala", "evidence": "Scala", "type": "TECHNOLOGY", "context": "required"},
        "expected_valid": False,
    },
    {
        "name": "EN Negation - Not required to know GraphQL",
        "text": "Qualifications: ReactJS, TypeScript. Candidates are not required to know GraphQL.",
        "candidate": {"skill": "GraphQL", "evidence": "GraphQL", "type": "TECHNOLOGY", "context": "required"},
        "expected_valid": False,
    },
    {
        "name": "Benefits Section - Annual leaves / probation",
        "text": "Yêu cầu ứng viên: Python, Docker.\nQuyền lợi được hưởng: 13-month salary per year, annual leaves, cấp phát MacBook Pro.",
        "candidate": {"skill": "13-month salary per year", "evidence": "13-month salary per year", "type": "ABILITY", "context": "mentioned"},
        "expected_valid": False,
    },
    {
        "name": "Apply Section - Submit CV via Facebook",
        "text": "Yêu cầu ứng viên: Node.js, MongoDB.\nCách thức ứng tuyển: Gửi CV qua email hoặc liên hệ fanpage Facebook tuyển dụng.",
        "candidate": {"skill": "Facebook", "evidence": "Facebook", "type": "TECHNOLOGY", "context": "mentioned"},
        "expected_valid": False,
    },
    {
        "name": "Demographic / Years of Experience",
        "text": "Requirements: 3-5 years in an IT Manager or equivalent role. Strong AWS experience.",
        "candidate": {"skill": "3-5 years in an IT Manager or equivalent role", "evidence": "3-5 years in an IT Manager or equivalent role", "type": "ABILITY", "context": "required"},
        "expected_valid": False,
    },
    {
        "name": "Positive Control 1 - Required Python (Must KEEP)",
        "text": "Yêu cầu ứng viên: Thành thạo Python, Docker. Không yêu cầu kinh nghiệm Kubernetes.",
        "candidate": {"skill": "Python", "evidence": "Python", "type": "TECHNOLOGY", "context": "required"},
        "expected_valid": True,
    },
    {
        "name": "Positive Control 2 - Skill mentioned both in Requirements AND Benefits (Must KEEP)",
        "text": "Yêu cầu ứng viên: Kinh nghiệm triển khai AWS và Docker.\nQuyền lợi được hưởng: Tài trợ thi chứng chỉ AWS quốc tế.",
        "candidate": {"skill": "AWS", "evidence": "AWS", "type": "TECHNOLOGY", "context": "required"},
        "expected_valid": True,
    },
]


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
        ("0. Raw LLM (Qwen2.5-7B, no Verifier)", None),
        ("1. + L1 Evidence Grounding", dict(enable_evidence_check=True, enable_boundary_check=False, enable_type_check=False, enable_negative_rules=False, enable_dedup=False, enable_context_guard=False)),
        ("2. + L1-L2 (+ Boundary Trim)", dict(enable_evidence_check=True, enable_boundary_check=True, enable_type_check=False, enable_negative_rules=False, enable_dedup=False, enable_context_guard=False)),
        ("3. + L1-L3 (+ Type Guard)", dict(enable_evidence_check=True, enable_boundary_check=True, enable_type_check=True, enable_negative_rules=False, enable_dedup=False, enable_context_guard=False)),
        ("4. + L1-L4 (+ Negative Rules)", dict(enable_evidence_check=True, enable_boundary_check=True, enable_type_check=True, enable_negative_rules=True, enable_dedup=False, enable_context_guard=False)),
        ("5. Verifier 5 Layers (+ Dedup, GEM v1)", dict(enable_evidence_check=True, enable_boundary_check=True, enable_type_check=True, enable_negative_rules=True, enable_dedup=True, enable_context_guard=False)),
        ("6. Verifier 6 Layers (+ Context/Negation, GEM v2)", dict(enable_evidence_check=True, enable_boundary_check=True, enable_type_check=True, enable_negative_rules=True, enable_dedup=True, enable_context_guard=True)),
    ]

    evaluator = ExtractionEvaluator()
    ref_verifier_v6 = SkillExtractionVerifier()
    reports = []
    issue_breakdown_v6: Dict[str, int] = {}

    for label, cfg in configs:
        preds_for_eval: Dict[str, List[Dict[str, Any]]] = {}
        hall_counts: Dict[str, int] = {}
        viol_counts: Dict[str, int] = {}

        if cfg is None:
            # Raw baseline: count hallucinations & violations using reference verifier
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
                preds_for_eval[d] = accepted

                # Đo phần lỗi còn sót lại sau cấu hình này
                if cfg["enable_evidence_check"]:
                    hall_counts[d] = 0
                else:
                    hall_counts[d] = sum(1 for r in ref_verifier_v6.verify_document_skills(accepted, txt) if "HALLUCINATION_EVIDENCE_NOT_FOUND" in r.issues)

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

        rep = evaluator.evaluate_predictions(
            experiment_name=label,
            predictions_by_doc=preds_for_eval,
            ground_truth_by_doc=gt_subset,
            hallucination_counts_by_doc=hall_counts,
            violation_counts_by_doc=viol_counts,
        )
        reports.append(rep)

    df_comp = ExtractionEvaluator.compare_experiments(reports)
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 1000)

    print("=" * 120)
    print(f"VERIFIER LAYER-BY-LAYER ABLATION STUDY ({len(doc_ids)} DOCS — QWEN2.5-7B)")
    print("=" * 120)
    print(df_comp.to_string(index=False))
    print("\n--- Breakdown of Rejected Candidates by Verifier 6 Layers ---")
    for k, v in sorted(issue_breakdown_v6.items(), key=lambda x: -x[1]):
        print(f"  {k:45s}: {v}")

    # Adversarial Negation & Context Stress Test: V5 vs V6
    v5 = SkillExtractionVerifier(enable_context_guard=False)
    v6 = SkillExtractionVerifier(enable_context_guard=True)
    v5_correct = 0
    v6_correct = 0
    adv_details = []
    for case in ADVERSARIAL_CONTEXT_CASES:
        r5 = v5.verify_single(case["candidate"], case["text"])
        r6 = v6.verify_single(case["candidate"], case["text"])
        ok5 = r5.is_valid == case["expected_valid"]
        ok6 = r6.is_valid == case["expected_valid"]
        v5_correct += int(ok5)
        v6_correct += int(ok6)
        adv_details.append({
            "case": case["name"],
            "expected_valid": case["expected_valid"],
            "v5_valid": r5.is_valid,
            "v6_valid": r6.is_valid,
            "v6_issue": r6.issues,
        })

    print("\n--- Adversarial Context & Negation Stress Test (10 cases) ---")
    print(f"  Verifier 5 Layers Accuracy: {v5_correct}/{len(ADVERSARIAL_CONTEXT_CASES)} ({v5_correct*100/len(ADVERSARIAL_CONTEXT_CASES):.1f}%)")
    print(f"  Verifier 6 Layers Accuracy: {v6_correct}/{len(ADVERSARIAL_CONTEXT_CASES)} ({v6_correct*100/len(ADVERSARIAL_CONTEXT_CASES):.1f}%)")

    out_path = "data/gold/benchmark_verifier_v6_ablation.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "num_docs": len(doc_ids),
                "ablation_reports": [r.to_dict() for r in reports],
                "v6_rejection_breakdown": issue_breakdown_v6,
                "adversarial_stress_test": {
                    "total_cases": len(ADVERSARIAL_CONTEXT_CASES),
                    "v5_accuracy": round(v5_correct / len(ADVERSARIAL_CONTEXT_CASES), 4),
                    "v6_accuracy": round(v6_correct / len(ADVERSARIAL_CONTEXT_CASES), 4),
                    "details": adv_details,
                },
            },
            f,
            ensure_ascii=False,
            indent=2,
        )
    print(f"\nSaved full ablation report to: {out_path}")


if __name__ == "__main__":
    run_ablation()
