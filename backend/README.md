# 🚀 GEM Backend API Services (v4.0)

Hệ thống REST API FastAPI cho Nền tảng AI Định hướng và Khớp nối Năng lực Đồ án CNTT với Xu hướng Tuyển dụng (**GEM v4.0** — AISC'26, Đội LUSTRA).

---

## 📌 Các Endpoints Chính

### 1. Kiểm tra Hệ thống (Health & Metadata)
* `GET /`: Phục vụ trực tiếp giao diện Web App (`frontend/static/index.html`).
* `GET /health`: Kiểm tra trạng thái sống của FastAPI.
* `GET /api/info`: Thông tin phiên bản và cấu hình dịch vụ.

### 2. Nhóm Cố vấn & Đồng hành (Consultation & Lustra Co-Pilot)
* `POST /api/consultation/analyze-idea`:
  - **Mô tả:** Phân tích ý tưởng thô từ ngôn ngữ tự nhiên bằng Dual-Engine (`Gemini Flash` / `Ollama Qwen2.5-7B`).
  - **Đầu ra:** Miền bài toán (`domain`), các module kỹ thuật cốt lõi và 2–3 vị trí nghề nghiệp phù hợp trong 40 vị trí IT.
* `POST /api/consultation/blueprint`:
  - **Mô tả:** Chẩn đoán Skill Gap tất định v4.0: Qdrant Full Hybrid (`Dense BGE-M3` + `Tech-Aware Sparse IDF` + `RRF k=60`) → Cross-Encoder Reranker (`bge-reranker-v2-m3-int8`) → **CRAG Gate 3 mức (`0.44 / 0.50`)** → **CRITIC `R_market = 0.47·S_sem + 0.53·C_pot`** → **Exact Bitmask PC-SKP** trong quỹ giờ `B(T) = 6 + 10·T`.
  - **Đầu ra:** Blueprint 3 lớp, ma trận 3 trạng thái, bằng chứng Git, đồ án tham khảo và lộ trình Sprint.
* `POST /api/consultation/chat`:
  - **Mô tả:** Endpoint hội thoại đa lượt (`Stateful Lustra Co-Pilot`) với Fallback tất định khi mất kết nối cloud.

### 3. Nhóm Thị trường Lao động (Market Intelligence)
* `GET /api/market/roles`: Thống kê phân bổ theo **13 Lĩnh vực lớn (Domains)** và **37 Vị trí có dữ liệu** (`40` vị trí định nghĩa) từ **`1.732` JD TopCV sạch**.
* `GET /api/market/role-profile/{role_name}`: Trả về Hồ sơ Kỹ năng của một vị trí (tách biệt *Core Must-Have*, *Career Boosters*, `% Distinct-JD` và trọng số `RD-IDF`).
* `GET /api/market/analytics`: Dữ liệu đa chiều cho 5 biểu đồ Chart.js (Độ lệch Cung–Cầu TopCV vs. `529` Repo GitHub, Cơ cấu 13 lĩnh vực, Lương trung vị `1.017` JD, Động lượng kỹ năng MoM, Giá trị kinh tế kỹ năng).
* `POST /api/market/match-jds`: Truy xuất lai Qdrant Hybrid + Reranker cho truy vấn tự do.

---

## 🛠️ Hướng dẫn Khởi chạy Backend

```powershell
# 1. Bật PostgreSQL + Qdrant Hybrid nhẹ (< 1.3 GB RAM)
docker compose -f infra/docker-compose.yml up -d

# 2. Kích hoạt môi trường ảo & chạy FastAPI
.\.venv\Scripts\Activate.ps1
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

- **Web App:** http://127.0.0.1:8000/
- **Swagger UI:** http://127.0.0.1:8000/docs
