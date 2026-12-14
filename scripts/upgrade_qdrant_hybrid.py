"""
Nâng cấp Qdrant Collections (`market_jds` & `student_projects`) lên chế độ FULL HYBRID
(Named Dense Vector 1024d BGE-M3 + Named Sparse Lexical Vector BM25/IDF).
Dự án GEM (LUSTRA_GEM) - UIT AISC'26

ĐẶC ĐIỂM AN TOÀN & TỐC ĐỘ CAO:
- Bảo toàn 100% 2.261 vector Dense BGE-M3 (1024 chiều) đã nhúng sẵn trong Qdrant (KHÔNG cần nhúng lại!).
- Đọc toàn văn bản sạch từ PostgreSQL để tạo Sparse Vector chuyên biệt CNTT (giữ C#, C++, .NET, k8s, gRPC, dbt, OLAP).
- Bật `Modifier.IDF` ngay trong Qdrant để tự động tính trọng số IDF toàn kho.
- Tự động xuất snapshot mới lưu vào `data/qdrant_snapshots/` để phục hồi tức thì ngày 17/12.
"""

import os
import sys
import time
import requests
import pandas as pd
from sqlalchemy import create_engine
from qdrant_client import QdrantClient
from qdrant_client.http import models
from qdrant_client.http.models import (
    Distance,
    VectorParams,
    SparseVectorParams,
    SparseVector,
    Modifier,
    PointStruct,
)

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline", "src"))
from gem_pipeline.vector_store.hybrid_retrieval import sparse_encoder


def get_db_uri() -> str:
    pg_user = os.getenv("POSTGRES_USER", "gem_admin")
    pg_pass = os.getenv("POSTGRES_PASSWORD", "gem_secret_password")
    pg_host = os.getenv("POSTGRES_HOST", "localhost")
    pg_port = os.getenv("POSTGRES_PORT", "5432")
    pg_name = os.getenv("POSTGRES_DB", "gem_database")
    return f"postgresql+psycopg2://{pg_user}:{pg_pass}@{pg_host}:{pg_port}/{pg_name}"


def scroll_all_points(client: QdrantClient, collection_name: str):
    """Đọc toàn bộ points (id, vector, payload) từ collection hiện có."""
    all_pts = []
    offset = None
    while True:
        pts, next_offset = client.scroll(
            collection_name=collection_name,
            limit=250,
            offset=offset,
            with_payload=True,
            with_vectors=True,
        )
        all_pts.extend(pts)
        if next_offset is None:
            break
        offset = next_offset
    return all_pts


def extract_dense_vector(vec):
    if isinstance(vec, dict):
        return vec.get("dense") or next(iter(vec.values()))
    return vec


def save_snapshot(qdrant_url: str, collection_name: str, out_dir: str):
    os.makedirs(out_dir, exist_ok=True)
    resp = requests.post(f"{qdrant_url}/collections/{collection_name}/snapshots", timeout=60)
    resp.raise_for_status()
    snap_name = resp.json()["result"]["name"]
    dl = requests.get(f"{qdrant_url}/collections/{collection_name}/snapshots/{snap_name}", timeout=120)
    dl.raise_for_status()
    out_path = os.path.join(out_dir, f"{collection_name}.snapshot")
    with open(out_path, "wb") as f:
        f.write(dl.content)
    size_mb = os.path.getsize(out_path) / (1024 * 1024)
    print(f"  [Snapshot] Saved {out_path} ({size_mb:.2f} MB)")


def upgrade_collection(
    client: QdrantClient,
    collection_name: str,
    full_text_map: dict,
    text_builder,
):
    t0 = time.time()
    print(f"\n=== Upgrading collection `{collection_name}` to Full Hybrid (Dense + Sparse IDF) ===")
    existing_pts = scroll_all_points(client, collection_name)
    print(f"  Scrolled {len(existing_pts)} existing points (preserving 100% BGE-M3 dense vectors).")
    if not existing_pts:
        print("  WARNING: Collection is empty, skipping.")
        return 0

    new_points = []
    non_empty_sparse = 0
    for pt in existing_pts:
        dense_vec = extract_dense_vector(pt.vector)
        if not dense_vec or len(dense_vec) != 1024:
            continue
        payload = dict(pt.payload or {})
        full_text = full_text_map.get(int(pt.id), "")
        sparse_input = text_builder(payload, full_text)
        indices, values = sparse_encoder.encode(sparse_input)
        if indices:
            non_empty_sparse += 1

        new_points.append(
            PointStruct(
                id=pt.id,
                vector={
                    "dense": dense_vec,
                    "sparse": SparseVector(indices=indices, values=values),
                },
                payload=payload,
            )
        )

    # Tái tạo collection với Named Vectors ("dense" Cosine 1024d + "sparse" IDF)
    client.delete_collection(collection_name=collection_name)
    client.create_collection(
        collection_name=collection_name,
        vectors_config={
            "dense": VectorParams(size=1024, distance=Distance.COSINE),
        },
        sparse_vectors_config={
            "sparse": SparseVectorParams(modifier=Modifier.IDF),
        },
    )

    # Tạo payload index cho trường "role" trên market_jds để lọc nhanh
    if collection_name == "market_jds":
        try:
            client.create_payload_index(
                collection_name=collection_name,
                field_name="role",
                field_schema=models.PayloadSchemaType.KEYWORD,
            )
        except Exception:
            pass

    batch_size = 100
    for i in range(0, len(new_points), batch_size):
        client.upsert(collection_name=collection_name, points=new_points[i : i + batch_size])

    print(
        f"  Upserted {len(new_points)} hybrid points ({non_empty_sparse} with sparse lexical vectors) "
        f"in {time.time() - t0:.1f}s."
    )
    return len(new_points)


def main():
    qdrant_url = os.getenv("QDRANT_URL", "http://localhost:6333")
    client = QdrantClient(url=qdrant_url, timeout=30.0)
    engine = create_engine(get_db_uri())

    # Tải nội dung sạch đầy đủ từ PostgreSQL để Sparse Vector bao phủ toàn bộ văn bản
    df_jds = pd.read_sql("SELECT id, title, content_clean FROM cleaned_job_postings;", engine)
    jd_text_map = {int(r["id"]): f"{r['title'] or ''} {r['content_clean'] or ''}" for _, r in df_jds.iterrows()}

    df_projs = pd.read_sql("SELECT id, repo_name, language, combined_clean_text FROM cleaned_github_projects;", engine)
    proj_text_map = {
        int(r["id"]): f"{r['repo_name'] or ''} {r['language'] or ''} {r['combined_clean_text'] or ''}"
        for _, r in df_projs.iterrows()
    }

    upgrade_collection(
        client,
        "market_jds",
        jd_text_map,
        lambda p, full: f"{p.get('title', '')} {p.get('role', '')} {p.get('domain', '')} {' '.join(p.get('skills', []))} {full}",
    )

    upgrade_collection(
        client,
        "student_projects",
        proj_text_map,
        lambda p, full: f"{p.get('repo_name', '')} {p.get('language', '')} {' '.join(p.get('skills', []))} {full}",
    )

    snap_dir = os.path.join(os.path.dirname(__file__), "..", "data", "qdrant_snapshots")
    save_snapshot(qdrant_url, "market_jds", snap_dir)
    save_snapshot(qdrant_url, "student_projects", snap_dir)
    print("\nALL QDRANT COLLECTIONS UPGRADED TO FULL HYBRID (DENSE + SPARSE IDF) & SNAPSHOTS SAVED!")


if __name__ == "__main__":
    main()
