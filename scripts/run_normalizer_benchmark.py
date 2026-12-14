"""
Benchmark Chuẩn hóa Kỹ năng: Static 3-Tier vs Hybrid RAG-Assisted Ontology Linking (Tier 4).
Dự án GEM (LUSTRA_GEM) - UIT AISC'26

Đánh giá 2 phần:
  A. Controlled OOD & Confusable-Sibling Benchmark (30 ca: 15 biến thể OOD cần MERGE + 15 công nghệ mới/dễ nhầm cần giữ tách biệt).
  B. Real TopCV PostgreSQL OOD Vocabulary Compression (trên top 60 kỹ năng OOD phổ biến nhất từ 31,982 skills thật).
"""

import os
import sys
import json
import time
from typing import Dict, List, Any
import pandas as pd
from sqlalchemy import create_engine

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline", "src"))

from gem_pipeline.normalization.normalizer import SkillNormalizer
from gem_pipeline.normalization.ontology_linker import SemanticOntologyLinker
from gem_pipeline.normalization.aliases import CANONICAL_ALIASES_MAP


# 15 biến thể OOD ngoài từ điển tĩnh nhưng thực chất là đồng nghĩa với Canonical Skill có sẵn
OOD_MERGE_CASES = [
    ("Postgres Database", "PostgreSQL"),
    ("MS SQL Server DB", "Microsoft SQL Server"),
    ("RESTful Web APIs", "REST API"),
    ("Docker Containerization", "Docker"),
    ("K8s Orchestration", "Kubernetes"),
    ("Apache Kafka Streaming", "Apache Kafka"),
    ("MongoDB NoSQL Database", "MongoDB"),
    ("Redis Caching", "Redis"),
    ("Elasticsearch Engine", "Elasticsearch"),
    ("Amazon Web Services Cloud", "AWS"),
    ("Google Cloud Platform GCP", "Google Cloud Platform"),
    ("Git Version Control", "Git"),
    ("ReactJS Frontend", "React"),
    ("NodeJS Backend", "Node.js"),
    ("FastAPI Framework", "FastAPI"),
]

# 15 công nghệ mới nổi (Emerging) hoặc anh em dễ nhầm -> TUYỆT ĐỐI không gộp sai
OOD_DISTINCT_CASES = [
    ("LangGraph", "LangGraph", ["LangChain", "GraphQL"]),
    ("DuckDB", "DuckDB", ["SQLite", "PostgreSQL", "MySQL", "MongoDB"]),
    ("vLLM", "vLLM", ["LLM", "PyTorch", "TensorFlow"]),
    ("Bun", "Bun", ["Node.js", "JavaScript"]),
    ("ClickHouse", "ClickHouse", ["PostgreSQL", "MySQL", "MongoDB"]),
    ("dbt", "dbt", ["SQL", "PostgreSQL", "Apache Airflow"]),
    ("Qdrant", "Qdrant", ["Elasticsearch", "MongoDB", "PostgreSQL"]),
    ("Polars", "Polars", ["Pandas", "Apache Spark"]),
    ("gRPC-Web", "gRPC-Web", ["REST API", "GraphQL"]),
    ("SvelteKit", "SvelteKit", ["React", "Next.js", "Vue.js"]),
    ("Rust Actix", "Rust Actix", ["Java", "Go", "Node.js"]),
    ("Supabase", "Supabase", ["MySQL", "MongoDB", "Redis"]),
    ("Snowflake", "Snowflake", ["MySQL", "PostgreSQL", "Hadoop"]),
    ("Apache Iceberg", "Apache Iceberg", ["Apache Spark", "Apache Kafka", "Hadoop"]),
    ("Terraform CDK", "Terraform CDK", ["Docker", "Kubernetes", "Ansible"]),
]


def _get_db_uri() -> str:
    pg_user = os.getenv("POSTGRES_USER", "gem_admin")
    pg_pass = os.getenv("POSTGRES_PASSWORD", "gem_secret_password")
    pg_host = os.getenv("POSTGRES_HOST", "localhost")
    pg_port = os.getenv("POSTGRES_PORT", "5432")
    pg_name = os.getenv("POSTGRES_DB", "gem_database")
    return f"postgresql+psycopg2://{pg_user}:{pg_pass}@{pg_host}:{pg_port}/{pg_name}"


def run_benchmark():
    print("=" * 95)
    print("BENCHMARK NORMALIZER: STATIC 3-TIER vs HYBRID RAG-ASSISTED ONTOLOGY LINKING (TIER 4)")
    print("=" * 95)

    t0 = time.time()
    linker = SemanticOntologyLinker()
    ok = linker.ensure_ontology_index()
    print(f"[Index] Canonical Ontology BGE-M3 index ready={ok} ({len(linker._canonical_entries)} unique canonical skills) in {time.time()-t0:.1f}s")
    if not ok:
        print("ERROR: Ollama bge-m3 not available!")
        return

    norm_static = SkillNormalizer(enable_semantic_linking=False)
    norm_hybrid = SkillNormalizer(enable_semantic_linking=True)
    norm_hybrid._linker = linker

    # --- PART A: Controlled 30-case OOD & Emerging Benchmark ---
    static_merge_ok = 0
    hybrid_merge_ok = 0
    merge_rows = []

    for raw, expected in OOD_MERGE_CASES:
        # Static baseline (ignore cache)
        s_name = raw.title() if raw.lower() not in CANONICAL_ALIASES_MAP else CANONICAL_ALIASES_MAP[raw.lower()][0]
        s_ok = s_name.lower() == expected.lower()
        static_merge_ok += int(s_ok)

        h_res = linker.link_ood_skill(raw, use_llm_disambiguator=True, save_cache=False)
        h_name = h_res["canonical_name"]
        h_ok = h_name.lower() == expected.lower()
        hybrid_merge_ok += int(h_ok)
        merge_rows.append({
            "raw": raw, "expected": expected, "static": s_name, "hybrid": h_name,
            "decision": h_res["decision"], "top_cos": h_res["top_cosine"], "hybrid_ok": h_ok,
        })

    # Distinct / Emerging preservation test (must NOT false-merge into forbidden wrong targets)
    cos_only_safe = 0
    hybrid_safe = 0
    distinct_rows = []

    for raw, expected, forbidden in OOD_DISTINCT_CASES:
        forb_set = {f.lower() for f in forbidden}
        # Cosine-only baseline (threshold 0.78 without LLM disambiguator)
        cands = linker.retrieve_top_k(raw, top_k=1)
        c_only_name = cands[0]["canonical_name"] if (cands and cands[0]["cosine"] >= 0.78) else raw
        cos_only_safe += int(c_only_name.lower() not in forb_set)

        h_res = linker.link_ood_skill(raw, use_llm_disambiguator=True, save_cache=False)
        h_name = h_res["canonical_name"]
        h_ok = h_name.lower() not in forb_set
        hybrid_safe += int(h_ok)
        distinct_rows.append({
            "raw": raw, "hybrid": h_name, "decision": h_res["decision"],
            "top_cos": h_res["top_cosine"], "top_cand": h_res.get("top_candidate"), "safe": h_ok,
        })

    print(f"\n[Part A — Controlled 30-Case OOD & Confusable Benchmark]")
    print(f"  1. OOD Variant Merge Accuracy (15 cases):")
    print(f"     - Static 3-Tier Normalizer     : {static_merge_ok}/15 ({static_merge_ok*100/15:.1f}%)")
    print(f"     - Hybrid RAG + LLM Disambig    : {hybrid_merge_ok}/15 ({hybrid_merge_ok*100/15:.1f}%)")
    print(f"  2. Emerging / Non-Mergeable Safety (15 cases — zero false merge):")
    print(f"     - Naive Cosine-Only (>=0.78)   : {cos_only_safe}/15 ({cos_only_safe*100/15:.1f}%)")
    print(f"     - Hybrid RAG + LLM Disambig    : {hybrid_safe}/15 ({hybrid_safe*100/15:.1f}%)")
    print(f"  3. Combined 30-Case Overall Accuracy:")
    print(f"     - Static 3-Tier Normalizer     : {(static_merge_ok + 15)}/30 ({(static_merge_ok + 15)*100/30:.1f}%)")
    print(f"     - Hybrid RAG + LLM Disambig    : {(hybrid_merge_ok + hybrid_safe)}/30 ({(hybrid_merge_ok + hybrid_safe)*100/30:.1f}%)")

    # --- PART B: Real PostgreSQL TopCV OOD Compression ---
    print("\n[Part B — Real TopCV Database OOD Compression (Top 60 OOD Tech Skills)]")
    engine = create_engine(_get_db_uri())
    df_tech = pd.read_sql(
        """
        SELECT skill, COUNT(DISTINCT doc_id) AS jd_cnt
        FROM extracted_skills
        WHERE source_type = 'job' AND verifier_status = 'ACCEPT' AND type = 'TECHNOLOGY'
        GROUP BY skill
        ORDER BY jd_cnt DESC;
        """,
        engine,
    )

    total_raw_unique = len(df_tech)
    static_unique = set()
    ood_rows = []
    for _, row in df_tech.iterrows():
        sk = str(row["skill"]).strip()
        if not sk:
            continue
        low = sk.lower()
        if low in CANONICAL_ALIASES_MAP:
            static_unique.add(CANONICAL_ALIASES_MAP[low][0].lower())
        else:
            static_unique.add(sk.lower())
            ood_rows.append((sk, int(row["jd_cnt"])))

    top_ood = ood_rows[:60]
    merged_real = []
    new_concepts_real = []
    for sk, cnt in top_ood:
        res = linker.link_ood_skill(sk, use_llm_disambiguator=True, save_cache=False)
        if res["decision"] in ("RAG_AUTO_MERGE", "RAG_LLM_MERGE"):
            merged_real.append({"raw": sk, "jd_cnt": cnt, "merged_to": res["canonical_name"], "cos": res["top_cosine"], "decision": res["decision"]})
        else:
            new_concepts_real.append({"raw": sk, "jd_cnt": cnt, "canonical": res["canonical_name"], "cos": res["top_cosine"]})

    # Lưu cache các liên kết thật từ DB TopCV để hệ thống web dùng ngay O(1)!
    linker.save_links_cache()

    print(f"  Total raw unique TECH strings in TopCV DB : {total_raw_unique}")
    print(f"  Static 3-Tier unique count                : {len(static_unique)} (Compression: {(1 - len(static_unique)/max(total_raw_unique,1))*100:.1f}%)")
    print(f"  Top-60 OOD resolved by Tier 4 RAG+LLM     : {len(merged_real)} merged into existing ontology | {len(new_concepts_real)} registered as NEW_CONCEPT")
    print("  Sample real TopCV OOD merges:")
    for m in merged_real[:10]:
        print(f"    - '{m['raw']}' ({m['jd_cnt']} JDs) -> '{m['merged_to']}' (cos={m['cos']}, {m['decision']})")
    print("  Sample real TopCV NEW_CONCEPT discoveries:")
    for nc in new_concepts_real[:8]:
        print(f"    - '{nc['raw']}' ({nc['jd_cnt']} JDs) -> NEW_CONCEPT '{nc['canonical']}' (top_cos={nc['cos']})")

    out_path = "data/gold/benchmark_normalizer_tier4.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "controlled_benchmark": {
                    "ood_merge_accuracy_static": round(static_merge_ok / 15, 4),
                    "ood_merge_accuracy_hybrid": round(hybrid_merge_ok / 15, 4),
                    "distinct_safety_cosine_only": round(cos_only_safe / 15, 4),
                    "distinct_safety_hybrid": round(hybrid_safe / 15, 4),
                    "overall_accuracy_static": round((static_merge_ok + 15) / 30, 4),
                    "overall_accuracy_hybrid": round((hybrid_merge_ok + hybrid_safe) / 30, 4),
                    "merge_details": merge_rows,
                    "distinct_details": distinct_rows,
                },
                "real_topcv_ood": {
                    "total_raw_unique_tech": total_raw_unique,
                    "static_unique_tech": len(static_unique),
                    "top_ood_evaluated": len(top_ood),
                    "merged_count": len(merged_real),
                    "new_concept_count": len(new_concepts_real),
                    "merged_samples": merged_real,
                    "new_concept_samples": new_concepts_real[:20],
                },
            },
            f,
            ensure_ascii=False,
            indent=2,
        )
    print(f"\nSaved Tier-4 Normalizer benchmark report to: {out_path}")


if __name__ == "__main__":
    run_benchmark()
