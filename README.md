# 💎 GEM (LUSTRA_GEM) — v4.0
### Nền tảng AI Định hướng và Khớp nối Năng lực Đồ án CNTT với Xu hướng Tuyển dụng
#### *Chung kết AISC'26 (Advanced Information Systems Contest) · Hội đồng Data-Driven Business · Khoa Hệ thống Thông tin — UIT (ĐHQG-HCM)*

<p align="center">
  <img src="docs/GEM_Pipeline_v4_Horizontal.png" alt="GEM v4.0 End-to-End Pipeline Architecture" width="960" />
</p>

<p align="center">
  <b>Hệ thống Chẩn đoán Độ vênh Kỹ năng (Skill Gap) & Tối ưu Lộ trình Đồ án Thực nghiệm (Shift-Left · Zero Pay-to-Play · Zero Magic Numbers)</b><br />
  <i>Đội LUSTRA · Trường Đại học Công nghệ Thông tin — ĐHQG-HCM</i>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/AISC'26-Finals%20v4.0-1D4ED8?style=for-the-badge" alt="AISC 2026" />
  <img src="https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/PostgreSQL-15-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/Qdrant-Full%20Hybrid-DC2626?style=for-the-badge&logo=qdrant&logoColor=white" alt="Qdrant Hybrid" />
  <img src="https://img.shields.io/badge/BGE--M3-Dense%20%2B%20Sparse%20%2B%20Reranker-059669?style=for-the-badge" alt="BGE-M3" />
  <img src="https://img.shields.io/badge/Local%20LLM-Qwen2.5%207B-FF6F00?style=for-the-badge" alt="Qwen 2.5 7B" />
  <img src="https://img.shields.io/badge/Cloud%20LLM-Gemini%20Flash-4285F4?style=for-the-badge&logo=google&logoColor=white" alt="Gemini" />
  <img src="https://img.shields.io/badge/FastAPI-Lustra%20Co--Pilot-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
</p>

---

## 📌 Mục lục

1. [Bối cảnh Thực tiễn, Triết lý Shift-Left & Zero Pay-to-Play](#-1-bối-cảnh-thực-tiễn-triết-lý-shift-left--zero-pay-to-play)
2. [Kho Dữ liệu Thực nghiệm & Taxonomy 2 Cấp](#-2-kho-dữ-liệu-thực-nghiệm--taxonomy-2-cấp)
3. [Kiến trúc Hệ thống 4 Giai đoạn (GEM v4.0)](#-3-kiến-trúc-hệ-thống-4-giai-đoạn-gem-v40)
4. [Minh bạch Khoa học — Hiệu chuẩn Thống kê 9/9 Tham số](#-4-minh-bạch-khoa-học--hiệu-chuẩn-thống-kê-99-tham-số)
5. [Kết quả Thực nghiệm Đối sánh Toàn diện (E1 → E6)](#-5-kết-quả-thực-nghiệm-đối-sánh-toàn-diện-e1--e6)
6. [Nền tảng Web App & Giao diện Lustra Co-Pilot](#-6-nền-tảng-web-app--giao-diện-lustra-co-pilot)
7. [Cấu trúc Kho mã nguồn](#-7-cấu-trúc-kho-mã-nguồn)
8. [Hướng dẫn Cài đặt, Khởi chạy & Tái chạy Benchmark](#-8-hướng-dẫn-cài-đặt-khởi-chạy--tái-chạy-benchmark)
9. [Hướng Phát triển Tương lai (Future Roadmap)](#-9-hướng-phát-triển-tương-lai-future-roadmap)
10. [Đội ngũ Tác giả (Đội LUSTRA — UIT)](#-10-đội-ngũ-tác-giả-đội-lustra--uit)

---

## 🎯 1. Bối cảnh Thực tiễn, Triết lý Shift-Left & Zero Pay-to-Play

### 1.1. Nghịch lý Thị trường & Nỗi đau 3 bên
- **Thị trường thiếu hụt lớn nhưng ứng viên khó đạt chuẩn:** Theo *TopDev*, Việt Nam thiếu hụt `150.000–220.000` nhân sự IT/năm, nhưng chỉ `~30%` sinh viên CNTT mới ra trường đáp ứng chuẩn thực chiến. Theo *WEF (2025–2030)*, `63%` doanh nghiệp toàn cầu coi **thiếu hụt kỹ năng (Skill Gap)** là rào cản số 1 cho chuyển đổi số.
- **Siết chi phí đào tạo lại (*onboarding*):** Doanh nghiệp cắt giảm ngân sách đào tạo từ đầu, ưu tiên ứng viên **Job-Ready** có bằng chứng dự án thật.
- **Đứt gãy từ khâu làm đồ án:** Sinh viên thường chọn công nghệ theo cảm tính, dùng stack cũ hoặc sa vào *over-engineering* (nhồi nhét Microservices, Kafka, Kubernetes cho đồ án 1–3 tháng), dẫn đến đồ án điểm cao nhưng không dùng được khi ứng tuyển.

### 1.2. Đột phá Tư duy: Shift-Left Career Alignment
Thay vì đợi làm xong đồ án rồi mới đem CV đi đối chiếu JD (*học → làm đồ án → rải CV → phát hiện thiếu kỹ năng*), **GEM kéo việc đối chiếu thị trường về ngay từ Ngày 0 (Day 0)** khi sinh viên vừa hình thành ý tưởng:
- **Sinh viên:** Nhận chẩn đoán độ vênh kỹ năng định lượng, lộ trình 3 lớp chống quá tải theo quỹ giờ thực tế và danh sách **Bằng chứng nộp Git** (`Dockerfile`, `docker-compose.yml`, Test Suite, CI workflow).
- **Doanh nghiệp:** Hưởng lợi từ nguồn ứng viên *Job-Ready* sát chuẩn công nghiệp hơn, giảm chi phí sàng lọc và đào tạo lại.
- **Nhà trường:** Có bức tranh đo lường trực tiếp **Độ lệch Cung – Cầu** giữa đồ án sinh viên và nhu cầu tuyển dụng thực tế.

### 1.3. Cam kết Khách quan Khoa học: Zero Pay-to-Play
Mọi xếp hạng kỹ năng, trọng số và điểm thực chiến trong GEM được tính toán **100% tất định từ dữ liệu tuyển dụng thực nghiệm** — tuyệt đối không thiên vị công nghệ của bất kỳ doanh nghiệp trả phí nào.

---

## 📊 2. Kho Dữ liệu Thực nghiệm & Taxonomy 2 Cấp

| Hạng mục Dữ liệu | Quy mô Hiện tại | Vai trò trong Hệ thống |
|---|---|---|
| **Tin tuyển dụng TopCV sạch** | **`1.732` JDs** (`1.017` có mức lương công khai) | Nguồn *Cầu (Demand)*: xây hồ sơ kỹ năng theo vị trí, tính `RD-IDF`, `PPMI` và phân tích mức lương. |
| **Đồ án Sinh viên GitHub** | **`529` Repositories** (README + Metadata) | Nguồn *Cung (Supply)*: đo độ lệch Cung–Cầu, làm kho tham khảo và dữ liệu chạy benchmark E4–E5. |
| **Kỹ năng đã Kiểm định (`ACCEPT`)** | **`31.982` thực thể** (`TECHNOLOGY` & `ABILITY`) | 100% qua bộ kiểm định 6 lớp (`0.00%` ảo giác, `0.00%` vi phạm ngữ cảnh). |
| **Hệ phân tầng Nghề nghiệp (Taxonomy)** | **`13` Lĩnh vực → `37` Vị trí có dữ liệu** (`40` vị trí định nghĩa) | Phân tách rõ kỹ năng *Core Must-Have* và *Career Boosters* cho từng vị trí chuyên môn. |
| **Ma trận Đồng xuất hiện (`PPMI`)** | **`5.443` cặp kỹ năng** (từ `1.732` JD TopCV) | Định lượng tính hiệp đồng công nghệ (vd: `Docker ↔ CI/CD`, `Python ↔ Airflow`) cho bộ tối ưu PC-SKP. |
| **Không gian Vector Qdrant Hybrid** | **`2.261` điểm vector** (`1.732` JD + `529` Repo) | Lưu đồng thời Dense (`BGE-M3` 1.024 chiều) + Tech-Aware Sparse IDF trong 2 snapshots khôi phục tức thì. |
| **Tập tham chiếu Golden Set** | **`280` văn bản** (`200` JD + `80` Repo · `3.187` nhãn) | Chuẩn đánh giá Ablation Study V1 → V6 (`benchmark_verifier_v6_ablation.json`). |

---

## 🏗️ 3. Kiến trúc Hệ thống 4 Giai đoạn (GEM v4.0)

1. **Giai đoạn 1 — Thu thập & Tiền xử lý (`Data Ingestion & Cleaning`):**
   - Thu thập tin tuyển dụng TopCV và đồ án GitHub; làm sạch Unicode NFC, loại bỏ thông tin liên hệ/nhiễu HTML, khử trùng lặp bằng Hash.
   - Điều phối cập nhật định kỳ bằng **Apache Airflow** (tách riêng bằng Docker Profile để bản Web Demo chỉ cần `PostgreSQL + Qdrant`, tiêu thụ `< 1.3 GB RAM`).

2. **Giai đoạn 2 — Trích xuất, Kiểm định 6 Lớp, Chuẩn hóa 4 Tầng & Lập chỉ mục Hybrid:**
   - **LLM Extractor:** Trích xuất `TECHNOLOGY` & `ABILITY` kèm nguyên văn trích dẫn (`evidence`) bằng `Qwen2.5-7B` cục bộ.
   - **6-Layer Deterministic Verifier (`verifier.py`):**
     - `L1 Evidence Grounding` (bắt buộc tồn tại nguyên văn 100% → triệt tiêu hoàn toàn ảo giác)
     - `L2 Boundary Cleaning` (cắt từ đệm, giữ cụm tối thiểu có nghĩa)
     - `L3 Taxonomy Type Guard` (chuẩn hóa 2 nhóm `TECHNOLOGY` / `ABILITY`)
     - `L4 Negative Rules` (loại chức danh, tên công ty, soft skills mơ hồ)
     - `L5 Deduplication & Splitting` (tách chuỗi gộp `/`, `,` và khử trùng lặp)
     - `L6 Context & Negation Guard` (chặn câu phủ định Việt–Anh như *"Không yêu cầu Kubernetes"* và rác trong mục Phúc lợi/Ứng tuyển).
   - **4-Tier Hybrid Normalizer (`normalizer.py` + `ontology_linker.py`):**
     - 3 tầng tất định (Exact Alias, Version Stripping, Format Normalization) + **Tầng 4 RAG Ontology Linking** dùng `BGE-M3` (truy xuất Top-5 trên tập 98 kỹ năng chuẩn) kết hợp `Qwen2.5-7B` phân giải biên (`0.74 ≤ Cosine < 0.91`), tự động gộp biến thể ngoài từ điển (*OOD*) hoặc cấp nhãn **`NEW_CONCEPT`** an toàn cho công nghệ mới (*LangGraph, DuckDB, vLLM, ClickHouse, dbt*).
   - **Qdrant Full Hybrid Indexing (`hybrid_retrieval.py`):** Lưu song song **Dense (`BGE-M3` 1.024d)** và **Tech-Aware Sparse IDF** (bảo toàn token CNTT đặc thù như `C#`, `C++`, `.NET`, `k8s`, `gRPC`, `dbt`, `OLAP`).

3. **Giai đoạn 3 — Hệ quy chiếu Thị trường & Ma trận Hiệp đồng (`role_profiler.py` + `optimizer.py`):**
   - Tính tần suất độc lập **Distinct-JD Demand** (chống *keyword stuffing*), trọng số phân biệt đặc thù nghề **RD-IDF (Role-Discriminative IDF)** và ma trận đồng xuất hiện **PPMI** (`5.443` cặp từ dữ liệu thật TopCV, cache $O(1)$).

4. **Giai đoạn 4 — Truy xuất Tự sửa lỗi CRAG, Chấm điểm Tất định & Tối ưu Exact PC-SKP:**
   - **Hybrid RRF + Cross-Encoder Reranker + CRAG Gate 3 mức (`hybrid_retrieval.py`):**
     - Hợp nhất Dense + Sparse bằng **Qdrant Native RRF ($k=60$)** lấy Top-20 → chấm lại chéo bằng **`BAAI/bge-reranker-v2-m3-int8`** (ONNX INT8 chạy offline trên CPU) chọn Top-5.
     - **CRAG Gate (Corrective RAG):** Phân loại theo ngưỡng hiệu chuẩn *Youden's J* (`0.44 / 0.50`): `HIGH` (dùng trực tiếp), `AMBIGUOUS` (tự động mở rộng truy vấn bằng RD-IDF ngành và truy xuất vòng 2), `LOW` (bật cảnh báo đề tài ngách, tuyệt đối không ép khớp JD rác).
   - **Bộ giải tối ưu Exact Bitmask Branch-and-Bound PC-SKP (`optimizer.py`):**
     - Nâng cấp từ 0/1 Knapsack độc lập lên **Precedence-Constrained Submodular Knapsack Problem (PC-SKP)**: tối đa hóa giá trị kỹ năng trong quỹ giờ $B(T) = 6 + 10 \cdot T$ (giờ), thỏa mãn **ràng buộc tiên quyết DAG** (vd: không gợi ý `Kubernetes` nếu chưa có `Docker`), **phạt trùng nhóm chức năng** ($\lambda_1 = 0.50$, tránh khuyên thêm `MySQL` khi đã có `PostgreSQL`) và **thưởng hiệp đồng PPMI** ($\lambda_2 = 0.04$). Giải tối ưu toàn cục 100% trong `~6 ms/đồ án`.
   - **Chấm điểm Thực chiến Tất định (`skill_gap.py`):**
     $$R_{\text{market}} = \operatorname{round}\!\bigl(0.47 \cdot S_{\text{semantic}} + 0.53 \cdot C_{\text{potential}}\bigr)$$
     Hoàn toàn tất định từ Cosine thật của Qdrant (trọng số thứ hạng DCG, chuẩn hóa phân vị $[0.27, 0.72]$) và độ phủ có trọng số TopCV — **phương sai giữa các lần chạy = `0.0000`**.

---

## 🔬 4. Minh bạch Khoa học — Hiệu chuẩn Thống kê 9/9 Tham số

Toàn bộ hằng số trong GEM v4.0 đều có căn cứ chuẩn mực hoặc được hiệu chuẩn trực tiếp trên dữ liệu thật (`scripts/run_statistical_calibration.py` → [data/gold/statistical_calibration_report.json](data/gold/statistical_calibration_report.json)):

| # | Tham số | Giá trị chốt v4.0 | Cơ sở Khoa học & Kiểm chứng |
|---:|---|---|---|
| 1 | RRF hằng số $k$ | `k = 60` | Chuẩn kinh điển SIGIR 2009 (*Cormack, Clarke & Buettcher*) |
| 2 | Trọng số thứ hạng $S_{\text{sem}}$ | $w_i = 1/\log_2(i+1)$ | Chuẩn IR **DCG Discount** (*Järvelin & Kekäläinen, TOIS 2002*) |
| 3 | Ngân sách giờ học $B(T)$ | `B(T) = 6 + 10·T` (`16h→66h`) | Mô hình giờ học tín chỉ đại học (ECTS / UIT) |
| 4 | Ngưỡng Normalizer Tầng 4 | `0.74 / 0.91` | Phân tách thực nghiệm phân bố Cosine OOD vs. Công nghệ mới |
| 5 | Biên chuẩn hóa $S_{\text{sem}}$ | `[0.27, 0.72]` | **Empirical Quantiles** (`P5` Out-of-Market → `P95` In-Domain + 60 Repos) |
| 6 | Ngưỡng CRAG Gate | `0.44 / 0.50` | Tối ưu hóa **Youden's J** trên 45 truy vấn (`J = 0.7667 / 0.8000`, Acc 3 mức `82.2%`) |
| 7 | Trọng số $R_{\text{market}}$ ($\alpha / \beta$) | **`0.47 / 0.53`** | **CRITIC Weighting** (*Diakoulaki et al., 1995*) trên 60 repo thật; Spearman $\rho \ge 0.971$ khi quét độ nhạy |
| 8 | Cân bằng RD-IDF / Demand ($w_1 / w_2$) | **`0.50 / 0.50`** | **Pareto Knee Point** trên 180 ca (`UtopiaDist = 0.2356` cực tiểu toàn cục) |
| 9 | Phạt trùng & Thưởng PPMI ($\lambda_1 / \lambda_2$) | **`0.50 / 0.04`** | **2D Grid Sweep** (`Redundancy` giảm `25.6% → 0.0%`, giữ `97.6%` RD-IDF gốc) |

---

## 📈 5. Kết quả Thực nghiệm Đối sánh Toàn diện (E1 → E6)

Mọi con số dưới đây đều trích nguyên văn từ các file JSON thực nghiệm trong `data/gold/`:

### E1a — Ablation Study Bộ Kiểm Định 6 Lớp (`280` docs Golden Set, `Qwen2.5-7B`)
*Nguồn: [data/gold/benchmark_verifier_v6_ablation.json](data/gold/benchmark_verifier_v6_ablation.json)*

| Cấu hình thử nghiệm | Strict F1 | Relaxed F1 | TECH Strict F1 | TECH Relaxed F1 | Lỗi ảo giác | Lỗi vi phạm |
|---|---:|---:|---:|---:|---:|---:|
| `0. Raw LLM (Qwen2.5-7B, no Verifier)` | 43.63% | 49.50% | 60.06% | 66.24% | 311 (6.42%) | 114 (2.35%) |
| `1. + L1 Evidence Grounding` | 46.31% | 51.37% | 61.47% | 66.53% | **0 (0.00%)** | 114 (2.46%) |
| `2. + L1–L2 (+ Boundary Trim)` | 46.35% | 51.41% | 61.47% | 66.53% | 0 (0.00%) | 114 (2.46%) |
| `3. + L1–L3 (+ Type Guard)` | 46.37% | 51.43% | 61.47% | 66.53% | 0 (0.00%) | 114 (2.46%) |
| `4. + L1–L4 (+ Negative Rules)` | 46.60% | 51.71% | 61.43% | 66.52% | 0 (0.00%) | 38 (0.83%) |
| `5. Verifier 5 Lớp (+ Dedup, GEM v1)` | 46.60% | 53.63% | 61.43% | 66.52% | 0 (0.00%) | 38 (0.89%) |
| `6. Verifier 6 Lớp (+ Context/Neg, GEM v2)` | 46.76% | **53.82%** | 61.49% | **66.58%** | 0 (0.00%) | **0 (0.00%)** |
| **`7. Full GEM v4.0 (Verifier 6L + Norm 4T)`** | **47.95%** | 53.42% | **63.33%** | **66.58%** | **0 (0.00%)** | **0 (0.00%)** |

- **E1b — Stress-Test 60 ca bẫy phủ định Việt–Anh & phúc lợi:** Verifier 5 lớp chỉ đạt `16/60` (**`26.7%`**) $\rightarrow$ **Verifier 6 lớp đạt `58/60` (`96.7%`)** (`VN Negation 14/15`, `EN Negation 14/15`, `Benefit/Trap 15/15`, `Hard Positive 15/15`).

### E2 — Chuẩn hóa Thực thể: 3 Tầng Tĩnh vs. 4 Tầng RAG (`100` ca OOD & Công nghệ mới)
*Nguồn: [data/gold/benchmark_normalizer_tier4.json](data/gold/benchmark_normalizer_tier4.json)*

| Phương pháp chuẩn hóa | Gộp đúng OOD (50 ca) | An toàn công nghệ mới (50 ca) | Tổng Độ chính xác (100 ca) |
|---|---:|---:|---:|
| `1. Static 3-Tier Normalizer (GEM v1)` | 1/50 (2.0%) | 50/50 (100.0%) | 51.0% |
| `2. Naive Cosine-Only (BGE-M3 >= 0.78)` | 40/50 (80.0%) | 44/50 (88.0%) | 84.0% |
| **`3. GEM v4.0: 4-Tier RAG (BGE-M3 + Qwen2.5-7B)`** | **49/50 (98.0%)** | **47/50 (94.0%)** | **96.0%** |

### E3 — Truy xuất 4 Chế độ trên `1.732` JD TopCV (`100` truy vấn: `30` Đồ án chuẩn + `70` GitHub Repo thật)
*Nguồn: [data/gold/benchmark_retrieval_hybrid_rerank.json](data/gold/benchmark_retrieval_hybrid_rerank.json)*

| Chế độ Truy xuất (Unconstrained Top-5) | MRR@5 (100 ca) | nDCG@5 (100 ca) | Tech-Hit@5 (100 ca) |
|---|---:|---:|---:|
| `1. Sparse Lexical Only (Tech-Aware BM25/IDF)` | 0.3688 | 0.2588 | 46.2% |
| `2. Hybrid Dense + Sparse (Qdrant Native RRF)` | 0.4480 | 0.3127 | 62.4% |
| `3. Dense Only (BGE-M3 1024d — GEM v1)` | 0.5077 | 0.3613 | 74.8% |
| **`4. Full Hybrid RRF + Reranker (bge-reranker-v2-m3-int8)`** | **0.5168** | **0.3748** | **75.8%** |

*(Riêng trên tập 30 truy vấn đồ án IT đa ngành sạch, Full Hybrid + Reranker đạt `MRR@5 = 0.7417`, `nDCG@5 = 0.6295`, `Tech-Hit@5 = 98.7%`.)*

### E4 & E5 — Tối ưu chống Over-Engineering (`300` ca) & Kiểm định Phản thực (`100` Repo thật)
*Nguồn: [data/gold/benchmark_knapsack_counterfactual.json](data/gold/benchmark_knapsack_counterfactual.json)*

| Phương pháp chọn kỹ năng (`100` Repo × 3 mốc `1/3/6` tháng = `300` ca) | Vượt ngân sách | Vi phạm Tiên quyết | Trùng nhóm chức năng | Điểm mục tiêu PC-Obj | Đạt Tối ưu Toàn cục Khả thi |
|---|---:|---:|---:|---:|---:|
| `1. Unconstrained Top-5 (Tràn lan)` | 69.0% | 19.0% | 18.0% | 2.134 *(bất khả thi)* | 0.3% |
| `2. Budgeted Demand-Only Greedy` | 0.0% | 7.3% | 8.7% | 1.572 | 21.0% |
| `3. RD-IDF Ratio Greedy Heuristic` | 0.0% | 6.7% | 25.0% | 1.651 | 46.0% |
| `4. GEM v1: 0/1 Knapsack DP (Độc lập)` | 0.0% | 5.0% | 24.7% | 1.689 | 67.7% |
| **`5. GEM v4.0: Exact Bitmask PC-SKP`** | **0.0%** | **0.0%** | **1.0%** | **1.784** | **100.0%** |

- **E5 — Kiểm định Phản thực (`100` Repo thật):** Budget Monotonicity **`100.0%`**, Skill Injection Monotonicity **`100.0%`**, Multi-Run Determinism (5 lần liên tiếp) **`100.0%` (`Variance = 0.0000`)**.
- **E6 — Cổng Tự sửa lỗi CRAG Gate (`45` truy vấn):** Độ chính xác phân loại 3 mức **`82.2%` (`37/45`)**; truy vấn mơ hồ qua mở rộng vòng 2 tăng trung bình **`+0.2097`** Cosine (`73.3%` ca được cải thiện).

---

## 💻 6. Nền tảng Web App & Giao diện Lustra Co-Pilot

Ứng dụng Web SPA (`frontend/static/`) chạy trực tiếp qua FastAPI tại `http://127.0.0.1:8000` gồm 3 không gian làm việc:

1. **Tab 1 — Cố vấn Định hướng Đồ án (`Lustra Co-Pilot` & `Project Blueprint`):**
   - **Hội thoại đa lượt tự nhiên:** Ghi nhớ bối cảnh qua nhiều lượt chat, gợi ý 2–3 câu hỏi mở tương tác và có **Fallback tất định** (không bao giờ trả lời trắng kể cả khi mất kết nối cloud).
   - **4 Nút Demo 1-Click:** *OLAP Fraud (Data Engineer)*, *Web E-Commerce (Backend · test đổi 3 tháng ↔ 1 tháng)*, *Y tế AI (AI/ML)* và **Test CRAG Gate (*Tàu ngầm tự hành — đề tài ngách chống bịa*)**.
   - **Báo cáo Skill Gap Minh bạch:** Vòng điểm Readiness Score chạy số động, dải kiểm toán công thức `Formula Audit Strip` (`0.47 × S_sem + 0.53 × C_pot`), biểu ngữ CRAG / PC-SKP, mô phỏng bật/tắt kỹ năng theo thời gian thực, chip tệp bằng chứng Git (`Dockerfile`, `docker-compose.yml`, `pytest.ini`), và **xuất báo cáo PDF A4 / Gói Khởi động ZIP**.
2. **Tab 2 — Thị trường Tuyển dụng (`Market Intelligence Explorer`):**
   - **5 Biểu đồ Chart.js Offline tương tác:** (1) *Độ lệch Cung–Cầu Đào tạo TopCV vs. 529 Đồ án GitHub*, (2) *Cơ cấu 13 Lĩnh vực CNTT*, (3) *Lương trung vị theo Lĩnh vực (P25–P75)*, (4) *Xu hướng Động lượng Kỹ năng (MoM)*, (5) *Giá trị Kinh tế Kỹ năng (Skill Salary Premium)*.
   - **Khám phá & So sánh 2 vị trí:** Tra cứu nhanh 37 vị trí chuyên môn và đối chiếu trực tiếp 2 vai trò nghề nghiệp.
3. **Tab 3 — Thuyết minh Đề tài:** Triết lý Shift-Left, công thức CRITIC v4.0, khung 3 lớp và đội ngũ LUSTRA.

---

## 📂 7. Cấu trúc Kho mã nguồn

```text
AISC26_LUSTRA_GEM/
├── backend/
│   ├── app/main.py                       # FastAPI server + REST APIs + phục vụ Static Frontend
│   └── README.md                         # Tài liệu API Backend
├── frontend/
│   ├── static/
│   │   ├── index.html                    # Giao diện 3-Tab (Co-Pilot, Market Intelligence, About)
│   │   ├── styles.css                    # Entry CSS
│   │   ├── css/                          # tokens, layout, chat, blueprint, market, modals, about, competition, print
│   │   ├── js/                           # main, api, state, chat, blueprint, market, charts, export, markdown, utils
│   │   ├── assets/                       # Logo GEM & Linh vật Lustra
│   │   └── vendor/                       # Chart.js offline
│   └── README.md                         # Tài liệu Frontend
├── pipeline/src/gem_pipeline/
│   ├── ingestion/                        # topcv.py, github.py
│   ├── cleaning/                         # job_cleaner.py, project_cleaner.py
│   ├── extraction/                       # extractor.py, prompts.py, verifier.py (6 lớp)
│   ├── normalization/                    # aliases.py, normalizer.py, ontology_linker.py (4 tầng RAG)
│   ├── market/                           # role_taxonomy.py (13/40), role_profiler.py (RD-IDF), demand.py
│   ├── vector_store/                     # qdrant_service.py, hybrid_retrieval.py (Hybrid+RRF+Rerank+CRAG)
│   ├── recommendation/                   # idea_analyzer.py, skill_gap.py, optimizer.py (Exact PC-SKP + PPMI),
│   │                                     # consultant.py, chat_service.py, blueprint.py, roadmap.py, prompts.py
│   ├── llm/client.py                     # Dual-Engine Gemini Flash + Ollama Local Circuit Breaker
│   └── golden_set/evaluator.py           # Bộ đánh giá Strict/Relaxed & TECH F1
├── scripts/
│   ├── seed_database.py                  # Nạp nhanh PostgreSQL + khôi phục Qdrant Hybrid Snapshots
│   ├── upgrade_qdrant_hybrid.py          # Nâng cấp chỉ mục Dense + Tech-Aware Sparse IDF
│   ├── run_statistical_calibration.py    # Hiệu chuẩn thống kê 9/9 tham số v4.0
│   ├── run_verifier_ablation_benchmark.py# Benchmark E1a (280 docs) & E1b (60 ca bẫy)
│   ├── run_normalizer_benchmark.py       # Benchmark E2 (100 ca OOD & công nghệ mới)
│   ├── run_retrieval_benchmark.py        # Benchmark E3 (100 truy vấn 4 chế độ)
│   ├── run_knapsack_ablation_benchmark.py# Benchmark E4 (300 ca), E5 (100 repo) & E6 (CRAG)
│   └── test_user_tc*.py                  # Bộ 21 kịch bản kiểm thử chấp nhận người dùng (TC01–TC21)
├── data/
│   ├── gold/                             # Golden Set 280 docs + 5 file JSON benchmark & calibration v4.0
│   ├── cache/                            # Cache PPMI, Canonical Ontology BGE-M3 (Reranker ONNX tự tải)
│   └── qdrant_snapshots/                 # Snapshots Hybrid cho market_jds & student_projects
├── docs/
│   ├── GEM_Pipeline_v4_Horizontal.png    # Sơ đồ Pipeline v4.0 (Retina PNG & SVG)
│   ├── TEAM_SYNC_AND_CHANGELOG.md        # Hướng dẫn đồng bộ & nhật ký nâng cấp v4.0
│   ├── GEM_Ban_Mo_Ta_De_Tai_Gui_Mentor.md
│   ├── GEM_Thuyet_Minh_De_Tai.md
│   └── annotation/GEM_Annotation_Guideline_v1.0.md
├── infra/docker-compose.yml              # Docker Core nhẹ (Postgres + Qdrant) & Airflow profile riêng
├── requirements.txt
└── .env.example
```

---

## 🚀 8. Hướng dẫn Cài đặt, Khởi chạy & Tái chạy Benchmark

### 8.1. Khởi chạy Web App trong 5 bước (Windows PowerShell)

```powershell
# Bước 1: Clone repo & cài môi trường ảo Python 3.11 / 3.12
git clone https://github.com/PoemN-1212/AISC26_LUSTRA_GEM.git
cd AISC26_LUSTRA_GEM
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Bước 2: Tạo file .env từ mẫu (điền GEMINI_API_KEY nếu có; không có vẫn chạy offline qua Ollama)
Copy-Item .env.example .env

# Bước 3: Bật hạ tầng nhẹ Docker Core (CHỈ chạy PostgreSQL + Qdrant, tốn < 1.3 GB RAM)
docker compose -f infra/docker-compose.yml up -d
# (Chỉ bật Airflow khi cần chạy pipeline cào dữ liệu mới: docker compose -f infra/docker-compose.yml --profile pipeline up -d)

# Bước 4: Nạp PostgreSQL & khôi phục Qdrant Hybrid Snapshots (~25 giây)
python scripts/seed_database.py

# Bước 5: Chuẩn bị model cục bộ Ollama (nếu máy chưa có) & bật FastAPI Web App
ollama pull bge-m3
ollama pull qwen2.5:7b
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

Mở trình duyệt tại **`http://127.0.0.1:8000/`** (Swagger API tại `http://127.0.0.1:8000/docs`).

*(Mẹo Windows khi tải lần đầu ONNX Reranker `BAAI/bge-reranker-v2-m3-int8` ~570 MB vào `data/cache/fastembed_reranker`: đặt `$env:HF_HUB_DISABLE_XET = "1"` trước khi khởi chạy nếu mạng bị chậm kết nối HuggingFace.)*

### 8.2. Các REST API Endpoints chính
- `GET /health` · `GET /api/info` — Trạng thái hệ thống
- `POST /api/consultation/analyze-idea` — Phân tích ý tưởng đồ án & gợi ý nghề nghiệp
- `POST /api/consultation/blueprint` — Chẩn đoán Skill Gap, CRAG, CRITIC `R_market` & tối ưu Exact PC-SKP
- `POST /api/consultation/chat` — Hội thoại đa lượt Lustra Co-Pilot
- `GET /api/market/roles` · `GET /api/market/role-profile/{role_name}` — Hồ sơ 13 lĩnh vực / 37 vị trí
- `GET /api/market/analytics` — Dữ liệu tổng hợp cho 5 biểu đồ thị trường & độ lệch Cung–Cầu
- `POST /api/market/match-jds` — Truy xuất lai Qdrant Hybrid + Reranker

### 8.3. Lệnh tái chạy Toàn bộ Hiệu chuẩn & 6 Thí nghiệm Benchmark (E1 → E6)

```powershell
python scripts/run_statistical_calibration.py      # Hiệu chuẩn 9/9 tham số v4.0
python scripts/run_verifier_ablation_benchmark.py  # E1a (280 docs) + E1b (60 ca phủ định)
python scripts/run_normalizer_benchmark.py         # E2 (100 ca Normalizer 3T vs 4T RAG)
python scripts/run_retrieval_benchmark.py          # E3 (100 truy vấn 4 chế độ Retrieval)
python scripts/run_knapsack_ablation_benchmark.py  # E4 (300 ca PC-SKP) + E5 (100 repo) + E6 (CRAG)
```

---

## 🔭 9. Hướng Phát triển Tương lai (Future Roadmap)

1. **Đồ thị Tri thức Kỹ năng Đa quan hệ (Skill Knowledge Graph & Personalized PageRank):** Lưu đồ thị ~1.500 nút kỹ năng (cạnh `CO_OCCURS_WITH`, `PREREQUISITE_OF`, `ROLE_ASSOCIATION`) trong PostgreSQL + NetworkX để khám phá kỹ năng cầu nối đa bước cho đề tài liên ngành.
2. **Định lượng Biên độ Lương theo Kỹ năng (Skill-to-Salary Attribution):** Huấn luyện mô hình hồi quy có điều chuẩn (`Ridge / LightGBM + SHAP`) trên `1.017` JD có lương thật (kiểm soát theo vị trí & kinh nghiệm) để bổ sung tiêu chí giá trị kinh tế.
3. **Cổng Phân tích Đào tạo cho Nhà trường (Curriculum Alignment Portal):** Đối chiếu chương trình khung môn học với tín hiệu tuyển dụng theo học kỳ.
4. **Cổng Hỗ trợ Sàng lọc Hồ sơ Doanh nghiệp (Inbound Evidence Audit):** Ứng viên chủ động nộp link đồ án ứng tuyển → GEM đối chiếu kỹ năng có bằng chứng thật với JD và gợi ý câu hỏi phỏng vấn kỹ thuật (giữ trọn vẹn nguyên tắc **Zero Pay-to-Play**).

---

## 👥 10. Đội ngũ Tác giả (Đội LUSTRA — UIT)

- **Cuộc thi:** Advanced Information Systems Contest 2026 (**AISC'26**) — Hội đồng *Data-Driven Business*
- **Đơn vị:** Khoa Hệ thống Thông tin — Trường Đại học Công nghệ Thông tin, ĐHQG-HCM (**UIT**)

| Thành viên | MSSV | Chức vụ |
| :--- | :---: | :--- |
| **Lê Vĩnh Thái** | 23521417 | **Nhóm trưởng** |
| **Nguyễn Văn Mạnh Huy** | 23520641 | Thành viên |
| **Trần Nhụy Tam Tử Phục** | 24521400 | Thành viên |
| **Phạm Nhật Khoa** | 23520753 | Thành viên |

---

<p align="center">
  <b>💎 GEM v4.0 × Đội LUSTRA (UIT)</b><br />
  <i>Shift-Left Career Alignment · Deterministic Skill-Gap Intelligence · Zero Pay-to-Play</i>
</p>
