/**
 * GEM Platform — Application Entrypoint (ES Modules)
 * Coordinates Theme, Tabs, System Health, Keyboard Shortcuts & Delegated Events.
 */

import { checkHealth } from "./api.js";
import { showToast } from "./utils.js";
import {
  initChat,
  resetChatSession,
  loadDemoProject,
  sendQuickPrompt,
  handleChatSubmit,
  toggleVoiceRecognition,
  triggerFileInput,
  handleFileUpload,
  exportChatTranscript,
  copyMessageText,
  speakMessageText,
  replyNumberedQuestion,
  copySnippet,
} from "./chat.js";
import { handleSkillToggle, resetSimulator, renderEmptyBlueprint } from "./blueprint.js";
import {
  loadMarketRoles,
  loadMarketAnalytics,
  switchMarketSubtab,
  setSwitchTabCallback,
  handleTunerRoleChange,
  handleTunerTimeChange,
  selectMarketDomain,
  filterMarketRoles,
  selectMarketRole,
  consultForMarketRole,
  openRoleCompareModal,
  closeRoleCompareModal,
  runRoleComparison,
} from "./market.js?v=6.2";
import { refreshMarketChartsTheme, resizeMarketCharts } from "./charts.js?v=6.2";
import {
  openExportModal,
  closeExportModal,
  switchModalTab,
  copyExportCode,
  downloadExportFile,
  printAssessmentReport,
} from "./export.js";

// ===================================================================
// 1. THEME & TAB NAVIGATION
// ===================================================================
function applyThemeLogos(theme) {
  const src = theme === "dark" ? "/static/assets/gem_logo.png" : "/static/assets/gem_logo_light.png";
  const headerLogo = document.getElementById("brand-logo-img");
  const aboutLogo = document.getElementById("about-hero-logo");
  if (headerLogo) headerLogo.src = src;
  if (aboutLogo) aboutLogo.src = src;
}

function initTheme() {
  const saved = localStorage.getItem("gem_theme_v2") || "light";
  document.documentElement.setAttribute("data-theme", saved);
  applyThemeLogos(saved);
}

function toggleTheme() {
  const current = document.documentElement.getAttribute("data-theme") || "light";
  const next = current === "dark" ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", next);
  localStorage.setItem("gem_theme_v2", next);
  applyThemeLogos(next);
  refreshMarketChartsTheme();
  showToast(next === "light" ? "Đã chuyển sang Giao diện Sáng" : "Đã chuyển sang Giao diện Tối", "info");
}

function initPresentationMode() {
  const saved = localStorage.getItem("gem_presentation_mode") === "true";
  document.documentElement.setAttribute("data-presentation", String(saved));
  const btn = document.getElementById("presentation-toggle-btn");
  const label = document.getElementById("presentation-toggle-label");
  if (btn) {
    btn.classList.toggle("active", saved);
    btn.setAttribute("aria-pressed", String(saved));
  }
  if (label) label.textContent = saved ? "Đang Trình chiếu" : "Trình chiếu";
}

function togglePresentationMode() {
  const current = document.documentElement.getAttribute("data-presentation") === "true";
  const next = !current;
  document.documentElement.setAttribute("data-presentation", String(next));
  localStorage.setItem("gem_presentation_mode", String(next));
  const btn = document.getElementById("presentation-toggle-btn");
  const label = document.getElementById("presentation-toggle-label");
  if (btn) {
    btn.classList.toggle("active", next);
    btn.setAttribute("aria-pressed", String(next));
  }
  if (label) label.textContent = next ? "Đang Trình chiếu" : "Trình chiếu";
  setTimeout(resizeMarketCharts, 120);
  showToast(
    next ? "Đã bật Chế độ Trình chiếu (Phóng to chữ cho máy chiếu)" : "Đã tắt Chế độ Trình chiếu",
    "info"
  );
}

function switchTab(tabId) {
  document.querySelectorAll(".tab-pane").forEach(pane => {
    const active = pane.id === `tab-pane-${tabId}`;
    pane.classList.toggle("active", active);
    pane.setAttribute("aria-hidden", String(!active));
  });
  document.querySelectorAll(".nav-tab-btn").forEach(btn => {
    const active = btn.dataset.tab === tabId;
    btn.classList.toggle("active", active);
    btn.setAttribute("aria-selected", String(active));
  });
  if (tabId === "market") {
    setTimeout(resizeMarketCharts, 60);
  }
}

// ===================================================================
// 2. LIVE BACKEND HEALTH INDICATOR
// ===================================================================
async function updateSystemHealth() {
  const pill = document.getElementById("system-status-pill");
  const text = document.getElementById("system-status-text");
  if (!pill || !text) return;

  try {
    await checkHealth();
    pill.classList.remove("offline");
    text.textContent = "FastAPI & Qdrant Live";
  } catch {
    pill.classList.add("offline");
    text.textContent = "Backend Offline";
  }
}

// ===================================================================
// 3. EVENT LISTENERS & DELEGATION
// ===================================================================
function bindEvents() {
  // Header controls
  document.querySelectorAll(".nav-tab-btn").forEach(btn => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });
  document.getElementById("btn-print-report")?.addEventListener("click", printAssessmentReport);
  document.getElementById("starter-kit-btn")?.addEventListener("click", openExportModal);
  document.getElementById("presentation-toggle-btn")?.addEventListener("click", togglePresentationMode);
  document.getElementById("theme-toggle-btn")?.addEventListener("click", toggleTheme);

  // Chat controls
  document.getElementById("btn-export-chat")?.addEventListener("click", exportChatTranscript);
  document.getElementById("btn-reset-chat")?.addEventListener("click", () => resetChatSession(false));
  document.getElementById("file-upload-btn")?.addEventListener("click", triggerFileInput);
  document.getElementById("syllabus-file-input")?.addEventListener("change", handleFileUpload);
  document.getElementById("voice-input-btn")?.addEventListener("click", toggleVoiceRecognition);
  document.getElementById("chat-form")?.addEventListener("submit", handleChatSubmit);

  document.querySelectorAll(".chip-btn[data-prompt]").forEach(btn => {
    btn.addEventListener("click", () => sendQuickPrompt(btn.dataset.prompt));
  });

  // Delegated events inside Chat Stream
  document.getElementById("chat-messages")?.addEventListener("click", (e) => {
    const copyBtn = e.target.closest("[data-action='copy-msg']");
    if (copyBtn) return copyMessageText(copyBtn);

    const speakBtn = e.target.closest("[data-action='speak-msg']");
    if (speakBtn) return speakMessageText(speakBtn);

    const snippetBtn = e.target.closest("[data-action='copy-snippet']");
    if (snippetBtn) return copySnippet(snippetBtn);

    const probingCard = e.target.closest("[data-reply-prompt]");
    if (probingCard) return replyNumberedQuestion(probingCard.dataset.replyPrompt);
  });

  // Quick Tuner controls
  document.getElementById("tuner-role-select")?.addEventListener("change", (e) => {
    handleTunerRoleChange(e.target.value);
  });
  document.querySelectorAll("#tuner-time-pills .time-pill").forEach(pill => {
    pill.addEventListener("click", () => handleTunerTimeChange(parseInt(pill.dataset.months, 10)));
  });

  // Delegated events inside Blueprint Panel (Demo buttons, Simulator switches, Reset simulator)
  const bpPanel = document.getElementById("blueprint-content");
  bpPanel?.addEventListener("click", (e) => {
    const demoBtn = e.target.closest(".demo-btn[data-demo]");
    if (demoBtn) return loadDemoProject(demoBtn.dataset.demo);

    const resetSimBtn = e.target.closest("[data-action='reset-simulator']");
    if (resetSimBtn) return resetSimulator();
  });
  bpPanel?.addEventListener("change", (e) => {
    if (e.target.classList.contains("toggle-switch-input")) {
      handleSkillToggle(e.target);
    }
  });

  // Tab 2 Market Explorer controls
  document.querySelectorAll(".market-subtab-btn[data-market-subtab]").forEach(btn => {
    btn.addEventListener("click", () => switchMarketSubtab(btn.dataset.marketSubtab));
  });
  document.getElementById("role-search-input")?.addEventListener("input", filterMarketRoles);
  document.getElementById("btn-open-compare")?.addEventListener("click", openRoleCompareModal);

  document.getElementById("domain-filter-pills")?.addEventListener("click", (e) => {
    const pill = e.target.closest(".domain-pill[data-domain]");
    if (pill) selectMarketDomain(pill.dataset.domain, pill);
  });

  document.getElementById("roles-sidebar")?.addEventListener("click", (e) => {
    const btn = e.target.closest(".role-select-btn[data-role]");
    if (btn) selectMarketRole(btn.dataset.role, btn);
  });

  document.getElementById("role-details-panel")?.addEventListener("click", (e) => {
    const consultBtn = e.target.closest("[data-consult-role]");
    if (consultBtn) consultForMarketRole(consultBtn.dataset.consultRole);
  });

  // Export Modal controls
  const exportModal = document.getElementById("export-modal");
  exportModal?.addEventListener("click", (e) => {
    if (e.target === exportModal || e.target.closest("[data-close-modal='export']")) {
      closeExportModal();
    }
  });
  document.querySelectorAll(".modal-tab-btn[data-export-tab]").forEach(btn => {
    btn.addEventListener("click", () => switchModalTab(btn.dataset.exportTab));
  });
  document.getElementById("copy-code-btn")?.addEventListener("click", copyExportCode);
  document.getElementById("btn-download-export")?.addEventListener("click", downloadExportFile);

  // Compare Modal controls
  const compareModal = document.getElementById("compare-modal");
  compareModal?.addEventListener("click", (e) => {
    if (e.target === compareModal || e.target.closest("[data-close-modal='compare']")) {
      closeRoleCompareModal();
    }
  });
  document.getElementById("compare-role-a")?.addEventListener("change", runRoleComparison);
  document.getElementById("compare-role-b")?.addEventListener("change", runRoleComparison);

  // Global keyboard shortcuts
  document.addEventListener("keydown", (e) => {
    if (e.ctrlKey && e.key === "Enter") {
      const chatInput = document.getElementById("chat-input");
      if (chatInput && chatInput.value.trim()) {
        e.preventDefault();
        handleChatSubmit(new Event("submit"));
      }
    }
    if (e.key === "/" && !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)) {
      const chatInput = document.getElementById("chat-input");
      if (chatInput) {
        e.preventDefault();
        chatInput.focus();
      }
    }
    if (e.key === "Escape") {
      closeExportModal();
      closeRoleCompareModal();
    }
  });
}

// ===================================================================
// 4. BOOTSTRAP
// ===================================================================
document.addEventListener("DOMContentLoaded", () => {
  setSwitchTabCallback(switchTab);
  initTheme();
  initPresentationMode();
  bindEvents();
  initChat();
  renderEmptyBlueprint();
  loadMarketRoles();
  loadMarketAnalytics();
  updateSystemHealth();
  setInterval(updateSystemHealth, 30000);
});
