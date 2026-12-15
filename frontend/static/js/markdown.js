/**
 * GEM Platform — Rich Markdown Renderer
 * Supports: Fenced code blocks, Display/Inline Math normalization,
 * Markdown tables, clickable [text](url) links, headings with semantic badges,
 * interactive probing cards, callouts, sub-bullet cards, JD demand & score badges.
 */

import { escapeHtml } from "./utils.js";

function cleanLatexFormula(expr) {
  return expr
    .replace(/\\text\{([^}]*)\}/g, "$1")
    .replace(/\\times/g, "×")
    .replace(/\\rightarrow|\\to/g, "→")
    .replace(/\\Delta/g, "Δ")
    .replace(/\\ge/g, "≥")
    .replace(/\\le/g, "≤")
    .replace(/\s+/g, " ")
    .trim();
}

function isMarkdownTable(block) {
  const lines = block.split("\n").map(l => l.trim()).filter(Boolean);
  if (lines.length < 2) return false;
  return lines[0].includes("|") && /^\|?[\s:-]+\|[\s|:-]+$/.test(lines[1]);
}

function renderMarkdownTable(block) {
  const lines = block.split("\n").map(l => l.trim()).filter(Boolean);
  const parseRow = (line) =>
    line
      .replace(/^\|/, "")
      .replace(/\|$/, "")
      .split("|")
      .map(cell => cell.trim());

  const headers = parseRow(lines[0]);
  const rows = lines.slice(2).map(parseRow);

  return `
    <div class="chat-table-wrap">
      <table class="chat-table">
        <thead>
          <tr>${headers.map(h => `<th>${formatInline(h)}</th>`).join("")}</tr>
        </thead>
        <tbody>
          ${rows.map(r => `<tr>${r.map(c => `<td>${formatInline(c)}</td>`).join("")}</tr>`).join("")}
        </tbody>
      </table>
    </div>
  `;
}

export function formatInline(str) {
  if (!str) return "";
  let out = escapeHtml(str);

  // Normalize inline LaTeX arrows / symbols (e.g., $\rightarrow$, $\times$)
  out = out.replace(/\$\\rightarrow\$/g, "→");
  out = out.replace(/\$\\to\$/g, "→");
  out = out.replace(/\$\\times\$/g, "×");
  out = out.replace(/\$\\ge\$/g, "≥");
  out = out.replace(/\$\\le\$/g, "≤");

  // Clickable Markdown links: [label](https://...)
  out = out.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, (_m, label, url) => {
    return `<a class="chat-link" href="${url}" target="_blank" rel="noopener noreferrer">${label}</a>`;
  });

  // Bold: **text**
  out = out.replace(/\*\*(.*?)\*\*/g, '<strong class="chat-strong">$1</strong>');

  // Italic: *text* or _text_
  out = out.replace(/(^|[^*])\*([^*]+)\*([^*]|$)/g, '$1<em class="chat-em">$2</em>$3');
  out = out.replace(/(^|\s)_([^_\n]+)_(\s|[.,;:!?]|$)/g, '$1<em class="chat-em">$2</em>$3');

  // Inline Code: `code`
  out = out.replace(/`([^`]+)`/g, '<code class="chat-inline-code">$1</code>');

  // Market Demand JD tags: (30.43% JD)
  out = out.replace(/\(?(\d+(?:\.\d+)?%\s*JD)\)?/gi, '<span class="chat-jd-tag"><span class="jd-pulse"></span>$1</span>');

  // Score Badge: 89/100
  out = out.replace(/\b(\d{1,3}\/100)\b/g, '<span class="chat-score-badge">$1</span>');

  // Metric Green: +40% khoảng cách
  out = out.replace(/\b(\+\d+%\s*khoảng cách[^\s,.<>)]*)/gi, '<span class="chat-metric-green">$1</span>');

  return out;
}

function formatBlockContent(text) {
  const lines = text.split("\n");
  const result = [];

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const trimmed = line.trim();

    // Nested sub-bullet: "  * ..." or "  + ..." or "  - ..."
    if (/^\s{2,}[*+-]\s+(.+)$/.test(line)) {
      const subMatch = line.match(/^\s{2,}[*+-]\s+(.+)$/);
      let content = subMatch[1];
      let icon = "🔹";
      let tagClass = "sub-generic";

      if (/^\*?Lý do:\*?/i.test(content)) {
        icon = "🎯";
        tagClass = "sub-reason";
        content = content.replace(/^\*?Lý do:\*?\s*/i, "<strong>Lý do cốt lõi:</strong> ");
      } else if (/^\*?Bằng chứng nộp:\*?/i.test(content)) {
        icon = "📦";
        tagClass = "sub-artifact";
        content = content.replace(/^\*?Bằng chứng nộp:\*?\s*/i, "<strong>Bằng chứng cần nộp (Artifacts):</strong> ");
      } else if (/^\*?Tại sao\??\*?/i.test(content)) {
        icon = "⚡";
        tagClass = "sub-why";
        content = content.replace(/^\*?Tại sao\??\*?\s*/i, "<strong>Giải thích:</strong> ");
      }

      result.push(`
        <div class="chat-sub-bullet-card ${tagClass}">
          <span class="sub-bullet-icon">${icon}</span>
          <div class="sub-bullet-body">${formatInline(content)}</div>
        </div>
      `);
      continue;
    }

    // Main bullet item: • or - or * or +
    if (/^[•*+-]\s+(.+)$/.test(trimmed)) {
      const itemMatch = trimmed.match(/^[•*+-]\s+(.+)$/);
      const itemContent = itemMatch[1];
      const isTechHeader = /^\*\*[^*]+(?:\d+(?:\.\d+)?%\s*JD)[^*]*\*\*/i.test(itemContent);

      result.push(`
        <div class="chat-main-bullet-item ${isTechHeader ? "tech-spec-item" : ""}">
          <span class="bullet-dot"></span>
          <div class="bullet-content">${formatInline(itemContent)}</div>
        </div>
      `);
      continue;
    }

    // Numbered item: 1. ...
    if (/^\d+\.\s+(.+)$/.test(trimmed)) {
      const numMatch = trimmed.match(/^(\d+)\.\s+(.+)$/);
      result.push(`
        <div class="chat-numbered-item" data-reply-prompt="Trả lời câu ${numMatch[1]}">
          <span class="chat-num-badge">${numMatch[1]}</span>
          <div class="chat-num-content">${formatInline(numMatch[2])}</div>
        </div>
      `);
      continue;
    }

    if (trimmed.length > 0) {
      result.push(`<p class="chat-line">${formatInline(trimmed)}</p>`);
    }
  }

  return result.join("");
}

export function formatMarkdown(text) {
  if (!text) return "";
  let raw = text.trim().replace(/\r\n/g, "\n").replace(/\r/g, "\n");

  // 1. Extract fenced code blocks cleanly (wrapped with \n\n so single-newline never leaks placeholder!)
  const codeBlocks = [];
  raw = raw.replace(/```([a-zA-Z0-9_-]*)\n?([\s\S]*?)```/g, (_match, lang, code) => {
    const idx = codeBlocks.length;
    const langLabel = lang ? lang.toUpperCase() : "CODE";
    codeBlocks.push(`
      <div class="chat-code-card">
        <div class="code-card-header">
          <span class="code-lang-tag">${escapeHtml(langLabel)}</span>
          <button type="button" class="code-copy-btn" data-action="copy-snippet">
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="13" height="13" rx="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path></svg>
            <span>Sao chép</span>
          </button>
        </div>
        <pre class="code-pre"><code>${escapeHtml(code.trim())}</code></pre>
      </div>
    `);
    return `\n\n__CODE_BLOCK_${idx}__\n\n`;
  });

  // 2. Extract display math blocks: $$ ... $$
  const mathBlocks = [];
  raw = raw.replace(/\$\$([\s\S]+?)\$\$/g, (_match, expr) => {
    const idx = mathBlocks.length;
    mathBlocks.push(`<div class="chat-math-block">${escapeHtml(cleanLatexFormula(expr))}</div>`);
    return `\n\n__MATH_BLOCK_${idx}__\n\n`;
  });

  // 3. Split into blocks and render
  const blocks = raw.split(/\n{2,}/);
  const htmlBlocks = blocks.map(block => {
    block = block.trim();
    if (!block) return "";

    if (/^__CODE_BLOCK_\d+__$/.test(block)) {
      const idx = parseInt(block.replace("__CODE_BLOCK_", "").replace("__", ""), 10);
      return codeBlocks[idx] || "";
    }

    if (/^__MATH_BLOCK_\d+__$/.test(block)) {
      const idx = parseInt(block.replace("__MATH_BLOCK_", "").replace("__", ""), 10);
      return mathBlocks[idx] || "";
    }

    if (/^(---|___|\*\*\*)$/.test(block)) {
      return '<div class="chat-section-divider"><span class="divider-line"></span><span class="divider-gem">💎</span><span class="divider-line"></span></div>';
    }

    if (isMarkdownTable(block)) {
      return renderMarkdownTable(block);
    }

    // Headings
    const headingMatch = block.match(/^(#{1,4})\s+(.+)$/m);
    if (headingMatch && block.startsWith("#")) {
      const level = headingMatch[1].length;
      const headingContent = formatInline(headingMatch[2]);
      const restOfBlock = block.slice(headingMatch[0].length).trim();
      const restHtml = restOfBlock ? `<div class="heading-subcontent">${formatBlockContent(restOfBlock)}</div>` : "";

      const lowerHeading = headingContent.toLowerCase();
      let iconHtml = '<span class="heading-icon-badge default">💎 Phân tích</span>';
      if (lowerHeading.includes("câu hỏi") || lowerHeading.includes("💬") || lowerHeading.includes("probing") || lowerHeading.includes("đồng hành")) {
        iconHtml = '<span class="heading-icon-badge question">💬 Tương tác</span>';
      } else if (lowerHeading.includes("cảnh báo") || lowerHeading.includes("over-engineering") || lowerHeading.includes("sa lầy") || lowerHeading.includes("tạm hoãn") || lowerHeading.includes("3.")) {
        iconHtml = '<span class="heading-icon-badge warning">⚠️ Tránh sa lầy</span>';
      } else if (lowerHeading.includes("khoảng cách") || lowerHeading.includes("khoảng trống") || lowerHeading.includes("gap") || lowerHeading.includes("lấp đầy") || lowerHeading.includes("bổ sung") || lowerHeading.includes("2.")) {
        iconHtml = '<span class="heading-icon-badge gap">⚡ Cần bổ sung</span>';
      } else if (lowerHeading.includes("lộ trình") || lowerHeading.includes("bước tiếp theo") || lowerHeading.includes("sprint") || lowerHeading.includes("kế hoạch") || lowerHeading.includes("4.")) {
        iconHtml = '<span class="heading-icon-badge next">🚀 Lộ trình</span>';
      } else if (lowerHeading.includes("bản chất") || lowerHeading.includes("nền tảng") || lowerHeading.includes("điểm mạnh") || lowerHeading.includes("mổ xẻ") || lowerHeading.includes("cốt lõi") || lowerHeading.includes("1.")) {
        iconHtml = '<span class="heading-icon-badge strength">🎯 Trọng tâm</span>';
      }

      return `
        <div class="chat-heading-wrapper level-${level}">
          <div class="chat-heading-title">
            ${iconHtml}
            <h${level} class="chat-h${level}">${headingContent}</h${level}>
          </div>
          ${restHtml}
        </div>
      `;
    }

    // Callout Note Card
    const calloutMatch = block.match(/^\*\((?:Lưu ý|Chú ý|Mẹo|Gợi ý|Cảnh báo):\s*([\s\S]+?)\)\*$/);
    if (calloutMatch) {
      return `
        <div class="chat-callout-card note">
          <div class="callout-icon">💡</div>
          <div class="callout-body">
            <span class="callout-tag">Lưu ý cố vấn</span>
            <p>${formatInline(calloutMatch[1])}</p>
          </div>
        </div>
      `;
    }

    // Interactive Probing Numbered Group (ONLY when items are actual questions containing '?')
    if (/^1\.\s+[\s\S]+\n2\.\s+[\s\S]+/.test(block)) {
      const items = block.split(/\n(?=\d+\.\s+)/);
      const questionCount = items.filter(it => it.includes("?")).length;
      const isQuestionGroup = questionCount >= Math.ceil(items.length / 2);

      if (isQuestionGroup) {
        const itemsHtml = items.map(item => {
          const m = item.match(/^(\d+)\.\s+([\s\S]+)$/);
          if (!m) return `<p class="chat-line">${formatInline(item)}</p>`;
          const plainQ = m[2].replace(/\*\*/g, "").replace(/`/g, "").trim();
          const shortQ = plainQ.length > 70 ? `${plainQ.slice(0, 67)}...` : plainQ;
          return `
            <div class="chat-probing-card" data-reply-prompt="${escapeHtml(`Về câu hỏi "${shortQ}"`)}" title="Nhấn để trả lời câu hỏi này">
              <div class="probing-number">${m[1]}</div>
              <div class="probing-text">${formatInline(m[2])}</div>
              <span class="probing-action-hint">✍️ Trả lời</span>
            </div>
          `;
        }).join("");
        return `<div class="chat-probing-group">${itemsHtml}</div>`;
      }

      // Non-question numbered list: render clean numbered insight items (no 'Trả lời' button)
      const listHtml = items.map(item => {
        const m = item.match(/^(\d+)\.\s+([\s\S]+)$/);
        if (!m) return `<p class="chat-line">${formatInline(item)}</p>`;
        return `
          <div class="chat-bullet-item">
            <span class="probing-number" style="width:20px;height:20px;font-size:0.7rem;flex-shrink:0;">${m[1]}</span>
            <span class="bullet-text">${formatInline(m[2])}</span>
          </div>
        `;
      }).join("");
      return `<div class="chat-bullet-list">${listHtml}</div>`;
    }

    return `<div class="chat-text-paragraph">${formatBlockContent(block)}</div>`;
  });

  // Safety pass: restore any inline placeholders if ever left embedded
  let finalHtml = htmlBlocks.filter(b => b.trim().length > 0).join("");
  finalHtml = finalHtml.replace(/__CODE_BLOCK_(\d+)__/g, (_m, i) => codeBlocks[Number(i)] || "");
  finalHtml = finalHtml.replace(/__MATH_BLOCK_(\d+)__/g, (_m, i) => mathBlocks[Number(i)] || "");
  return finalHtml;
}
