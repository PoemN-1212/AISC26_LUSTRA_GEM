/**
 * GEM Platform — Tab 2 Market Intelligence Explorer, Role Comparison & Quick Tuner
 */

import { state } from "./state.js";
import { fetchMarketRoles, fetchRoleProfile, fetchMarketAnalytics } from "./api.js?v=6.2";
import { escapeHtml, formatNumber, showToast } from "./utils.js";
import { sendQuickPrompt } from "./chat.js";
import { renderMarketAnalyticsCharts, resizeMarketCharts } from "./charts.js?v=6.2";

let switchTabCallback = null;

export function setSwitchTabCallback(fn) {
  switchTabCallback = fn;
}

export async function loadMarketRoles() {
  try {
    const data = await fetchMarketRoles();
    state.allRoles = data.roles || [];

    // Dynamically update all KPI counters across UI from real DB telemetry
    if (data.total_jds) {
      state.totalJds = Number(data.total_jds);
      const formattedJds = formatNumber(state.totalJds);
      const elTotalJds = document.getElementById("market-total-jds");
      const elBpSub = document.getElementById("blueprint-jd-subtitle");
      const elCompareSub = document.getElementById("compare-jd-subtitle");
      if (elTotalJds) elTotalJds.textContent = formattedJds;
      if (elBpSub) elBpSub.textContent = `Hệ quy chiếu ${formattedJds} JDs TopCV thực tế · Chuẩn kiểm định AISC 2026`;
      if (elCompareSub) elCompareSub.textContent = `So sánh giao thoa (Common Core) và khác biệt (Differentiators) trên ${formattedJds} JDs TopCV`;
    }

    if (data.total_accepted_skills) {
      state.totalAcceptedSkills = Number(data.total_accepted_skills);
      const elSkills = document.getElementById("market-accepted-skills");
      if (elSkills) elSkills.textContent = formatNumber(state.totalAcceptedSkills);
    }

    const domainCount = data.total_domains || (data.domains ? data.domains.length : 13);
    const roleCount = data.total_roles || state.allRoles.length || 40;
    const elTaxCount = document.getElementById("market-taxonomy-count");
    const elTaxDesc = document.getElementById("market-taxonomy-desc");
    const elRoleSearch = document.getElementById("role-search-input");
    if (elTaxCount) elTaxCount.textContent = `${domainCount} / ${roleCount}`;
    if (elTaxDesc) elTaxDesc.textContent = `${domainCount} Phân tầng lớn → ${roleCount} Vị trí Chuyên môn`;
    if (elRoleSearch) elRoleSearch.placeholder = `Tìm nhanh ${roleCount} vị trí việc làm...`;

    if (state.allRoles.length === 0) return;

    populateTunerRoles(state.allRoles);
    initDomainFilters();
    renderRolesList(state.allRoles);

    // Ưu tiên chọn mặc định Backend Developer thay vì nhóm Software Engineer (General)
    const defaultRole =
      state.allRoles.find(r => r.specific_role === "Backend Developer") ||
      state.allRoles.find(r => !String(r.specific_role).includes("(General)")) ||
      state.allRoles[0];
    if (defaultRole) {
      loadRoleProfile(defaultRole.specific_role);
      const sidebarBtn = document.querySelector(`.role-select-btn[data-role="${CSS.escape(defaultRole.specific_role)}"]`);
      if (sidebarBtn) {
        document.querySelectorAll(".role-select-btn").forEach(b => b.classList.remove("active"));
        sidebarBtn.classList.add("active");
      }
    }
  } catch (err) {
    console.error("Lỗi nạp roles:", err);
  }
}

export async function loadMarketAnalytics() {
  try {
    const data = await fetchMarketAnalytics();
    renderMarketAnalyticsCharts(data);
  } catch (err) {
    console.error("Lỗi nạp market analytics:", err);
  }
}

export function switchMarketSubtab(subtabId) {
  document.querySelectorAll(".market-subtab-btn").forEach(btn => {
    const active = btn.dataset.marketSubtab === subtabId;
    btn.classList.toggle("active", active);
    btn.setAttribute("aria-selected", String(active));
  });
  document.querySelectorAll(".market-subview").forEach(view => {
    view.classList.toggle("active", view.id === `market-view-${subtabId}`);
  });
  if (subtabId === "analytics") {
    setTimeout(resizeMarketCharts, 60);
  }
}

function populateTunerRoles(roles) {
  const select = document.getElementById("tuner-role-select");
  if (!select) return;
  select.innerHTML = "";
  roles.forEach(r => {
    const opt = document.createElement("option");
    opt.value = r.specific_role;
    opt.textContent = r.specific_role;
    select.appendChild(opt);
  });
}

export function handleTunerRoleChange(role) {
  if (!role) return;
  showToast(`🎯 Chuyển hướng mục tiêu nghề nghiệp: ${role}`, "info");
  sendQuickPrompt(`Tôi muốn định hướng nghề nghiệp của đồ án này chuyển sang vị trí ${role}`);
}

export function handleTunerTimeChange(months) {
  document.querySelectorAll("#tuner-time-pills .time-pill").forEach(pill => {
    pill.classList.toggle("active", parseInt(pill.dataset.months, 10) === months);
  });
  showToast(`⏱️ Điều chỉnh thời gian đồ án sang: ${months} tháng`, "info");
  sendQuickPrompt(`Tôi muốn điều chỉnh thời gian thực hiện đồ án là ${months} tháng, hãy cập nhật lộ trình cho tôi`);
}

function initDomainFilters() {
  const container = document.getElementById("domain-filter-pills");
  if (!container || state.allRoles.length === 0) return;

  const domains = ["Tất cả"];
  state.allRoles.forEach(r => {
    if (r.domain && !domains.includes(r.domain)) domains.push(r.domain);
  });

  container.innerHTML = domains
    .map(d => {
      const activeClass = d === state.selectedDomain ? "active" : "";
      return `<button type="button" class="domain-pill ${activeClass}" data-domain="${escapeHtml(d)}">${escapeHtml(d)}</button>`;
    })
    .join("");
}

export function selectMarketDomain(domainName, btnEl) {
  state.selectedDomain = domainName;
  document.querySelectorAll(".domain-pill").forEach(p => p.classList.remove("active"));
  btnEl?.classList.add("active");
  applyRoleFilter();
}

export function filterMarketRoles() {
  applyRoleFilter();
}

function applyRoleFilter() {
  const searchInput = document.getElementById("role-search-input");
  const q = (searchInput?.value || "").toLowerCase().trim();

  let filtered = state.allRoles;
  if (state.selectedDomain && state.selectedDomain !== "Tất cả") {
    filtered = filtered.filter(r => r.domain === state.selectedDomain);
  }
  if (q) {
    filtered = filtered.filter(
      r => r.specific_role.toLowerCase().includes(q) || (r.domain && r.domain.toLowerCase().includes(q))
    );
  }
  renderRolesList(filtered);
}

function renderRolesList(roles) {
  const sidebar = document.getElementById("roles-sidebar");
  if (!sidebar) return;

  if (roles.length === 0) {
    sidebar.innerHTML = '<div style="font-size: 0.78rem; color: var(--text-muted); padding: 1.25rem; text-align: center;">Không tìm thấy vị trí phù hợp</div>';
    return;
  }

  sidebar.innerHTML = roles
    .map((r, idx) => `
      <button type="button" class="role-select-btn ${idx === 0 ? "active" : ""}" data-role="${escapeHtml(r.specific_role)}">
        <span>${escapeHtml(r.specific_role)}</span>
        <span class="role-badge-count">${r.jd_count} JDs</span>
      </button>
    `)
    .join("");
}

export function selectMarketRole(roleName, btnEl) {
  document.querySelectorAll(".role-select-btn").forEach(b => b.classList.remove("active"));
  btnEl?.classList.add("active");
  loadRoleProfile(roleName);
}

async function getCachedRoleProfile(roleName) {
  if (state.roleProfilesCache[roleName]) return state.roleProfilesCache[roleName];
  const data = await fetchRoleProfile(roleName);
  state.roleProfilesCache[roleName] = data;
  return data;
}

export async function loadRoleProfile(roleName) {
  const panel = document.getElementById("role-details-panel");
  if (!panel) return;
  panel.innerHTML = `<div style="color: var(--text-muted); padding: 3rem; text-align: center;">Đang phân tích hồ sơ kỹ năng ${escapeHtml(roleName)}...</div>`;

  try {
    const data = await getCachedRoleProfile(roleName);
    const displayRole = data.role || data.role_name || roleName;
    const core = data.core_skills || [];
    const boost = data.boost_skills || [];
    const totalJds = data.total_jds ?? 0;

    const renderBar = (s, isBooster = false) => {
      const jdCount = s.jd_count ?? s.frequency ?? 0;
      const pct = Number(s.demand_pct ?? 0);
      const barWidth = Math.min(100, pct * (isBooster ? 1.5 : 1.25));
      return `
        <div class="skill-bar-row">
          <div class="skill-bar-meta">
            <span style="color: var(--text-primary);">${escapeHtml(s.canonical_name)}</span>
            <span style="font-family: var(--font-mono); color: ${isBooster ? "var(--accent-purple)" : "var(--accent-cyan)"};">${pct}% (${jdCount}/${totalJds} JDs)</span>
          </div>
          <div class="skill-bar-track">
            <div class="skill-bar-fill ${isBooster ? "booster" : ""}" style="width: ${barWidth}%;"></div>
          </div>
        </div>
      `;
    };

    panel.innerHTML = `
      <div class="role-profile-header">
        <div>
          <h2 class="role-profile-title">${escapeHtml(displayRole)}</h2>
          <span class="role-profile-meta">Lĩnh vực: <b>${escapeHtml(data.domain || "IT")}</b> · Hệ quy chiếu từ <b>${totalJds}</b> tin tuyển dụng thực tế TopCV</span>
        </div>
        <button type="button" class="header-btn btn-starter-kit" data-consult-role="${escapeHtml(displayRole)}">
          🎯 Tư vấn đề tài cho vị trí này
        </button>
      </div>

      <div>
        <h3 class="skill-group-title" style="color: var(--accent-cyan);">🟢 Kỹ Năng Cốt Lõi (Core Must-Have Requirements)</h3>
        <div class="skill-bars-list">
          ${core.length ? core.map(s => renderBar(s, false)).join("") : '<div style="font-size: 0.8rem; color: var(--text-muted);">Chưa đủ dữ liệu trích xuất cho vị trí này.</div>'}
        </div>
      </div>

      <div style="margin-top: 0.5rem;">
        <h3 class="skill-group-title" style="color: var(--accent-purple);">🚀 Kỹ Năng Bứt Phá (Career Boosters / Differentiators)</h3>
        <div class="skill-bars-list">
          ${boost.length ? boost.map(s => renderBar(s, true)).join("") : '<div style="font-size: 0.8rem; color: var(--text-muted);">Chưa có kỹ năng bổ trợ nổi bật.</div>'}
        </div>
      </div>
    `;
  } catch (err) {
    panel.innerHTML = `<div style="color: var(--accent-rose); padding: 2rem;">Lỗi tải dữ liệu vị trí: ${escapeHtml(err.message)}</div>`;
  }
}

export function consultForMarketRole(roleName) {
  if (!roleName) return;
  if (typeof switchTabCallback === "function") {
    switchTabCallback("copilot");
  }
  sendQuickPrompt(`Tôi muốn làm đồ án hướng tới vị trí ${roleName}, hãy gợi ý đề tài và bộ kỹ năng ưu tiên cho tôi.`);
}

// ===================================================================
// ROLE COMPARISON MODAL
// ===================================================================
export function openRoleCompareModal() {
  const modal = document.getElementById("compare-modal");
  if (!modal) return;
  modal.classList.add("active");

  const selectA = document.getElementById("compare-role-a");
  const selectB = document.getElementById("compare-role-b");

  if (selectA && selectB && selectA.options.length === 0 && state.allRoles.length > 0) {
    state.allRoles.forEach(r => {
      const label = `${r.specific_role} (${r.jd_count} JDs)`;
      selectA.add(new Option(label, r.specific_role));
      selectB.add(new Option(label, r.specific_role));
    });
    if (selectA.options.length > 1) {
      selectA.selectedIndex = 0;
      selectB.selectedIndex = Math.min(2, selectB.options.length - 1);
    }
  }
  runRoleComparison();
}

export function closeRoleCompareModal() {
  document.getElementById("compare-modal")?.classList.remove("active");
}

export async function runRoleComparison() {
  const selectA = document.getElementById("compare-role-a");
  const selectB = document.getElementById("compare-role-b");
  const container = document.getElementById("compare-results-container");
  if (!selectA || !selectB || !container) return;

  const roleA = selectA.value;
  const roleB = selectB.value;
  if (roleA === roleB) {
    container.innerHTML = '<div style="text-align: center; color: var(--accent-amber); padding: 2rem;">Vui lòng chọn 2 vị trí khác nhau để so sánh đối chiếu!</div>';
    return;
  }

  container.innerHTML = `<div style="text-align: center; color: var(--text-muted); padding: 2rem;">Đang đối chiếu dữ liệu tuyển dụng TopCV giữa <b>${escapeHtml(roleA)}</b> và <b>${escapeHtml(roleB)}</b>...</div>`;

  try {
    const [dataA, dataB] = await Promise.all([
      getCachedRoleProfile(roleA),
      getCachedRoleProfile(roleB),
    ]);

    const skillsA = [...(dataA.core_skills || []), ...(dataA.boost_skills || [])];
    const skillsB = [...(dataB.core_skills || []), ...(dataB.boost_skills || [])];
    const mapA = new Map(skillsA.map(s => [s.canonical_name.toLowerCase(), s]));
    const mapB = new Map(skillsB.map(s => [s.canonical_name.toLowerCase(), s]));

    const common = [];
    const onlyA = [];
    const onlyB = [];

    mapA.forEach((val, key) => {
      if (mapB.has(key)) {
        common.push({ name: val.canonical_name, demandA: val.demand_pct, demandB: mapB.get(key).demand_pct });
      } else {
        onlyA.push(val);
      }
    });
    mapB.forEach((val, key) => {
      if (!mapA.has(key)) onlyB.push(val);
    });

    common.sort((a, b) => b.demandA + b.demandB - (a.demandA + a.demandB));
    onlyA.sort((a, b) => b.demand_pct - a.demand_pct);
    onlyB.sort((a, b) => b.demand_pct - a.demand_pct);

    const renderList = (items, color, formatter) =>
      items.length
        ? items.slice(0, 7).map(item => `
            <div class="compare-skill-row">
              <span>${escapeHtml(item.name || item.canonical_name)}</span>
              <span style="color: ${color}; font-family: var(--font-mono); font-weight: 700;">${formatter(item)}</span>
            </div>
          `).join("")
        : '<div style="font-size: 0.74rem; color: var(--text-muted);">Không có kỹ năng tách biệt</div>';

    container.innerHTML = `
      <div class="compare-grid-layout">
        <div class="compare-box" style="border-top: 3px solid var(--accent-cyan);">
          <div class="compare-box-title" style="color: var(--accent-cyan);">🔵 Đặc trưng riêng: ${escapeHtml(roleA)}</div>
          <div style="display: flex; flex-direction: column; gap: 0.45rem;">${renderList(onlyA, "var(--accent-cyan)", s => `${s.demand_pct}%`)}</div>
        </div>
        <div class="compare-box" style="border-top: 3px solid var(--accent-emerald); background: rgba(16, 185, 129, 0.04);">
          <div class="compare-box-title" style="color: var(--accent-emerald);">🟢 Điểm Giao Thoa (Common Core)</div>
          <div style="display: flex; flex-direction: column; gap: 0.45rem;">${renderList(common, "var(--accent-emerald)", s => `${s.demandA}% / ${s.demandB}%`)}</div>
        </div>
        <div class="compare-box" style="border-top: 3px solid var(--accent-purple);">
          <div class="compare-box-title" style="color: var(--accent-purple);">🟣 Đặc trưng riêng: ${escapeHtml(roleB)}</div>
          <div style="display: flex; flex-direction: column; gap: 0.45rem;">${renderList(onlyB, "var(--accent-purple)", s => `${s.demand_pct}%`)}</div>
        </div>
      </div>
    `;
  } catch (err) {
    container.innerHTML = `<div style="text-align: center; color: var(--accent-rose); padding: 2rem;">Lỗi tải dữ liệu so sánh: ${escapeHtml(err.message)}</div>`;
  }
}
