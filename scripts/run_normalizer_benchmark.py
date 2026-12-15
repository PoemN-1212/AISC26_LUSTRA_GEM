"""
Benchmark Chuẩn hóa Kỹ năng Quy mô 100 Mẫu:
  1. Static 3-Tier Normalizer (GEM v1)
  2. Naive Cosine-Only Linking (>= 0.78, không có LLM Disambiguator)
  3. GEM Tier-4 Hybrid RAG-Assisted Ontology Linking (BGE-M3 + Qwen2.5-7B Disambiguator)
Dự án GEM (LUSTRA_GEM) - UIT AISC'26

Tập kiểm thử 100 ca thực tế:
  - 50 ca biến thể ngoài từ điển (OOD Variants) cần gộp đúng vào Canonical Ontology
  - 50 ca công nghệ mới nổi (Emerging 2024-2026) & anh em dễ nhầm cần bảo toàn tách biệt (0 gộp sai)
"""

import os
import sys
import json
import time
from typing import Dict, List, Any

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline", "src"))

from gem_pipeline.normalization.ontology_linker import SemanticOntologyLinker
from gem_pipeline.normalization.aliases import CANONICAL_ALIASES_MAP


# 50 biến thể OOD thực tế (ngoài bảng tra cứu tĩnh nhưng là cùng 1 công nghệ trong Canonical Ontology)
OOD_MERGE_50 = [
    ("Postgres Database", "PostgreSQL"),
    ("PostgreSQL RDBMS", "PostgreSQL"),
    ("MS SQL Server DB", "Microsoft SQL Server"),
    ("MSSQL Database", "Microsoft SQL Server"),
    ("MySQL RDBMS", "MySQL"),
    ("Oracle DB", "Oracle Database"),
    ("MongoDB NoSQL Database", "MongoDB"),
    ("Redis Caching", "Redis"),
    ("Redis In-Memory Store", "Redis"),
    ("Elasticsearch Engine", "Elasticsearch"),
    ("RESTful Web APIs", "REST API"),
    ("REST API Services", "REST API"),
    ("GraphQL API Layer", "GraphQL"),
    ("gRPC Protocol", "gRPC"),
    ("Docker Containerization", "Docker"),
    ("Docker Containers", "Docker"),
    ("K8s Orchestration", "Kubernetes"),
    ("Kubernetes Cluster", "Kubernetes"),
    ("Apache Kafka Streaming", "Apache Kafka"),
    ("Kafka Message Broker", "Apache Kafka"),
    ("RabbitMQ Messaging", "RabbitMQ"),
    ("Amazon Web Services Cloud", "AWS"),
    ("AWS Cloud Infrastructure", "AWS"),
    ("Google Cloud Platform GCP", "Google Cloud Platform"),
    ("Azure Cloud Platform", "Microsoft Azure"),
    ("Git Version Control", "Git"),
    ("GitHub Repositories", "GitHub"),
    ("GitLab DevOps", "GitLab"),
    ("CI/CD Automation", "CI/CD"),
    ("Linux Operating System", "Linux"),
    ("Nginx Web Server", "Nginx"),
    ("Terraform IaC", "Terraform"),
    ("ReactJS Frontend", "React"),
    ("React UI Library", "React"),
    ("NextJS Framework", "Next.js"),
    ("VueJS Frontend", "Vue.js"),
    ("Angular Web Framework", "Angular"),
    ("Tailwind CSS Framework", "TailwindCSS"),
    ("NodeJS Backend", "Node.js"),
    ("ExpressJS Server", "Express.js"),
    ("NestJS Backend", "NestJS"),
    ("FastAPI Framework", "FastAPI"),
    ("Django Web Framework", "Django"),
    ("Flask Microframework", "Flask"),
    ("Spring Boot Framework", "Spring Boot"),
    ("Laravel PHP Framework", "Laravel"),
    ("Golang Programming", "Go"),
    ("TypeScript Language", "TypeScript"),
    ("PyTorch Deep Learning", "PyTorch"),
    ("TensorFlow Framework", "TensorFlow"),
]

# 50 công nghệ mới nổi (2024-2026) & công nghệ chuyên biệt/anh em TUYỆT ĐỐI không gộp sai vào công nghệ khác
OOD_DISTINCT_50 = [
    ("LangGraph", ["LangChain", "GraphQL", "Angular"]),
    ("DuckDB", ["SQLite", "PostgreSQL", "MySQL", "MongoDB"]),
    ("vLLM", ["LLM", "PyTorch", "TensorFlow", "C++"]),
    ("Bun", ["Node.js", "JavaScript", "Rust"]),
    ("ClickHouse", ["PostgreSQL", "MySQL", "MongoDB", "Elasticsearch"]),
    ("dbt", ["SQL", "PostgreSQL", "Apache Airflow", "Dart"]),
    ("Qdrant", ["Elasticsearch", "MongoDB", "PostgreSQL", "Kubernetes"]),
    ("Polars", ["Pandas", "Python", "Docker"]),
    ("SvelteKit", ["React", "Next.js", "Vue.js"]),
    ("Supabase", ["PostgreSQL", "MySQL", "MongoDB", "Firebase"]),
    ("Snowflake", ["MySQL", "PostgreSQL", "Oracle Database"]),
    ("Apache Iceberg", ["Apache Kafka", "PostgreSQL", "Docker"]),
    ("Milvus", ["MongoDB", "Elasticsearch", "PostgreSQL"]),
    ("Weaviate", ["Elasticsearch", "MongoDB", "GraphQL"]),
    ("Ollama", ["Docker", "Python", "PyTorch"]),
    ("CrewAI", ["PyTorch", "TensorFlow", "Python"]),
    ("LlamaIndex", ["Elasticsearch", "Python", "SQL"]),
    ("Astro", ["React", "Next.js", "Vue.js"]),
    ("HTMX", ["HTML", "React", "JavaScript"]),
    ("Tauri", ["React", "Rust", "Flutter"]),
    ("Deno", ["Node.js", "TypeScript", "JavaScript"]),
    ("Zig", ["C", "C++", "Rust"]),
    ("Trino", ["SQL", "PostgreSQL", "MySQL"]),
    ("Apache Flink", ["Apache Kafka", "Java", "Python"]),
    ("Airbyte", ["Apache Kafka", "Docker", "Python"]),
    ("gRPC-Web", ["REST API", "GraphQL", "WebSocket"]),
    ("Rust Actix", ["Java", "Go", "Node.js", "Express.js"]),
    ("Terraform CDK", ["Docker", "Kubernetes", "AWS"]),
    ("TimescaleDB", ["MySQL", "MongoDB", "Redis"]),
    ("Cassandra", ["MongoDB", "PostgreSQL", "MySQL", "Redis"]),
    ("DynamoDB", ["MongoDB", "PostgreSQL", "MySQL"]),
    ("Cloudflare Workers", ["AWS", "Docker", "Node.js"]),
    ("Vercel Edge", ["Next.js", "AWS", "Nginx"]),
    ("Istio", ["Docker", "Kubernetes", "Nginx"]),
    ("Helm", ["Docker", "Kubernetes", "Linux"]),
    ("ArgoCD", ["Git", "Kubernetes", "Jenkins"]),
    ("Prometheus", ["Docker", "Linux", "Elasticsearch"]),
    ("Grafana", ["Power BI", "Tableau", "Elasticsearch"]),
    ("Datadog", ["AWS", "Docker", "Linux"]),
    ("Sentry", ["Git", "Docker", "JavaScript"]),
    ("Celery", ["Redis", "RabbitMQ", "Django", "Python"]),
    ("Pydantic", ["FastAPI", "Python", "TypeScript"]),
    ("SQLAlchemy", ["SQL", "PostgreSQL", "Python"]),
    ("Prisma", ["PostgreSQL", "MySQL", "TypeScript", "Node.js"]),
    ("Playwright", ["Selenium", "Cypress", "JavaScript"]),
    ("Vitest", ["Jest", "Vue.js", "TypeScript"]),
    ("Drizzle ORM", ["PostgreSQL", "MySQL", "SQL"]),
    ("Remix", ["React", "Next.js", "Node.js"]),
    ("SolidJS", ["React", "Vue.js", "JavaScript"]),
    ("Fastify", ["Express.js", "Node.js", "FastAPI"]),
]


def run_benchmark():
    print("=" * 105)
    print("E2: NORMALIZER BENCHMARK ON 100 REALISTIC OOD & EMERGING/CONFUSABLE CASES (50 MERGE + 50 DISTINCT)")
    print("=" * 105)

    t0 = time.time()
    linker = SemanticOntologyLinker()
    ok = linker.ensure_ontology_index()
    if not ok:
        print("ERROR: Ollama bge-m3 unavailable!")
        return
    print(f"[Index] Canonical Ontology ready ({len(linker._canonical_entries)} unique canonical skills) in {time.time()-t0:.2f}s")

    # Đánh giá không ghi đè cache production để đo thuần thuật toán (save_cache=False)
    static_merge_ok, cos_merge_ok, hyb_merge_ok = 0, 0, 0
    merge_details = []
    for raw, exp in OOD_MERGE_50:
        # 1. Static 3-Tier
        st_name = CANONICAL_ALIASES_MAP[raw.lower()][0] if raw.lower() in CANONICAL_ALIASES_MAP else raw.title()
        static_merge_ok += int(st_name.lower() == exp.lower())

        # 2. Naive Cosine-Only (>= 0.78)
        cands = linker.retrieve_top_k(raw, top_k=1)
        co_name = cands[0]["canonical_name"] if (cands and cands[0]["cosine"] >= 0.78) else raw
        cos_merge_ok += int(co_name.lower() == exp.lower())

        # 3. GEM Tier-4 RAG + Qwen2.5-7B Disambiguator
        h_res = linker.link_ood_skill(raw, use_llm_disambiguator=True, save_cache=False)
        h_ok = h_res["canonical_name"].lower() == exp.lower()
        hyb_merge_ok += int(h_ok)
        merge_details.append({"raw": raw, "expected": exp, "hybrid": h_res["canonical_name"], "decision": h_res["decision"], "cos": h_res["top_cosine"], "ok": h_ok})

    static_safe_ok, cos_safe_ok, hyb_safe_ok = 0, 0, 0
    distinct_details = []
    for raw, forbidden in OOD_DISTINCT_50:
        forb_set = {f.lower() for f in forbidden}
        # Static không gộp OOD nên mặc định không gộp nhầm
        static_safe_ok += 1

        # Naive Cosine-Only (>= 0.78) -> dễ gộp nhầm công nghệ mới/anh em!
        cands = linker.retrieve_top_k(raw, top_k=1)
        co_name = cands[0]["canonical_name"] if (cands and cands[0]["cosine"] >= 0.78) else raw
        co_safe = (co_name.lower() not in forb_set) and (co_name.lower() == raw.lower())
        cos_safe_ok += int(co_safe)

        # GEM Tier-4 RAG + Qwen2.5-7B Disambiguator
        h_res = linker.link_ood_skill(raw, use_llm_disambiguator=True, save_cache=False)
        h_name = h_res["canonical_name"]
        h_safe = (h_name.lower() not in forb_set) and (h_res["decision"] == "NEW_CONCEPT")
        hyb_safe_ok += int(h_safe)
        distinct_details.append({"raw": raw, "hybrid": h_name, "decision": h_res["decision"], "cos": h_res["top_cosine"], "top_cand": h_res.get("top_candidate"), "safe": h_safe})

    rows = [
        {
            "method": "1. Static 3-Tier Normalizer (GEM v1)",
            "ood_merge_acc_pct": round(static_merge_ok * 100.0 / 50, 1),
            "distinct_safety_pct": round(static_safe_ok * 100.0 / 50, 1),
            "overall_acc_pct": round((static_merge_ok + static_safe_ok) * 100.0 / 100, 1),
        },
        {
            "method": "2. Naive Cosine-Only (>= 0.78, no LLM)",
            "ood_merge_acc_pct": round(cos_merge_ok * 100.0 / 50, 1),
            "distinct_safety_pct": round(cos_safe_ok * 100.0 / 50, 1),
            "overall_acc_pct": round((cos_merge_ok + cos_safe_ok) * 100.0 / 100, 1),
        },
        {
            "method": "3. GEM Tier-4 RAG + Qwen2.5-7B Disambiguator",
            "ood_merge_acc_pct": round(hyb_merge_ok * 100.0 / 50, 1),
            "distinct_safety_pct": round(hyb_safe_ok * 100.0 / 50, 1),
            "overall_acc_pct": round((hyb_merge_ok + hyb_safe_ok) * 100.0 / 100, 1),
        },
    ]

    print(f"\n[Results on 100 Cases (50 OOD Merge + 50 Emerging/Confusable Distinct) in {time.time()-t0:.1f}s]")
    for r in rows:
        print(f"  {r['method']:46s} | OOD Merge={r['ood_merge_acc_pct']:5.1f}% | Distinct Safety={r['distinct_safety_pct']:5.1f}% | Overall={r['overall_acc_pct']:5.1f}%")

    out_path = "data/gold/benchmark_normalizer_tier4.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "total_cases": 100,
                "ood_merge_cases": 50,
                "distinct_cases": 50,
                "comparison_summary": rows,
                "merge_details": merge_details,
                "distinct_details": distinct_details,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )
    print(f"Saved 100-case E2 benchmark report to: {out_path}")


if __name__ == "__main__":
    run_benchmark()
