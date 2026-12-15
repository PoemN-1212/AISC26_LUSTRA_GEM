/**
 * GEM Platform — Chat Co-Pilot Controller (Messaging, Voice STT, TTS, File Upload, Transcript Export)
 */

import { state, resetSessionState } from "./state.js";
import { sendChatMessage } from "./api.js";
import { formatMarkdown } from "./markdown.js";
import { escapeHtml, showToast, downloadTextFile, copyToClipboard } from "./utils.js";
import {
  renderBlueprint,
  renderEmptyBlueprint,
  setBlueprintReloadingState,
  triggerBlueprintReloadEffect,
} from "./blueprint.js";

function scrollToBottom() {
  const container = document.getElementById("chat-messages");
  if (container) container.scrollTop = container.scrollHeight;
}

export function appendUserMessage(text) {
  const container = document.getElementById("chat-messages");
  if (!container) return;
  const div = document.createElement("div");
  div.className = "chat-bubble-container user";
  div.innerHTML = `
    <div class="avatar user" title="Sinh viên / Thí sinh UIT" aria-label="Sinh viên">
      <svg class="user-avatar-svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M22 10v6M2 10l10-5 10 5-10 5z"></path>
        <path d="M6 12v5c0 1.66 2.69 3 6 3s6-1.34 6-3v-5"></path>
      </svg>
    </div>
    <div class="bubble-wrapper">
      <div class="bubble-content">
        <div class="bubble-body">
          <p class="user-bubble-text">${escapeHtml(text)}</p>
        </div>
      </div>
    </div>
  `;
  container.appendChild(div);
  scrollToBottom();
}

export function appendGemMessage(markdownText) {
  const container = document.getElementById("chat-messages");
  if (!container) return;
  const div = document.createElement("div");
  div.className = "chat-bubble-container gem";
  div.innerHTML = `
    <div class="gem-sender-row">
      <div class="avatar gem" title="Lustra — GEM AI Advisor (AISC 2026)">
        <img src="/static/assets/lustra_avatar.png?v=2" class="avatar-logo-img" alt="Lustra GEM">
      </div>
      <span class="gem-sender-name">Lustra</span>
      <span class="gem-sender-badge">GEM Advisor</span>
    </div>
    <div class="bubble-wrapper">
      <div class="bubble-content">
        <div class="bubble-body">${formatMarkdown(markdownText)}</div>
        <div class="bubble-actions-toolbar">
          <div class="toolbar-left-actions">
            <button type="button" class="bubble-action-btn copy-action-btn" data-action="copy-msg" title="Sao chép toàn bộ phản hồi">
              <svg class="action-icon" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
                <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
              </svg>
              <span class="btn-text">Sao chép</span>
            </button>
            <button type="button" class="bubble-action-btn tts-action-btn" data-action="speak-msg" title="Nghe đọc tư vấn bằng giọng nói AI">
              <svg class="action-icon" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"></polygon>
                <path d="M19.07 4.93a10 10 0 0 1 0 14.14M15.54 8.46a5 5 0 0 1 0 7.07"></path>
              </svg>
              <span class="btn-text">Đọc AI</span>
            </button>
          </div>
          <div class="bubble-meta-tag">
            <span class="meta-dot"></span>
            <span>GEM Cố Vấn AISC 2026</span>
          </div>
        </div>
      </div>
    </div>
  `;
  container.appendChild(div);
  scrollToBottom();
}

let _pipelineStepperTimer = null;

function removeTypingIndicator(id) {
  if (_pipelineStepperTimer) {
    clearInterval(_pipelineStepperTimer);
    _pipelineStepperTimer = null;
  }
  document.getElementById(id)?.remove();
}

function appendTypingIndicator() {
  const id = `typing-${Date.now()}`;
  const container = document.getElementById("chat-messages");
  if (!container) return id;
  if (_pipelineStepperTimer) clearInterval(_pipelineStepperTimer);

  const steps = [
    { tag: "Qdrant Hybrid", text: "Truy xuất ngữ nghĩa BGE-M3 (1024d) + Sparse IDF trên 1,732 JDs TopCV" },
    { tag: "ONNX Reranker", text: "Chấm lại độ khớp Cross-Encoder & kiểm định cổng CRAG Gate" },
    { tag: "Exact PC-SKP", text: "Tối ưu hóa kỹ năng theo quỹ thời gian & chặn Over-engineering" },
    { tag: "Git Artifacts", text: "Tổng hợp bằng chứng kỹ thuật bàn giao & lộ trình Sprint" },
  ];

  const div = document.createElement("div");
  div.id = id;
  div.className = "chat-bubble-container gem";
  div.innerHTML = `
    <div class="gem-sender-row">
      <div class="avatar gem" title="Lustra — GEM AI Advisor (AISC 2026)"><img src="/static/assets/lustra_avatar.png?v=2" class="avatar-logo-img" alt="Lustra GEM"></div>
      <span class="gem-sender-name">Lustra</span>
      <span class="gem-sender-badge">Đang phân tích</span>
    </div>
    <div class="bubble-wrapper">
      <div class="bubble-content pipeline-trace-card">
        <div class="pipeline-trace-header">
          <span class="pipeline-trace-spinner"></span>
          <span class="pipeline-trace-title">GEM v3.0 Engine đang chạy chẩn đoán thực nghiệm...</span>
        </div>
        <div class="pipeline-trace-steps">
          ${steps.map((s, idx) => `
            <div class="pipeline-step ${idx === 0 ? "active" : ""}" data-step-idx="${idx}">
              <span class="pipeline-step-dot"></span>
              <span class="pipeline-step-tag">${s.tag}</span>
              <span class="pipeline-step-text">${s.text}</span>
            </div>
          `).join("")}
        </div>
      </div>
    </div>
  `;
  container.appendChild(div);
  scrollToBottom();

  let currentStep = 0;
  _pipelineStepperTimer = setInterval(() => {
    const el = document.getElementById(id);
    if (!el) {
      clearInterval(_pipelineStepperTimer);
      _pipelineStepperTimer = null;
      return;
    }
    if (currentStep < steps.length - 1) {
      const prevEl = el.querySelector(`.pipeline-step[data-step-idx="${currentStep}"]`);
      if (prevEl) {
        prevEl.classList.remove("active");
        prevEl.classList.add("done");
      }
      currentStep += 1;
      const nextEl = el.querySelector(`.pipeline-step[data-step-idx="${currentStep}"]`);
      if (nextEl) nextEl.classList.add("active");
    }
  }, 1100);

  return id;
}

export function initChat() {
  const container = document.getElementById("chat-messages");
  if (!container) return;
  container.innerHTML = "";
  appendGemMessage(
    "Chào bạn! Mình là **Lustra** — trợ lý cố vấn đồ án của **GEM**.\n\n" +
      "Bạn đang ấp ủ ý tưởng đồ án gì thế? Cứ kể tự nhiên cho mình nghe về **đề tài bạn thích**, **vị trí bạn muốn nhắm tới** (Backend, Data, AI, DevOps...) hoặc **quỹ thời gian** hiện có — mình sẽ đối chiếu trực tiếp với dữ liệu tuyển dụng TopCV để cùng bạn chốt hướng làm vừa sức mà vẫn ghi điểm mạnh trên CV nhé!"
  );
}

export function resetChatSession(silent = false) {
  resetSessionState();
  initChat();
  renderEmptyBlueprint();

  const tunerBar = document.getElementById("blueprint-tuner-bar");
  if (tunerBar) tunerBar.style.display = "none";

  const roleBadge = document.getElementById("blueprint-target-role");
  if (roleBadge) roleBadge.textContent = "Chờ phân tích";

  const scoreBadge = document.getElementById("blueprint-readiness-badge");
  if (scoreBadge) scoreBadge.style.display = "none";

  if (!silent) showToast("🔄 Đã làm mới phiên hội thoại", "info");
}

export function loadDemoProject(type) {
  resetChatSession(true);
  if (type === "olap") {
    state.projectTopic = "Hệ thống OLAP Big Data & Phát hiện Gian lận Giao dịch Ngân hàng (Bank Fraud Detection)";
    sendQuickPrompt("tôi muốn làm một đồ án OLAP về bank transaction fraud ấy");
  } else if (type === "ecom") {
    state.projectTopic = "Website Thương mại Điện tử Đa Kênh Tích Hợp (E-Commerce Platform)";
    sendQuickPrompt("Tôi muốn làm website thương mại điện tử cho cửa hàng nhỏ. Tôi chưa biết nên chọn công nghệ nào.");
  } else if (type === "ai") {
    state.projectTopic = "Hệ thống Y tế Hỗ trợ Chẩn đoán Hình ảnh & Bệnh án (HealthTech AI)";
    sendQuickPrompt("Tôi muốn làm hệ thống y tế hỗ trợ chẩn đoán hình ảnh và phân tích bệnh án cho bệnh viện, hướng tới AI Engineer.");
  } else if (type === "crag") {
    state.projectTopic = "Hệ thống Điều khiển Tàu ngầm Tự hành bằng Sóng Thủy âm (CRAG Gate Test)";
    sendQuickPrompt("Tôi muốn làm đồ án điều khiển tàu ngầm tự hành bằng sóng thủy âm trong 1 tháng.");
  }
}

export function sendQuickPrompt(promptText) {
  const input = document.getElementById("chat-input");
  if (!input) return;
  input.value = promptText;
  handleChatSubmit(new Event("submit"));
}

export async function handleChatSubmit(e) {
  if (e && typeof e.preventDefault === "function") e.preventDefault();
  const input = document.getElementById("chat-input");
  const sendBtn = document.getElementById("send-btn");
  if (!input || !sendBtn) return;

  const text = input.value.trim();
  if (!text) return;

  state.latestUserQuery = text;
  appendUserMessage(text);
  input.value = "";
  input.disabled = true;
  sendBtn.disabled = true;

  const typingId = appendTypingIndicator();
  setBlueprintReloadingState(true, text);

  try {
    const data = await sendChatMessage(state.sessionId, text);
    removeTypingIndicator(typingId);

    state.sessionId = data.session_id;
    appendGemMessage(data.reply);

    if (data.blueprint) {
      if (data.blueprint.domain) {
        state.projectTopic = data.blueprint.domain;
      } else if (!state.projectTopic) {
        state.projectTopic = text;
      }
      data.blueprint.idea_text = data.blueprint.domain || state.projectTopic;
      data.blueprint.user_inquiry = state.latestUserQuery;
      state.blueprint = data.blueprint;

      renderBlueprint(data.blueprint);
      triggerBlueprintReloadEffect();
      showToast("✓ Đã cập nhật Báo cáo Định hướng & Thu hẹp Skill Gap!", "success");
    }
  } catch (err) {
    removeTypingIndicator(typingId);
    appendGemMessage("⚠️ Xin lỗi, đã có lỗi kết nối tới máy chủ GEM. Vui lòng kiểm tra lại dịch vụ Backend (port 8000).");
    showToast("Lỗi kết nối Backend", "error");
    console.error("Chat error:", err);
  } finally {
    setBlueprintReloadingState(false);
    input.disabled = false;
    sendBtn.disabled = false;
    input.focus();
  }
}

export function toggleVoiceRecognition() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    showToast("⚠️ Trình duyệt chưa hỗ trợ Web Speech API. Vui lòng dùng Chrome hoặc Edge.", "warning");
    return;
  }

  const voiceBtn = document.getElementById("voice-input-btn");
  const voiceIcon = document.getElementById("voice-icon");
  const statusText = document.getElementById("voice-status-text");
  const chatInput = document.getElementById("chat-input");

  const micSvg = `<svg class="ui-icon" viewBox="0 0 24 24"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/><line x1="8" y1="23" x2="16" y2="23"/></svg>`;
  const stopSvg = `<svg class="ui-icon" viewBox="0 0 24 24"><rect x="6" y="6" width="12" height="12" rx="2"/></svg>`;

  const stopUi = () => {
    state.isVoiceListening = false;
    voiceBtn?.classList.remove("listening");
    if (voiceIcon) voiceIcon.innerHTML = micSvg;
    if (statusText) statusText.style.display = "none";
  };

  if (state.isVoiceListening) {
    state.voiceRecognition?.stop();
    stopUi();
    showToast("Đã dừng ghi âm", "info");
    return;
  }

  try {
    const rec = new SpeechRecognition();
    rec.lang = "vi-VN";
    rec.continuous = false;
    rec.interimResults = false;
    state.voiceRecognition = rec;

    rec.onstart = () => {
      state.isVoiceListening = true;
      voiceBtn?.classList.add("listening");
      if (voiceIcon) voiceIcon.innerHTML = stopSvg;
      if (statusText) statusText.style.display = "inline";
      showToast("Đang nghe... Hãy nói ý tưởng đề tài bằng Tiếng Việt", "info");
    };

    rec.onresult = (event) => {
      const transcript = event.results?.[0]?.[0]?.transcript;
      if (transcript && chatInput) {
        chatInput.value = (chatInput.value ? `${chatInput.value} ` : "") + transcript;
        chatInput.focus();
        showToast("✓ Đã nhận diện giọng nói", "success");
      }
    };

    rec.onerror = (event) => {
      stopUi();
      if (event.error !== "no-speech") {
        showToast(`⚠️ Lỗi giọng nói: ${event.error}`, "error");
      }
    };

    rec.onend = stopUi;
    rec.start();
  } catch (err) {
    stopUi();
    showToast(`Không thể khởi động ghi âm: ${err.message}`, "error");
  }
}

export function triggerFileInput() {
  document.getElementById("syllabus-file-input")?.click();
}

export function handleFileUpload(event) {
  const file = event.target?.files?.[0];
  if (!file) return;

  const reader = new FileReader();
  reader.onload = (e) => {
    const content = String(e.target?.result || "");
    const chatInput = document.getElementById("chat-input");
    const summary = content.substring(0, 1000);
    if (chatInput) {
      chatInput.value = `Tôi có tóm tắt đề cương đề tài (${file.name}):\n"${summary}${content.length > 1000 ? "..." : ""}"\nHãy phân tích và định hướng đồ án cho tôi.`;
      chatInput.focus();
    }
    showToast(`📎 Đã đọc file "${file.name}" (${file.size} bytes)`, "success");
  };
  reader.onerror = () => showToast("⚠️ Không thể đọc file văn bản này", "error");
  reader.readAsText(file);
  event.target.value = "";
}

export function exportChatTranscript() {
  const messages = document.querySelectorAll("#chat-messages .chat-bubble-container");
  if (messages.length <= 1) {
    showToast("⚠️ Chưa có nội dung hội thoại nào để lưu!", "warning");
    return;
  }

  let markdown = "# 💎 BẢN GHI HỘI THOẠI CỐ VẤN ĐỒ ÁN CNTT — GEM PLATFORM (AISC 2026)\n";
  markdown += `*Thời gian xuất:* ${new Date().toLocaleString("vi-VN")}\n`;
  markdown += "*Hệ thống:* Dual Engine Google Gemini Flash & Local Qwen 2.5 · TopCV Vietnam Intelligence\n\n---\n\n";

  messages.forEach(msg => {
    const isUser = msg.classList.contains("user");
    const sender = isUser ? "🧑‍🎓 **Sinh Viên**" : "💎 **Cố Vấn GEM**";
    const body = msg.querySelector(".bubble-body") || msg.querySelector(".bubble-content");
    if (!body) return;
    const clone = body.cloneNode(true);
    clone.querySelectorAll(".bubble-actions-toolbar, .code-copy-btn, .probing-action-hint").forEach(el => el.remove());
    markdown += `### ${sender}:\n${clone.innerText.trim()}\n\n`;
  });

  downloadTextFile(`GEM_Lich_Su_Tu_Van_${Date.now()}.md`, markdown, "text/markdown;charset=utf-8");
  showToast("💾 Đã lưu lịch sử tư vấn ra file Markdown", "success");
}

export async function copyMessageText(btn) {
  const container = btn.closest(".bubble-content");
  if (!container) return;
  const body = container.querySelector(".bubble-body") || container;
  const clone = body.cloneNode(true);
  clone.querySelectorAll(".bubble-actions-toolbar, .code-copy-btn").forEach(el => el.remove());

  try {
    await copyToClipboard(clone.innerText.trim());
    const origHtml = btn.innerHTML;
    btn.classList.add("copied");
    btn.innerHTML = `
      <svg class="action-icon" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#10b981" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
        <polyline points="20 6 9 17 4 12"></polyline>
      </svg>
      <span class="btn-text" style="color: #10b981; font-weight: 700;">Đã chép</span>
    `;
    showToast("📋 Đã sao chép nội dung phản hồi", "success");
    setTimeout(() => {
      btn.classList.remove("copied");
      btn.innerHTML = origHtml;
    }, 2000);
  } catch {
    showToast("Không thể sao chép tự động", "warning");
  }
}

export function speakMessageText(btn) {
  if (!("speechSynthesis" in window)) {
    showToast("Trình duyệt chưa hỗ trợ đọc giọng nói", "warning");
    return;
  }
  const label = btn.querySelector(".btn-text");
  if (window.speechSynthesis.speaking) {
    window.speechSynthesis.cancel();
    btn.classList.remove("speaking");
    if (label) label.textContent = "Đọc AI";
    showToast("⏹️ Đã dừng đọc", "info");
    return;
  }

  const body = btn.closest(".bubble-content")?.querySelector(".bubble-body");
  if (!body) return;
  const rawText = body.innerText.replace(/[•#*`_~]/g, " ").replace(/\s+/g, " ").trim();
  if (!rawText) return;

  const utterance = new SpeechSynthesisUtterance(rawText);
  utterance.lang = "vi-VN";
  utterance.rate = 1.05;
  btn.classList.add("speaking");
  if (label) label.textContent = "Dừng đọc";

  const cleanup = () => {
    btn.classList.remove("speaking");
    if (label) label.textContent = "Đọc AI";
  };
  utterance.onend = cleanup;
  utterance.onerror = cleanup;
  window.speechSynthesis.speak(utterance);
  showToast("🔊 GEM đang đọc phản hồi bằng giọng nói...", "info");
}

export function replyNumberedQuestion(text) {
  const input = document.getElementById("chat-input");
  if (!input) return;
  input.focus();
  input.value = `${text.trim()}: `;
  input.scrollIntoView({ behavior: "smooth", block: "center" });
  showToast("✍️ Đã chọn câu hỏi, hãy nhập thêm thông tin và nhấn Gửi nhé!", "info");
}

export async function copySnippet(btn) {
  const code = btn.closest(".chat-code-card")?.querySelector("code");
  if (!code) return;
  try {
    await copyToClipboard(code.innerText.trim());
    const orig = btn.innerHTML;
    btn.innerHTML = "<span>✓ Đã chép</span>";
    showToast("📋 Đã sao chép đoạn mã", "success");
    setTimeout(() => { btn.innerHTML = orig; }, 2000);
  } catch {
    showToast("Không thể sao chép đoạn mã", "warning");
  }
}
