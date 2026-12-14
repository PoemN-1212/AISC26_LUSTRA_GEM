"""
Tái nhúng toàn bộ 2 collections Qdrant (market_jds & student_projects) bằng vector
BAAI/bge-m3 1,024 chiều THẬT qua Ollama /api/embed (batch 16), giữ nguyên 100% payload,
sau đó xuất lại 2 file snapshot chuẩn vào data/qdrant_snapshots/.
"""

import os
import sys
import time
import requests
from pathlib import Path
from typing import List, Dict, Any
from qdrant_client import QdrantClient
from qdrant_client.http.models import PointStruct

QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
MODEL_NAME = "bge-m3"
BATCH_SIZE = 16
SNAPSHOT_DIR = Path("data/qdrant_snapshots")


def fetch_all_points(client: QdrantClient, collection: str) -> List[Any]:
    points = []
    offset = None
    while True:
        batch, offset = client.scroll(
            collection_name=collection,
            limit=250,
            offset=offset,
            with_payload=True,
            with_vectors=False,
        )
        points.extend(batch)
        if offset is None or not batch:
            break
    return points


def build_semantic_text(collection: str, payload: Dict[str, Any]) -> str:
    skills = payload.get("skills") or payload.get("tech_skills") or []
    skills_str = ", ".join(str(s) for s in skills[:18])
    if collection == "market_jds":
        title = payload.get("title", "")
        role = payload.get("role", "")
        domain = payload.get("domain", "")
        snippet = payload.get("snippet", "")
        text = f"Vị trí: {title}. Ngành: {role} ({domain}). Kỹ năng: {skills_str}. Mô tả: {snippet}"
    else:
        repo = payload.get("repo_name", "")
        lang = payload.get("language", "")
        snippet = payload.get("snippet", "")
        text = f"Đồ án: {repo}. Ngôn ngữ: {lang}. Công nghệ: {skills_str}. Mô tả: {snippet}"
    return " ".join(text.split())[:1000]


def embed_batch(texts: List[str]) -> List[List[float]]:
    r = requests.post(
        f"{OLLAMA_URL}/api/embed",
        json={"model": MODEL_NAME, "input": texts},
        timeout=120,
    )
    r.raise_for_status()
    embs = r.json().get("embeddings", [])
    if len(embs) != len(texts):
        raise RuntimeError(f"Expected {len(texts)} embeddings, got {len(embs)}")
    return embs


def reembed_collection(client: QdrantClient, collection: str) -> int:
    print(f"\n[Re-embed] Đang đọc toàn bộ điểm từ collection '{collection}'...", flush=True)
    points = fetch_all_points(client, collection)
    total = len(points)
    print(f"[Re-embed] Tìm thấy {total} điểm trong '{collection}'. Bắt đầu nhúng BGE-M3...", flush=True)

    t_start = time.time()
    updated = 0
    for start in range(0, total, BATCH_SIZE):
        chunk = points[start : start + BATCH_SIZE]
        texts = [build_semantic_text(collection, pt.payload or {}) for pt in chunk]

        try:
            vectors = embed_batch(texts)
        except Exception as e:
            print(f"  [WARN] Batch {start} lỗi ({e}), chuyển sang nhúng từng mục...", flush=True)
            vectors = []
            for t in texts:
                vectors.append(embed_batch([t[:600]])[0])

        upsert_pts = [
            PointStruct(id=pt.id, vector=vec, payload=pt.payload or {})
            for pt, vec in zip(chunk, vectors)
        ]
        client.upsert(collection_name=collection, points=upsert_pts)
        updated += len(upsert_pts)

        if updated % 160 == 0 or updated == total:
            elapsed = time.time() - t_start
            rate = updated / max(elapsed, 0.1)
            eta = (total - updated) / max(rate, 0.01)
            print(
                f"  [{collection}] {updated}/{total} ({updated/total*100:.1f}%) | "
                f"elapsed={elapsed:.1f}s | ETA={eta:.0f}s",
                flush=True,
            )

    print(f"[OK] Hoàn tất tái nhúng {updated} vectors thật cho '{collection}' trong {time.time()-t_start:.1f}s!", flush=True)
    return updated


def export_snapshot(collection: str) -> None:
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    r = requests.post(f"{QDRANT_URL}/collections/{collection}/snapshots", timeout=120)
    r.raise_for_status()
    snap_name = r.json()["result"]["name"]
    dl_url = f"{QDRANT_URL}/collections/{collection}/snapshots/{snap_name}"
    dest = SNAPSHOT_DIR / f"{collection}.snapshot"
    with requests.get(dl_url, stream=True, timeout=180) as resp:
        resp.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in resp.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)
    size_mb = dest.stat().st_size / (1024 * 1024)
    print(f"[Snapshot] Đã lưu {dest} ({size_mb:.2f} MB)", flush=True)


def main():
    t0 = time.time()
    client = QdrantClient(url=QDRANT_URL, timeout=30.0)
    reembed_collection(client, "market_jds")
    reembed_collection(client, "student_projects")
    export_snapshot("market_jds")
    export_snapshot("student_projects")
    print(f"\n[DONE] Toàn bộ quá trình hoàn tất sau {(time.time()-t0)/60:.2f} phút!", flush=True)


if __name__ == "__main__":
    main()
