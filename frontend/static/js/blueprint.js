/**
 * GEM Platform — Right Blueprint Panel, SVG Gauge, 5-Axis Radar & Live Simulator
 */

import { state } from "./state.js";
import { escapeHtml, formatNumber, showToast } from "./utils.js";

const RADAR_AXES = [
  { name: "Kiến trúc & Logic", bFactor: 0.95, pFactor: 1.0 },
  { name: "CSDL & Lưu trữ", bFactor: 1.05, pFactor: 0.98 },
  { name: "Kiểm thử & QA", bFactor: 0.70, pFactor: 0.92 },
  { name: "Docker & DevOps", bFactor: 0.75, pFactor: 1.02 },
  { name: "Chuẩn Bàn Giao", bFactor: 0.90, pFactor: 1.0 },
];

const RADAR_ANGLES = [0, 1, 2, 3, 4].map(i => -Math.PI / 2 + (i * 2 * Math.PI) / 5);

export function calculateGaugeOffset(score) {
  const circumference = 283;
  const pct = Math.min(100, Math.max(0, Number(score) || 0));
  return circumference - (circumference * pct) / 100;
}

function getScoreColor(score) {
  if (score >= 80) return "var(--accent-emerald)";
  if (score >= 60) return "var(--accent-cyan)";
  return "var(--accent-amber)";
}

function formatProofArtifacts(rawText) {
  const safe = escapeHtml(rawText || "");
  return safe.replace(
    /(\b(?:Dockerfile|docker-compose\.ya?ml|README\.md|openapi\.ya?ml|swagger\.json|pytest\.ini|Makefile|requirements\.txt|\.github\/workflows\/[\w.-]+|[\w./-]+\.(?:ya?ml|json|sql|py|ts|tsx|js|sh|tf|md)|tests\/[\w./-]*)\b)/g,
    '<code class="git-file-chip">$1</code>'
  );
}

function animateGaugeScore(targetScore) {
  const numEl = document.getElementById("gauge-score-num");
  const circleEl = document.getElementById("gauge-fill-circle");
  if (!numEl || !circleEl) return;

  const finalVal = Math.max(0, Math.min(100, Math.round(Number(targetScore) || 0)));
  const finalOffset = calculateGaugeOffset(finalVal);

  circleEl.style.transition = "none";
  circleEl.style.strokeDashoffset = "283";
  void circleEl.getBoundingClientRect();
  circleEl.style.transition = "stroke-dashoffset 0.75s cubic-bezier(0.22, 1, 0.36, 1), stroke 0.3s ease";
  circleEl.style.strokeDashoffset = String(finalOffset);

  const duration = 680;
  const start = performance.now();
  const tick = (now) => {
    const progress = Math.min(1, (now - start) / duration);
    const eased = 1 - Math.pow(1 - progress, 3);
    numEl.textContent = String(Math.round(finalVal * eased));
    if (progress < 1) {
      requestAnimationFrame(tick);
    } else {
      numEl.textContent = String(finalVal);
    }
  };
  requestAnimationFrame(tick);
}

export function generateRadarSvg(baselinePct, potentialPct) {
  const cx = 200;
  const cy = 132;
  const maxR = 82;

  const getPolygonPoints = (score, factorKey) =>
    RADAR_AXES.map((axis, i) => {
      const val = Math.min(100, Math.max(15, score * axis[factorKey]));
      const r = (val / 100) * maxR;
      return `${(cx + r * Math.cos(RADAR_ANGLES[i])).toFixed(1)},${(cy + r * Math.sin(RADAR_ANGLES[i])).toFixed(1)}`;
    }).join(" ");

  const gridPolygons = [0.25, 0.5, 0.75, 1.0]
    .map(lvl => {
      const pts = RADAR_ANGLES.map(a =>
        `${(cx + maxR * lvl * Math.cos(a)).toFixed(1)},${(cy + maxR * lvl * Math.sin(a)).toFixed(1)}`
      ).join(" ");
      return `<polygon points="${pts}" fill="none" stroke="rgba(148,163,184,0.16)" stroke-width="1"/>`;
    })
    .join("");

  const axisLines = RADAR_ANGLES.map(a =>
    `<line x1="${cx}" y1="${cy}" x2="${(cx + maxR * Math.cos(a)).toFixed(1)}" y2="${(cy + maxR * Math.sin(a)).toFixed(1)}" stroke="rgba(148,163,184,0.18)" stroke-width="1"/>`
  ).join("");

  const labelOffsets = [
    { dx: 0, dy: -10, anchor: "middle" },
    { dx: 6, dy: 3, anchor: "start" },
    { dx: 6, dy: 12, anchor: "start" },
    { dx: -6, dy: 12, anchor: "end" },
    { dx: -6, dy: 3, anchor: "end" },
  ];

  const axisLabels = RADAR_AXES.map((axis, i) => {
    const x = cx + (maxR + 12) * Math.cos(RADAR_ANGLES[i]) + labelOffsets[i].dx;
    const y = cy + (maxR + 12) * Math.sin(RADAR_ANGLES[i]) + labelOffsets[i].dy;
    return `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" text-anchor="${labelOffsets[i].anchor}" font-size="9.5" font-weight="600">${axis.name}</text>`;
  }).join("");

  return `
    <svg class="radar-svg" viewBox="0 0 400 255">
      ${gridPolygons}
      ${axisLines}
      <polygon id="radar-baseline-poly" points="${getPolygonPoints(baselinePct, "bFactor")}" fill="rgba(100, 116, 139, 0.16)" stroke="#64748b" stroke-width="1.5" stroke-dasharray="3,3"/>
      <polygon id="radar-potential-poly" points="${getPolygonPoints(potentialPct, "pFactor")}" fill="rgba(37, 99, 235, 0.18)" stroke="var(--accent-cyan)" stroke-width="2"/>
      ${axisLabels}
    </svg>
  `;
}

export function renderEmptyBlueprint() {
  const container = document.getElementById("blueprint-content");
  if (!container) return;
  document.getElementById("blueprint-header-exports")?.classList.remove("has-report");

  container.innerHTML = `
    <div class="empty-blueprint-state executive-showcase">
      <div class="showcase-hero">
        <div class="showcase-eyebrow">
          <span class="showcase-live-dot"></span>
          <span>SHIFT-LEFT CAREER ALIGNMENT · GEM v4.0</span>
        </div>
        <h3 class="showcase-title">Định lượng Độ vênh Kỹ năng &amp; Chuẩn hóa Bằng chứng Đồ án IT</h3>
        <p class="showcase-desc">
          Khớp nối trực tiếp ý tưởng đồ án với dữ liệu tuyển dụng thực tế TopCV, tính điểm thực chiến tất định <code>R_market</code> và chống Over-engineering bằng tối ưu hóa tổ hợp <b>PC-SKP</b>.
        </p>

        <div class="showcase-kpi-strip">
          <div class="showcase-kpi">
            <span class="showcase-kpi-val">1,732</span>
            <span class="showcase-kpi-lbl">JDs TopCV Sạch</span>
          </div>
          <div class="showcase-kpi">
            <span class="showcase-kpi-val emerald">31,982</span>
            <span class="showcase-kpi-lbl">Skills · 0% Ảo giác</span>
          </div>
          <div class="showcase-kpi">
            <span class="showcase-kpi-val indigo">529</span>
            <span class="showcase-kpi-lbl">Đồ án GitHub</span>
          </div>
        </div>

        <div class="showcase-pipeline-strip">
          <span class="pipe-node"><b>1.</b> Qdrant Hybrid BGE-M3</span>
          <span class="pipe-arrow">→</span>
          <span class="pipe-node"><b>2.</b> ONNX Reranker</span>
          <span class="pipe-arrow">→</span>
          <span class="pipe-node"><b>3.</b> CRAG Gate</span>
          <span class="pipe-arrow">→</span>
          <span class="pipe-node"><b>4.</b> Exact PC-SKP</span>
        </div>
      </div>

      <div class="demo-showcase-box">
        <div class="demo-showcase-label">Kịch bản Demo Hội đồng (1-Click Live Run)</div>
        <div class="demo-showcase-buttons">
          <button type="button" class="demo-btn" data-demo="olap">
            <span class="demo-btn-icon">
              <svg class="ui-icon ui-icon-lg" viewBox="0 0 24 24"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>
            </span>
            <div class="demo-btn-text">
              <div class="demo-btn-top">
                <b>OLAP Big Data &amp; Fraud Detection</b>
                <span class="demo-case-tag tag-blue">CRAG HIGH · Data Engineer</span>
              </div>
              <span>ClickHouse, dbt, Airflow · Đối chiếu 100% JD thực tế · 3 Tháng</span>
            </div>
            <span class="demo-arrow">→</span>
          </button>

          <button type="button" class="demo-btn" data-demo="ecom">
            <span class="demo-btn-icon">
              <svg class="ui-icon ui-icon-lg" viewBox="0 0 24 24"><circle cx="9" cy="21" r="1"/><circle cx="20" cy="21" r="1"/><path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6"/></svg>
            </span>
            <div class="demo-btn-text">
              <div class="demo-btn-top">
                <b>Web E-Commerce Đa Kênh Tích Hợp</b>
                <span class="demo-case-tag tag-emerald">Backend · PC-SKP Tối ưu</span>
              </div>
              <span>PostgreSQL, Redis, Docker · Thử chuyển 3 Tháng → 1 Tháng để xem PC-SKP</span>
            </div>
            <span class="demo-arrow">→</span>
          </button>

          <button type="button" class="demo-btn" data-demo="ai">
            <span class="demo-btn-icon">
              <svg class="ui-icon ui-icon-lg" viewBox="0 0 24 24"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><line x1="9" y1="1" x2="9" y2="4"/><line x1="15" y1="1" x2="15" y2="4"/><line x1="9" y1="20" x2="9" y2="23"/><line x1="15" y1="20" x2="15" y2="23"/><line x1="20" y1="9" x2="23" y2="9"/><line x1="20" y1="14" x2="23" y2="14"/><line x1="1" y1="9" x2="4" y2="9"/><line x1="1" y1="14" x2="4" y2="14"/></svg>
            </span>
            <div class="demo-btn-text">
              <div class="demo-btn-top">
                <b>Hệ Thống Y Tế &amp; Chẩn Đoán Hình Ảnh AI</b>
                <span class="demo-case-tag tag-purple">AI / ML Engineer</span>
              </div>
              <span>FastAPI Model Serving, PyTorch, Docker · Lộ trình chuẩn triển khai</span>
            </div>
            <span class="demo-arrow">→</span>
          </button>

          <button type="button" class="demo-btn demo-btn-crag" data-demo="crag">
            <span class="demo-btn-icon">
              <svg class="ui-icon ui-icon-lg" viewBox="0 0 24 24"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
            </span>
            <div class="demo-btn-text">
              <div class="demo-btn-top">
                <b>Điều Khiển Tàu Ngầm Tự Hành (Đề Tài Ngách)</b>
                <span class="demo-case-tag tag-amber">Test CRAG Gate · Chống Bịa</span>
              </div>
              <span>Kiểm chứng hệ thống trung thực cảnh báo khi độ khớp JD TopCV thấp</span>
            </div>
            <span class="demo-arrow">→</span>
          </button>
        </div>
      </div>
    </div>
  `;
}

export function setBlueprintReloadingState(isLoading, queryText = "") {
  const roleBadge = document.getElementById("blueprint-target-role");
  const blueprintContent = document.getElementById("blueprint-content");
  if (!blueprintContent) return;

  if (isLoading) {
    if (roleBadge) {
      roleBadge.dataset.origText = roleBadge.textContent;
      roleBadge.innerHTML = '<span class="reloading-spin">🔄</span> Đang cập nhật...';
      roleBadge.classList.add("role-badge-reloading");
    }

    const inquiryBox = blueprintContent.querySelector(".readiness-inquiry-box .inquiry-text");
    if (inquiryBox && queryText) {
      inquiryBox.innerHTML = `"${escapeHtml(queryText)}" <span class="inquiry-updating-tag">⏳ Đang phân tích...</span>`;
    }

    let reloadBanner = document.getElementById("blueprint-reload-banner");
    if (!reloadBanner) {
      reloadBanner = document.createElement("div");
      reloadBanner.id = "blueprint-reload-banner";
      reloadBanner.className = "blueprint-reload-banner";
      reloadBanner.innerHTML = `
        <div class="reload-banner-inner">
          <div class="reload-banner-spinner"></div>
          <div class="reload-banner-text">
            <b>Đang tái phân tích độ vênh kỹ năng &amp; cập nhật báo cáo cho câu hỏi mới...</b>
            <span>Hệ thống đang đối chiếu ${formatNumber(state.totalJds)} JDs TopCV, tính toán lại điểm thực chiến &amp; ma trận kỹ năng.</span>
          </div>
        </div>
      `;
      blueprintContent.insertBefore(reloadBanner, blueprintContent.firstChild);
      blueprintContent.classList.add("blueprint-is-reloading");
      blueprintContent.scrollTop = 0;
    }

    const emptyState = blueprintContent.querySelector(".empty-blueprint-state");
    if (emptyState) {
      emptyState.style.display = "none";
      if (!document.getElementById("blueprint-skeleton-loading")) {
        const skeleton = document.createElement("div");
        skeleton.id = "blueprint-skeleton-loading";
        skeleton.className = "blueprint-skeleton-loading";
        skeleton.innerHTML = `
          <div class="skeleton-card-pulse">
            <div class="skeleton-shimmer-line skeleton-title"></div>
            <div class="skeleton-shimmer-line skeleton-desc"></div>
            <div class="skeleton-row">
              <div class="skeleton-circle"></div>
              <div class="skeleton-shimmer-line skeleton-col"></div>
            </div>
            <div class="skeleton-shimmer-line skeleton-desc" style="width: 78%;"></div>
          </div>
        `;
        blueprintContent.appendChild(skeleton);
      }
    }
  } else {
    document.getElementById("blueprint-reload-banner")?.remove();
    document.getElementById("blueprint-skeleton-loading")?.remove();
    blueprintContent.classList.remove("blueprint-is-reloading");
    roleBadge?.classList.remove("role-badge-reloading");

    const emptyState = blueprintContent.querySelector(".empty-blueprint-state");
    if (emptyState && !state.blueprint) {
      emptyState.style.display = "flex";
    }
  }
}

export function triggerBlueprintReloadEffect() {
  const blueprintContent = document.getElementById("blueprint-content");
  if (!blueprintContent) return;
  blueprintContent.classList.remove("blueprint-updated-pulse");
  void blueprintContent.offsetWidth;
  blueprintContent.classList.add("blueprint-updated-pulse");
  setTimeout(() => blueprintContent.classList.remove("blueprint-updated-pulse"), 1500);
}

export function renderBlueprint(bp) {
  const container = document.getElementById("blueprint-content");
  const roleBadge = document.getElementById("blueprint-target-role");
  const scoreBadge = document.getElementById("blueprint-readiness-badge");
  const tunerBar = document.getElementById("blueprint-tuner-bar");
  const tunerSelect = document.getElementById("tuner-role-select");

  if (!container) return;

  if (roleBadge) roleBadge.textContent = bp.target_role || "Định hướng";
  if (tunerBar) tunerBar.style.display = "flex";
  if (tunerSelect && bp.target_role) tunerSelect.value = bp.target_role;

  // Sync active time pill
  if (bp.time_months) {
    document.querySelectorAll("#tuner-time-pills .time-pill").forEach(pill => {
      pill.classList.toggle("active", parseInt(pill.dataset.months, 10) === Number(bp.time_months));
    });
  }

  const gap = bp.skill_gap_report || {};
  const metrics = bp.readiness_metrics || gap.metrics || {};
  const score = metrics.readiness_score ?? 80;
  const baseline = metrics.baseline_coverage ?? 45;
  const potential = metrics.potential_coverage ?? 85;
  const semantic = metrics.semantic_fit ?? 85;
  const scoreColor = getScoreColor(score);

  // Sync initial simulated metrics
  state.simulatedMetrics = {
    readiness_score: score,
    semantic_fit: semantic,
    baseline_coverage: baseline,
    potential_coverage: potential,
    gap_reduction_delta: metrics.gap_reduction_delta || `+${potential - baseline}%`,
  };

  if (scoreBadge) {
    scoreBadge.textContent = `🎯 ${score}/100 Điểm Thực Chiến`;
    scoreBadge.style.display = "inline-flex";
  }

  state.activeGaps.clear();
  (gap.actionable_gaps || []).forEach((g, idx) => {
    state.activeGaps.add(g.skill || `gap-${idx}`);
  });

  const displayDomain = bp.domain || state.projectTopic || "Đồ án Kỹ thuật & Công nghệ Thông tin";
  const displayInquiry = bp.user_inquiry || state.latestUserQuery || "";

  let html = "";

  // 1. Readiness Dashboard
  html += `
    <div class="readiness-card">
      <div class="readiness-top-bar">
        <div class="readiness-project-badge" title="Miền đề tài: ${escapeHtml(displayDomain)}">
          <span class="project-badge-tag">💡 Đề tài</span>
          <span class="project-badge-name">${escapeHtml(displayDomain)}</span>
        </div>
        ${displayInquiry ? `
          <div class="readiness-inquiry-box">
            <span class="inquiry-icon">💬</span>
            <div class="inquiry-body">
              <span class="inquiry-label">Nội dung đang hỏi:</span>
              <span class="inquiry-text">"${escapeHtml(displayInquiry)}"</span>
            </div>
          </div>
        ` : ""}
      </div>

      <div class="readiness-hero-row">
        <div class="readiness-info">
          <div class="readiness-title">🎯 Điểm Khớp Nối Thực Chiến (Market Readiness)</div>
          <div class="readiness-desc">
            Đo lường độ sẵn sàng thực tế khi đối chiếu với <b>${gap.sample_jd_count || 50}</b> tin tuyển dụng <b>${escapeHtml(bp.target_role || "IT")}</b> trên TopCV Việt Nam.
          </div>
        </div>

        <div class="readiness-gauge-box" title="Điểm thực chiến đồ án">
          <svg class="readiness-gauge-svg" width="94" height="94" viewBox="0 0 100 100">
            <circle class="gauge-bg" cx="50" cy="50" r="45"></circle>
            <circle class="gauge-fill" id="gauge-fill-circle" cx="50" cy="50" r="45"
              style="stroke-dashoffset: ${calculateGaugeOffset(score)}; stroke: ${scoreColor};"></circle>
          </svg>
          <div class="gauge-center">
            <span class="gauge-score-value" id="gauge-score-num" style="color: ${scoreColor};">${score}</span>
            <span class="gauge-score-label">ĐIỂM</span>
          </div>
        </div>

        <div class="readiness-radar-box" title="Radar phân bổ năng lực 5 chiều">
          <span class="radar-title">Radar Năng Lực Đa Chiều</span>
          <div id="radar-chart-container">${generateRadarSvg(baseline, potential)}</div>
          <div class="radar-legend">
            <span class="radar-legend-item"><span class="radar-dot baseline"></span> Xuất phát: ${baseline}%</span>
            <span class="radar-legend-item"><span class="radar-dot potential"></span> GEM: <span id="radar-legend-pot">${potential}%</span></span>
          </div>
        </div>
      </div>

      <div class="metric-pill-grid">
        <div class="metric-pill">
          <div class="metric-pill-label">Phù hợp ngữ nghĩa</div>
          <div class="metric-pill-val" style="color: var(--accent-cyan);">${semantic}%</div>
        </div>
        <div class="metric-pill">
          <div class="metric-pill-label">Độ phủ ban đầu</div>
          <div class="metric-pill-val" style="color: var(--text-muted);">${baseline}%</div>
        </div>
        <div class="metric-pill">
          <div class="metric-pill-label">Độ phủ sau can thiệp</div>
          <div class="metric-pill-val" id="val-potential-coverage" style="color: var(--accent-emerald);">${potential}%</div>
        </div>
        <div class="metric-pill">
          <div class="metric-pill-label">Mức thu hẹp Gap</div>
          <div class="metric-pill-val metric-pill-delta" id="val-gap-delta">${escapeHtml(state.simulatedMetrics.gap_reduction_delta)}</div>
        </div>
      </div>

      ${(() => {
        const src = metrics.semantic_source || "";
        const rawCos = typeof metrics.raw_cosine_avg === "number" ? metrics.raw_cosine_avg.toFixed(4) : "—";
        const jdCnt = metrics.matched_jd_count || 0;
        const isQdrant = src === "qdrant_bge_m3_cosine";
        const isHybridRerank = (metrics.retrieval_pipeline || "").includes("reranked");
        const isHybridRrf = (metrics.retrieval_pipeline || "").includes("hybrid");
        const cragSuffix = metrics.crag_tier
          ? ` · CRAG ${metrics.crag_tier}${metrics.crag_expanded_round2 ? " (R2 Expanded)" : ""}`
          : "";
        const srcLabel = isQdrant
          ? (isHybridRerank
              ? `Qdrant Hybrid BGE-M3 + Reranker · raw ${rawCos} (Top-${jdCnt} JDs)${cragSuffix}`
              : isHybridRrf
                ? `Qdrant Hybrid BGE-M3 RRF · raw ${rawCos} (Top-${jdCnt} JDs)${cragSuffix}`
                : `Qdrant BGE-M3 Cosine · raw ${rawCos} (Top-${jdCnt} JDs)${cragSuffix}`)
          : src === "sql_keyword_fallback"
            ? `SQL Keyword Fallback · raw ${rawCos}`
            : "TopCV Weighted Coverage";
        const srcCls = isQdrant ? "source-qdrant" : "source-fallback";
        const opt = metrics.optimization;
        const optTag = (opt && (opt.algorithm || "").includes("PC-SKP")) ? "PC-SKP" : "Knapsack";
        const optPill = opt && typeof opt.budget_hours === "number"
          ? `<span class="formula-source-pill source-knapsack" title="Tối ưu ${opt.algorithm || 'PC-SKP'} trong quỹ ${opt.time_months || 3} tháng (chọn ${opt.selected_count}/${opt.total_candidates} kỹ năng · PPMI +${opt.synergy_bonus || 0} · 0 vi phạm tiên quyết)">
               <span class="source-dot"></span>
               <span>${optTag}: ${opt.used_hours}/${opt.budget_hours}h · RD-IDF</span>
             </span>`
          : "";
        const cragBanner = metrics.crag_warning
          ? `<div class="crag-alert-banner crag-low" role="alert">
               <strong>Cảnh báo CRAG Gate (Độ khớp JD thấp):</strong> ${escapeHtml(metrics.crag_warning)}
             </div>`
          : (metrics.crag_expanded_round2
              ? `<div class="crag-alert-banner crag-expanded">
                   <strong>CRAG Tự sửa lỗi (Query Expansion Vòng 2):</strong> Đề tài mô tả ngắn/mơ hồ — hệ thống đã tự động mở rộng truy vấn bằng kỹ năng RD-IDF lõi của ngành để tìm JD sát hơn.
                 </div>`
              : "");
        const alphaW = typeof metrics.alpha_weight === "number" ? metrics.alpha_weight.toFixed(2) : "0.47";
        const betaW = typeof metrics.beta_weight === "number" ? metrics.beta_weight.toFixed(2) : "0.53";
        return `
          <div class="formula-audit-strip" title="Công thức hiệu chuẩn CRITIC (Diakoulaki et al., 1995) + Empirical Quantiles + DCG Discount + Exact PC-SKP">
            <div class="formula-audit-eq">
              <span class="formula-audit-label">Công thức (CRITIC):</span>
              <code>R_market = ${alphaW} × ${semantic}% + ${betaW} × <span id="formula-audit-pot">${potential}%</span> = <strong id="formula-audit-score">${score}/100</strong></code>
            </div>
            <div class="formula-audit-pills">
              <span class="formula-source-pill ${srcCls}">
                <span class="source-dot"></span>
                <span>${escapeHtml(srcLabel)}</span>
              </span>
              ${optPill}
            </div>
          </div>
          ${cragBanner}
        `;
      })()}

      <div class="simulator-alert-banner" id="simulator-banner" style="display: none;">
        <span>⚡ Đang mô phỏng thay đổi công nghệ theo thời gian thực!</span>
        <button type="button" class="btn-copy-code" data-action="reset-simulator">Khôi phục gốc</button>
      </div>
    </div>
  `;

  // 2. 3-State Skill Gap Matrix
  if (gap.covered_skills || gap.actionable_gaps || gap.deferred_or_overkill) {
    html += `
      <div class="layer-card">
        <span class="section-badge badge-layer1">Phần 1 · Đối chiếu Năng lực</span>
        <div class="layer-title">Ma trận 3 Trạng thái Skill Gap (${escapeHtml(bp.target_role || "IT")})</div>
        <div class="layer-desc">Phân định rõ kỹ năng tự nhiên đã bao phủ, kỹ năng cần bổ sung và kỹ năng nên tạm hoãn:</div>
        <div class="gap-matrix-container">
          ${gap.covered_skills?.length ? `
            <div class="matrix-group covered">
              <div class="matrix-group-title">
                <span class="matrix-tag-covered">🟢 Đã Bao Phủ trong Kế hoạch Đồ án</span>
                <span style="font-size: 0.7rem; color: var(--text-muted);">(Tự nhiên rèn luyện qua phạm vi đề tài)</span>
              </div>
              <div class="matrix-item-list">
                ${gap.covered_skills.map(s => `
                  <div class="matrix-item">
                    <div class="matrix-item-left">
                      <span class="matrix-item-name">${escapeHtml(s.skill)}</span>
                      <span class="matrix-item-reason">${escapeHtml(s.reason)}</span>
                    </div>
                    <span class="matrix-item-demand" style="color: var(--accent-emerald);">${s.demand_pct ? `${s.demand_pct}% JD` : "Core"}</span>
                  </div>
                `).join("")}
              </div>
            </div>
          ` : ""}

          ${gap.actionable_gaps?.length ? `
            <div class="matrix-group actionable">
              <div class="matrix-group-title">
                <span class="matrix-tag-actionable">🟡 Cần Xem Xét Bổ Sung (Actionable Gaps)</span>
                <span style="font-size: 0.7rem; color: var(--text-muted);">(Bật/tắt công tắc bên dưới để mô phỏng điểm)</span>
              </div>
              <div class="matrix-item-list">
                ${gap.actionable_gaps.map(g => `
                  <div class="matrix-item">
                    <div class="matrix-item-left">
                      <span class="matrix-item-name">${escapeHtml(g.skill)}</span>
                      <span class="matrix-item-reason">${escapeHtml(g.why_needed)}</span>
                    </div>
                    <span class="matrix-item-demand" style="color: var(--accent-amber);">${g.demand_pct ? `${g.demand_pct}% JD` : "+Booster"}</span>
                  </div>
                `).join("")}
              </div>
            </div>
          ` : ""}

          ${gap.deferred_or_overkill?.length ? `
            <div class="matrix-group deferred">
              <div class="matrix-group-title">
                <span class="matrix-tag-deferred">⚪ Tạm Hoãn / Tránh Over-engineering</span>
                <span style="font-size: 0.7rem; color: var(--text-muted);">(Chưa cần cho MVP, tránh quá tải đồ án)</span>
              </div>
              <div class="matrix-item-list">
                ${gap.deferred_or_overkill.map(d => `
                  <div class="matrix-item">
                    <div class="matrix-item-left">
                      <span class="matrix-item-name" style="color: var(--text-muted);">${escapeHtml(d.skill)}</span>
                      <span class="matrix-item-reason">${escapeHtml(d.reason)}</span>
                    </div>
                    <span class="matrix-item-demand" style="color: var(--text-muted);">${escapeHtml(d.verdict || "Tạm hoãn")}</span>
                  </div>
                `).join("")}
              </div>
            </div>
          ` : ""}
        </div>
      </div>
    `;
  }

  // 3. Actionable Gap Cards + Simulator Switch
  if (gap.actionable_gaps?.length) {
    html += `
      <div class="layer-card">
        <span class="section-badge badge-layer2">Phần 2 · Kế hoạch Hành động &amp; Mô phỏng</span>
        <div class="layer-title">Hành Động Can Thiệp &amp; Bằng Chứng Nộp Git (Artifacts)</div>
        <div class="layer-desc">Thử bật/tắt từng kỹ năng dưới đây để thấy <b>Điểm Thực Chiến</b> thay đổi ngay lập tức:</div>
        <div class="action-cards-container">
          ${gap.actionable_gaps.map((g, idx) => {
            const isHigh = (g.priority || "").toLowerCase().includes("cao") || (g.priority || "").toLowerCase().includes("hàng đầu");
            return `
              <div class="action-card" id="action-card-${idx}">
                <div class="action-card-header">
                  <div class="action-card-title-group">
                    <span class="action-card-title">⚡ ${escapeHtml(g.skill)}</span>
                    <span class="priority-pill ${isHigh ? "priority-high" : "priority-medium"}">${escapeHtml(g.priority || "Khuyến nghị")}</span>
                    ${g.demand_pct ? `<span style="font-size: 0.72rem; color: var(--accent-cyan); font-weight: 700;">${g.demand_pct}% JD</span>` : ""}
                    ${g.effort_hours ? `<span style="font-size: 0.7rem; color: var(--text-muted); font-weight: 600;">~${g.effort_hours}h${typeof g.rd_idf === "number" ? ` · RD-IDF ${g.rd_idf.toFixed(2)}` : ""}</span>` : ""}
                  </div>
                  <label class="skill-toggle-control" title="Bật/tắt kỹ năng này để mô phỏng điểm số">
                    <input type="checkbox" class="toggle-switch-input" data-skill="${escapeHtml(g.skill || `gap-${idx}`)}" checked>
                    <div class="toggle-switch-track"><div class="toggle-switch-thumb"></div></div>
                    <span class="toggle-switch-label">Áp dụng</span>
                  </label>
                </div>
                <div class="action-field"><b>🎯 Lý do kỹ thuật:</b> ${escapeHtml(g.why_needed)}</div>
                <div class="action-field"><b>🛠️ Hành động triển khai:</b> ${escapeHtml(g.action_item)}</div>
                <div class="proof-artifact-box">
                  <span class="proof-artifact-icon" aria-hidden="true">
                    <svg class="ui-icon ui-icon-sm" viewBox="0 0 24 24"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><path d="M9 15l2 2 4-4"/></svg>
                  </span>
                  <div class="proof-artifact-text"><b>Bằng chứng nộp Git:</b> ${formatProofArtifacts(g.proof_deliverable)}</div>
                </div>
              </div>
            `;
          }).join("")}
        </div>
      </div>
    `;
  }

  // 4. Layer 3 Personal Extension
  if (bp.layer3_extension) {
    const l3 = bp.layer3_extension;
    html += `
      <div class="layer-card" style="border-left: 3px solid var(--accent-purple);">
        <span class="section-badge badge-layer3">Phần 3 · Mở rộng Hướng nghiệp (${escapeHtml(l3.target_role || bp.target_role)})</span>
        <div class="layer-title" style="color: var(--accent-purple);">🚀 ${escapeHtml(l3.proposed_module)}</div>
        <div class="layer-desc"><b>Công nghệ đề xuất:</b> <span style="color: var(--accent-cyan); font-weight: 700;">${escapeHtml(l3.technologies)}</span></div>
        <p style="font-size: 0.8rem; color: var(--text-secondary); margin-bottom: 0.75rem; line-height: 1.55;">${escapeHtml(l3.implementation_detail)}</p>
        <div style="font-size: 0.76rem; background: rgba(139, 92, 246, 0.08); border-left: 3px solid var(--accent-purple); padding: 0.55rem 0.85rem; border-radius: 4px;">
          <b>💎 Điểm cộng CV phỏng vấn:</b> ${escapeHtml(l3.cv_value)}
        </div>
      </div>
    `;
  }

  // 5. Real TopCV Matching JDs
  if (bp.matched_jds?.length) {
    html += `
      <div class="layer-card" style="border-left: 3px solid var(--accent-cyan);">
        <span class="section-badge badge-layer1">Phần 4 · Khớp Nối Thị Trường TopCV</span>
        <div class="layer-title">💼 Cơ Hội Việc Làm Thực Tế Khớp Nhất (${escapeHtml(bp.target_role)})</div>
        <div class="layer-desc">Các tin tuyển dụng thật từ kho dữ liệu TopCV mà đồ án này giúp sinh viên tự tin nộp CV:</div>
        <div class="matched-jds-list">
          ${bp.matched_jds.map(jd => `
            <div class="jd-match-item">
              <div class="jd-match-header">
                <span class="jd-match-title">${escapeHtml(jd.title)}</span>
                <span class="jd-similarity-badge">${jd.similarity_score ? (jd.similarity_score * 100).toFixed(0) : 85}% Khớp</span>
              </div>
              <div class="jd-match-company">🏢 ${escapeHtml(jd.company || "Công ty Công nghệ")} · <i>${escapeHtml(jd.role || bp.target_role)}</i></div>
              <div class="jd-match-snippet">${escapeHtml(jd.snippet || "")}</div>
            </div>
          `).join("")}
        </div>
      </div>
    `;
  }

  // 6. Sprint Roadmap
  if (bp.roadmap?.length) {
    html += `
      <div class="layer-card">
        <div class="layer-title" style="margin-bottom: 0.75rem;">📅 Lộ trình Sprint Thu hẹp Khoảng cách (${bp.time_months || 3} Tháng)</div>
        <div class="roadmap-container">
          ${bp.roadmap.map(r => `
            <div class="roadmap-phase">
              <div class="phase-title">${escapeHtml(r.phase)}</div>
              ${r.milestones ? `
                <ul class="phase-milestones">
                  ${r.milestones.map(m => `<li>${escapeHtml(m)}</li>`).join("")}
                </ul>
              ` : `<div style="font-size: 0.76rem; color: var(--text-secondary);">${escapeHtml(r.focus || "")}</div>`}
            </div>
          `).join("")}
        </div>
      </div>
    `;
  }

  // 7. GitHub Reference Projects
  if (bp.reference_projects) {
    const ref = bp.reference_projects;
    html += `
      <div class="layer-card">
        <div style="font-size: 0.84rem; font-weight: 700; color: var(--accent-cyan); margin-bottom: 0.35rem;">📚 Dự Án GitHub Thực Tế Tham Khảo</div>
        <p style="font-size: 0.76rem; color: var(--text-secondary); line-height: 1.5;">${escapeHtml(ref.message)}</p>
        ${ref.projects?.length ? `
          <div style="margin-top: 0.65rem; display: flex; flex-direction: column; gap: 0.45rem;">
            ${ref.projects.map(p => `
              <div style="font-size: 0.76rem; background: var(--bg-surface); padding: 0.5rem 0.75rem; border-radius: 6px; border: 1px solid var(--border-subtle);">
                🔗 <a class="chat-link" href="${escapeHtml(p.repo_url || `https://github.com/${p.author}/${p.repo_name}`)}" target="_blank" rel="noopener noreferrer">${escapeHtml(p.repo_name)}</a>
                (${escapeHtml(p.language || "Code")}) — Độ khớp ngữ nghĩa: <b>${(Number(p.similarity_score || 0) * 100).toFixed(1)}%</b>
              </div>
            `).join("")}
          </div>
        ` : ""}
      </div>
    `;
  }

  container.innerHTML = html;
  document.getElementById("blueprint-header-exports")?.classList.add("has-report");
  animateGaugeScore(score);
}

export function handleSkillToggle(checkbox) {
  const skill = checkbox.getAttribute("data-skill");
  if (!skill) return;
  if (checkbox.checked) {
    state.activeGaps.add(skill);
  } else {
    state.activeGaps.delete(skill);
  }
  recalculateSimulatedMetrics();
}

export function recalculateSimulatedMetrics() {
  if (!state.blueprint) return;

  const gap = state.blueprint.skill_gap_report || {};
  const metrics = state.blueprint.readiness_metrics || gap.metrics || {};
  const actionableGaps = gap.actionable_gaps || [];

  const baseline = metrics.baseline_coverage ?? 45;
  const originalPotential = metrics.potential_coverage ?? 85;
  const semantic = metrics.semantic_fit ?? 85;

  const totalActionable = actionableGaps.length || 1;
  const activeCount = state.activeGaps.size;
  const activeRatio = activeCount / totalActionable;

  const alphaW = typeof metrics.alpha_weight === "number" ? metrics.alpha_weight : 0.47;
  const betaW = typeof metrics.beta_weight === "number" ? metrics.beta_weight : 0.53;
  const newPotential = Math.round(baseline + activeRatio * (originalPotential - baseline));
  const newReadiness = Math.round(alphaW * semantic + betaW * newPotential);
  const newDelta = `+${newPotential - baseline}%`;

  // Persist simulated metrics into central state so PDF/GVHD exports stay in sync
  state.simulatedMetrics = {
    readiness_score: newReadiness,
    semantic_fit: semantic,
    baseline_coverage: baseline,
    potential_coverage: newPotential,
    gap_reduction_delta: newDelta,
  };

  const scoreColor = getScoreColor(newReadiness);
  const gaugeNum = document.getElementById("gauge-score-num");
  const gaugeFill = document.getElementById("gauge-fill-circle");
  const badgeScore = document.getElementById("blueprint-readiness-badge");
  const valPotential = document.getElementById("val-potential-coverage");
  const valDelta = document.getElementById("val-gap-delta");
  const banner = document.getElementById("simulator-banner");

  if (gaugeNum) {
    gaugeNum.textContent = String(newReadiness);
    gaugeNum.style.color = scoreColor;
  }
  if (gaugeFill) {
    gaugeFill.style.strokeDashoffset = String(calculateGaugeOffset(newReadiness));
    gaugeFill.style.stroke = scoreColor;
  }
  if (badgeScore) badgeScore.textContent = `${newReadiness}/100 Điểm Thực Chiến`;
  if (valPotential) valPotential.textContent = `${newPotential}%`;
  if (valDelta) valDelta.textContent = newDelta;
  const formulaPot = document.getElementById("formula-audit-pot");
  const formulaScore = document.getElementById("formula-audit-score");
  if (formulaPot) formulaPot.textContent = `${newPotential}%`;
  if (formulaScore) formulaScore.textContent = `${newReadiness}/100`;
  if (banner) banner.style.display = activeCount < totalActionable ? "flex" : "none";

  const potentialPoly = document.getElementById("radar-potential-poly");
  if (potentialPoly) {
    const cx = 200;
    const cy = 132;
    const maxR = 82;
    const newPts = RADAR_AXES.map((axis, i) => {
      const val = Math.min(100, Math.max(15, newPotential * axis.pFactor));
      const r = (val / 100) * maxR;
      return `${(cx + r * Math.cos(RADAR_ANGLES[i])).toFixed(1)},${(cy + r * Math.sin(RADAR_ANGLES[i])).toFixed(1)}`;
    }).join(" ");
    potentialPoly.setAttribute("points", newPts);
    potentialPoly.style.stroke = scoreColor;
  }

  const radarLegPot = document.getElementById("radar-legend-pot");
  if (radarLegPot) radarLegPot.textContent = `${newPotential}%`;

  showToast(`🎯 Điểm Thực Chiến mô phỏng: ${newReadiness} điểm (${activeCount}/${totalActionable} kỹ năng)`, "info");
}

export function resetSimulator() {
  document.querySelectorAll(".toggle-switch-input").forEach(cb => {
    cb.checked = true;
    const skill = cb.getAttribute("data-skill");
    if (skill) state.activeGaps.add(skill);
  });
  recalculateSimulatedMetrics();
}
