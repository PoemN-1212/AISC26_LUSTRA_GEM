# BẢN MÔ TẢ ĐỀ TÀI GỬI MENTOR — VÒNG CHUNG KẾT AISC 2026

> **Cuộc thi:** Advanced Information Systems Contest 2026 (AISC'26) — Khoa Hệ thống Thông tin, Trường ĐH Công nghệ Thông tin (UIT – ĐHQG-HCM)  
> **Bảng thi:** Hội đồng 2 — *Data-Driven Business*  
> **Tên đề tài:** **GEM** — *Nền tảng AI Định hướng và Khớp nối Năng lực Đồ án CNTT với Xu hướng Tuyển dụng*  
> **Đội thi:** **LUSTRA**  
> **Kính gửi Mentor:** Anh **Nguyễn Minh Trường** — Phó phòng Kiểm soát nội bộ và Vận hành thông minh (*Deputy Head of IC&SO Dept*), PPJ Group  
> **Ngày thi Chung kết:** Thứ Năm, ngày 17/12/2026 (08h00 – 10h45, Phòng E3.4)

---

## 1. Thông tin Đội thi (Đội LUSTRA — Khoa Hệ thống Thông tin, UIT)

| STT | Họ và tên | MSSV | Email | Chức danh trong đội |
| :-: | :--- | :---: | :--- | :---: |
| 1 | **Lê Vĩnh Thái** | 23521417 | 23521417@gm.uit.edu.vn | **Nhóm trưởng** *(SĐT: 0768411768)* |
| 2 | **Nguyễn Văn Mạnh Huy** | 23520641 | 23520641@gm.uit.edu.vn | Thành viên |
| 3 | **Trần Nhụy Tam Tử Phục** | 24521400 | 24521400@gm.uit.edu.vn | Thành viên |
| 4 | **Phạm Nhật Khoa** | 23520753 | 23520753@gm.uit.edu.vn | Thành viên |

---

## 2. Bài toán Thực tiễn & Triết lý Giải pháp

### 2.1. Thực trạng & Các vấn đề cốt lõi cần giải quyết
Thị trường lao động CNTT hiện nay đang dịch chuyển mạnh mẽ từ đánh giá theo *"bằng cấp"* sang ưu tiên *"năng lực thực chiến"*, trong khi chu kỳ đổi mới công nghệ ngày càng ngắn (6–12 tháng). Tuy nhiên, trong hệ sinh thái **Sinh viên – Nhà trường – Doanh nghiệp** đang tồn tại những điểm nghẽn nghiêm trọng tạo ra **Độ vênh kỹ năng (Skill Gap)** rất lớn:

- **Từ phía Sinh viên:**
  - *Làm đồ án/khóa luận theo cảm tính và lối mòn:* Phần lớn sinh viên chọn đề tài và công nghệ dựa trên thói quen, tutorial cũ hoặc đề tài khóa trước — dẫn đến việc sử dụng các công nghệ lỗi thời, lạc lối giữa ma trận công nghệ mới mà không có cơ sở dữ liệu định lượng để biết thị trường thực sự đang cần gì.
  - *Nghịch lý "Điểm đồ án cao nhưng giá trị thực tiễn thấp":* Sinh viên dành 3–6 tháng làm đồ án và đạt điểm học thuật cao (8.5–9.0), nhưng sản phẩm chỉ dừng ở mức bài tập qua môn trên localhost (thiếu Docker, kiểm thử tự động, CI/CD, tối ưu CSDL...). Hệ quả là **không thể tái sử dụng đồ án làm Portfolio thực chiến khi viết CV**.
  - *Hai thái cực sai lầm khi ứng tuyển:* Một bộ phận sinh viên rơi vào căn bệnh **Keyword Stuffing** (liệt kê hàng loạt công nghệ "hot" vào CV nhưng thực tế không hiểu bản chất và không có bằng chứng triển khai); bộ phận khác lại sa vào bẫy **Over-engineering** (nhồi nhét Microservices, Kafka, Kubernetes vào một đồ án nhỏ vượt quá quỹ thời gian, dẫn đến hệ thống lỗi và vỡ tiến độ).
- **Từ phía Doanh nghiệp:**
  - *Tốn kém chi phí sàng lọc ứng viên:* Bộ phận HR và Tech Lead quá tải khi phải duyệt hàng trăm CV sinh viên mới ra trường có danh sách từ khóa giống hệt nhau, rất khó phân biệt ai thực sự làm được việc và ai chỉ ghi tên công nghệ cho đẹp hồ sơ.
  - *Chi phí đào tạo lại (Retraining / Onboarding) rất lớn:* Nhân sự Fresher mới tuyển thường mất 2–3 tháng đào tạo lại các quy chuẩn vận hành và công cụ thực tế trước khi có thể tham gia dự án, làm tăng rủi ro tuyển dụng sai người.
- **Từ phía Nhà trường:**
  - *Độ trễ trong cập nhật giáo trình:* Chu kỳ rà soát và cập nhật chương trình đào tạo đại học thường mất nhiều năm, khó bắt kịp tốc độ biến động theo từng quý của thị trường tuyển dụng IT.
  - *Thiếu công cụ đo lường định lượng:* Khoa và giảng viên chưa có hệ thống tự động thống kê độ chênh lệch thực tế giữa nội dung đào tạo / đồ án sinh viên với yêu cầu tuyển dụng hiện hành để làm căn cứ điều chỉnh giảng dạy và phê duyệt đề tài.

**Hệ quả chung:** Sinh viên tốt nghiệp ra trường **không đáp ứng được những gì doanh nghiệp cần ngay**, bộ kỹ năng tích lũy trong 4 năm đại học thiếu *"tính thanh khoản"* trên thị trường lao động, gây lãng phí nguồn lực cho cả ba bên.

### 2.2. Tư duy giải quyết vấn đề của GEM: *Shift-Left Career Alignment*
Thay vì đợi sinh viên làm xong đồ án rồi mới phát hiện thiếu kỹ năng khi đi xin việc (*Shift-Right* — chi phí sửa sai rất cao), **GEM đưa dữ liệu tình báo thị trường vào can thiệp ngay từ giai đoạn thai nghén ý tưởng đồ án (Sprint 0)** dựa trên 3 trụ cột:
1. **Định hướng dựa trên dữ liệu thực nghiệm (Data-Driven):** Mọi đề xuất kỹ năng đều neo vào tỷ lệ nhu cầu thực tế trên tin tuyển dụng TopCV (**Distinct-JD Demand** — mỗi tin tuyển dụng chỉ tính tối đa `+1` cho mỗi kỹ năng để chống nhiễu từ khóa).
2. **Phân định Ma trận 3 trạng thái chống Over-engineering:**
   - 🟢 **Đã bao phủ (Covered):** Kỹ năng phạm vi đề tài tự nhiên rèn luyện được.
   - 🟡 **Cần bổ sung có trọng tâm (Actionable Gap):** Kỹ năng thị trường đòi hỏi cao, khả thi trong quỹ thời gian đồ án.
   - ⚪ **Tạm hoãn (Deferred / Overkill):** Công nghệ quá tầm so với quy mô đồ án sinh viên.
3. **Vật chất hóa bằng Chứng cứ Kỹ thuật (Verifiable Evidence Artifacts):** Mỗi kỹ năng 🟡 đều đi kèm lý do kỹ thuật cụ thể và **bằng chứng bàn giao kiểm chứng được trên Git** (`Dockerfile`, `docker-compose.yml`, thư mục `tests/`, `.github/workflows/ci.yml`, OpenAPI spec...).

### 2.3. Nguyên tắc Kiểm soát & Tính Khách quan (*Zero Pay-to-Play*)
Để đảm bảo tính khoa học và uy tín dài hạn của nền tảng, GEM cam kết thiết lập **"Bức tường lửa Khách quan"**:
- **Tuyệt đối không nhận tài trợ từ doanh nghiệp để ưu tiên hay bẻ cong đề xuất công nghệ cho sinh viên.** Mọi xếp hạng kỹ năng đều phản ánh trung thực phân bố dữ liệu thị trường.
- **Giá trị cho Doanh nghiệp & Nhà trường được xây dựng tách biệt, không xung đột lợi ích:** Doanh nghiệp giảm chi phí đào tạo lại ở tầm vĩ mô và tiếp cận các công cụ hỗ trợ sàng lọc ứng viên dựa trên bằng chứng năng lực thật; Nhà trường có góc nhìn dữ liệu khách quan để đối chiếu khoảng cách đào tạo.

---

## 3. Kho Dữ liệu Thực nghiệm & Kiểm chứng Khoa học

Đội đã hoàn thành việc thu thập, làm sạch, trích xuất và đóng gói toàn bộ kho dữ liệu thực nghiệm song ngữ Việt–Anh:

| Thành phần dữ liệu | Quy mô thực tế | Ghi chú kỹ thuật |
| :--- | :---: | :--- |
| **Tin tuyển dụng TopCV (Thô → Sạch)** | **4,151 → 1,732 JDs** | Thu thập qua FlareSolverr + JSON-LD; chuẩn hóa Unicode NFC, khử trùng lặp URL + MD5 `content_hash`. Trong đó **1,017 JDs (58.7%) có mức lương số cụ thể** (trung vị 17.5 triệu VNĐ). |
| **Đồ án sinh viên GitHub** | **527 repositories** | Thu thập qua GitHub REST API (truy vấn đồ án/khóa luận CNTT Việt–Anh), làm sạch README & metadata. |
| **Thực thể kỹ năng trích xuất** | **35,586 thực thể** | **31,982 `ACCEPT` (89.87%)** & **3,604 `REJECT` (10.13%)** — gồm 23,356 `TECHNOLOGY` và 12,211 `ABILITY`, kèm trích dẫn nguyên văn `evidence`. |
| **Phân tầng nghề nghiệp (Taxonomy)** | **13 Domains → 40 Roles** | Chuẩn hóa 2 cấp từ nhóm Software, Data, AI, QA, DevOps, Security, IoT, BA/PM đến IT Sales/Consultant. |
| **Không gian Vector Qdrant** | **2,259 vectors (1,024d)** | Mô hình nhúng đa ngôn ngữ `BAAI/bge-m3`: `market_jds` (1,732) & `student_projects` (527), có Snapshot phục hồi trong ~25 giây. |

### Kết quả Kiểm định Thực nghiệm E1 (Chống Ảo giác LLM)
Để đảm bảo chất lượng dữ liệu đầu vào, đội xây dựng **Bộ Kiểm định Tất định 5 Lớp (`5-Layer Deterministic Verifier`)**: *(1) Kiểm tra trích dẫn nguyên văn tồn tại trong văn bản gốc → (2) Cắt từ đệm thừa → (3) Ép chuẩn 2 nhãn `TECHNOLOGY`/`ABILITY` → (4) Khử trùng lặp nội tài liệu → (5) Chặn 50+ từ cấm (chức danh, tên công ty, phúc lợi)*.

| Chỉ số đánh giá trên Tập kiểm chuẩn | Baseline LLM (`Qwen2.5-7B`) | GEM Pipeline (`Qwen2.5-7B + 5-Layer Verifier`) | Cải thiện |
| :--- | :---: | :---: | :--- |
| **Strict F1-Score** | 43.63% | **46.60%** | +2.97% |
| **Relaxed F1-Score** | 49.50% | **53.63%** | +4.13% (`F1 TECH: 61.43%`) |
| **Lỗi Ảo giác (Hallucination)** | 311 lỗi (6.42%) | **0 lỗi (0.00%)** | **Triệt tiêu 100%** |
| **Lỗi Vi phạm ranh giới / Negative Rules** | 76 lỗi (1.57%) | **0 lỗi (0.00%)** | **Triệt tiêu 100%** |

---

## 4. Kiến trúc Hệ thống & Hiện trạng Sản phẩm Demo hiện tại

Hệ thống đã hoàn thiện và **chạy thực tế End-to-End** kết nối đầy đủ PostgreSQL 15 + Qdrant Vector DB + Dual-Engine LLM:

```text
[TopCV & GitHub] ──► [Airflow + Cleaning] ──► [Qwen2.5-7B + 5-Layer Verifier + Normalizer]
                                                            │
                           ┌────────────────────────────────┴────────────────────────────────┐
                           ▼                                                                 ▼
                 [PostgreSQL 15 (Triple Storage)]                              [Qdrant Vector DB (BGE-M3 1024d)]
                 (1,732 JDs · 527 Repos · 31,982 Skills)                       (Semantic Search + SQL Fallback)
                           └────────────────────────────────┬────────────────────────────────┘
                                                            ▼
                                     [IdeationConsultant & FastAPI Backend]
                           (Dual-Engine: Gemini Flash + Circuit Breaker -> Qwen2.5 Offline)
                                                            │
                                                            ▼
                                  [Web App Modular SPA (3 Tabs · Dark/Light Mode)]
```

### Các tính năng đã hoạt động hoàn chỉnh trên Web App (sẵn sàng Demo)
1. **Tab 1 — Cố vấn Định hướng Đồ án (Co-Pilot 2 cột đồng bộ):**
   - **Hội thoại đa lượt có trí nhớ phiên (`session_id`):** Hiểu ràng buộc thời gian (1–6 tháng), đổi mục tiêu nghề nghiệp giữa chừng không mất ngữ cảnh, hỗ trợ nhập giọng nói tiếng Việt (*Voice-to-Text*), tải đề cương (`.txt/.md/.json`), đọc to phản hồi và xuất lịch sử chat. Đã kiểm thử tự động vượt qua **21 kịch bản chấp nhận người dùng (`TC01–TC21`)**.
   - **Live Skill-Gap Blueprint:** Hiển thị đồng hồ **Điểm Thực Chiến ($R_{\text{market}} = 0.35 \times S_{\text{semantic}} + 0.65 \times C_{\text{potential}}$)**, **Biểu đồ Radar 5 trục**, **Quick Parameter Tuner** (đổi Role / thời gian tức thì), **Live Skill Simulator** (bật/tắt kỹ năng để xem điểm nhảy theo thời gian thực), Top JD TopCV khớp nhất và Lộ trình triển khai theo từng tháng.
2. **Tab 2 — Thị trường Tuyển dụng (Market Intelligence Explorer):**
   - Thống kê trực quan theo **13 Domains / 40 Roles**, phân tách Core Skills vs. Booster Skills theo `% Distinct-JD Demand`.
   - **Modal Đối chiếu 2 Vị trí nghề nghiệp** (3 cột: Đặc trưng vị trí A · Giao thoa Common Core · Đặc trưng vị trí B).
3. **Tab 3 & Bộ tiện ích bàn giao:**
   - **Gói Khởi Động Đồ Án (Starter Kit):** Tự động sinh `README.md`, `docker-compose.yml` (nhận diện tự động DB phù hợp như PostgreSQL, MySQL, MongoDB, ClickHouse) và `Tom_tat_de_tai_GVHD.md`.
   - **Xuất Báo cáo Thẩm định Năng lực chuẩn A4 (PDF):** Đồng bộ trực tiếp kết quả sau mô phỏng Simulator, có khung chữ ký Sinh viên & Giảng viên hướng dẫn.
4. **Cơ chế dự phòng ổn định khi Demo:** Kiến trúc **Circuit Breaker** tự động chuyển từ Google Gemini sang mô hình **Qwen2.5-7B chạy cục bộ (Ollama)** nếu mạng hội trường gặp sự cố hoặc hết quota.

---

## 5. Định hướng Hoàn thiện trước Chung kết (05/12 – 17/12) & Các Vấn đề Xin Ý kiến Mentor

Với quỹ thời gian 12 ngày trước Vòng Chung kết (17/12), đội rất mong nhận được góp ý từ anh Trường ở **6 vấn đề trọng tâm sau**:

1. **Chức năng dành cho Doanh nghiệp mà vẫn giữ trọn tính khách quan (*Zero Pay-to-Play*):**
   - Ở vòng trước, Hội đồng có góp ý nên làm rõ thêm các chức năng hỗ trợ doanh nghiệp/HR (giảm tải sàng lọc, tìm ứng viên phù hợp). Đội cam kết không để doanh nghiệp trả tiền nhằm ưu tiên hay bẻ cong đề xuất công nghệ cho sinh viên.
   - *Xin ý kiến anh:* Dưới góc nhìn doanh nghiệp, GEM nên thiết kế các chức năng cụ thể nào dành cho doanh nghiệp/HR để thực sự giải quyết đúng nhu cầu tuyển dụng mà vẫn bảo toàn 100% tính khách quan khoa học của hệ thống?

2. **Góc nhìn Nhà trường & Thu hẹp khoảng cách Giáo dục – Doanh nghiệp:**
   - Hiện đội đang có sẵn dữ liệu 2 chiều (1,732 JDs TopCV và 527 đồ án GitHub) nhưng chưa triển khai phân hệ riêng cho Nhà trường/Khoa.
   - *Xin ý kiến anh:* Theo góc nhìn thực tế của anh từ phía doanh nghiệp, sự chênh lệch hiện nay giữa những gì trường đại học đào tạo và những gì doanh nghiệp cần ở một ứng viên mới ra trường đang thể hiện rõ nhất ở điểm nào? Đề tài GEM có thể cải thiện hoặc bổ sung những chức năng/chỉ số nào để phục vụ thiết thực cho công tác giáo dục của nhà trường?

3. **Nâng cấp hàm lượng định lượng & Ứng dụng thuật toán / Model AI trên dữ liệu thật:**
   - Hiện tại các mô hình AI trong GEM chủ yếu dùng Pretrained LLM/Embedding + Bộ kiểm định 5 lớp; hai thành phần của `R_market` vẫn cần nối trực tiếp điểm Cosine thật từ Qdrant để minh bạch 100%. Ngoài ra, đội đang cân nhắc bổ sung 1–2 module định lượng nhẹ trên kho dữ liệu thật: *(a) Skill-to-Salary Impact* trên 1,017 JD có lương thật, và *(b) Skill Momentum (EWMA)* theo dõi tốc độ tăng/giảm kỹ năng khi Airflow cào dữ liệu liên tục.
   - *Xin ý kiến anh:* Trong thời gian còn lại tới 17/12, đội nên ưu tiên bổ sung tính năng nào để tối đa hóa điểm thuyết phục tại Hội đồng, và còn những bài toán nào có thể áp dụng thêm các kỹ thuật, thuật toán hay mô hình AI để tối ưu hóa việc khai thác kho dữ liệu hiện có?

4. **Cấu trúc câu chuyện thuyết trình & Kịch bản Demo Live:**
   - Đội cần chọn ra **1 kịch bản demo mạch lạc nhất** (trong thời lượng ngắn của Chung kết) kết nối trọn vẹn giá trị cho cả **Sinh viên – Nhà trường – Doanh nghiệp**. Rất mong anh góp ý cấu trúc Slide Vòng 2 đính kèm để tinh gọn và sắc nét hơn.

5. **Chuẩn bị Phản biện trước Hội đồng Giám khảo Doanh nghiệp & Học thuật:**
   - Rất mong anh chỉ ra những câu hỏi "xoáy" nhất về tính khả thi vận hành, chi phí hạ tầng, bảo mật/quyền riêng tư dữ liệu và khả năng mở rộng thực tế mà ban giám khảo doanh nghiệp thường đặt ra cho bài toán dạng này.

6. **Vấn đề Bản quyền & Pháp lý đối với Dữ liệu thu thập từ TopCV:**
   - Hiện tại kho dữ liệu tin tuyển dụng của đội được thu thập tự động từ nền tảng TopCV (chưa có văn bản xin phép chính thức từ đơn vị chủ quản), tuy nhiên toàn bộ dữ liệu chỉ được sử dụng cho mục đích học tập và nghiên cứu học thuật trong khuôn khổ cuộc thi, không dùng để thương mại hóa hay phát tán lại nguyên văn tin đăng.
   - *Xin ý kiến anh:* Ở góc độ Kiểm soát nội bộ và quản trị rủi ro tuân thủ, việc sử dụng dữ liệu này trong phạm vi học tập/nghiên cứu như hiện tại có ổn không? Đội có nên áp dụng thêm các biện pháp kỹ thuật tác động lên dữ liệu (ví dụ: ẩn danh hóa tên doanh nghiệp/thông tin định danh, chỉ lưu trữ các đặc trưng kỹ năng trích xuất và thống kê tổng hợp thay vì hiển thị nguyên văn JD...) để vừa giải quyết bài toán bản quyền vừa bảo toàn bản chất dữ liệu thật hay không? *(Đội vẫn ưu tiên giữ nguyên tính chân thực của dữ liệu thật nếu các biện pháp xử lý làm sai lệch quá nhiều bản chất dữ liệu).*

---

## 6. Phụ lục: Mẫu Email Gửi Mentor

> **Người nhận:** `nmtruong@ppj-international.com`  
> **Tiêu đề:** `[AISC'26 - Đội LUSTRA] Giới thiệu đội thi và xin lịch trao đổi Mentoring đề tài GEM`
>
> Kính gửi anh Nguyễn Minh Trường,
>
> Em là **Lê Vĩnh Thái**, sinh viên Khoa Hệ thống Thông tin – Trường ĐH Công nghệ Thông tin (UIT, ĐHQG-HCM), đại diện **đội LUSTRA** tham dự Vòng Chung kết cuộc thi **AISC'26** (Hội đồng 2 – *Data-Driven Business*, lịch thi ngày 17/12/2026).
>
> Qua thông báo từ Ban Tổ chức, đội em rất vinh dự khi được anh đồng hành và cố vấn cho đề tài **"GEM – Nền tảng AI định hướng và khớp nối năng lực Đồ án CNTT với xu hướng tuyển dụng"**.
>
> Để anh có thể nắm nhanh hiện trạng dự án trước buổi trao đổi, em xin phép gửi đính kèm:
> 1. **Bản mô tả chi tiết đề tài GEM** (tóm tắt bài toán thực tiễn, dữ liệu thực nghiệm, hiện trạng sản phẩm demo và 6 vấn đề trọng tâm đội rất mong nhận được góp ý từ anh).
> 2. **Slide thuyết trình Vòng 2** của đội.
>
> Đội em rất mong có thể sắp xếp một buổi trao đổi (online hoặc trực tiếp tùy theo sự thuận tiện của anh) trong khoảng **[điền 2–3 khung giờ đội rảnh trong 2–3 ngày tới, VD: tối Thứ Bảy 06/12 hoặc Chủ Nhật 07/12 / chiều Thứ Hai 08/12]** để lắng nghe những góp ý quý báu từ anh và sớm hoàn thiện sản phẩm trước ngày thi 17/12.
>
> Nếu có thông tin nào cần trao đổi nhanh, anh có thể liên hệ em qua email này hoặc số điện thoại **0768411768**.
>
> Đội LUSTRA xin chân thành cảm ơn anh và rất mong sớm nhận được phản hồi từ anh!
>
> Trân trọng,  
> **Lê Vĩnh Thái**  
> Nhóm trưởng đội LUSTRA – AISC'26  
> SĐT: 0768411768 | Email: 23521417@gm.uit.edu.vn
