import { get, post } from "./api.js";
import { $, esc, go, time, toast } from "./ui.js";

const bellIcon = '<svg aria-hidden="true" width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
  'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">' +
  '<path d="M18 9a6 6 0 0 0-12 0c0 6-2 6-2 8h16c0-2-2-2-2-8M10 21h4"/></svg>';

export function notificationBell() {
  return '<div class="shop-notifications" data-notifications>' +
    '<button type="button" class="notification-bell" aria-label="Thông báo" aria-expanded="false" ' +
    'aria-controls="notification-panel">' + bellIcon + '<span class="notification-count" aria-hidden="true" hidden></span></button>' +
    '<section class="notification-panel" id="notification-panel" aria-labelledby="notification-title" hidden>' +
    '<div class="notification-heading"><h2 id="notification-title">Thông báo</h2>' +
    '<button type="button" class="text-btn" data-read-all hidden>Đánh dấu tất cả đã đọc</button></div>' +
    '<div class="notification-scroll"></div><p class="notification-status" role="status" hidden></p></section></div>';
}

function renderMessage(item) {
  const unread = item.da_doc_luc ? "" : ' data-unread="true"';
  return '<li' + unread + '><a href="' + esc(item.duong_dan) + '" data-notification-id="' + item.thong_bao_id + '">' +
    '<span class="notification-dot" aria-hidden="true"></span><div><strong>' + esc(item.tieu_de) + '</strong>' +
    '<span>' + esc(item.noi_dung) + '</span><time datetime="' + esc(item.tao_luc) + '">' + time(item.tao_luc) +
    '</time></div>' + (unread ? '<span class="notification-sr">Chưa đọc</span>' : "") + '</a></li>';
}

export function mountNotifications() {
  const root = $("[data-notifications]");
  if (!root) return;
  const bell = $(".notification-bell", root);
  const panel = $(".notification-panel", root);
  const counter = $(".notification-count", root);
  const list = $(".notification-scroll", root);
  const status = $(".notification-status", root);
  const markAll = $("[data-read-all]", root);
  let newest;
  let unread;
  let revision = 0;

  function showStatus(message = "") {
    status.textContent = message;
    status.hidden = !message;
  }

  function showCount(count) {
    unread = count;
    counter.hidden = count === 0;
    counter.textContent = count > 99 ? "99+" : String(count);
    bell.setAttribute("aria-label", count ? "Thông báo, " + count + " chưa đọc" : "Thông báo");
  }

  async function refresh(full = false) {
    const request = ++revision;
    try {
      const data = await get("notifications", full ? {} : { summary: 1 });
      if (request !== revision) return;
      const changed = unread !== data.chua_doc;
      showCount(data.chua_doc);
      if (!full) {
        if (changed && !panel.hidden) await refresh(true);
        return;
      }
      newest = data.items[0]?.thong_bao_id;
      markAll.hidden = !newest || !unread;
      list.innerHTML = data.items.length ? '<ul>' + data.items.map(renderMessage).join("") + '</ul>' : "";
      showStatus(data.items.length ? "" : "Bạn chưa có thông báo nào.");
    } catch {
      if (full && request === revision) showStatus("Chưa tải được thông báo. Hãy mở lại để thử lại.");
    }
  }

  function close() {
    panel.hidden = true;
    bell.setAttribute("aria-expanded", "false");
  }

  bell.addEventListener("click", () => {
    if (!panel.hidden) return close();
    panel.hidden = false;
    bell.setAttribute("aria-expanded", "true");
    if (!list.children.length) showStatus("Đang tải thông báo…");
    refresh(true);
  });
  document.addEventListener("click", event => {
    if (!root.contains(event.target)) close();
  });
  document.addEventListener("keydown", event => {
    if (event.key !== "Escape" || panel.hidden) return;
    close();
    bell.focus();
  });
  markAll.addEventListener("click", async () => {
    if (markAll.disabled) return;
    markAll.disabled = true;
    try {
      await post("notifications/read-all", { den_thong_bao_id: newest });
      await refresh(true);
    } catch (error) {
      showStatus(error.message);
    } finally {
      markAll.disabled = false;
    }
  });
  list.addEventListener("click", async event => {
    const link = event.target.closest("[data-notification-id]");
    if (!link?.closest("[data-unread]") || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    if (link.dataset.busy) return;
    link.dataset.busy = "true";
    try {
      await post("notifications/" + link.dataset.notificationId + "/read");
    } catch (error) {
      toast(error.message, "error");
    }
    go(link.href);
  });
  refresh();
  window.setInterval(() => { if (!document.hidden) refresh(); }, 25000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) refresh(); });
}
