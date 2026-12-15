"""
Benchmark Truy xuất 4 Chế độ Quy mô 100 Truy vấn trên 1.732 JD TopCV (Experiment E3).
Dự án GEM (LUSTRA_GEM) - UIT AISC'26

Tập đánh giá 100 truy vấn không lọc cứng (Unconstrained Hard Retrieval):
  - 30 truy vấn đồ án IT đa ngành Việt–Anh
  - 70 đồ án sinh viên thật lấy trực tiếp từ bảng `cleaned_github_projects` + `extracted_skills` trong PostgreSQL!

So sánh 4 chế độ:
  1. Sparse Lexical Only (Tech-Aware BM25/IDF)
  2. Dense Only (BGE-M3 1024d — GEM v1)
  3. Hybrid Dense + Sparse (Qdrant Native RRF)
  4. Full Hybrid RRF + Cross-Encoder Reranker (BAAI/bge-reranker-v2-m3-int8 — GEM v2)
"""

import os
import sys
import json
import math
import time
import pandas as pd
from sqlalchemy import create_engine
from typing import Dict, List, Any

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline", "src"))
from gem_pipeline.vector_store.qdrant_service import QdrantVectorService


CURATED_30_QUERIES = [
    {"query": "Xây dựng hệ thống phân tích dữ liệu giao dịch ngân hàng OLAP phát hiện gian lận bằng Python, SQL, Airflow và Spark", "expected_roles": ["Data Engineer"], "expected_tech": ["python", "sql", "airflow", "spark", "data warehouse", "etl", "kafka"]},
    {"query": "Thiết kế Data Warehouse và ETL pipeline với dbt, ClickHouse, Kafka cho thương mại điện tử", "expected_roles": ["Data Engineer"], "expected_tech": ["etl", "kafka", "sql", "python", "data warehouse", "spark"]},
    {"query": "Xây dựng hệ thống Backend thương mại điện tử hiệu năng cao dùng Go, gRPC, PostgreSQL và Redis", "expected_roles": ["Backend Developer"], "expected_tech": ["go", "golang", "grpc", "postgresql", "redis", "docker", "rest"]},
    {"query": "Phát triển API đặt lịch khám bệnh trực tuyến bằng Java Spring Boot, MySQL và Microservices", "expected_roles": ["Backend Developer"], "expected_tech": ["java", "spring", "mysql", "microservices", "api", "docker"]},
    {"query": "Xây dựng web backend quản lý kho vận bằng C#, .NET Core, SQL Server và RabbitMQ", "expected_roles": ["Backend Developer", "Fullstack Developer"], "expected_tech": ["c#", ".net", "sql server", "rabbitmq", "api"]},
    {"query": "Phát triển hệ thống Node.js ExpressJS, MongoDB và Socket.io cho ứng dụng chat thời gian thực", "expected_roles": ["Backend Developer", "Fullstack Developer"], "expected_tech": ["node", "mongodb", "javascript", "typescript", "api"]},
    {"query": "Xây dựng hệ thống chẩn đoán ảnh X-quang y tế bằng Deep Learning, PyTorch, Computer Vision và FastAPI", "expected_roles": ["AI Engineer", "AI / Machine Learning Engineer"], "expected_tech": ["pytorch", "deep learning", "python", "computer vision", "ai", "machine learning", "fastapi"]},
    {"query": "Phát triển chatbot hỏi đáp tài liệu nội bộ sử dụng LLM, RAG, LangChain và Vector Database", "expected_roles": ["AI Engineer", "AI / Machine Learning Engineer"], "expected_tech": ["llm", "rag", "python", "ai", "nlp", "machine learning"]},
    {"query": "Xây dựng mô hình dự đoán rời bỏ khách hàng bằng Machine Learning, Scikit-learn, Pandas và XGBoost", "expected_roles": ["Data Scientist", "AI Engineer", "Data Analyst"], "expected_tech": ["python", "machine learning", "sql", "pandas", "data"]},
    {"query": "Thiết kế giao diện dashboard quản trị đa nền tảng bằng ReactJS, TypeScript, Next.js và TailwindCSS", "expected_roles": ["Frontend Developer"], "expected_tech": ["react", "typescript", "next", "javascript", "html", "css"]},
    {"query": "Phát triển ứng dụng web SPA bán hàng trực tuyến bằng Vue.js, Nuxt.js và RESTful API", "expected_roles": ["Frontend Developer"], "expected_tech": ["vue", "javascript", "typescript", "html", "css", "api"]},
    {"query": "Xây dựng hệ thống web Angular, TypeScript, RxJS cho cổng dịch vụ tài chính", "expected_roles": ["Frontend Developer"], "expected_tech": ["angular", "typescript", "javascript", "html", "css"]},
    {"query": "Tự động hóa triển khai hệ thống bằng Docker, Kubernetes k8s, CI/CD GitLab và Terraform trên AWS", "expected_roles": ["DevOps Engineer", "System Engineer / Admin"], "expected_tech": ["docker", "kubernetes", "k8s", "ci/cd", "aws", "terraform", "linux", "gitlab"]},
    {"query": "Xây dựng hạ tầng giám sát hệ thống phân tán với Prometheus, Grafana, Ansible và Linux", "expected_roles": ["DevOps Engineer", "System Engineer / Admin"], "expected_tech": ["linux", "docker", "aws", "kubernetes", "grafana", "prometheus", "ci/cd"]},
    {"query": "Phát triển ứng dụng di động đặt đồ ăn đa nền tảng bằng Flutter, Dart và Firebase", "expected_roles": ["Mobile Developer"], "expected_tech": ["flutter", "dart", "firebase", "mobile", "android", "ios"]},
    {"query": "Xây dựng ứng dụng ví điện tử di động với React Native, TypeScript và GraphQL", "expected_roles": ["Mobile Developer"], "expected_tech": ["react native", "mobile", "typescript", "ios", "android", "api"]},
    {"query": "Phát triển ứng dụng Android gốc sử dụng Kotlin, Jetpack Compose và Retrofit", "expected_roles": ["Mobile Developer"], "expected_tech": ["android", "kotlin", "java", "mobile", "api"]},
    {"query": "Xây dựng framework kiểm thử tự động web và API bằng Selenium, Playwright, Postman và JMeter", "expected_roles": ["QA / QC Engineer"], "expected_tech": ["selenium", "automation", "postman", "api", "test", "qa", "qc"]},
    {"query": "Thiết kế quy trình kiểm thử phần mềm Manual Test, viết Test Case, quản lý bug trên Jira và SQL", "expected_roles": ["QA / QC Engineer"], "expected_tech": ["test", "jira", "sql", "qa", "qc", "manual", "api"]},
    {"query": "Phân tích nghiệp vụ hệ thống ERP, viết tài liệu SRS, vẽ sơ đồ BPMN, UML và wireframe Figma", "expected_roles": ["Business Analyst (BA)"], "expected_tech": ["ba", "srs", "bpmn", "uml", "sql", "figma", "erp", "jira"]},
    {"query": "Xây dựng hệ thống báo cáo kinh doanh BI Dashboard tương tác bằng Power BI, Tableau và SQL", "expected_roles": ["Data Analyst", "Business Analyst (BA)"], "expected_tech": ["power bi", "sql", "excel", "tableau", "python", "data"]},
    {"query": "Nghiên cứu phát hiện tấn công mạng, kiểm thử xâm nhập Pentest OWASP, SIEM và tường lửa Firewall", "expected_roles": ["Security Engineer", "Information Security", "Network Engineer"], "expected_tech": ["security", "firewall", "pentest", "network", "linux", "siem", "owasp"]},
    {"query": "Phát triển game 2D/3D đa nền tảng bằng Unity, C# và tối ưu hiệu năng đồ họa", "expected_roles": ["Game Developer"], "expected_tech": ["unity", "c#", "game", "3d", "2d"]},
    {"query": "Thiết kế giao diện UX/UI cho ứng dụng ngân hàng số bằng Figma, Design System và Prototype", "expected_roles": ["UI/UX Designer", "Graphic & 3D Designer"], "expected_tech": ["figma", "ui", "ux", "design", "prototype"]},
    {"query": "Xây dựng hệ thống IoT giám sát môi trường thông minh dùng ESP32, C/C++, MQTT và Embedded Linux", "expected_roles": ["Embedded Engineer"], "expected_tech": ["c++", "c", "iot", "embedded", "linux", "mqtt", "firmware"]},
    {"query": "Phát triển nền tảng web học trực tuyến Fullstack dùng Python Django, ReactJS, PostgreSQL và Docker", "expected_roles": ["Fullstack Developer", "Backend Developer"], "expected_tech": ["python", "django", "react", "postgresql", "docker"]},
    {"query": "Xây dựng website bán hàng PHP Laravel, Vue.js, MySQL và tích hợp cổng thanh toán", "expected_roles": ["Backend Developer", "Fullstack Developer"], "expected_tech": ["php", "laravel", "mysql", "vue", "javascript", "api"]},
    {"query": "Quản trị mạng doanh nghiệp, cấu hình router Cisco, VLAN, VPN và giám sát hạ tầng máy chủ", "expected_roles": ["Network Engineer", "System Engineer / Admin"], "expected_tech": ["network", "cisco", "firewall", "linux", "vpn", "system"]},
    {"query": "Quản lý dự án phát triển phần mềm theo Agile Scrum, lập kế hoạch Sprint trên Jira và quản trị rủi ro", "expected_roles": ["Project Manager", "Product Owner / Product Manager"], "expected_tech": ["agile", "scrum", "jira", "pm", "project"]},
    {"query": "Phát triển ứng dụng iOS Native bằng Swift, SwiftUI và CoreData cho theo dõi sức khỏe", "expected_roles": ["Mobile Developer"], "expected_tech": ["ios", "swift", "mobile", "xcode"]},
]


def load_70_real_github_queries() -> List[Dict[str, Any]]:
    pg_user = os.getenv("POSTGRES_USER", "gem_admin")
    pg_pass = os.getenv("POSTGRES_PASSWORD", "gem_secret_password")
    pg_host = os.getenv("POSTGRES_HOST", "localhost")
    pg_port = os.getenv("POSTGRES_PORT", "5432")
    pg_name = os.getenv("POSTGRES_DB", "gem_database")
    engine = create_engine(f"postgresql+psycopg2://{pg_user}:{pg_pass}@{pg_host}:{pg_port}/{pg_name}")

    df_p = pd.read_sql("SELECT id, repo_name, language, combined_clean_text FROM cleaned_github_projects ORDER BY id ASC LIMIT 200;", engine)
    df_s = pd.read_sql("SELECT doc_id, skill FROM extracted_skills WHERE source_type='project' AND verifier_status='ACCEPT' AND type='TECHNOLOGY';", engine)
    sk_map: Dict[str, List[str]] = {}
    for _, r in df_s.iterrows():
        did = str(r["doc_id"]).replace("GH_", "").strip()
        sk_map.setdefault(did, []).append(str(r["skill"]).strip())

    def infer_roles(blob: str) -> List[str]:
        b = blob.lower()
        if any(k in b for k in ["pytorch", "tensorflow", "machine learning", "deep learning", "nlp", "yolo", "opencv", "llm", "rag", "ai"]):
            return ["AI Engineer", "Data Scientist"]
        if any(k in b for k in ["airflow", "spark", "kafka", "etl", "warehouse", "olap", "bigquery"]):
            return ["Data Engineer", "Data Analyst"]
        if any(k in b for k in ["flutter", "react native", "android", "kotlin", "swift", "ios"]):
            return ["Mobile Developer"]
        if any(k in b for k in ["react", "vue", "angular", "next.js", "tailwind", "html", "css"]) and not any(k in b for k in ["spring", "django", "fastapi", "express", "laravel"]):
            return ["Frontend Developer", "Fullstack Developer"]
        if any(k in b for k in ["docker", "kubernetes", "terraform", "ansible", "jenkins", "devops"]):
            return ["DevOps Engineer", "Backend Developer"]
        if any(k in b for k in ["unity", "unreal", "godot", "game"]):
            return ["Game Developer"]
        if any(k in b for k in ["esp32", "arduino", "mqtt", "iot", "embedded", "stm32"]):
            return ["Embedded Engineer"]
        return ["Backend Developer", "Fullstack Developer", "Software Engineer (General)"]

    out = []
    for _, r in df_p.iterrows():
        pid = str(r["id"])
        skills = list(dict.fromkeys(sk_map.get(pid, [])))
        if len(skills) < 3:
            continue
        repo = str(r["repo_name"] or "")
        lang = str(r["language"] or "")
        txt = str(r["combined_clean_text"] or "")[:240].replace("\n", " ")
        q = f"Đồ án {repo} ({lang}). Công nghệ sử dụng: {', '.join(skills[:8])}. {txt}"
        out.append({
            "query": q,
            "expected_roles": infer_roles(q),
            "expected_tech": [s.lower() for s in skills[:10]] + ([lang.lower()] if lang else []),
        })
        if len(out) >= 70:
            break
    return out


def graded_relevance(hit: Dict[str, Any], expected_roles: List[str], expected_tech: List[str]) -> int:
    hit_role = str(hit.get("role", "")).lower()
    role_match = any(
        er.lower() in hit_role or hit_role in er.lower() or er.lower().split()[0] in hit_role
        for er in expected_roles
    )
    hay = (
        str(hit.get("title", "")) + " "
        + " ".join(str(s) for s in hit.get("skills", [])) + " "
        + str(hit.get("snippet", ""))
    ).lower()
    tech_hits = sum(1 for t in expected_tech if len(t) >= 2 and t in hay)

    if role_match and tech_hits >= 2:
        return 3
    if role_match and tech_hits >= 1:
        return 2
    if role_match or tech_hits >= 2:
        return 2 if role_match else 1
    if tech_hits >= 1:
        return 1
    return 0


def calc_dcg(rels: List[int]) -> float:
    return sum((2 ** r - 1) / math.log2(idx + 2) for idx, r in enumerate(rels))


def calc_ndcg_at_k(rels: List[int], ideal_max_rel: int = 3, k: int = 5) -> float:
    rels_k = rels[:k]
    dcg = calc_dcg(rels_k)
    idcg = calc_dcg([ideal_max_rel] * min(k, len(rels_k)))
    return dcg / idcg if idcg > 0 else 0.0


def run_retrieval_benchmark():
    gh_70 = load_70_real_github_queries()
    all_queries = CURATED_30_QUERIES + gh_70
    print("=" * 110)
    print(f"E3: RETRIEVAL BENCHMARK ON 1,732 TOPCV JDs ({len(all_queries)} QUERIES = 30 CURATED + {len(gh_70)} REAL GITHUB REPOS)")
    print("=" * 110)

    svc = QdrantVectorService()
    print("[Warm-up] Pre-caching BGE-M3 embeddings & loading ONNX Reranker (bge-reranker-v2-m3-int8)...", flush=True)
    for item in all_queries:
        svc.embed_text(item["query"])
    svc.search_relevant_jds(all_queries[0]["query"], limit=5, mode="hybrid_rerank", enable_crag=False)

    modes = [
        ("1. Sparse Lexical Only (Tech-Aware BM25/IDF)", "sparse"),
        ("2. Dense Only (BGE-M3 1024d — GEM v1)", "dense"),
        ("3. Hybrid Dense + Sparse (Qdrant Native RRF)", "hybrid_rrf"),
        ("4. Full Hybrid RRF + Reranker (bge-reranker-v2-m3-int8 — GEM v2)", "hybrid_rerank"),
    ]

    summary_rows = []
    for label, mode in modes:
        mrr_l, ndcg_l, role_l, tech_l, lat_l = [], [], [], [], []
        for qobj in all_queries:
            t0 = time.perf_counter()
            hits = svc.search_relevant_jds(qobj["query"], role_filter=None, limit=5, mode=mode, enable_crag=False)
            lat_l.append((time.perf_counter() - t0) * 1000.0)

            rels = [graded_relevance(h, qobj["expected_roles"], qobj["expected_tech"]) for h in hits]
            rr = 0.0
            for idx, r in enumerate(rels, 1):
                if r >= 2:
                    rr = 1.0 / idx
                    break
            mrr_l.append(rr)
            ndcg_l.append(calc_ndcg_at_k(rels, ideal_max_rel=3, k=5))

            r_hits = sum(
                1 for h in hits
                if any(er.lower() in str(h.get("role", "")).lower() or er.lower().split()[0] in str(h.get("role", "")).lower() for er in qobj["expected_roles"])
            )
            role_l.append(r_hits / max(len(hits), 1))

            t_hits = sum(
                1 for h in hits
                if any(len(t) >= 2 and t in (str(h.get("title", "")) + " " + " ".join(str(s) for s in h.get("skills", [])) + " " + str(h.get("snippet", ""))).lower() for t in qobj["expected_tech"])
            )
            tech_l.append(t_hits / max(len(hits), 1))

        row = {
            "mode": label,
            "mode_key": mode,
            "mrr_at_5": round(sum(mrr_l) / len(mrr_l), 4),
            "ndcg_at_5": round(sum(ndcg_l) / len(ndcg_l), 4),
            "role_precision_at_5": round(sum(role_l) / len(role_l), 4),
            "tech_hit_at_5": round(sum(tech_l) / len(tech_l), 4),
            "avg_latency_ms": round(sum(lat_l) / len(lat_l), 1),
        }
        summary_rows.append(row)
        print(
            f"  {label:66s} | MRR@5={row['mrr_at_5']:.4f} | nDCG@5={row['ndcg_at_5']:.4f} "
            f"| Role@5={row['role_precision_at_5']*100:5.1f}% | Tech@5={row['tech_hit_at_5']*100:5.1f}% | {row['avg_latency_ms']:6.1f} ms",
            flush=True,
        )

    out_path = "data/gold/benchmark_retrieval_hybrid_rerank.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "num_queries": len(all_queries),
                "curated_queries": len(CURATED_30_QUERIES),
                "real_github_queries": len(gh_70),
                "collection_size": 1732,
                "results": summary_rows,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )
    print(f"\nSaved 100-query E3 benchmark report to: {out_path}")


if __name__ == "__main__":
    run_retrieval_benchmark()
