const prefix = "/api/v1/";
let csrfRequest;

export class ApiError extends Error {
  constructor(message, status, code, details = {}) {
    super(message);
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

export function queryString(values = {}) {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(values)) {
    if (value !== undefined && value !== null && value !== "") query.set(key, value);
  }
  const encoded = query.toString();
  return encoded ? "?" + encoded : "";
}

export function apiUrl(path, query) {
  return prefix + path.replace(/^\/|\/$/g, "") + "/" + queryString(query);
}

async function csrfToken() {
  const cookie = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
  if (cookie) return decodeURIComponent(cookie[1]);
  if (!csrfRequest) {
    csrfRequest = request("csrf").then(data => data.csrf_token).finally(() => { csrfRequest = null; });
  }
  return csrfRequest;
}

export async function request(path, { method = "GET", query, body, signal } = {}) {
  const headers = { Accept: "application/json" };
  if (method !== "GET") {
    headers["X-CSRFToken"] = await csrfToken();
    if (body !== undefined && !(body instanceof FormData)) {
      headers["Content-Type"] = "application/json";
      body = JSON.stringify(body);
    }
  }
  let response;
  try {
    response = await fetch(apiUrl(path, query), { method, headers, body, signal, credentials: "same-origin" });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new ApiError("Không kết nối được với cửa hàng. Vui lòng thử lại.", 0, "network");
  }
  if (response.status === 204) return null;
  const type = response.headers.get("content-type") || "";
  const payload = type.includes("application/json") ? await response.json() : {};
  if (!response.ok) {
    const error = payload.error || {};
    throw new ApiError(error.message || "Máy chủ chưa xử lý được yêu cầu.", response.status, error.code, error);
  }
  return payload.data;
}

export const get = (path, query) => request(path, { query });
export const post = (path, body = {}) => request(path, { method: "POST", body });
export const patch = (path, body) => request(path, { method: "PATCH", body });
export const put = (path, body) => request(path, { method: "PUT", body });
export const remove = (path, query) => request(path, { method: "DELETE", query });

export async function uploadImage(file) {
  if (!file || file.size === 0) return null;
  if (file.size > 5 * 1024 * 1024) throw new Error("Ảnh tối đa 5 MB.");
  const body = new FormData();
  body.append("anh", file);
  return (await post("images", body)).url;
}

// Selectors for foreign keys need every option. Screens with listings stay paginated.
export async function allPages(path) {
  const items = [];
  for (let offset = 0; ; offset += 100) {
    const page = await get(path, { limit: 100, offset });
    items.push(...page.items);
    if (items.length >= page.total || page.items.length < 100) return items;
  }
}

