/**
 * GEM Platform — Multi-Dimensional Interactive Charts (Chart.js 4.4 Offline)
 * Renders 5 real-data visualizations for Tab 2 Market & Ecosystem Intelligence.
 */

import { escapeHtml } from "./utils.js";

const chartInstances = new Map();
let cachedAnalytics = null;

function getThemePalette() {
  const isLight = document.documentElement.getAttribute("data-theme") === "light";
  return {
    text: isLight ? "#1e293b" : "#e2e8f0",
    muted: isLight ? "#64748b" : "#94a3b8",
    grid: isLight ? "rgba(148, 163, 184, 0.22)" : "rgba(148, 163, 184, 0.12)",
    tooltipBg: isLight ? "rgba(15, 23, 42, 0.94)" : "rgba(15, 23, 42, 0.96)",
    tooltipBorder: isLight ? "#cbd5e1" : "#334155",
  };
}

function destroyChart(id) {
  const existing = chartInstances.get(id);
  if (existing) {
    existing.destroy();
    chartInstances.delete(id);
  }
}

function registerChart(id, config) {
  if (typeof window.Chart === "undefined") return null;
  const canvas = document.getElementById(id);
  if (!canvas) return null;
  destroyChart(id);
  const instance = new window.Chart(canvas.getContext("2d"), config);
  chartInstances.set(id, instance);
  return instance;
}

function renderHighlights(data) {
  const row = document.getElementById("analytics-highlights-row");
  if (!row || !data) return;

  const h = data.highlights || {};
  const deficit = h.top_deficit;
  const rising = h.top_rising;
  const paid = h.top_paid;

  const cards = [
    {
      icon: `<svg class="ui-icon ui-icon-lg" viewBox="0 0 24 24"><line x1="12" y1="1" x2="12" y2="23"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg>`,
      tone: "emerald",
      label: "Mức Lương Trung Vị Toàn Ngành",
      value: `${data.overall_median_salary_m || 0} triệu VNĐ`,
      sub: `Thống kê trên ${data.salary_jd_count || 0} tin tuyển dụng công khai lương`,
    },
    {
      icon: `<svg class="ui-icon ui-icon-lg" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/></svg>`,
      tone: "amber",
      label: "Độ Lệch Cung – Cầu Nổi Bật",
      value: deficit ? `${escapeHtml(deficit.skill)} (${deficit.gap_pct >= 0 ? "+" : ""}${deficit.gap_pct}%)` : "Đang cập nhật",
      sub: deficit
        ? `TopCV cần ${deficit.market_pct}% · Đồ án SV GitHub đạt ${deficit.student_pct}%`
        : "Đối chiếu TopCV vs. 527 đồ án GitHub",
    },
    {
      icon: `<svg class="ui-icon ui-icon-lg" viewBox="0 0 24 24"><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/></svg>`,
      tone: "cyan",
      label: "Kỹ Năng Tăng Tốc Mạnh Nhất",
      value: rising ? `${escapeHtml(rising.skill)} (+${rising.delta_pct}%)` : "Đang cập nhật",
      sub: rising && data.momentum_window?.curr_month
        ? `Biến động ${data.momentum_window.prev_month} → ${data.momentum_window.curr_month}`
        : "Đo bằng Động lượng ngắn hạn (MoM)",
    },
    {
      icon: `<svg class="ui-icon ui-icon-lg" viewBox="0 0 24 24"><circle cx="12" cy="8" r="7"/><polyline points="8.21 13.89 7 23 12 20 17 23 15.79 13.88"/></svg>`,
      tone: "purple",
      label: "Kỹ Năng Lương Trung Vị Cao Nhất",
      value: paid ? `${escapeHtml(paid.skill)} · ${paid.median_m}tr` : "Đang cập nhật",
      sub: paid ? `Trung vị trên ${paid.jd_count} JD (P75: ${paid.p75_m} triệu)` : "Mẫu ≥ 15 JD có mức lương",
    },
  ];

  row.innerHTML = cards
    .map(
      c => `
      <div class="insight-pill-card tone-${c.tone}">
        <div class="insight-pill-icon">${c.icon}</div>
        <div class="insight-pill-body">
          <div class="insight-pill-label">${c.label}</div>
          <div class="insight-pill-value">${c.value}</div>
          <div class="insight-pill-sub">${c.sub}</div>
        </div>
      </div>`
    )
    .join("");
}

export function renderMarketAnalyticsCharts(data) {
  if (!data) return;
  cachedAnalytics = data;
  renderHighlights(data);

  if (typeof window.Chart === "undefined") {
    console.warn("Chart.js chưa được nạp.");
    return;
  }

  const pal = getThemePalette();
  const baseTooltip = {
    backgroundColor: pal.tooltipBg,
    borderColor: pal.tooltipBorder,
    borderWidth: 1,
    titleColor: "#f8fafc",
    bodyColor: "#e2e8f0",
    padding: 10,
    cornerRadius: 8,
  };

  // Update momentum subtitle dynamically
  const momBadge = document.getElementById("chart-momentum-window");
  if (momBadge && data.momentum_window?.prev_month && data.momentum_window?.curr_month) {
    momBadge.textContent = `${data.momentum_window.prev_month} → ${data.momentum_window.curr_month}`;
  }

  // 1. DOUGHNUT CHART — Domain Distribution
  const domData = data.domain_distribution || [];
  const donutColors = [
    "#2563eb", "#0ea5e9", "#059669", "#d97706", "#4f46e5",
    "#0d9488", "#e11d48", "#64748b", "#7c3aed", "#94a3b8",
  ];
  registerChart("chart-domain-donut", {
    type: "doughnut",
    data: {
      labels: domData.map(d => d.domain),
      datasets: [
        {
          data: domData.map(d => d.jd_count),
          backgroundColor: donutColors.slice(0, domData.length),
          borderColor: "transparent",
          hoverOffset: 8,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "62%",
      plugins: {
        legend: {
          position: "right",
          labels: {
            color: pal.text,
            boxWidth: 11,
            padding: 10,
            font: { size: 11, family: "Plus Jakarta Sans" },
          },
        },
        tooltip: {
          ...baseTooltip,
          callbacks: {
            label: ctx => {
              const item = domData[ctx.dataIndex];
              return ` ${item.domain}: ${item.jd_count} JDs (${item.share_pct}%)`;
            },
          },
        },
      },
    },
  });

  // 2. HORIZONTAL BAR — Median Salary by Domain
  const salDom = data.salary_by_domain || [];
  registerChart("chart-salary-domain", {
    type: "bar",
    data: {
      labels: salDom.map(d => d.domain),
      datasets: [
        {
          label: "Lương trung vị (Triệu VNĐ)",
          data: salDom.map(d => d.median_m),
          backgroundColor: "rgba(16, 185, 129, 0.78)",
          hoverBackgroundColor: "#10b981",
          borderRadius: 6,
          barThickness: 18,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          ...baseTooltip,
          callbacks: {
            label: ctx => {
              const d = salDom[ctx.dataIndex];
              return [
                ` Trung vị: ${d.median_m} triệu VNĐ`,
                ` Khoảng P25 – P75: ${d.p25_m} – ${d.p75_m} triệu`,
                ` Mẫu thống kê: ${d.jd_count} tin tuyển dụng`,
              ];
            },
          },
        },
      },
      scales: {
        x: {
          grid: { color: pal.grid },
          ticks: { color: pal.muted, callback: v => `${v}tr`, font: { size: 11 } },
        },
        y: {
          grid: { display: false },
          ticks: { color: pal.text, font: { size: 11, weight: "600" } },
        },
      },
    },
  });

  // 3. GROUPED BAR — Supply (527 GitHub Projects) vs Demand (1,732 TopCV JDs)
  const svd = data.supply_vs_demand || [];
  registerChart("chart-supply-demand", {
    type: "bar",
    data: {
      labels: svd.map(d => d.skill),
      datasets: [
        {
          label: "Cầu Thị Trường TopCV (% JD)",
          data: svd.map(d => d.market_pct),
          backgroundColor: "#2563eb",
          hoverBackgroundColor: "#1d4ed8",
          borderRadius: 5,
        },
        {
          label: "Cung Đồ Án Sinh Viên GitHub (% Repo)",
          data: svd.map(d => d.student_pct),
          backgroundColor: "#94a3b8",
          hoverBackgroundColor: "#64748b",
          borderRadius: 5,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: "top",
          labels: { color: pal.text, usePointStyle: true, padding: 16, font: { size: 12, weight: "600" } },
        },
        tooltip: {
          ...baseTooltip,
          callbacks: {
            afterBody: items => {
              const idx = items[0]?.dataIndex;
              if (idx === undefined) return "";
              const d = svd[idx];
              const sign = d.gap_pct >= 0 ? "+" : "";
              const note = d.gap_pct > 0 ? "Thị trường cần nhiều hơn đồ án SV" : "Đồ án SV phủ cao hơn mặt bằng chung";
              return `\n Độ lệch (Cầu - Cung): ${sign}${d.gap_pct}%\n (${note})`;
            },
          },
        },
      },
      scales: {
        x: {
          grid: { display: false },
          ticks: { color: pal.text, font: { size: 11, weight: "600" } },
        },
        y: {
          grid: { color: pal.grid },
          ticks: { color: pal.muted, callback: v => `${v}%`, font: { size: 11 } },
        },
      },
    },
  });

  // 4. DIVERGING HORIZONTAL BAR — Skill Momentum (Rising vs Cooling)
  const mom = data.skill_momentum || [];
  registerChart("chart-skill-momentum", {
    type: "bar",
    data: {
      labels: mom.map(d => d.skill),
      datasets: [
        {
          label: "Biến động tỷ trọng (% MoM)",
          data: mom.map(d => d.delta_pct),
          backgroundColor: mom.map(d => (d.delta_pct >= 0 ? "rgba(16, 185, 129, 0.82)" : "rgba(244, 63, 94, 0.78)")),
          borderRadius: 5,
          barThickness: 16,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          ...baseTooltip,
          callbacks: {
            label: ctx => {
              const d = mom[ctx.dataIndex];
              const sign = d.delta_pct >= 0 ? "+" : "";
              return [
                ` Thay đổi: ${sign}${d.delta_pct}% tỷ trọng JD`,
                ` Tháng trước: ${d.prev_pct}% (${d.prev_count} JD) → Tháng sau: ${d.curr_pct}% (${d.curr_count} JD)`,
              ];
            },
          },
        },
      },
      scales: {
        x: {
          grid: { color: pal.grid },
          ticks: { color: pal.muted, callback: v => `${v > 0 ? "+" : ""}${v}%`, font: { size: 11 } },
        },
        y: {
          grid: { display: false },
          ticks: { color: pal.text, font: { size: 11, weight: "600" } },
        },
      },
    },
  });

  // 5. HORIZONTAL BAR — Top Skills by Median Salary
  const salSk = data.salary_by_skill || [];
  registerChart("chart-salary-skill", {
    type: "bar",
    data: {
      labels: salSk.map(d => d.skill),
      datasets: [
        {
          label: "Lương trung vị (Triệu VNĐ)",
          data: salSk.map(d => d.median_m),
          backgroundColor: "rgba(245, 158, 11, 0.82)",
          hoverBackgroundColor: "#f59e0b",
          borderRadius: 5,
          barThickness: 16,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          ...baseTooltip,
          callbacks: {
            label: ctx => {
              const d = salSk[ctx.dataIndex];
              return [
                ` Trung vị: ${d.median_m} triệu VNĐ (P75: ${d.p75_m}tr)`,
                ` Mẫu thống kê: ${d.jd_count} tin tuyển dụng`,
              ];
            },
          },
        },
      },
      scales: {
        x: {
          grid: { color: pal.grid },
          ticks: { color: pal.muted, callback: v => `${v}tr`, font: { size: 11 } },
        },
        y: {
          grid: { display: false },
          ticks: { color: pal.text, font: { size: 11, weight: "600" } },
        },
      },
    },
  });
}

export function refreshMarketChartsTheme() {
  if (cachedAnalytics) {
    renderMarketAnalyticsCharts(cachedAnalytics);
  }
}

export function resizeMarketCharts() {
  chartInstances.forEach(chart => {
    try {
      chart.resize();
    } catch {
      // ignore if hidden
    }
  });
}
