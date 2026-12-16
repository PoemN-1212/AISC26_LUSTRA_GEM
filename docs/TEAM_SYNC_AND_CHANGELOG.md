# GEM v4.0 — Bảng Tổng Hợp Thay Đổi & Hướng Dẫn Đồng Bộ Máy Đồng Đội

> **Phiên bản:** GEM v4.0 — Finals Edition (Chung kết AISC'26 — **17/12/2026**, Phòng E3.4)  
> **Mục đích:** Tóm tắt toàn bộ nâng cấp từ v1 → v4.0 (bao gồm giao diện Lustra Co-Pilot đã gộp từ nhánh đồng đội và bộ hiệu chuẩn thống kê 9/9 tham số) cùng đúng 5 bước đồng bộ 100% giữa các máy.

---

## 1. Bảng Tổng Hợp Toàn Bộ Nâng Cấp GEM v4.0

| Nhóm nâng cấp | File thêm mới / chỉnh sửa | Nội dung thay đổi chi tiết |
| :--- | :--- | :--- |
| **1. Bộ Kiểm Định 6 Lớp (`Verifier v2`)** | `pipeline/src/gem_pipeline/extraction/verifier.py`<br/>`scripts/run_verifier_ablation_benchmark.py`<br/>`data/gold/benchmark_verifier_v6_ablation.json` | Nâng từ 5 → **6 lớp** (thêm **Lớp 6: Context & Negation Guard** chặn kỹ năng bị phủ định Việt–Anh, rác mục Phúc lợi/Ứng tuyển và câu dài hành chính). Đạt **`0.00%` ảo giác**, **`0.00%` vi phạm** trên 280 docs, và **`96.7%` (`58/60`)** trên stress-test phủ định. |
| **2. Chuẩn Hóa 4 Tầng (`RAG Ontology Linking`)** | `pipeline/src/gem_pipeline/normalization/ontology_linker.py`<br/>`pipeline/src/gem_pipeline/normalization/normalizer.py`<br/>`data/cache/canonical_ontology_bge_m3.npz`<br/>`scripts/run_normalizer_benchmark.py` | Nâng từ 3 → **4 tầng**: kỹ năng ngoài từ điển (`OOD`) được nhúng `BGE-M3` so với 98 khái niệm chuẩn giàu bí danh + `Qwen2.5-7B` phân giải biên (`0.74 / 0.91`), tự gộp biến thể OOD (`98.0%`) hoặc tạo nhãn `NEW_CONCEPT` an toàn (`94.0%`), tổng **`96.0%`** trên 100 ca. |
| **3. Qdrant Full Hybrid + ONNX Reranker + CRAG Gate** | `pipeline/src/gem_pipeline/vector_store/hybrid_retrieval.py`<br/>`pipeline/src/gem_pipeline/vector_store/qdrant_service.py`<br/>`scripts/upgrade_qdrant_hybrid.py`<br/>`data/qdrant_snapshots/*.snapshot`<br/>`scripts/run_retrieval_benchmark.py` | • Full Hybrid (`Dense BGE-M3 1024d` + `Tech-Aware Sparse IDF` bảo toàn `C#`, `C++`, `.NET`, `k8s`, `gRPC`, `dbt` + `Qdrant Native RRF k=60`).<br/>• Cross-Encoder Reranker **`BAAI/bge-reranker-v2-m3-int8`** chạy ONNX cục bộ không cần PyTorch.<br/>• **CRAG Gate 3 mức (`0.44 / 0.50` — Youden's J):** tự mở rộng truy vấn vòng 2 (`+0.2097` Cosine) hoặc cảnh báo đề tài ngách (`82.2%` Acc trên 45 truy vấn). |
| **4. Hiệu chuẩn Thống kê 9/9 Tham số (`Zero Magic Numbers`)** | `scripts/run_statistical_calibration.py`<br/>`data/gold/statistical_calibration_report.json`<br/>`pipeline/src/gem_pipeline/recommendation/skill_gap.py`<br/>`pipeline/src/gem_pipeline/recommendation/consultant.py` | • Thay trọng số thứ hạng viết tay bằng **DCG Discount** ($1/\log_2(i+1)$, *TOIS 2002*).<br/>• Chuẩn hóa $S_{\text{sem}}$ theo **Empirical Quantiles `[0.27, 0.72]`**.<br/>• Trọng số **`R_market = 0.47·S_sem + 0.53·C_pot`** từ **CRITIC Weighting** (*Diakoulaki et al., 1995*, Spearman $\rho \ge 0.971$).<br/>• Cân bằng RD-IDF/Demand **`0.50 / 0.50`** (*Pareto Knee Point*), quỹ giờ **`B(T) = 6 + 10·T`**. |
| **5. Bộ Tối Ưu Toàn Cục `Exact Bitmask PC-SKP`** | `pipeline/src/gem_pipeline/recommendation/optimizer.py`<br/>`data/cache/skill_ppmi_matrix.json` *(5.443 cặp TopCV)*<br/>`scripts/run_knapsack_ablation_benchmark.py` | Nâng cấp từ 0/1 Knapsack độc lập lên **Exact Branch-and-Bound PC-SKP**: `0%` vượt ngân sách, **`0%` vi phạm tiên quyết DAG**, giảm trùng nhóm chức năng xuống **`1.0%`** ($\lambda_1=0.50$), thưởng hiệp đồng PPMI ($\lambda_2=0.04$), đạt **`100%` tối ưu toàn cục** trên 300 ca & **`100%` Counterfactual** trên 100 repo thật (`Variance = 0.0000`). |
| **6. Giao Diện Finals Polish & Lustra Co-Pilot** | `frontend/static/index.html`, `css/competition.css`, `css/chat.css`, `css/print.css`, `js/blueprint.js`, `js/chat.js`, `js/charts.js`, `assets/lustra_*.png`<br/>`pipeline/src/gem_pipeline/llm/client.py`<br/>`pipeline/src/gem_pipeline/recommendation/chat_service.py` & `prompts.py` | • Tích hợp trọn vẹn linh vật **Lustra**, vòng điểm chạy số động, chip tệp bằng chứng Git, nút Demo 1-Click **Test CRAG Gate (Tàu ngầm)**, và CSS in PDF A4.<br/>• Giọng chat Senior Tech Lead tự nhiên + Fallback tất định chống trắng khung chat + 5 biểu đồ Chart.js offline.<br/>• Đồng bộ đồng nhất `GEM v4.0` & `0.47 / 0.53` trên toàn bộ Tab 1, Tab 3, Blueprint & Chat Prompt. |
| **7. Hạ Tầng Docker Nhẹ & Sơ Đồ v4.0** | `infra/docker-compose.yml`, `README.md`<br/>`docs/GEM_Pipeline_v4_Horizontal.png` & `.svg`<br/>`scripts/seed_database.py` | • Docker Core chỉ chạy `postgres` + `qdrant` (`< 1.3 GB RAM`); `airflow` tách sang `--profile pipeline`.<br/>• `seed_database.py` tự xóa collection cũ trước khi restore Hybrid Snapshot & xử lý ID/timestamp.<br/>• Đã dọn sạch file thừa (`scratch/`, `frontend_backup/`, bản v3 cũ, ảnh trùng lặp). |

---

## 2. Hướng Dẫn Đồng Bộ & Chạy Thử Trên Máy Đồng Đội (Đúng 5 Bước — ~5 Phút)

### Bước 1: Kéo code mới & cài thư viện
```powershell
git pull origin feature/data-pipelineV1
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Bước 2: Khởi động Docker Core (chỉ chạy PostgreSQL + Qdrant)
```powershell
docker compose -f infra/docker-compose.yml up -d
docker ps
```
> Đảm bảo thấy 2 container `gem_postgres` và `gem_qdrant` ở trạng thái **`healthy`**.

### Bước 3: Khôi phục đồng bộ 100% PostgreSQL + Qdrant Hybrid Snapshots (~25 giây)
```powershell
python scripts/seed_database.py --source file
```
Tự động nạp đủ **`1.732` JD + `529` GitHub Repo + `31.982` Skills** vào PostgreSQL và khôi phục tức thì 2 collection Full Hybrid vào Qdrant.

### Bước 4: Đảm bảo Ollama Local (`bge-m3`, `qwen2.5:7b`) & ONNX Reranker (chạy 1 lần duy nhất)
```powershell
ollama pull bge-m3
ollama pull qwen2.5:7b

$env:HF_HUB_DISABLE_XET = "1"
$env:HF_HUB_DISABLE_SYMLINKS_WARNING = "1"
python -c "from fastembed.rerank.cross_encoder import TextCrossEncoder; TextCrossEncoder('BAAI/bge-reranker-v2-m3-int8', cache_dir='data/cache/fastembed_reranker'); print('RERANKER READY!')"
```

### Bước 5: Khởi động Web App & Kiểm thử nhanh
```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
Mở **http://127.0.0.1:8000/** (`Ctrl + Shift + R`) và kiểm tra 4 kịch bản demo Chung kết:
1. **Tab 1 — OLAP Fraud / E-Commerce:** Dải công thức hiện **`R_market = 0.47 × S_sem + 0.53 × C_pot`** (`CRITIC`), nguồn `Qdrant Hybrid BGE-M3 + Reranker`, badge `Exact PC-SKP` với quỹ giờ `B(3) = 36h`.
2. **Test chống Over-engineering:** Nhắn *"Tôi chỉ có 1 tháng làm đồ án"* → quỹ giờ co về `B(1) = 16h`, kỹ năng nặng chuyển sang *Tạm hoãn (PC-SKP)*.
3. **Test CRAG Gate:** Bấm nút Demo 1-Click **Tàu Ngầm Tự Hành** → kiểm tra banner cảnh báo **`CRAG Gate (LOW)`** chống bịa JD.
4. **Tab 2 — Thị trường Tuyển dụng:** Kiểm tra 5 biểu đồ Chart.js offline (`1.732` JD, `31.982` skills, `13 / 37` vị trí).

---

## 3. Lệnh Chạy Lại Toàn Bộ Hiệu Chuẩn & 6 Benchmark (E1 → E6)
```powershell
python scripts/run_statistical_calibration.py      # Hiệu chuẩn 9/9 tham số v4.0
python scripts/run_verifier_ablation_benchmark.py  # E1a (280 docs) + E1b (60 ca bẫy)
python scripts/run_normalizer_benchmark.py         # E2 (100 ca OOD & công nghệ mới)
python scripts/run_retrieval_benchmark.py          # E3 (100 truy vấn 4 chế độ)
python scripts/run_knapsack_ablation_benchmark.py  # E4 (300 ca PC-SKP) + E5 (100 repo) + E6 (CRAG)
```
Kết quả JSON chuẩn nằm trong `data/gold/`.
