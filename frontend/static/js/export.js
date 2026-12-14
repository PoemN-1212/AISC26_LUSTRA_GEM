/**
 * GEM Platform — Starter Kit Exporter & Printable A4 Academic Assessment Report
 */

import { state } from "./state.js";
import { escapeHtml, formatNumber, showToast, downloadTextFile, copyToClipboard } from "./utils.js";

function getActiveMetrics(bp) {
  if (state.simulatedMetrics) return state.simulatedMetrics;
  const gap = bp.skill_gap_report || {};
  return bp.readiness_metrics || gap.metrics || {};
}

function buildDynamicDockerCompose(bp) {
  const techText = JSON.stringify(bp || {}).toLowerCase();
  const usesMySQL = techText.includes("mysql");
  const usesMongo = techText.includes("mongodb") || techText.includes("mongo");
  const usesClickHouse = techText.includes("clickhouse") || techText.includes("olap");

  let dbService = `  postgres:
    image: postgres:15-alpine
    container_name: app_postgres
    restart: always
    environment:
      POSTGRES_USER: dev_user
      POSTGRES_PASSWORD: dev_password
      POSTGRES_DB: app_db
    ports:
      - "5432:5432"
    volumes:
      - db_data:/var/lib/postgresql/data`;

  if (usesClickHouse) {
    dbService = `  clickhouse:
    image: clickhouse/clickhouse-server:latest
    container_name: app_clickhouse_olap
    restart: always
    ports:
      - "8123:8123"
      - "9000:9000"
    volumes:
      - db_data:/var/lib/clickhouse`;
  } else if (usesMySQL) {
    dbService = `  mysql:
    image: mysql:8.0
    container_name: app_mysql
    restart: always
    environment:
      MYSQL_ROOT_PASSWORD: dev_root_password
      MYSQL_DATABASE: app_db
      MYSQL_USER: dev_user
      MYSQL_PASSWORD: dev_password
    ports:
      - "3306:3306"
    volumes:
      - db_data:/var/lib/mysql`;
  } else if (usesMongo) {
    dbService = `  mongodb:
    image: mongo:7
    container_name: app_mongodb
    restart: always
    ports:
      - "27017:27017"
    volumes:
      - db_data:/data/db`;
  }

  return `services:
${dbService}

  # Caching Layer (Career Booster)
  redis:
    image: redis:7-alpine
    container_name: app_redis
    restart: always
    ports:
      - "6379:6379"

volumes:
  db_data:
`;
}

export function openExportModal() {
  document.getElementById("export-modal")?.classList.add("active");
  updateExportContent();
}

export function closeExportModal() {
  document.getElementById("export-modal")?.classList.remove("active");
}

export function switchModalTab(tabKey) {
  state.exportTab = tabKey;
  document.querySelectorAll(".modal-tab-btn").forEach(btn => {
    btn.classList.toggle("active", btn.id === `modal-tab-${tabKey}`);
  });
  updateExportContent();
}

export function updateExportContent() {
  const bp = state.blueprint || {};
  const role = bp.target_role || "Backend Developer";
  const idea = bp.idea_text || "Hệ thống CNTT";
  const domain = bp.domain || "Phần mềm & Dữ liệu";
  const gap = bp.skill_gap_report || {};
  const metrics = getActiveMetrics(bp);

  const filenameEl = document.getElementById("export-filename");
  const codeEl = document.getElementById("export-code-preview");
  if (!filenameEl || !codeEl) return;

  let code = "";

  if (state.exportTab === "readme") {
    filenameEl.textContent = "README.md";
    code = `# 💎 Đề Tài: ${idea}
### Định hướng Vị trí: ${role} · Lĩnh vực: ${domain}
*Đồ án áp dụng Chuẩn Kiến trúc Năng lực & Thu hẹp Skill Gap của GEM (AISC 2026 - UIT)*

---

## 🎯 1. Mục tiêu Đề tài & Nghiệp vụ Cốt lõi
- Xây dựng hoàn chỉnh sản phẩm giải quyết bài toán ${domain}.
- Áp dụng các chuẩn công nghệ thực tế đòi hỏi từ kho ${formatNumber(state.totalJds)} JDs TopCV Việt Nam.

## 🏗️ 2. Kiến trúc Công nghệ 3 Lớp (GEM Blueprint)
- **Lớp 1 (Core Foundation):** Xây dựng MVP sản phẩm chạy được phục vụ bảo vệ đồ án.
- **Lớp 2 (Career Boosters):** Bổ sung Docker, Redis Caching, CI/CD và Unit Test tự động để nâng cao năng lực thực chiến.
- **Lớp 3 (Personal Extension):** Module chuyên sâu hướng nghiệp theo định hướng ${role}.

## 📦 3. Bằng chứng Bàn giao Kỹ thuật (Verifiable Evidence Artifacts)
${(gap.actionable_gaps || []).length
  ? (gap.actionable_gaps || []).map(g => `- **${g.skill}:** ${g.proof_deliverable}`).join("\n")
  : "- `Dockerfile` & `docker-compose.yml`: Đóng gói môi trường chạy 1 lệnh.\n- `tests/`: Bộ kiểm thử tự động đảm bảo chất lượng source code.\n- `docs/api_spec.yaml`: Tài liệu đặc tả OpenAPI/Swagger."}

## 🚀 4. Hướng dẫn Khởi chạy Nhanh
\`\`\`bash
docker compose up -d
\`\`\`
`;
  } else if (state.exportTab === "docker") {
    filenameEl.textContent = "docker-compose.yml";
    code = buildDynamicDockerCompose(bp);
  } else {
    filenameEl.textContent = "Tom_tat_de_tai_GVHD.md";
    code = `# BẢN TÓM TẮT ĐỀ TÀI & LUẬN ĐIỂM KỸ THUẬT NỘP GIẢNG VIÊN HƯỚNG DẪN
**Đề tài:** ${idea}
**Sinh viên thực hiện:** Nhóm sinh viên CNTT
**Vị trí nghề nghiệp định hướng:** ${role}

---

### 1. Bối cảnh & Tính cấp thiết của Đề tài
Đề tài tập trung giải quyết bài toán thuộc miền ${domain}. Nhóm sử dụng Nền tảng GEM (AISC 2026) đối chiếu với ${formatNumber(state.totalJds)} tin tuyển dụng TopCV để lượng hóa khoảng cách kỹ năng (Skill Gap).

### 2. Các Chỉ số Định lượng Khoa học (GEM Engine)
- Điểm Khớp nối Thực chiến (Market Readiness): ${metrics.readiness_score ?? 80}/100 Điểm.
- Độ bao phủ kỹ năng tự nhiên ban đầu (Baseline Coverage): ${metrics.baseline_coverage ?? 45}%.
- Độ bao phủ tiềm năng sau can thiệp (Potential Coverage): ${metrics.potential_coverage ?? 85}%.
- Mức độ thu hẹp khoảng cách kỹ năng: ${metrics.gap_reduction_delta || "+40%"}.

### 3. Kế hoạch Hành động & Bằng chứng Nộp Git Repo
${(gap.actionable_gaps || []).map(g => `- Công nghệ: ${g.skill}\n  + Lý do kỹ thuật: ${g.why_needed}\n  + Bằng chứng bàn giao: ${g.proof_deliverable}`).join("\n\n")}

Kính trình Giảng viên hướng dẫn xem xét và phê duyệt!
`;
  }

  codeEl.textContent = code;
}

export async function copyExportCode() {
  const codeEl = document.getElementById("export-code-preview");
  const copyBtnText = document.getElementById("copy-btn-text");
  if (!codeEl) return;

  try {
    await copyToClipboard(codeEl.textContent || "");
    if (copyBtnText) copyBtnText.textContent = "Đã chép! ✓";
    showToast("📋 Đã sao chép nội dung vào Clipboard", "success");
    setTimeout(() => {
      if (copyBtnText) copyBtnText.textContent = "Sao chép";
    }, 2000);
  } catch {
    showToast("Không thể sao chép tự động", "warning");
  }
}

export function downloadExportFile() {
  const filename = document.getElementById("export-filename")?.textContent || "starter_kit.txt";
  const content = document.getElementById("export-code-preview")?.textContent || "";
  downloadTextFile(filename, content);
  showToast(`💾 Đã tải file ${filename} về máy`, "success");
}

export function printAssessmentReport() {
  if (!state.blueprint) {
    showToast("⚠️ Vui lòng phân tích đề tài hoặc bấm xem đề tài mẫu trước khi in báo cáo!", "warning");
    return;
  }

  const bp = state.blueprint;
  const gap = bp.skill_gap_report || {};
  const metrics = getActiveMetrics(bp);
  const printContainer = document.getElementById("printable-report");
  if (!printContainer) return;

  const role = bp.target_role || "Backend Developer";
  const idea = bp.idea_text || "Đề tài Đồ án Tốt nghiệp CNTT";
  const domain = bp.domain || "Công nghệ Thông tin & Dữ liệu";

  printContainer.innerHTML = `
    <div style="border-bottom: 2px solid #000; padding-bottom: 12px; margin-bottom: 20px;">
      <div style="display: flex; justify-content: space-between; align-items: flex-start;">
        <div>
          <div style="font-size: 13pt; font-weight: bold; text-transform: uppercase;">TRƯỜNG ĐẠI HỌC CÔNG NGHỆ THÔNG TIN - ĐHQG-HCM</div>
          <div style="font-size: 10pt; font-weight: 600;">CUỘC THI AI SOLUTION CHALLENGE 2026 (AISC 2026)</div>
        </div>
        <div style="text-align: right;">
          <div style="font-size: 14pt; font-weight: 800; color: #0284c7;">GEM PLATFORM</div>
          <div style="font-size: 9pt; font-style: italic;">Hệ Thống Thẩm Định Năng Lực Đồ Án CNTT</div>
        </div>
      </div>
      <h1 style="text-align: center; margin: 20px 0 6px 0; font-size: 16pt; text-transform: uppercase;">
        BẢN BÁO CÁO THẨM ĐỊNH NĂNG LỰC ĐỒ ÁN &amp; THU HẸP SKILL GAP
      </h1>
      <div style="text-align: center; font-size: 10pt; font-style: italic;">
        (Căn cứ hệ quy chiếu ${formatNumber(state.totalJds)} Tin Tuyển Dụng IT Thực Tế TopCV Việt Nam · Chuẩn Kiểm Định AISC 2026)
      </div>
    </div>

    <table style="width: 100%; border-collapse: collapse; margin-bottom: 18px; font-size: 10.5pt;">
      <tr><td style="padding: 6px; border: 1px solid #ccc; width: 28%; font-weight: bold; background: #f9fafb;">Tên Đề Tài:</td><td style="padding: 6px; border: 1px solid #ccc; font-weight: 600;">${escapeHtml(idea)}</td></tr>
      <tr><td style="padding: 6px; border: 1px solid #ccc; font-weight: bold; background: #f9fafb;">Miền Nghiệp Vụ:</td><td style="padding: 6px; border: 1px solid #ccc;">${escapeHtml(domain)}</td></tr>
      <tr><td style="padding: 6px; border: 1px solid #ccc; font-weight: bold; background: #f9fafb;">Vị Trí Hướng Tới:</td><td style="padding: 6px; border: 1px solid #ccc; font-weight: bold; color: #0284c7;">${escapeHtml(role)}</td></tr>
      <tr><td style="padding: 6px; border: 1px solid #ccc; font-weight: bold; background: #f9fafb;">Quỹ Thời Gian:</td><td style="padding: 6px; border: 1px solid #ccc;">${bp.time_months || 3} Tháng (Theo Lộ trình Sprint)</td></tr>
      <tr>
        <td style="padding: 6px; border: 1px solid #ccc; font-weight: bold; background: #f9fafb;">Điểm Khớp Nối Thực Chiến:</td>
        <td style="padding: 6px; border: 1px solid #ccc; font-weight: 800; font-size: 11.5pt; color: #059669;">
          ${metrics.readiness_score ?? 80}/100 Điểm (Độ phủ tiềm năng: ${metrics.potential_coverage ?? 85}%, Mức thu hẹp gap: ${escapeHtml(metrics.gap_reduction_delta || "+40%")})
        </td>
      </tr>
    </table>

    <h3 style="font-size: 12pt; margin: 14px 0 8px 0; border-bottom: 1px solid #ccc; padding-bottom: 4px;">1. Kỹ Năng Tự Nhiên Đã Bao Phủ (Covered Baseline)</h3>
    <table style="width: 100%; border-collapse: collapse; margin-bottom: 16px; font-size: 10pt;">
      <thead><tr style="background: #f3f4f6;"><th style="border: 1px solid #ccc; padding: 6px; text-align: left; width: 30%;">Kỹ Năng</th><th style="border: 1px solid #ccc; padding: 6px; text-align: left;">Lý Do Kỹ Thuật</th><th style="border: 1px solid #ccc; padding: 6px; text-align: center; width: 15%;">Nhu Cầu</th></tr></thead>
      <tbody>
        ${(gap.covered_skills || []).map(s => `
          <tr>
            <td style="border: 1px solid #ccc; padding: 6px; font-weight: bold;">${escapeHtml(s.skill)}</td>
            <td style="border: 1px solid #ccc; padding: 6px;">${escapeHtml(s.reason)}</td>
            <td style="border: 1px solid #ccc; padding: 6px; text-align: center; font-weight: bold;">${s.demand_pct ? `${s.demand_pct}%` : "Core"}</td>
          </tr>
        `).join("")}
      </tbody>
    </table>

    <h3 style="font-size: 12pt; margin: 14px 0 8px 0; border-bottom: 1px solid #ccc; padding-bottom: 4px;">2. Kế Hoạch Can Thiệp Bổ Sung &amp; Bằng Chứng Nộp Git (Verifiable Evidence Artifacts)</h3>
    <table style="width: 100%; border-collapse: collapse; margin-bottom: 16px; font-size: 10pt;">
      <thead><tr style="background: #f3f4f6;"><th style="border: 1px solid #ccc; padding: 6px; text-align: left; width: 25%;">Kỹ Năng Cần Bổ Sung</th><th style="border: 1px solid #ccc; padding: 6px; text-align: left;">Hành Động Triển Khai</th><th style="border: 1px solid #ccc; padding: 6px; text-align: left; width: 35%;">Bằng Chứng Git (Artifact)</th></tr></thead>
      <tbody>
        ${(gap.actionable_gaps || []).map(g => `
          <tr>
            <td style="border: 1px solid #ccc; padding: 6px; font-weight: bold; color: #b45309;">${escapeHtml(g.skill)}</td>
            <td style="border: 1px solid #ccc; padding: 6px;">${escapeHtml(g.action_item)}</td>
            <td style="border: 1px solid #ccc; padding: 6px; font-weight: 600;">📦 ${escapeHtml(g.proof_deliverable)}</td>
          </tr>
        `).join("")}
      </tbody>
    </table>

    <h3 style="font-size: 12pt; margin: 14px 0 8px 0; border-bottom: 1px solid #ccc; padding-bottom: 4px;">3. Kỹ Năng Tạm Hoãn để Tránh Over-engineering</h3>
    <ul style="font-size: 10pt; line-height: 1.6; margin-left: 18px; margin-bottom: 24px;">
      ${(gap.deferred_or_overkill || []).map(d => `<li><b>${escapeHtml(d.skill)}</b>: ${escapeHtml(d.reason)} <i>(${escapeHtml(d.verdict || "Tạm hoãn")})</i></li>`).join("")}
    </ul>

    <div style="margin-top: 36px; display: flex; justify-content: space-between; text-align: center; font-size: 10.5pt; page-break-inside: avoid;">
      <div style="width: 45%;">
        <div style="font-weight: bold;">ĐẠI DIỆN NHÓM SINH VIÊN</div>
        <div style="font-style: italic; font-size: 9pt; margin-bottom: 56px;">(Ký và ghi rõ họ tên)</div>
        <div style="font-weight: 600;">Nhóm Sinh viên Thực hiện</div>
      </div>
      <div style="width: 45%;">
        <div style="font-weight: bold;">GIẢNG VIÊN HƯỚNG DẪN DUYỆT</div>
        <div style="font-style: italic; font-size: 9pt; margin-bottom: 56px;">(Ký và cho ý kiến chuyên môn)</div>
        <div style="font-weight: 600;">Hội đồng / GVHD Đề tài</div>
      </div>
    </div>
  `;

  window.print();
}
