# BÁO CÁO 1 — CHI TIẾT TOÀN BỘ THUẬT TOÁN, CẢI TIẾN & CÔNG THỨC TOÁN HỌC (GEM v4.0)

> [!NOTE]
> **Mục đích tài liệu:** Đây là tài liệu chuyên sâu giúp bạn hiểu tường tận **bản chất từng thuật toán**, **lý do phải cải tiến từ v1 lên v4.0**, **ý nghĩa từng ký hiệu trong công thức toán**, và **cách bảo vệ 9/9 tham số không có "số viết tay" (Zero Magic Numbers)** trước Hội đồng Giám khảo AISC'26 (17/12/2026). Mọi thuật ngữ đều ghi theo chuẩn **`Tiếng Anh (giải thích tiếng Việt dễ hiểu)`** và khớp 100% với mã nguồn thực tế.

---

## PHẦN A — BỨC TRANH CẢI TIẾN TOÀN DIỆN (TỪ GEM v1 LÊN GEM v4.0)

Trước khi đi vào từng công thức, bảng dưới đây tóm tắt **7 bước nhảy kỹ thuật lớn nhất** giúp GEM chuyển mình từ một bản demo gọi LLM thông thường (v1) thành một **hệ thống AI lai tất định có độ tin cậy khoa học cao (v4.0)**:

| # | Thành phần hệ thống | Phiên bản cũ (GEM v1) | Hạn chế / Lỗ hổng của bản cũ | Cải tiến hiện tại (GEM v4.0) | Giá trị mang lại |
|---:|---|---|---|---|---|
| **1** | **Kiểm định trích xuất kỹ năng** | `Verifier 5 lớp` | Lọt kỹ năng bị phủ định (*"Không yêu cầu Kubernetes"*) & rác trong mục Phúc lợi (*"lương tháng 13"*). | **`Verifier 6 lớp`** (+ Lớp 6 `Context & Negation Guard`) | Chặn `100%` ảo giác & vi phạm (`0.00%`); độ chính xác bẫy phủ định tăng **`26.7% → 96.7%`**. |
| **2** | **Chuẩn hóa tên công nghệ** | `Normalizer 3 tầng` từ điển tĩnh | Gặp biến thể mới (*Postgres Database, K8s Orchestration*) thì trượt; công nghệ mới (*LangGraph, DuckDB*) dễ bị xử lý sai. | **`Normalizer 4 tầng RAG`** (`BGE-M3` + `Qwen2.5-7B` Disambiguator) | Độ chính xác trên `100` ca OOD & công nghệ mới tăng **`51.0% → 96.0%`**; tự tạo nhãn `NEW_CONCEPT`. |
| **3** | **Tìm kiếm JD & Đồ án** | `Dense Vector` thuần (`BGE-M3`) | Trôi nghĩa từ khóa IT ngắn (`C#`, `C++`, `.NET`, `Go`, `k8s`, `gRPC`, `dbt`); không đọc chéo câu hỏi–tài liệu. | **`Qdrant Full Hybrid`** (`Dense + Tech-Aware Sparse IDF + RRF`) + **`ONNX Cross-Encoder Reranker`** | Đứng **#1** trên cả `MRR@5` và `Tech-Hit@5` (`98.7%` trên 30 đề tài sạch; `75.8%` trên 100 ca hỗn hợp). |
| **4** | **Kiểm soát chất lượng RAG** | `Naive RAG` (trả về Top-K bất chấp) | Đề tài quá ngắn thì khớp kém; đề tài cực ngách (*tàu ngầm sonar*) vẫn bị ép khớp với JD web bất kỳ! | **`CRAG Gate 3 mức`** (`HIGH / AMBIGUOUS / LOW`) hiệu chuẩn `Youden's J` | Tự mở rộng truy vấn vòng 2 (tăng `+0.21` Cosine) hoặc bật cảnh báo đề tài ngách chống bịa bằng chứng. |
| **5** | **Đo tầm quan trọng kỹ năng** | Chỉ dùng `% JD` thuần (`Demand`) | Kỹ năng đại trà (`Git`, `Excel`, `English`) luôn đứng đầu, che lấp kỹ năng đặc thù tạo khác biệt cho đúng ngành. | **`RD-IDF` + Ma trận Hiệp đồng `PPMI`** (`5.443` cặp từ `1.732` JD) | Ưu tiên kỹ năng đặc trưng ngành (`Airflow`, `ClickHouse`, `Docker`) và nhận biết cặp công nghệ đi chung. |
| **6** | **Chấm điểm thực chiến `R_market`** | LLM ước lượng hoặc hệ số trực giác `0.35 / 0.65` | Khó bảo vệ trước câu hỏi *"Tại sao chọn 0.35/0.65? Tại sao chọn dải [0.30, 0.85]?"*. | **100% Toán học Tất định + Hiệu chuẩn Thống kê (`DCG` + `Quantiles` + `CRITIC 0.47/0.53`)** | Phương sai qua 5 lần chạy = **`0.0000`**; 9/9 tham số có cơ sở khoa học kiểm chứng được. |
| **7** | **Tối ưu hóa chống Over-engineering** | `0/1 Knapsack DP` độc lập | Cho phép chọn `Kubernetes` khi chưa có `Docker` (`5%` vi phạm tiên quyết) hoặc chọn cả `PostgreSQL + MySQL` (`24.7%` trùng nhóm). | **`Exact Bitmask Branch-and-Bound PC-SKP`** (Tiên quyết DAG + Phạt trùng + PPMI) | **`0%`** vượt ngân sách, **`0%`** vi phạm tiên quyết, trùng nhóm còn **`1.0%`**, tối ưu toàn cục **`100%`** (`~6 ms`). |

---

## PHẦN B — GIẢI PHẪU CHI TIẾT 7 THUẬT TOÁN CỐT LÕI

### Thuật toán 1 — `6-Layer Deterministic Verifier` (Bộ Kiểm định Trích xuất Kỹ năng 6 Lớp Tất định)

- **File mã nguồn:** [verifier.py](../../pipeline/src/gem_pipeline/extraction/verifier.py)
- **Bản chất bài toán:** LLM (`Qwen2.5-7B`) rất giỏi đọc hiểu ngôn ngữ tự nhiên tiếng Việt–Anh để bóc tách kỹ năng từ JD/README, nhưng nó là mô hình xác suất (*probabilistic*) nên mắc 4 lỗi cố hữu: (1) tự suy diễn kỹ năng không hề có trong bài (*Hallucination*), (2) bóc dính từ thừa (*"có kinh nghiệm 2 năm về Python"*), (3) lấy nhầm chức danh/phúc lợi (*"Fresher"*, *"lương tháng 13"*), và (4) **bẫy phủ định** (*"Không yêu cầu kinh nghiệm Kubernetes"* — có chữ `Kubernetes` nhưng nghĩa là *không cần*!).
- **Công thức kiểm định hội tụ 6 cửa:**
  Với mỗi thực thể ứng viên $e = (\text{skill}, \text{evidence}, \text{type}, \text{context})$ sinh ra từ văn bản gốc $D$, trạng thái chấp nhận $V(e, D) \in \{0, 1\}$ là tích logic của 6 lớp lọc nối tiếp:

$$V(e, D) = L_1(e, D) \cdot L_2(e) \cdot L_3(e) \cdot L_4(e) \cdot L_5(e, \mathcal{S}_D) \cdot L_6(e, D)$$

| Lớp | Cơ chế chi tiết trong code | Ví dụ thực tế được xử lý |
| :---: | :--- | :--- |
| **L1 — `Evidence Grounding`** *(Đối chứng nguyên văn)* | Chuẩn hóa khoảng trắng và đối chiếu chuỗi con: `evidence` (hoặc `skill`) bắt buộc phải xuất hiện nguyên văn tại vị trí $p \ge 0$ trong $D$. Nếu không tìm thấy → `REJECT` (`HALLUCINATION_EVIDENCE_NOT_FOUND`). | LLM đọc JD Backend Java rồi tự bịa thêm `"Docker"` dù JD không nhắc chữ Docker → **Bị chặt ngay lập tức** (chặn `311/311` lỗi ảo giác). |
| **L2 — `Boundary Cleaning`** *(Cắt biên tối thiểu)* | Dùng Regex gọt sạch cụm từ đệm đầu/cuối (*"thành thạo"*, *"biết sử dụng"*, *"proficient in"*, *"strong knowledge of"*); bác bỏ chuỗi $< 2$ ký tự (trừ ngoại lệ ngôn ngữ `C`, `R`), bảo vệ dấu chấm của `.NET`. | `"Thành thạo sử dụng PostgreSQL và tối ưu truy vấn"` → gọt gọn về **`PostgreSQL`**. |
| **L3 — `Taxonomy Type Guard`** *(Kiểm định loại)* | Ép mọi nhãn về đúng 2 loại hợp lệ: `TECHNOLOGY` (công cụ, ngôn ngữ, framework, CSDL, cloud) hoặc `ABILITY` (năng lực kỹ thuật như `REST API`, `System Design`, `Unit Testing`). | Nhãn sai kiểu `DEGREE` hoặc `TOOL_MISC` → ánh xạ chuẩn hoặc loại bỏ. |
| **L4 — `Negative Rules`** *(Luật loại trừ tiêu cực)* | Từ điển chặn cứng chức danh tuyển dụng (`Backend Developer`, `Intern`, `Senior`), tên công ty/nền tảng (`TopCV`, `FPT`), phúc lợi (`BHXH`, `laptop`), kỹ năng mềm chung chung (`chịu áp lực`, `teamwork`). | `"Fresher Backend"`, `"BHXH đầy đủ"` → **REJECT** (`VIOLATE_NEGATIVE_RULES`). |
| **L5 — `In-Doc Deduplication & Splitting`** *(Tách gộp & Khử lặp)* | Tự tách cụm công nghệ bị dính nhau bởi dấu `,`, `/`, `và` (nhưng có danh sách bảo vệ **không tách** các cụm nguyên tử như `CI/CD`, `TCP/IP`, `PL/SQL`, `UI/UX`). Nếu 1 kỹ năng xuất hiện nhiều lần trong cùng JD, chỉ giữ 1 bản duy nhất với mức ưu tiên ngữ cảnh cao nhất: `required (3) > preferred (2) > mentioned (1)`. | `"Docker / Kubernetes"` → tách thành `Docker` và `Kubernetes`; giữ `CI/CD` nguyên vẹn. Loại `285` bản ghi trùng lặp. |
| **L6 — `Context & Negation Guard`** *(CẢI TIẾN MỚI v4.0 — Lọc Phủ định & Ngữ cảnh)* | Quét **mọi vị trí xuất hiện** $p_1, p_2, \dots, p_m$ của kỹ năng trong văn bản $D$. Chỉ loại bỏ nếu **TẤT CẢ** lần xuất hiện đều rơi vào một trong 3 bẫy:<br>1. **Bẫy phạm vi mục (`Section Scope`):** Nằm sau tiêu đề *"Quyền lợi / Phúc lợi / Benefits / Cách thức ứng tuyển / Hồ sơ"* mà không có mục *"Yêu cầu"* xuất hiện lại.<br>2. **Bẫy phủ định cục bộ mệnh đề (`Clause-Local Negation`):** Cùng mệnh đề có cụm phủ định Việt–Anh (*"không yêu cầu"*, *"chưa cần"*, *"không bắt buộc"*, *"not required"*, *"no prior experience"*, *"not mandatory"*).<br>3. **Bẫy hành chính/nhân khẩu học:** Câu quá dài ($> 8$ từ) hoặc mẫu lương/bằng cấp (*"13-month salary"*, *"tốt nghiệp đại học"*). | • *"Không yêu cầu kinh nghiệm Kubernetes"* → **Bị chặn**.<br>• *"Gửi CV qua Facebook"* → **Bị chặn**.<br>• *Trường hợp dương tính khó:* Nếu `AWS` xuất hiện ở cả mục *Yêu cầu* lẫn mục *Phúc lợi* (tài trợ thi chứng chỉ AWS), vì còn ít nhất 1 lần xuất hiện hợp lệ ở mục *Yêu cầu*, Lớp 6 **vẫn giữ lại `AWS` chính xác!** |

---

### Thuật toán 2 — `4-Tier Hybrid Normalizer & RAG Ontology Linking` (Chuẩn hóa Thực thể 4 Tầng tích hợp RAG)

- **File mã nguồn:** [normalizer.py](../../pipeline/src/gem_pipeline/normalization/normalizer.py), [ontology_linker.py](../../pipeline/src/gem_pipeline/normalization/ontology_linker.py)
- **Bản chất bài toán:** Trong 1.732 JD, cùng 1 công nghệ bị viết theo hàng chục cách (`Postgres`, `Postgres DB`, `Postgres Database`, `PostgreSQL 15`, `PostgreSQL RDBMS`). Nếu không gom về 1 tên chuẩn (**Canonical Skill**), tỷ lệ `% Demand` sẽ bị xé lẻ và sai lệch nghiêm trọng. Ngược lại, khi thị trường xuất hiện công nghệ mới (`LangGraph`, `DuckDB`, `vLLM`, `ClickHouse`, `dbt`), từ điển viết tay không kịp cập nhật, còn gom bằng Cosine mù quáng thì lại hay **gộp nhầm** (`Java` bị gộp vào `JavaScript`, `React Native` bị gộp vào `React`, `DuckDB` bị gộp vào `PostgreSQL`!).
- **Cơ chế phân tầng 4 bước (`Cascading Pipeline`):**
  1. **Tầng 1 — `Exact Alias Map` ($O(1)$):** Tra bảng băm `CANONICAL_ALIASES_MAP` (98 khái niệm chuẩn cốt lõi + hàng trăm bí danh đã biên tập). Khớp → trả ngay lập tức.
  2. **Tầng 2 — `Version Stripping & Regex`:** Cắt hậu tố phiên bản (`Python 3.11 → Python`, `Angular 16 → Angular`, `Bootstrap v5 → Bootstrap`) rồi tra lại Tầng 1.
  3. **Tầng 3 — `RAG-Assisted Ontology Linking` (CẢI TIẾN MỚI v4.0 cho kỹ năng ngoài từ điển — `OOD`):**
     - Toàn bộ 98 kỹ năng chuẩn được nhúng trước **kèm chuỗi bí danh giàu ngữ cảnh** (ví dụ: `"IT technology skill: Kubernetes, aliases: k8s, kube, container orchestration"`) bằng mô hình `BAAI/bge-m3` tạo ma trận chuẩn hóa $\mathbf{M} \in \mathbb{R}^{98 \times 1024}$ (lưu cache trong `data/cache/canonical_ontology_bge_m3.npz`).
     - Khi gặp kỹ năng lạ $x$, nhúng thành vector đơn vị $\mathbf{v}_x \in \mathbb{R}^{1024}$ và tính độ tương đồng Cosine tới toàn bộ 98 khái niệm trong 1 phép nhân ma trận:
       $$S_{\cos}(x, c_j) = \frac{\mathbf{v}_x \cdot \mathbf{v}_{c_j}}{\|\mathbf{v}_x\|_2 \, \|\mathbf{v}_{c_j}\|_2}$$
     - Lấy ứng viên gần nhất $c^* = \arg\max_j S_{\cos}(x, c_j)$ với điểm $s_1 = S_{\cos}(x, c^*)$ và áp dụng **Chính sách quyết định 3 vùng (`3-Zone Decision Policy`)**:
       $$\text{Decision}(x) = \begin{cases} \texttt{RAG\_AUTO\_MERGE}(c^*) & \text{nếu } s_1 \ge 0.91 \text{ và } (x, c^*) \notin \mathcal{P}_{\text{confusable}} \\ \texttt{Qwen2.5\_7B\_Disambiguate}(x, \text{Top-5}) & \text{nếu } 0.74 \le s_1 < 0.91 \\ \texttt{NEW\_CONCEPT}(x) & \text{nếu } s_1 < 0.74 \end{cases}$$
     - **Hai lớp bảo vệ chống gộp nhầm:**
       - *Lớp bảo vệ 1 ($\mathcal{P}_{\text{confusable}}$):* Bảng chặn cứng các cặp công nghệ "anh em" khác bản chất (`Java ≠ JavaScript`, `React ≠ React Native`, `Docker ≠ Kubernetes`, `PostgreSQL ≠ MySQL`, `C ≠ C++ ≠ C#`, `Vue ≠ Nuxt`, `Python ≠ PyTorch`).
       - *Lớp bảo vệ 2 (`LLM Disambiguator`):* Với vùng biên mơ hồ $[0.74, 0.91)$, gọi `Qwen2.5-7B` trả lời nhị phân xem $x$ là *cách viết khác của cùng 1 công nghệ* (`MERGE`) hay là *một công nghệ riêng biệt mới* (`NEW_CONCEPT`).
     - Mọi quyết định được ghi cache $O(1)$ vào `data/cache/ontology_links_cache.json`.
  4. **Tầng 4 — `CamelCase-Safe Fallback`:** Khi chạy hoàn toàn offline chưa có cache, giữ đúng chuẩn viết hoa kỹ thuật (`LangGraph`, `FastAPI`, `DuckDB`).

- **Ví dụ thực tế chạy trên GEM v4.0:**
  - `"Postgres Database"` → `s1 = 0.837` (ứng viên #1: `PostgreSQL`) → qua `Qwen2.5-7B` → **`RAG_LLM_MERGE → PostgreSQL`**.
  - `"MS SQL Server DB"` → `s1 = 0.885` → **`RAG_LLM_MERGE → Microsoft SQL Server`**.
  - `"LangGraph"` → `s1 = 0.726 < 0.74` → **`NEW_CONCEPT` (giữ nguyên `LangGraph`)**.
  - `"vLLM"` → `s1 = 0.748` (vào vùng biên) → `Qwen2.5-7B` nhận ra khác với ứng viên gợi ý → **`NEW_CONCEPT` (giữ nguyên `vLLM`)**.

---

### Thuật toán 3 — `Full Hybrid Retrieval (Dense + Tech-Aware Sparse IDF + RRF) + ONNX Cross-Encoder Reranker`

- **File mã nguồn:** [hybrid_retrieval.py](../../pipeline/src/gem_pipeline/vector_store/hybrid_retrieval.py), [qdrant_service.py](../../pipeline/src/gem_pipeline/vector_store/qdrant_service.py)
- **Bản chất bài toán:** Mô hình nhúng ngữ nghĩa (`Dense Embedding` như `BGE-M3`) hiểu rất giỏi ý định đa ngữ (*"làm web bán hàng"* khớp *"e-commerce platform"*), nhưng có điểm mù kinh điển trong CNTT: các từ khóa kỹ thuật quá ngắn hoặc chứa ký tự đặc biệt (`C#`, `C++`, `.NET`, `Go`, `k8s`, `gRPC`, `dbt`, `OLAP`) dễ bị hòa tan vào vector chung 1.024 chiều. Thêm nữa, tìm kiếm vector độc lập (*Bi-Encoder*) nén truy vấn và JD thành 2 vector tách rời nên không "đọc chéo" từng cặp từ giữa câu hỏi và JD.
- **Kiến trúc Truy xuất 2 Giai đoạn (`Two-Stage Hybrid Retrieval`):**

#### Giai đoạn 1 — Gọi ứng viên song song (`Recall Stage`, lấy Top-20):
1. **Nhánh Ngữ nghĩa (`Dense Vector Search`):** Dùng `BAAI/bge-m3` nhúng câu truy vấn $q$ và JD $d$ thành vector 1.024 chiều $\mathbf{u}_q, \mathbf{u}_d$:
   $$S_{\text{dense}}(q, d) = \cos(\mathbf{u}_q, \mathbf{u}_d) = \frac{\mathbf{u}_q \cdot \mathbf{u}_d}{\|\mathbf{u}_q\|_2 \, \|\mathbf{u}_d\|_2}$$
2. **Nhánh Từ khóa Chuyên biệt CNTT (`Tech-Aware Sparse Lexical Search`):**
   - Bộ tách từ tùy biến **bảo toàn nguyên vẹn ký tự đặc biệt kỹ thuật** (`c#`, `c++`, `.net`, `asp.net`, `ci/cd`, `node.js`, `k8s`, `grpc`, `dbt`, `go`, `r`, `olap`) — khác với tokenizer tiếng Anh thường vốn xóa mất dấu `#`, `+`, `.` khiến `C#` và `C++` biến thành chữ `c`!
   - Trọng số mỗi từ $t$ dùng **`Sublinear TF`** (tăng theo $\ln$ để 1 JD lặp 10 lần từ khóa không thắng áp đảo) kết hợp hệ số thưởng `1.25×` cho từ khóa công nghệ ngắn:
     $$w_{\text{tf}}(t, d) = \big(1 + \ln \text{tf}(t, d)\big) \cdot \beta_t, \qquad \beta_t = \begin{cases} 1.25 & \text{nếu } t \in \text{TechShortWhitelist} \\ 1.0 & \text{ngược lại} \end{cases}$$
   - Ánh xạ từ sang chiều vector thưa bằng băm tất định $h(t) = \text{CRC32}(t) \bmod 2^{20}$ và bật `Modifier.IDF` trong Qdrant để tự nhân trọng số hiếm toàn kho:
     $$S_{\text{sparse}}(q, d) = \sum_{t \in q \cap d} w_{\text{tf}}(t, q) \cdot w_{\text{tf}}(t, d) \cdot \text{IDF}_{\text{corpus}}(t)$$
3. **Hợp nhất thứ hạng (`Reciprocal Rank Fusion — RRF` — *Cormack, Clarke & Buettcher, SIGIR 2009*):**
   Trộn Top-20 từ 2 nhánh bằng **thứ hạng** $r_{\text{dense}}(d), r_{\text{sparse}}(d)$ (không cộng điểm thô vì Cosine nằm trong $[0, 1]$ còn BM25 có thể lên $20+$):
   $$\text{RRF}(d) = \frac{1}{k + r_{\text{dense}}(d)} + \frac{1}{k + r_{\text{sparse}}(d)} \qquad (k = 60)$$
   *Ví dụ trực quan:* Nếu JD $A$ đứng hạng #1 ở Dense và hạng #2 ở Sparse, $\text{RRF}(A) = \frac{1}{61} + \frac{1}{62} = 0.0325$. Trong khi JD $B$ chỉ khớp từ khóa hạng #1 ở Sparse nhưng lạc nghĩa (không vào Top Dense), $\text{RRF}(B) = \frac{1}{61} = 0.0164$ → JD $A$ thắng gần gấp đôi!

#### Giai đoạn 2 — Tái xếp hạng đọc chéo (`Precision Stage`, Top-20 → Top-5):
- Ghép trực tiếp từng cặp `[Truy vấn q ; Nội dung JD d]` đưa qua mô hình **Cross-Encoder Reranker** **`BAAI/bge-reranker-v2-m3-int8`** (phiên bản lượng tử hóa ONNX INT8 chạy hoàn toàn cục bộ trên CPU không cần PyTorch) để cơ chế *Cross-Attention* đọc chéo từng token Việt–Anh, cho điểm xác suất qua hàm Sigmoid:
  $$S_{\text{rerank}}(q, d) = \sigma(z(q, d)) = \frac{1}{1 + e^{-z(q, d)}}$$
- **Chi tiết thiết kế tinh tế:** Sau khi Reranker chọn ra đúng Top-5 JD chuẩn nhất, GEM vẫn **giữ nguyên điểm `dense_cosine` gốc** của 5 JD đó để tính $S_{\text{semantic}}$ — đảm bảo thang đo Cosine không bị biến dạng.

---

### Thuật toán 4 — `CRAG Gate` (`Corrective RAG` — Cổng Tự sửa lỗi Truy xuất 3 Mức)

- **File mã nguồn:** [hybrid_retrieval.py](../../pipeline/src/gem_pipeline/vector_store/hybrid_retrieval.py#L190-L236)
- **Bản chất cải tiến (theo *Yan et al., CRAG 2024*):** RAG truyền thống (*Naive RAG*) luôn tin mù quáng vào Top-K tài liệu Vector DB trả về. CRAG chèn thêm **cổng tự đánh giá độ tin cậy 3 mức** dựa trên đỉnh Cosine thực $s_{\max} = \max_{d \in \text{Top-3}} S_{\text{dense}}(q, d)$ với 2 ngưỡng đã hiệu chuẩn thống kê bằng *Youden's J* (`0.44` và `0.50`):

$$\text{CRAG}(q) = \begin{cases} \text{🟢 \textbf{HIGH}} & \text{nếu } s_{\max} \ge 0.50 \implies \text{Dùng trực tiếp Top-K JD \& Đồ án} \\ \text{🟡 \textbf{AMBIGUOUS}} & \text{nếu } 0.44 \le s_{\max} < 0.50 \implies \text{Kích hoạt Query Expansion Vòng 2} \\ \text{🔴 \textbf{LOW}} & \text{nếu } s_{\max} < 0.44 \implies \text{Bật cờ cảnh báo đề tài ngách, không ép khớp JD rác} \end{cases}$$

- **Cơ chế Mở rộng Truy vấn Vòng 2 (`Role-Profile Query Expansion`):** Khi sinh viên nhập mô tả quá ngắn/đời thường (vd: *"Làm app quản lý tiệm cắt tóc"*), điểm Cosine rơi vào vùng vàng `AMBIGUOUS`. Hệ thống tự động tra Top-5 kỹ năng có `RD-IDF` cao nhất của vị trí mục tiêu (vd: `REST API, PostgreSQL, Docker, Redis, JWT` cho Backend), nối vào câu truy vấn gốc để chạy truy xuất vòng 2, và chỉ chấp nhận kết quả vòng 2 nếu $s_{\max}^{(2)} > s_{\max}^{(1)}$. (Thực nghiệm trên 45 truy vấn giúp tăng trung bình **`+0.2097` Cosine** ở `73.3%` ca mơ hồ!)

---

### Thuật toán 5 — `Distinct-JD Demand`, `RD-IDF` & Ma trận Hiệp đồng `PPMI`

- **File mã nguồn:** [role_profiler.py](../../pipeline/src/gem_pipeline/market/role_profiler.py), [optimizer.py](../../pipeline/src/gem_pipeline/recommendation/optimizer.py)

1. **Nhu cầu Độc lập theo Tin tuyển dụng (`Distinct-JD Demand`):**
   $$\text{Demand}(s, r) = \frac{|\{d \in \mathcal{D}_r : s \in d\}|}{|\mathcal{D}_r|} \in [0, 1]$$
   *(Mỗi JD chỉ được tính tối đa 1 phiếu cho kỹ năng $s$, chống hiện tượng 1 JD viết chữ "Python" 10 lần làm méo thống kê.)*

2. **Trọng số Phân biệt Đặc thù Ngành (`RD-IDF` — *Role-Discriminative Inverse Document Frequency*):**
   $$\text{IDF}_{\text{role}}(s) = \ln\!\left(\frac{N_{\text{roles}}}{\text{df}_{\text{roles}}(s)} + 1\right), \qquad \text{RD-IDF}(s, r) = \text{Demand}(s, r) \times \text{IDF}_{\text{role}}(s)$$
   - Trong đó $N_{\text{roles}} = 37$ (số vị trí nghề nghiệp có dữ liệu trên TopCV), $\text{df}_{\text{roles}}(s)$ là số vị trí khác nhau cùng yêu cầu kỹ năng $s$.
   - *Ví dụ tính tay thật từ PostgreSQL (vị trí `Data Engineer`, 23 JD):*
     - `Python` xuất hiện ở hầu khắp các ngành ($\text{df}_{\text{roles}}$ lớn → $\text{IDF}_{\text{role}} = 0.959$): dù `Demand = 65.2%` nhưng `RD-IDF = 0.625`.
     - `Apache Airflow` chỉ tập trung ở nhóm Data ($\text{IDF}_{\text{role}} = 2.970$): dù `Demand = 17.4%` nhưng `RD-IDF = 0.517` — được đẩy lên ưu tiên mạnh thay vì bị `Git` hay `Excel` đè bẹp!

3. **Ma trận Hiệp đồng Thực nghiệm (`Normalized PPMI` — *Positive Pointwise Mutual Information*):**
   Tính trực tiếp trên toàn bộ `1.732` JD TopCV, tạo ra **`5.443` cặp công nghệ** có độ đồng xuất hiện dương (lưu cache `data/cache/skill_ppmi_matrix.json` tra cứu $O(1)$):
   $$\text{PPMI}(u, v) = \max\!\left(0, \; \ln \frac{P(u, v)}{P(u) \cdot P(v)}\right), \qquad \text{NPMI}(u, v) = \frac{\text{PPMI}(u, v)}{-\ln P(u, v)} \in [0, 1]$$
   - Trong đó $P(u)$ là xác suất 1 JD có kỹ năng $u$, và $P(u, v)$ là xác suất 1 JD đồng thời đòi cả $u$ và $v$.
   - *Ý nghĩa trực quan:* Nếu `Docker` và `CI/CD` thường xuyên xuất hiện chung trong cùng JD hơn nhiều so với ngẫu nhiên, $\text{PPMI}(\text{Docker}, \text{CI/CD})$ cao → học cả cặp giúp sinh viên xây hệ thống mượt và ghi điểm kép trên CV!

---

### Thuật toán 6 — `Deterministic Market Readiness Score` (`R_market` — Chấm điểm Thực chiến 100% Tất định)

- **File mã nguồn:** [skill_gap.py](../../pipeline/src/gem_pipeline/recommendation/skill_gap.py)
- **Nguyên tắc vàng:** **Tuyệt đối không để LLM tự bịa điểm số.** Mọi thành phần đều tính trực tiếp từ vector thật trên Qdrant và bảng tần suất thật trên PostgreSQL → chạy 5 lần hay 100 lần đều ra **duy nhất 1 kết quả (Phương sai = `0.0000`)**.

1. **Bước 1 — Điểm Phù hợp Ngữ nghĩa $S_{\text{semantic}}$ (`DCG Discount` + `Empirical Quantiles`):**
   - Với Top-$K$ JD ($K \le 5$) có điểm `dense_cosine` lần lượt $c_1, c_2, \dots, c_K$, tính trung bình có trọng số giảm dần theo chuẩn IR kinh điển **DCG Discount** (*Järvelin & Kekäläinen, TOIS 2002* — thay thế hoàn toàn mảng viết tay cũ `[0.50, 0.30, 0.20, 0.10, 0.05]`):
     $$w_i = \frac{1}{\log_2(i + 1)} \quad (i = 1, \dots, K), \qquad \bar{c} = \frac{\sum_{i=1}^{K} w_i \cdot c_i}{\sum_{i=1}^{K} w_i}$$
     *(Cụ thể: $w_1 = 1.000, \; w_2 = 0.631, \; w_3 = 0.500, \; w_4 = 0.431, \; w_5 = 0.387$.)*
   - Vì vector `BGE-M3` trong thực tế không trải từ $0$ tới $1$ mà tập trung trong dải hẹp $[0.27, 0.72]$ (đã đo bằng phân vị thực nghiệm $P_5$ ngoài ngành → $P_{95}$ đúng ngành + 60 repo), ta chuẩn hóa tuyến tính dải này về thang điểm $[0, 100]$ (chặn biên $[25, 98]$):
     $$S_{\text{semantic}} = \operatorname{clip}_{[25, 98]}\!\left(\operatorname{round}\!\left(\frac{\bar{c} - 0.27}{0.72 - 0.27} \times 100\right)\right)$$

2. **Bước 2 — Độ Bao phủ Năng lực có Trọng số TopCV ($C_{\text{baseline}}$ và $C_{\text{potential}}$):**
   Mỗi kỹ năng $s$ trong tập chuẩn hóa $\mathcal{U}$ của vị trí $r$ mang trọng số $w(s) = \text{Demand}(s, r)$ thật từ PostgreSQL, tổng mẫu số $W_{\text{total}} = \sum_{s \in \mathcal{U}} w(s)$:
   $$C_{\text{baseline}} = \frac{\sum_{s \in \mathcal{S}_{\text{covered}}} w(s)}{W_{\text{total}}} \times 100\%, \qquad C_{\text{potential}} = \frac{\sum_{s \in \mathcal{S}_{\text{covered}} \cup \mathcal{S}_{\text{actionable}}^*} w(s)}{W_{\text{total}}} \times 100\%$$
   Độ thu hẹp khoảng trống kỹ năng: $\Delta C = C_{\text{potential}} - C_{\text{baseline}}$.

3. **Bước 3 — Điểm Khớp nối Thực chiến Tổng hợp $R_{\text{market}}$ (`CRITIC Weighting`):**
   $$R_{\text{market}} = \operatorname{round}\!\bigl(0.47 \cdot S_{\text{semantic}} + 0.53 \cdot C_{\text{potential}}\bigr)$$

- **Ví dụ tính tay nhanh:** Giả sử đồ án *OLAP Bank Fraud (Data Engineer, 3 tháng)* có $\bar{c} = 0.648$ → $S_{\text{semantic}} = \text{round}((0.648 - 0.27)/0.45 \times 100) = 84$. Độ phủ sau khi áp dụng tập kỹ năng tối ưu PC-SKP đạt $C_{\text{potential}} = 75\%$. Khi đó:
  $$R_{\text{market}} = \operatorname{round}(0.47 \times 84 + 0.53 \times 75) = \operatorname{round}(39.48 + 39.75) = \mathbf{79 / 100}$$

---

### Thuật toán 7 — `Exact Bitmask Branch-and-Bound PC-SKP` (Tối ưu Tổ hợp Chống Over-engineering)

- **File mã nguồn:** [optimizer.py](../../pipeline/src/gem_pipeline/recommendation/optimizer.py)
- **Vì sao nâng cấp từ `0/1 Knapsack` (v1) lên `Exact PC-SKP` (v4.0)?**
  Bài toán cái túi 0/1 truyền thống giả định mọi kỹ năng hoàn toàn độc lập nhau. Thực tế đồ án IT có **3 quy luật kỹ thuật bắt buộc** mà 0/1 Knapsack bỏ sót:
  1. **Ràng buộc tiên quyết (`Precedence DAG`):** Không thể khuyên sinh viên học `Kubernetes` nếu chưa có `Docker`, không thể học `dbt` nếu chưa có `SQL`, không thể học `Airflow / PyTorch` nếu chưa có `Python`!
  2. **Lợi ích cận biên giảm dần (`Submodular Redundancy Penalty`):** Nếu đồ án đã dùng `PostgreSQL` thì bổ sung thêm `MySQL` (cùng nhóm RDBMS) mang lại giá trị rất thấp mà tốn thời gian vô ích — cần **phạt trùng nhóm chức năng**.
  3. **Hiệu ứng hiệp đồng (`Synergy Bonus`):** Chọn cặp kỹ năng hay đi cùng nhau trên thị trường (có `PPMI` cao như `Docker + CI/CD`) giúp tăng tính gắn kết kiến trúc đồ án.

- **Phát biểu toán học chính xác của bài toán `PC-SKP` (*Precedence-Constrained Submodular Knapsack Problem*):**
  Cho tập kỹ năng ứng viên còn thiếu $\mathcal{C} = \{s_1, \dots, s_n\}$ ($n \le 15$), tập kỹ năng đồ án đã có $S_{\text{cur}}$, và quỹ thời gian đồ án $T \in \{1..6\}$ tháng:
  - **Ngân sách giờ học & tích hợp công nghệ mới (Mô hình giờ tín chỉ đại học UIT/ECTS):**
    Sinh viên dành $\sim 40\text{h/tháng}$ cho đồ án; trích $\sim 25\%$ ($10\text{h/tháng}$) cộng $6\text{h}$ khởi động nền cho việc học & tích hợp công nghệ mới:
    $$B(T) = 6 + 10 \cdot T \implies B(1)=16\text{h}, \; B(2)=26\text{h}, \; B(3)=36\text{h}, \; B(4)=46\text{h}, \; B(5)=56\text{h}, \; B(6)=66\text{h}$$
  - **Giá trị nền mỗi kỹ năng (cân bằng `50/50` hiệu chuẩn theo *Pareto Knee Point*):**
    $$v(s) = 0.50 \cdot \text{RD-IDF}(s, r) + 0.50 \cdot \text{Demand}(s, r)$$
  - **Hàm mục tiêu cần tối đa hóa:**
    $$\max_{S \subseteq \mathcal{C}} \; F(S) = \sum_{s \in S} v(s) \;-\; \lambda_1 \sum_{\{u, v\} \subseteq S \cup S_{\text{cur}}} \mathbb{I}\!\left[\text{SameGroup}(u, v)\right] \;+\; \lambda_2 \sum_{\{u, v\} \subseteq S \cup S_{\text{cur}}} \text{PPMI}(u, v)$$
    với $\lambda_1 = 0.50$, $\lambda_2 = 0.04$, thỏa mãn **đồng thời 2 ràng buộc cứng**:
    $$(1) \; \sum_{s \in S} c(s) \le B(T) \qquad \text{và} \qquad (2) \; \forall s \in S, \; \operatorname{Pre}(s) \subseteq S \cup S_{\text{cur}}$$

- **Thuật toán giải Exact Solver (`Bitmask Branch-and-Bound`):**
  - Trước khi duyệt cây tìm kiếm, mã nguồn tiền tính toán toàn bộ ràng buộc tiên quyết thành mặt nạ bit số nguyên (`req_masks`), ma trận trùng nhóm (`pair_red`) và ma trận hiệp đồng (`pair_ppmi`), đồng thời sắp xếp ứng viên theo tỷ suất giá trị/giờ giảm dần.
  - Ở mỗi nút của cây tìm kiếm nhị phân (chọn / không chọn $s_i$), tính **cận trên lạc quan (`Upper Bound`)**: nếu `điểm hiện tại + tổng giá trị tối đa còn lại ≤ nghiệm tốt nhất hiện có` thì **cắt nhánh ngay lập tức** (`Pruning`).
  - Vì $|\mathcal{C}| \le 15$, thuật toán đảm bảo tìm ra **nghiệm Tối ưu Toàn cục 100% (Globally Optimal)** trong thời gian cực ngắn (`~6 ms/đồ án` thực tế, `0%` vượt ngân sách, `0%` vi phạm tiên quyết).

- **Ví dụ minh họa trực quan (để kể trước Hội đồng):**
  Một sinh viên làm đồ án Data Engineer đã có `{Python, SQL, PostgreSQL}`, còn thiếu `{Docker (8h), CI/CD (6h), Airflow (18h), Kubernetes (28h), MySQL (8h)}`:
  - **Nếu quỹ thời gian = 1 tháng ($B(1) = 16\text{h}$):** `Airflow (18h)` và `Kubernetes (28h)` vượt ngân sách → tự động tạm hoãn chống *over-engineering*; `MySQL (8h)` bị phạt nặng $-\lambda_1 = -0.50$ vì trùng nhóm RDBMS với `PostgreSQL` đã có → PC-SKP chọn đúng cặp **`{Docker (8h) + CI/CD (6h)} = 14/16h`** (vừa gọn ngân sách, vừa ăn thêm điểm thưởng hiệp đồng `PPMI(Docker, CI/CD)`!).
  - **Nếu chỉ dùng 0/1 Knapsack cũ (v1) ở mốc 3 tháng:** Nó có thể chọn `Kubernetes (28h)` mà bỏ `Docker (8h)` (bất khả thi thực tế!) hoặc chọn cả `MySQL` dù đã có `PostgreSQL`! Exact PC-SKP loại trừ 100% hai lỗi này.

---

## PHẦN C — CƠ SỞ KHOA HỌC HIỆU CHUẨN 9/9 THAM SỐ (ZERO MAGIC NUMBERS)

Đây là **"lá chắn thép"** nếu Ban Giám khảo hỏi xoáy: *"Các con số `0.47`, `0.53`, `0.44`, `0.50`, `0.27`, `0.72`... các em tự nghĩ ra hay lấy ở đâu?"*

Toàn bộ `9/9` tham số đều được lập trình kiểm định tự động trong [run_statistical_calibration.py](../../scripts/run_statistical_calibration.py) và lưu bằng chứng tại [statistical_calibration_report.json](../../data/gold/statistical_calibration_report.json):

| # | Tham số | Giá trị chốt v4.0 | Phương pháp khoa học & Công thức xác định |
|---:|---|---|---|
| **1** | Hằng số RRF $k$ | **`60`** | Chuẩn kinh điển từ bài báo gốc **SIGIR 2009** (*Cormack, Clarke & Buettcher*), mặc định của Qdrant & Elasticsearch. |
| **2** | Trọng số thứ hạng $S_{\text{sem}}$ | **$w_i = \frac{1}{\log_2(i+1)}$** | Chuẩn IR **DCG Discount** (*Järvelin & Kekäläinen, TOIS 2002*), bỏ hoàn toàn mảng viết tay `[0.50, 0.30, 0.20, 0.10, 0.05]`. |
| **3** | Ngân sách giờ $B(T)$ | **`6 + 10·T`** | Mô hình giờ học tín chỉ đại học (**UIT / ECTS**): ~25% của 40h đồ án/tháng (`10h/tháng`) + `6h` thiết lập nền tảng. |
| **4** | Ngưỡng Normalizer T4 | **`0.74 / 0.91`** | Phân tách thực nghiệm phân bố Cosine `BGE-M3` giữa nhóm *Công nghệ mới tách biệt* (`0.68–0.78`) và *Biến thể OOD cần gộp* (`0.76–0.91`). |
| **5** | Dải chuẩn hóa $S_{\text{sem}}$ | **`[0.27, 0.72]`** | **Empirical Quantiles** (Phân vị thực nghiệm) đo trực tiếp trên tập truy vấn BGE-M3: $q_{\text{low}} = P_5(\text{Out-of-Market}) = 0.27$, $q_{\text{high}} = P_{95}(\text{In-Domain} + 60 \text{ Repos}) = 0.72$. |
| **6** | Ngưỡng CRAG Gate | **`0.44 / 0.50`** | Tối đa hóa chỉ số **Youden's J** ($J = \text{TPR} - \text{FPR} = \text{Sensitivity} + \text{Specificity} - 1$) trên 45 truy vấn 3 lớp: $J_{\text{low}} = 0.7667$ tại `0.44`, $J_{\text{high}} = 0.8000$ tại `0.49–0.50`. |
| **7** | Trọng số $R_{\text{market}}$ ($\alpha / \beta$) | **`0.47 / 0.53`** | **CRITIC Weighting** (*Diakoulaki et al., 1995*) trên 60 đồ án GitHub thật: chuẩn hóa min-max 2 tiêu chí $j \in \{S_{\text{sem}}, C_{\text{pot}}\}$, tính độ lệch chuẩn $\sigma_j$ (`0.2498` & `0.2828`) và tương quan Pearson $r = 0.2475$, suy ra lượng thông tin $C_j = \sigma_j \sum_k (1 - r_{jk})$ và trọng số khách quan $w_j = C_j / \sum_m C_m \implies \mathbf{(0.47, 0.53)}$. Kết hợp **Phân tích độ nhạy (Sensitivity Analysis)**: khi quét $\alpha \in [0.35, 0.50]$, hệ số tương quan hạng Spearman luôn đạt **$\rho \ge 0.9714$** (chứng minh thứ hạng đánh giá đồ án cực kỳ bền vững!). |
| **8** | Cân bằng RD-IDF / Demand ($w_1 / w_2$) | **`0.50 / 0.50`** | **Pareto Knee Point** (Điểm khuỷu tối ưu đa mục tiêu) quét $w_1 \in \{0.0, 0.1, \dots, 1.0\}$ trên 180 ca: tìm điểm gần điểm lý tưởng $(1, 1)$ nhất theo khoảng cách Euclid $d_{\text{utopia}} = \sqrt{(1 - \tilde{f}_{\text{RD-IDF}})^2 + (1 - \tilde{f}_{\text{Demand}})^2}$ → đạt cực tiểu toàn cục **`0.2356`** đúng tại **`(0.50, 0.50)`**! |
| **9** | Phạt trùng & PPMI ($\lambda_1 / \lambda_2$) | **`0.50 / 0.04`** | **2D Grid Sensitivity Sweep** trên 24 tổ hợp $(\lambda_1, \lambda_2)$: đưa tỷ lệ trùng nhóm chức năng từ **`25.6% → 0.0%`** (trên tập hiệu chuẩn 180 ca), giữ **`97.58%`** giá trị RD-IDF gốc và tăng dương **`+0.17%`** hiệp đồng PPMI. |

---

### Câu trả lời "đinh" 30 giây khi Giám khảo hỏi về hàm lượng khoa học của GEM

> *"Thưa Hội đồng, điểm khác biệt lớn nhất của GEM v4.0 là chúng em **không biến LLM thành hộp đen tự đoán điểm hay khuyên bừa**. LLM chỉ làm đúng 2 việc nó giỏi nhất là đọc hiểu ngôn ngữ và giải thích thân thiện. Toàn bộ phần cốt lõi — từ **Verifier 6 lớp triệt tiêu 0% ảo giác**, **Normalizer 4 tầng RAG**, **Hybrid Search + Cross-Encoder Reranker + CRAG chống bịa JD**, đến **Chấm điểm CRITIC tất định (phương sai = 0)** và **Bộ giải tối ưu Exact PC-SKP chống over-engineering** — đều được mô hình hóa bằng toán học tường minh và **hiệu chuẩn thống kê 9/9 tham số từ chính dữ liệu thật 1.732 JD TopCV và 529 đồ án GitHub**."*
