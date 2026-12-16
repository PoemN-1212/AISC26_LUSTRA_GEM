# 🎨 GEM Frontend Web Application (Clean SaaS v7.0 · Lustra Co-Pilot)

Giao diện Web App SPA mô-đun hóa (Zero-Build, phục vụ trực tiếp qua FastAPI tại `http://127.0.0.1:8000/`) cho Nền tảng **GEM v4.0** (AISC'26 — Đội LUSTRA).

---

## 📌 Kiến trúc & Công nghệ

- **Core:** Modular HTML5 + Vanilla JavaScript ES Modules (`frontend/static/js/*.js`) — không cần chạy riêng Node/Vite server khi demo Chung kết.
- **Styling:** Hệ thống Design Tokens & 9 stylesheet tách mô-đun (`tokens.css`, `layout.css`, `chat.css`, `blueprint.css`, `market.css`, `modals.css`, `about.css`, `competition.css`, `print.css` chuẩn in PDF A4).
- **Charts Offline:** `Chart.js` tích hợp cục bộ trong `frontend/static/vendor/` (hoạt động mượt ngay cả khi không có Internet).
- **Nhận diện Thương hiệu:** Logo GEM (Light/Dark) + Linh vật **Lustra** (`lustra_avatar.png`, `lustra_mascot_full.png`).

---

## 🚀 Cách chạy Giao diện

Giao diện được FastAPI mount trực tiếp tại `/` và `/static/`:

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

Truy cập ngay: **http://127.0.0.1:8000/**

---

## 🌟 3 Phân hệ Chức năng Chính

1. **Tab 1 — Cố vấn Định hướng Đồ án (`Lustra Co-Pilot` & `Project Blueprint`):**
   - Khung chat đa lượt tự nhiên kèm hiệu ứng tiến trình pipeline và câu hỏi gợi mở 1-click.
   - 4 kịch bản demo sẵn (bao gồm kịch bản *Tàu ngầm tự hành* kiểm chứng **CRAG Gate**).
   - Báo cáo Skill Gap v4.0: Vòng điểm chạy số động (`animateGaugeScore`), dải kiểm toán công thức CRITIC (`R_market = 0.47 × S_sem + 0.53 × C_pot`), biểu ngữ CRAG & PC-SKP, bộ mô phỏng bật/tắt kỹ năng trực tiếp, chip bằng chứng Git, và nút xuất **PDF A4 / Gói Khởi động ZIP**.
2. **Tab 2 — Thị trường Tuyển dụng (`Market Intelligence Explorer`):**
   - **5 Biểu đồ tương tác offline:** Độ lệch Cung–Cầu (`1.732` JD TopCV vs. `529` Repo GitHub), Cơ cấu **13 Lĩnh vực CNTT**, Lương trung vị (`1.017` JD), Động lượng kỹ năng (MoM), Giá trị kinh tế kỹ năng.
   - Tra cứu chi tiết và **So sánh trực tiếp 2 vị trí việc làm** trong 37 vị trí chuyên môn.
3. **Tab 3 — Thuyết minh Đề tài:** Triết lý Shift-Left, công thức định lượng v4.0, kiến trúc 3 lớp và đội ngũ LUSTRA.
