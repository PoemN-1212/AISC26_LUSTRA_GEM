# BÁO CÁO 3 — CHI TIẾT PIPELINE 4 GIAI ĐOẠN & LUỒNG DỮ LIỆU END-TO-END (GEM v4.0)

> [!NOTE]
> **Mục đích tài liệu:** Giúp bạn nhìn thấu **"đường đi của từng mảnh dữ liệu"** bên trong GEM v4.0 — từ lúc 1 tin tuyển dụng TopCV hay 1 repo GitHub còn là trang web thô, đi qua từng file Python, lưu vào từng bảng PostgreSQL / Qdrant nào, cho tới lúc sinh viên gõ 1 câu hỏi trên trình duyệt và nhận được báo cáo Blueprint kèm điểm `R_market` và lộ trình tối ưu PC-SKP.

![Sơ đồ Pipeline Ngang GEM v4.0](../GEM_Pipeline_v4_Horizontal.png)

---

## TỔNG QUAN KIẾN TRÚC 2 LUỒNG TÁCH BIỆT

Toàn bộ hệ thống GEM v4.0 được tách rành mạch thành **2 luồng vận hành độc lập** để bảo đảm Web App chạy cực nhanh và nhẹ khi demo trực tiếp:

1. **LUỒNG OFFLINE (Giai đoạn 1 → 2 → 3 — Data & Hybrid Indexing Pipeline):**
   - Chạy định kỳ theo lịch (hoặc khi cần cập nhật kho dữ liệu mới) thông qua **Apache Airflow** (đặt ở Docker profile riêng `--profile pipeline`).
   - Nhiệm vụ: Thu thập dữ liệu thật → Làm sạch → Trích xuất & Kiểm định 6 lớp → Chuẩn hóa 4 tầng → Lập chỉ mục **PostgreSQL 15**, **Qdrant Full Hybrid**, và tạo sẵn các **bảng tính tiền xử lý** (`RD-IDF`, ma trận `PPMI`, cache Ontology `BGE-M3`).
2. **LUỒNG ONLINE REAL-TIME (Giai đoạn 4 — Diagnostic & Co-Pilot Serving Pipeline):**
   - Chạy liên tục qua **FastAPI (`uvicorn`)** chỉ cần 2 container siêu nhẹ là **`gem_postgres` + `gem_qdrant`** (`< 1.3 GB RAM`) + **Ollama Local** (`bge-m3`, `qwen2.5:7b`) + **ONNX Reranker** trên CPU.
   - Nhiệm vụ: Tiếp nhận ý tưởng đồ án của sinh viên → Truy xuất lai Hybrid + Reranker + CRAG → Tính điểm tất định `R_market` → Giải tối ưu `Exact PC-SKP` → Trả JSON Blueprint + Hội thoại Lustra Co-Pilot về trình duyệt.

---

## PHẦN 1 — CHI TIẾT LUỒNG OFFLINE (GIAI ĐOẠN 1 → 2 → 3)

### Giai đoạn 1 — Thu thập & Tiền xử lý (`Data Ingestion & Cleaning`)

| Bước | Module mã nguồn | Đầu vào (Input) | Cơ chế xử lý chi tiết | Đầu ra (Output) & Lưu trữ |
|---:|---|---|---|---|
| **1.1** | [topcv.py](../../pipeline/src/gem_pipeline/ingestion/topcv.py) | Trang tuyển dụng IT TopCV Việt Nam | Cào metadata (tiêu đề, công ty, lương min/max, địa điểm, ngày đăng) và toàn văn mô tả công việc (`full_content`). Chống trùng URL bằng ràng buộc `UNIQUE(url)`. | Bảng PostgreSQL **`raw_job_postings`** |
| **1.2** | [github.py](../../pipeline/src/gem_pipeline/ingestion/github.py) | GitHub API (đồ án CNTT sinh viên) | Lấy `repo_url`, `repo_name`, `author`, `description`, toàn văn `readme_content`, `language`, `stars`, mốc thời gian tạo/cập nhật. | Bảng PostgreSQL **`raw_github_projects`** |
| **1.3** | [job_cleaner.py](../../pipeline/src/gem_pipeline/cleaning/job_cleaner.py)<br/>[run_cleaning.py](../../scripts/run_cleaning.py) | `raw_job_postings` | 1. Chuẩn hóa **Unicode NFC** (tránh lỗi tiếng Việt tổ hợp vs dựng sẵn).<br/>2. Xóa thẻ HTML, icon rác, SĐT, email, link ứng tuyển (`Strip Contact`).<br/>3. Tính **SHA-256 `content_hash`** để loại sạch các JD đăng lại trùng nội dung (`Hash Dedup`).<br/>4. Tách `posted_year`, `posted_month` phục vụ biểu đồ xu hướng động lượng kỹ năng (MoM). | Bảng PostgreSQL **`cleaned_job_postings`** (`1.732` JD sạch, trong đó `1.017` JD có mức lương thật) |
| **1.4** | [project_cleaner.py](../../pipeline/src/gem_pipeline/cleaning/project_cleaner.py) | `raw_github_projects` | Làm sạch Markdown badge/HTML ảnh trong `README.md`, ghép `repo_name + description + language + readme` thành `combined_clean_text`, tính `content_hash` khử trùng lặp. | Bảng PostgreSQL **`cleaned_github_projects`** (`529` đồ án sạch) |

---

### Giai đoạn 2 — Rẽ 2 Nhánh Song Song: Lập chỉ mục Hybrid (Qdrant) & Trích xuất Kỹ năng Sạch (PostgreSQL)

Ngay sau khi dữ liệu sạch nằm trong `cleaned_job_postings` (`1.732`) và `cleaned_github_projects` (`529`), dữ liệu được đưa đồng thời vào **2 nhánh song song**:

#### Nhánh 2A — Lập chỉ mục Vector Lai (`Qdrant Full Hybrid Indexing`)
- **File mã nguồn:** [upgrade_qdrant_hybrid.py](../../scripts/upgrade_qdrant_hybrid.py), [hybrid_retrieval.py](../../pipeline/src/gem_pipeline/vector_store/hybrid_retrieval.py), [qdrant_service.py](../../pipeline/src/gem_pipeline/vector_store/qdrant_service.py)
- **Luồng biến đổi từng bản ghi:**
  1. Văn bản sạch đi qua mô hình **`BAAI/bge-m3`** (Ollama cục bộ) → sinh ra **Dense Vector 1.024 chiều** chuẩn hóa L2 (hiểu ngữ nghĩa đa ngữ Việt–Anh).
  2. Song song đó, văn bản sạch đi qua **`TechAwareSparseEncoder`** → tách từ bảo toàn ký tự kỹ thuật (`C#`, `C++`, `.NET`, `k8s`, `gRPC`, `dbt`, `OLAP`), tính trọng số *Sublinear TF* có thưởng `1.25×` cho từ ngắn CNTT, băm `CRC32 mod 2^20` → sinh ra **Sparse Vector** (Qdrant tự gắn `Modifier.IDF` toàn kho).
  3. Cả 2 vector (`dense` + `sparse`) cùng payload (`title`, `company`, `role`, `domain`, `skills`, `content_snippet`, `repo_url`...) được lưu vào **2 Qdrant Hybrid Collections**:
     - **`market_jds`**: `1.732` điểm vector (đã xuất snapshot `data/qdrant_snapshots/market_jds.snapshot`, 22.8 MB).
     - **`student_projects`**: `529` điểm vector (đã xuất snapshot `data/qdrant_snapshots/student_projects.snapshot`, 7.8 MB).

#### Nhánh 2B — Trích xuất LLM → Kiểm định 6 Lớp → Chuẩn hóa 4 Tầng → PostgreSQL
- **Bước 2B.1 — `LLM Extractor`** ([extractor.py](../../pipeline/src/gem_pipeline/extraction/extractor.py), [run_batch_extraction.py](../../scripts/run_batch_extraction.py)):
  - Gọi **`Qwen2.5-7B`** (chạy cục bộ qua Ollama CUDA) với Guideline Prompt bắt buộc xuất JSON gồm 4 trường cho từng kỹ năng: `{skill, evidence, type, context}`.
- **Bước 2B.2 — `6-Layer Deterministic Verifier`** ([verifier.py](../../pipeline/src/gem_pipeline/extraction/verifier.py)):
  - Mỗi ứng viên đi tuần tự qua 6 cửa: `L1 Evidence Grounding` → `L2 Boundary Cleaning` → `L3 Type Guard` → `L4 Negative Rules` → `L5 Dedup & Splitting` → `L6 Context & Negation Guard`.
  - Gắn nhãn `verifier_status = 'ACCEPT'` hoặc `'REJECT'` (kèm `rejection_reason` rõ ràng để kiểm toán). Tỷ lệ ảo giác & vi phạm sau lọc = **`0.00%`**.
- **Bước 2B.3 — `4-Tier Hybrid Normalizer`** ([normalizer.py](../../pipeline/src/gem_pipeline/normalization/normalizer.py), [ontology_linker.py](../../pipeline/src/gem_pipeline/normalization/ontology_linker.py)):
  - Đi qua `T1 Exact Alias` → `T2 Version Strip` → `T3 RAG Ontology Linking` (`BGE-M3` so với 98 khái niệm chuẩn trong `data/cache/canonical_ontology_bge_m3.npz` + `Qwen2.5-7B` phân giải vùng biên `[0.74, 0.91)`, cache vào `ontology_links_cache.json`) → `T4 CamelCase-Safe Fallback`.
- **Bước 2B.4 — Lưu trữ vào PostgreSQL 15:**
  - Ghi vào bảng **`extracted_skills`** (`31.982` thực thể `ACCEPT` kèm `source_type` `'job'/'project'`, `doc_id`, `evidence`, `skill`, `type`, `context`, `posted_year/month`), tạo 3 chỉ mục B-Tree (`idx_skills_source`, `idx_skills_name`, `idx_skills_year_month`) để truy vấn tức thì.

---

### Giai đoạn 3 — Hệ quy chiếu Thị trường & Ma trận Hiệp đồng (`Market Intelligence`)

Từ bảng `extracted_skills` + `cleaned_job_postings` + `cleaned_github_projects` trong PostgreSQL:
1. **Phân tầng Nghề nghiệp 2 Cấp (`Role Taxonomy` — [role_taxonomy.py](../../pipeline/src/gem_pipeline/market/role_taxonomy.py)):**
   - Gán nhãn tự động từng JD vào **`13` Lĩnh vực lớn (Domains)** → **`37` Vị trí chuyên môn có dữ liệu** (`40` vị trí định nghĩa).
2. **Xây dựng Hồ sơ Kỹ năng theo Vị trí (`Role-Skill Profiler` — [role_profiler.py](../../pipeline/src/gem_pipeline/market/role_profiler.py)):**
   - Với mỗi vị trí $r$, tính **`Distinct-JD Demand`** (mỗi JD tính tối đa 1 lần cho mỗi kỹ năng), phân nhóm **`Core Must-Have Skills`** và **`Career Booster Skills`**, đồng thời tính trọng số đặc thù nghề **`RD-IDF`** trên toàn bộ $N_{\text{roles}} = 37$ vị trí.
3. **Tính Ma trận Hiệp đồng Thực nghiệm (`PPMI Matrix` — [optimizer.py](../../pipeline/src/gem_pipeline/recommendation/optimizer.py)):**
   - Quét toàn bộ các cặp kỹ năng cùng xuất hiện trong từng JD của `1.732` JD TopCV → sinh ma trận **`5.443` cặp công nghệ** có $\text{PPMI} > 0$, lưu cứng vào `data/cache/skill_ppmi_matrix.json` để tra cứu $O(1)$ lúc phục vụ trực tuyến.

---

### Bảng Tổng kết 5 Bảng PostgreSQL & Kho Cache Đĩa của GEM v4.0

| Lớp lưu trữ | Tên thực thể / File | Quy mô / Nội dung | Thời điểm dùng |
|---|---|---|---|
| **PostgreSQL 15** | `raw_job_postings` & `raw_github_projects` | Dữ liệu thô gốc từ TopCV & GitHub | GĐ 1 (Offline) |
| **PostgreSQL 15** | `cleaned_job_postings` | `1.732` JD sạch (`1.017` có lương, `posted_year/month`) | GĐ 2, 3, 4 (Market Charts) |
| **PostgreSQL 15** | `cleaned_github_projects` | `529` đồ án GitHub sạch | GĐ 2, 3, 4 (Supply vs Demand) |
| **PostgreSQL 15** | `extracted_skills` | `31.982` kỹ năng `ACCEPT` (qua Verifier 6L + Norm 4T) | GĐ 3, 4 (`Role Profiler`, `PPMI`) |
| **Qdrant Hybrid** | `market_jds` & `student_projects` | `1.732` + `529` điểm (`Dense 1024d` + `Sparse IDF`) | GĐ 4 (Truy xuất + `S_semantic`) |
| **Disk Cache $O(1)$** | `data/cache/skill_ppmi_matrix.json` | `5.443` cặp công nghệ hiệp đồng TopCV | GĐ 4 (`Exact PC-SKP`) |
| **Disk Cache $O(1)$** | `data/cache/canonical_ontology_bge_m3.npz` & `ontology_links_cache.json` | Ma trận `98×1024` kỹ năng chuẩn + cache ánh xạ OOD | GĐ 2 & GĐ 4 (`Normalizer 4T`) |
| **Model Cục bộ** | `data/cache/fastembed_reranker/` | ONNX INT8 `BAAI/bge-reranker-v2-m3-int8` (`~570 MB`) | GĐ 4 (Tái xếp hạng Top-20→5) |

---

## PHẦN 2 — CHI TIẾT LUỒNG ONLINE REAL-TIME (GIAI ĐOẠN 4)

Sơ đồ tuần tự dưới đây mô tả chính xác mọi bước diễn ra khi sinh viên gõ một ý tưởng đồ án (hoặc bấm nút Demo 1-Click) trên Web App **`http://127.0.0.1:8000/`**:

```mermaid
sequenceDiagram
    autonumber
    actor SV as Sinh viên (Trình duyệt)
    participant FE as Frontend SPA (chat.js / blueprint.js)
    participant API as FastAPI (backend/app/main.py)
    participant CO as Consultant & ChatService
    participant LLM as Dual-Engine (Gemini / Qwen 7B)
    participant QD as Qdrant Hybrid + ONNX Reranker + CRAG
    participant PG as PostgreSQL (RoleProfiler + RD-IDF)
    participant OPT as SkillGap + Exact PC-SKP (PPMI)

    SV->>FE: Nhập ý tưởng, mục tiêu nghề & quỹ thời gian T
    FE->>API: POST /api/consultation/chat hoặc /blueprint
    API->>CO: Nhận session_id, trích xuất intent (role, time_months, tech)
    CO->>LLM: Phân tích nghiệp vụ (IdeaAnalyzer: Domain, Pillars, Stack)
    LLM-->>CO: JSON phân tích nghiệp vụ + danh sách kỹ năng hiện có

    par Thực thi song song (ThreadPool / Parallel)
        CO->>QD: Nhúng BGE-M3 + Sparse -> RRF (Top-20) -> ONNX Rerank (Top-5)
        QD->>QD: Kiểm tra CRAG Gate (0.44 / 0.50)
        alt Nếu AMBIGUOUS (0.44 - 0.50)
            QD->>QD: Mở rộng truy vấn bằng RD-IDF ngành -> Truy xuất Vòng 2
        end
        QD-->>CO: Top-5 JD + Top-3 Đồ án GitHub + dense_cosine + CRAG status
    and
        CO->>PG: Lấy Role Profile (Core, Boosters, % Distinct-JD, RD-IDF)
        PG-->>CO: Hồ sơ kỹ năng chuẩn hóa cho vị trí mục tiêu
    end

    CO->>OPT: Đưa (Kỹ năng hiện có, Role Profile, Top-5 JD Cosine, T tháng)
    OPT->>OPT: Tính S_sem (DCG + Quantiles [0.27, 0.72])
    OPT->>OPT: Giải Exact Bitmask PC-SKP (B(T)=6+10T, DAG, λ1=0.50, λ2=0.04) trong ~6ms
    OPT->>OPT: Tính C_baseline, C_potential & R_market = round(0.47·S_sem + 0.53·C_pot)
    OPT-->>CO: Skill Gap Report + Ma trận 3 trạng thái + Action Items + Bằng chứng Git

    CO->>LLM: Sinh phản hồi Lustra Co-Pilot tự nhiên (có Deterministic Fallback nếu offline)
    LLM-->>CO: Markdown tư vấn + 2-3 câu hỏi gợi mở
    CO-->>API: JSON hoàn chỉnh (reply + blueprint + readiness_metrics + matched_jds)
    API-->>FE: HTTP 200 (SafeJSONResponse, chống NaN/Inf)
    FE->>SV: Chạy hiệu ứng vòng điểm + Formula Audit Strip + CRAG/PC-SKP + Simulator động
```

### Giải thích từng bước xử lý trên Backend & Frontend ở Giai đoạn 4

1. **Tiếp nhận & Duy trì Trạng thái Hội thoại ([chat_service.py](../../pipeline/src/gem_pipeline/recommendation/chat_service.py)):**
   - Phát hiện tự động ý định của người dùng qua các lượt chat: đổi mục tiêu nghề nghiệp (vd: *Backend → Data Engineer*), thay đổi quỹ thời gian (*"Tôi chỉ còn 1 tháng"* → kích hoạt tính lại PC-SKP tức thì mà không làm mất lịch sử), hỏi giải thích điểm `R_market`, hoặc hỏi về 1 công nghệ cụ thể.
2. **Phân tích Nghiệp vụ ([idea_analyzer.py](../../pipeline/src/gem_pipeline/recommendation/idea_analyzer.py)):**
   - Gọi Dual-Engine LLM ([client.py](../../pipeline/src/gem_pipeline/llm/client.py)) tách bài toán của sinh viên thành: `domain`, `problem_statement`, `technical_pillars`, `detected_skills` và 2–3 vị trí nghề nghiệp tiềm năng.
3. **Truy xuất Song song & Cổng CRAG ([consultant.py](../../pipeline/src/gem_pipeline/recommendation/consultant.py) + [hybrid_retrieval.py](../../pipeline/src/gem_pipeline/vector_store/hybrid_retrieval.py)):**
   - Tìm đồng thời **Top-5 JD TopCV** (trên `market_jds`) và **Top-3 Đồ án GitHub tham khảo** (trên `student_projects`).
   - Chạy qua **CRAG Gate (`0.44 / 0.50`)**: nếu `AMBIGUOUS` tự kích hoạt mở rộng vòng 2; nếu `LOW` tự đính kèm cảnh báo minh bạch.
4. **Chẩn đoán Skill Gap, Chấm điểm CRITIC & Tối ưu Exact PC-SKP ([skill_gap.py](../../pipeline/src/gem_pipeline/recommendation/skill_gap.py) + [optimizer.py](../../pipeline/src/gem_pipeline/recommendation/optimizer.py)):**
   - Chuẩn hóa toàn bộ kỹ năng đồ án đang có → đối chiếu với Hồ sơ TopCV của vị trí mục tiêu → chia danh sách kỹ năng thành **Ma trận 3 trạng thái**:
     - **Đã bao phủ (`Covered`):** Kỹ năng đồ án đã có.
     - **Cần bổ sung trọng tâm (`Actionable Gaps`):** Tập nghiệm tối ưu toàn cục $S^*$ do **Exact Bitmask PC-SKP** chọn ra trong đúng ngân sách $B(T) = 6 + 10 \cdot T$ giờ (`0%` vượt ngân sách, `0%` vi phạm tiên quyết, tránh trùng nhóm, ưu tiên cặp hiệp đồng PPMI). Mỗi kỹ năng kèm sẵn **Lý do kỹ thuật**, **Hành động triển khai**, và **Bằng chứng nộp Git** (`Dockerfile`, `docker-compose.yml`, `pytest`, `.github/workflows/ci.yml`).
     - **Tạm hoãn chống Over-engineering (`Deferred / Overkill`):** Các kỹ năng nặng vượt quỹ giờ $T$ tháng, thiếu điều kiện tiên quyết, hoặc trùng nhóm chức năng — ghi rõ nguyên nhân từng thẻ.
   - Tính điểm `R_market = round(0.47 * S_semantic + 0.53 * C_potential)` và đóng gói `Formula Audit Strip`.
5. **Sinh Kiến trúc 3 Lớp, Lộ trình Sprint & Gói Khởi động ([blueprint.py](../../pipeline/src/gem_pipeline/recommendation/blueprint.py), [roadmap.py](../../pipeline/src/gem_pipeline/recommendation/roadmap.py), [export.js](../../frontend/static/js/export.js)):**
   - Sắp xếp công nghệ vào 3 lớp (*Lớp 1 Core Foundation*, *Lớp 2 Career Boosters*, *Lớp 3 Personal Extension*) và phân bổ vào các Sprint tuần/tháng.
   - Cho phép sinh viên **bật/tắt thử nghiệm từng kỹ năng ngay trên giao diện** (Simulator tính lại `R_market` trực tiếp theo đúng `0.47 / 0.53` không cần gọi lại server) và **xuất Báo cáo PDF chuẩn in A4** hoặc tải **Gói Khởi động Đồ án (`README.md`, `docker-compose.yml`, cấu trúc thư mục)**.

---

## PHẦN 3 — HAI VÍ DỤ TRUY VẾT DỮ LIỆU SỐNG (TỪ ĐẦU TỚI CUỐI)

### Ví dụ 1 — Truy vết 1 Tin tuyển dụng TopCV đi qua Luồng Offline (GĐ 1 → GĐ 3)
1. **Đầu vào thô (`raw_job_postings`):** JD *"Tuyển Data Engineer (Python, SQL, Airflow)"*, có đoạn *"Yêu cầu: Thành thạo Python 3.11, Postgres Database, Apache Airflow. Không yêu cầu kinh nghiệm Scala. Quyền lợi: Lương tháng 13, gửi CV qua Facebook."*
2. **Qua GĐ 1 (`job_cleaner.py`):** Chuẩn hóa Unicode NFC, cắt link ứng tuyển, tính SHA-256 kiểm tra không trùng → lưu vào **`cleaned_job_postings`** (kèm `salary_min/max`, `posted_year/month`).
3. **Qua Nhánh 2A (Qdrant):** Nhúng `BGE-M3` (1024d) + `TechAwareSparseEncoder` (giữ token `python`, `sql`, `airflow`, `postgres`) → nạp thành 1 điểm trong **`market_jds`**.
4. **Qua Nhánh 2B (`Extractor` → `Verifier 6L` → `Normalizer 4T`):**
   - `Qwen2.5-7B` rút ra 6 ứng viên: `Thành thạo Python 3.11`, `Postgres Database`, `Apache Airflow`, `Scala`, `Lương tháng 13`, `Facebook`.
   - **`Verifier 6L`:**
     - `Thành thạo Python 3.11` → L2 gọt chữ *"Thành thạo"* thành `Python 3.11` (`ACCEPT`).
     - `Postgres Database`, `Apache Airflow` → qua sạch 6 lớp (`ACCEPT`).
     - `Scala` → **L6 chặn** vì dính cụm phủ định *"Không yêu cầu kinh nghiệm"* (`REJECT`).
     - `Lương tháng 13`, `Facebook` → **L4 & L6 chặn** vì nằm trong mục *Quyền lợi / Ứng tuyển* (`REJECT`).
   - **`Normalizer 4T`:**
     - `Python 3.11` → T2 cắt version thành **`Python`**.
     - `Postgres Database` → trượt T1/T2 → T3 RAG (`BGE-M3` `s1 = 0.837` + `Qwen2.5-7B`) → gộp về **`PostgreSQL`**.
     - `Apache Airflow` → T1 khớp chuẩn **`Apache Airflow`**.
   - Lưu 3 bản ghi `ACCEPT` sạch tuyệt đối vào **`extracted_skills`**.
5. **Qua GĐ 3 (`Role Profiler` & `PPMI`):** JD được gán vào nhóm `Data Science → Data Engineer`; đóng góp `+1` phiếu `Distinct-JD` cho `Python`, `PostgreSQL`, `Apache Airflow` và tăng tần suất đồng xuất hiện cho các cặp `(Python, Apache Airflow)`, `(PostgreSQL, Apache Airflow)` trong ma trận **`PPMI`**.

### Ví dụ 2 — Truy vết 1 Truy vấn Sinh viên đi qua Luồng Online (GĐ 4 — Đã kiểm thử Live)
- **Đầu vào từ sinh viên:** *"Xây dựng hệ thống OLAP phân tích giao dịch và phát hiện gian lận ngân hàng dùng Python, SQL, PostgreSQL, Docker"* · Vị trí: **`Data Engineer`** · Quỹ thời gian: **`3 tháng`** ($B(3) = 6 + 10 \times 3 = \mathbf{36\text{h}}$).
- **Bước 1 (`IdeaAnalyzer`):** Nhận diện `domain = FinTech / Big Data OLAP`, kỹ năng đã có `S_cur = {Python, SQL, PostgreSQL, Docker}`.
- **Bước 2 (`Qdrant Hybrid + Reranker + CRAG`):** Trả Top-5 JD `Data Engineer` khớp sâu, `CRAG = HIGH` (dùng thẳng không cần vòng 2), tính trọng số DCG trên `dense_cosine` → chuẩn hóa phân vị `[0.27, 0.72]` ra $S_{\text{semantic}}$.
- **Bước 3 (`Exact PC-SKP` giải trong `6.346 ms`):** Trong quỹ `36/36h`, chọn chính xác `2` kỹ năng nâng cấp có tổng `RD-IDF` + `Demand` + `PPMI` cao nhất mà không vi phạm tiên quyết (`0` vi phạm), không trùng nhóm với `PostgreSQL` (`0` trùng), tự động đẩy `1` kỹ năng quá quỹ giờ sang cột *Tạm hoãn*.
- **Bước 4 (`CRITIC R_market`):** Tính tất định $R_{\text{market}} = \text{round}(0.47 \cdot S_{\text{sem}} + 0.53 \cdot C_{\text{pot}}) = \mathbf{79/100}$ → trả HTTP 200 trong `~20s` (gồm cả lời giải thích tự nhiên của Lustra Co-Pilot) và hiển thị đồng bộ trên màn hình!

---

## PHẦN 4 — KIẾN TRÚC HẠ TẦNG & CƠ CHẾ CHỐNG SẬP KHI DEMO CHUNG KẾT

1. **Tách Profile Docker chống tràn RAM (`infra/docker-compose.yml`):**
   - Chế độ mặc định (`docker compose up -d`) **chỉ bật 2 container cốt lõi**: `gem_postgres` (`512 MB`) + `gem_qdrant` (`768 MB`) → tổng `< 1.3 GB RAM`, máy chạy êm ru.
   - `airflow-webserver`, `airflow-scheduler`, `flaresolverr` được tách sang `profiles: ["pipeline"]`, chỉ bật khi cần cào dữ liệu mới.
2. **Động cơ AI 3 Tầng Dự phòng (`3-Layer Fault Tolerance` — [client.py](../../pipeline/src/gem_pipeline/llm/client.py), [chat_service.py](../../pipeline/src/gem_pipeline/recommendation/chat_service.py)):**
   - **Tầng 1 (Ưu tiên tốc độ):** Cloud `Gemini Flash` (khi phòng thi có Wi-Fi tốt).
   - **Tầng 2 (Mất mạng / hết quota — Circuit Breaker 60s):** Tự động chuyển sang **`Ollama Qwen2.5-7B`** chạy cục bộ trên GPU RTX 3050 (`D:\ollama_models`), `BGE-M3` và `ONNX Reranker` vốn **100% cục bộ không cần Internet**!
   - **Tầng 3 (Dự phòng cuối cùng):** Nếu cả Cloud lẫn Local LLM gặp sự cố, `chat_service.py` có **Deterministic Blueprint Fallback** tự tổng hợp câu trả lời rõ ràng từ số liệu thật của Blueprint → **giao diện cam kết không bao giờ bị treo hay trắng khung chat trong suốt giờ thi!**
3. **Frontend 100% Offline-Ready:** `Chart.js` đặt cục bộ trong `frontend/static/vendor/`, không lệ thuộc CDN ngoài, có middleware chống cache cũ và stylesheet `@media print` xuất PDF A4 sạch sẽ.
