/**
 * GEM Platform — REST API Client
 */

export async function checkHealth() {
  const res = await fetch("/health", { cache: "no-store" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function sendChatMessage(sessionId, message) {
  const res = await fetch("/api/consultation/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      session_id: sessionId,
      message,
    }),
  });
  if (!res.ok) {
    throw new Error(`Máy chủ trả về mã ${res.status}`);
  }
  return res.json();
}

export async function fetchMarketRoles() {
  const res = await fetch("/api/market/roles");
  if (!res.ok) {
    throw new Error(`Không thể tải danh sách vị trí (HTTP ${res.status})`);
  }
  return res.json();
}

export async function fetchRoleProfile(roleName) {
  const res = await fetch(`/api/market/role-profile/${encodeURIComponent(roleName)}`);
  if (!res.ok) {
    throw new Error(`Không thể tải hồ sơ kỹ năng (HTTP ${res.status})`);
  }
  return res.json();
}

export async function fetchMarketAnalytics() {
  const res = await fetch("/api/market/analytics");
  if (!res.ok) {
    throw new Error(`Không thể tải dữ liệu phân tích đa chiều (HTTP ${res.status})`);
  }
  return res.json();
}
