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
    <div class="avatar user" title="Sinh viên / Thí sinh UIT">SV</div>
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
    <div class="avatar gem" title="GEM AI Advisor (AISC 2026)">
      <img src="/static/assets/gem_logo.png" class="avatar-logo-img" alt="GEM">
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

function appendTypingIndicator() {
  const id = `typing-${Date.now()}`;
  const container = document.getElementById("chat-messages");
  if (!container) return id;
  const div = document.createElement("div");
  div.id = id;
  div.className = "chat-bubble-container gem";
  div.innerHTML = `
    <div class="avatar gem"><img src="/static/assets/gem_logo.png" class="avatar-logo-img" alt="GEM"></div>
    <div class="bubble-content" style="color: var(--text-muted); font-style: italic;">
      <span>GEM đang phân tích độ vênh kỹ năng và đối chiếu TopCV</span>
      <span class="typing-dots">
        <span class="typing-dot"></span>
        <span class="typing-dot"></span>
        <span class="typing-dot"></span>
      </span>
    </div>
  `;
  container.appendChild(div);
  scrollToBottom();
  return id;
}

export function initChat() {
  const container = document.getElementById("chat-messages");
  if (!container) return;
  container.innerHTML = "";
  appendGemMessage(
    "👋 Chào bạn! Mình là **GEM** — Nền tảng AI định hướng và khớp nối năng lực Đồ án CNTT với xu hướng tuyển dụng (AISC 2026 - UIT).\n\n" +
      "Bạn đang có ý tưởng làm đề tài gì cho đồ án tốt nghiệp sắp tới? Hãy chia sẻ tự do:\n" +
      "• **Bài toán muốn giải quyết** (ví dụ: OLAP Bank Transaction Fraud, Web E-Commerce, Hệ thống Bệnh viện,...)\n" +
      "• **Vị trí nghề nghiệp đang hướng tới** (Data Engineer, AI Engineer, Backend, DevOps,...)\n" +
      "• **Quỹ thời gian & công nghệ mong muốn** (3 tháng, 6 tháng, Python, Java,...)"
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
    document.getElementById(typingId)?.remove();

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
    document.getElementById(typingId)?.remove();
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
