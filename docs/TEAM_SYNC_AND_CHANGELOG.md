# GEM v3.0 — Bảng Tổng Hợp Thay Đổi & Hướng Dẫn Đồng Bộ Máy Đồng Đội

> **Phiên bản:** GEM v3.0 (Chuẩn bị Chung kết AISC'26 — **17/12/2026**)  
> **Mục đích:** Tóm tắt toàn bộ nâng cấp đã thực hiện và cung cấp đúng 5 bước để thành viên trong nhóm `pull` code, khôi phục dữ liệu **PostgreSQL + Qdrant Full Hybrid**, cài đủ thư viện và test giống hệt 100% máy chính.

---

## 1. Bảng Tổng Hợp Toàn Bộ Thay Đổi Đã Thực Hiện

| Nhóm nâng cấp | File thêm mới / chỉnh sửa | Nội dung thay đổi chi tiết |
| :--- | :--- | :--- |
| **1. Bộ Kiểm Định 6 Lớp (`Verifier v2`)** | `pipeline/src/gem_pipeline/extraction/verifier.py`<br/>`scripts/run_verifier_ablation_benchmark.py`<br/>`data/gold/benchmark_verifier_v6_ablation.json` | Nâng từ 5 → **6 lớp** (thêm **Lớp 6: Context & Negation Guard** chặn kỹ năng bị phủ định như *"không yêu cầu Kubernetes"*, rác trong mục Phúc lợi/Ứng tuyển và câu hành chính dài). Kèm cờ Ablation từng lớp `V1–V6`. |
| **2. Chuẩn Hóa 4 Tầng (`RAG Ontology Linking`)** | `pipeline/src/gem_pipeline/normalization/ontology_linker.py` *(mới)*<br/>`pipeline/src/gem_pipeline/normalization/normalizer.py`<br/>`data/cache/canonical_ontology_bge_m3.npz`<br/>`data/cache/ontology_links_cache.json`<br/>`scripts/run_normalizer_benchmark.py` | Nâng từ 3 → **4 tầng**: kỹ năng ngoài từ điển (`OOD`) được nhúng bằng `BGE-M3` đối chiếu 98 khái niệm chuẩn giàu bí danh + `Qwen2.5-7B` Disambiguator quyết định gộp (`MERGE`) hay tạo công nghệ mới (`NEW_CONCEPT`), lưu cache `O(1)`. |
| **3. Qdrant Full Hybrid + ONNX Reranker + CRAG Gate** | `pipeline/src/gem_pipeline/vector_store/hybrid_retrieval.py` *(mới)*<br/>`pipeline/src/gem_pipeline/vector_store/qdrant_service.py`<br/>`scripts/reembed_qdrant_bge_m3.py` *(mới)*<br/>`scripts/upgrade_qdrant_hybrid.py` *(mới)*<br/>`data/qdrant_snapshots/market_jds.snapshot` *(cập nhật 22.8 MB)*<br/>`data/qdrant_snapshots/student_projects.snapshot` *(cập nhật 7.8 MB)*<br/>`scripts/run_retrieval_benchmark.py` | • Tái nhúng toàn bộ 2.261 điểm bằng `BGE-M3` thật (1024d) thay vector thưa lỗi cũ.<br/>• Nâng Qdrant lên **Full Hybrid** (`Dense 1024d` + `Tech-Aware Sparse IDF` giữ nguyên `C#`, `C++`, `.NET`, `k8s`, `gRPC`, `dbt` + `Qdrant Native RRF`).<br/>• Tích hợp **ONNX Cross-Encoder Reranker (`BAAI/bge-reranker-v2-m3-int8`)** nhẹ không cần PyTorch.<br/>• Thêm **CRAG Gate 3 mức (`HIGH / AMBIGUOUS / LOW`)** tự mở rộng truy vấn vòng 2 hoặc cảnh báo đề tài ngách. |
| **4. Trọng Số `RD-IDF` + Chấm Điểm Tất Định `R_market`** | `pipeline/src/gem_pipeline/market/role_profiler.py`<br/>`pipeline/src/gem_pipeline/recommendation/skill_gap.py`<br/>`pipeline/src/gem_pipeline/recommendation/consultant.py` | • Thêm trọng số đặc thù nghề **`RD-IDF`** trên 37 vị trí TopCV.<br/>• Nối trực tiếp điểm `BGE-M3 Cosine` thật từ Qdrant + trọng số `Distinct-JD` vào `R_market = 0.35·S_sem + 0.65·C_pot` (100% tất định, `Variance = 0.0000`). |
| **5. Bộ Tối Ưu Toàn Cục `Exact PC-SKP`** | `pipeline/src/gem_pipeline/recommendation/optimizer.py` *(mới)*<br/>`data/cache/skill_ppmi_matrix.json` *(mới — 5.443 cặp TopCV)*<br/>`scripts/run_knapsack_ablation_benchmark.py` | Nâng cấp chống Over-engineering bằng **Exact Bitmask Branch-and-Bound PC-SKP**: thỏa mãn ngân sách giờ `B(T)`, **0% vi phạm tiên quyết** (`Docker → Kubernetes`, `SQL → dbt`), phạt trùng nhóm công nghệ (`-λ1·Redundancy`), thưởng hiệp đồng thực nghiệm (`+λ2·PPMI`). |
| **6. Giao Diện Clean Modern SaaS (`v7.0`) & 5 Biểu Đồ Offline** | `frontend/static/index.html`, `styles.css`, `css/*`, `js/*`, `vendor/chart.umd.min.js`<br/>*(xóa `frontend/static/app.js` cũ)*<br/>`backend/app/main.py` | • Tách Modular SPA (`8 CSS + 10 ES6 JS`), Light Mode hiện đại + Dark Mode Zinc, bỏ emoji thừa.<br/>• Tab 2 thêm **5 biểu đồ Chart.js chạy 100% offline** (`/api/market/analytics`).<br/>• Tab 1 thêm **Formula Audit Strip** (`R_market` + `Qdrant Hybrid + Reranker + CRAG` + `PC-SKP`) + Banner cảnh báo CRAG.<br/>• Thêm middleware chống cache JS/CSS cũ trên trình duyệt. |
| **7. Hạ Tầng Docker Nhẹ & Tài Liệu** | `infra/docker-compose.yml`<br/>`requirements.txt`, `.gitignore`, `README.md`<br/>`docs/GEM_Ban_Mo_Ta_De_Tai_Gui_Mentor.md` & `.pdf` | • Tách Docker `profiles`: mặc định chỉ chạy `postgres` (512 MB) + `qdrant` (768 MB); `airflow` + `flaresolverr` đưa vào `profiles: ["pipeline"]` chống treo RAM.<br/>• Thêm `fastembed>=0.3.0`, `numpy>=1.24.0` vào `requirements.txt` và ignore thư mục model ONNX 570 MB (`data/cache/fastembed_reranker/`) trong `.gitignore`. |

---

## 2. Hướng Dẫn Push Từ Máy Chính (Chạy 1 Lần Trước Khi Báo Đồng Đội Pull)

> **Lưu ý quan trọng:** Đã chặn `data/cache/fastembed_reranker/` (570 MB) trong `.gitignore` để GitHub không từ chối push. Trước khi commit, chạy lệnh kiểm tra xem chắc chắn không có file nào > 50 MB bị stage:

```powershell
# 1. (Tùy chọn) Xuất lại 5 file JSONL mới nhất từ PostgreSQL để đảm bảo 100% đồng bộ
.\.venv\Scripts\python.exe scripts/sync_data_storage.py

# 2. Kiểm tra git status (đảm bảo KHÔNG thấy fastembed_reranker trong danh sách)
git status

# 3. Commit và push lên nhánh hiện tại
git add .
git commit -m "feat: GEM v3.0 - Verifier 6L, Tier-4 RAG Normalizer, Hybrid Qdrant+Reranker+CRAG, Exact PC-SKP & Clean SaaS UI"
git push
```

---

## 3. Hướng Dẫn Đồng Bộ & Chạy Thử Trên Máy Đồng Đội (Đúng 5 Bước — ~5 Phút)

### Bước 1: Kéo code mới & cập nhật thư viện Python
```powershell
git pull

# Kích hoạt môi trường ảo của bạn (hoặc tạo mới nếu chưa có)
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Bước 2: Khởi động Docker Core (chỉ chạy Postgres + Qdrant siêu nhẹ)
Mở **Docker Desktop**, sau đó chạy:
```powershell
docker compose -f infra/docker-compose.yml up -d
docker ps
```
> Đảm bảo thấy 2 container `gem_postgres` và `gem_qdrant` ở trạng thái **`healthy`** *(không chạy Airflow/FlareSolverr khi test Web Demo để tránh tốn RAM)*.

### Bước 3: Khôi phục đồng bộ 100% PostgreSQL + Qdrant Full Hybrid Snapshot (~30 giây)
```powershell
python scripts/seed_database.py --source file
```
Lệnh này sẽ tự động làm cả 2 việc:
1. Nạp đủ **1.732 JDs + 529 GitHub Repos + 31.982 Skills** vào PostgreSQL cục bộ.
2. Upload 2 file snapshot mới (`data/qdrant_snapshots/market_jds.snapshot` & `student_projects.snapshot`) thẳng vào Qdrant — **khôi phục ngay lập tức toàn bộ Vector Full Hybrid (Dense BGE-M3 + Sparse IDF) trong 3 giây, KHÔNG cần nhúng lại!**

### Bước 4: Đảm bảo có Ollama Local (`bge-m3` + dự phòng `qwen2.5`) & tải sẵn ONNX Reranker (1 lần duy nhất)
```powershell
# Kéo model embedding BGE-M3 (bắt buộc để tính Cosine thật trên Qdrant)
ollama pull bge-m3

# (Khuyên dùng) Kéo model dự phòng offline nếu mất mạng / hết quota Gemini
ollama pull qwen2.5:7b

# Tải sẵn ONNX Cross-Encoder Reranker (~570MB, tắt Xet để tải nhanh qua HTTPS trên Windows)
$env:HF_HUB_DISABLE_XET = "1"
$env:HF_HUB_DISABLE_SYMLINKS_WARNING = "1"
python -c "from fastembed.rerank.cross_encoder import TextCrossEncoder; TextCrossEncoder('BAAI/bge-reranker-v2-m3-int8', cache_dir='data/cache/fastembed_reranker'); print('RERANKER READY!')"
```
> **Mẹo kiểm tra `.env`:** Đảm bảo file `.env` ở thư mục gốc có `GEMINI_API_KEY=...` (nếu không có hoặc hết quota, hệ thống vẫn tự chuyển sang `qwen2.5:7b` chạy bình thường).

### Bước 5: Khởi động Web App & Kiểm thử nhanh
```powershell
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
Mở trình duyệt vào **http://127.0.0.1:8000/** (nhấn `Ctrl + Shift + R` nếu trước đó từng mở bản cũ) và kiểm tra nhanh 4 điểm:
1. **Tab 1 — Cố vấn Đồ án:** Bấm 1 đề tài mẫu (vd: *OLAP Big Data & Fraud Detection*) → kiểm tra dải kiểm toán công thức hiện **`Qdrant Hybrid BGE-M3 + Reranker · raw ~0.72 · CRAG HIGH`** và badge **`PC-SKP: ...h · RD-IDF`**.
2. **Test chống Over-engineering:** Nhắn trong khung chat *"Tôi chỉ có 1 tháng làm đồ án"* → quan sát kỹ năng nặng tự đẩy sang mục **Tạm hoãn (PC-SKP)** và điểm `R_market` co giãn tương ứng.
3. **Test CRAG Gate:** Nhập đề tài cực ngách (vd: *"Điều khiển tàu ngầm tự hành bằng sóng thủy âm"*) → quan sát banner cảnh báo **`CRAG Gate (Độ khớp JD thấp)`**.
4. **Tab 2 — Thị trường Tuyển dụng:** Kiểm tra KPI hiển thị **`1.732`** JDs, **`31.982`** skills, **`13 / 37`** vị trí và 5 biểu đồ Chart.js tải mượt.

---

## 4. Lệnh Chạy Lại 4 Bộ Benchmark Khoa Học (Nếu Đồng Đội Muốn Kiểm Chứng Số Liệu)
```powershell
python scripts/run_verifier_ablation_benchmark.py   # E1: Ablation Verifier V1->V6 (280 docs)
python scripts/run_normalizer_benchmark.py          # E2: Normalizer 3-Tier vs 4-Tier RAG
python scripts/run_retrieval_benchmark.py           # E3: Retrieval 4 chế độ (MRR@5, nDCG@5)
python scripts/run_knapsack_ablation_benchmark.py   # E4-E6: PC-SKP (180 ca) + Phản thực + CRAG
```
Kết quả JSON chuẩn đã được lưu sẵn trong `data/gold/benchmark_*.json`.
