import { get, post, queryString } from "./api.js";
import { $, bindForm, errorBox, esc, link, listen, photo, time } from "./ui.js";

const pageSize = 24;
const staffRoles = ["NHAN_VIEN", "QUAN_LY", "ADMIN"];

function messageMarkup(item) {
  return '<li class="chat-message' + (item.cua_toi ? " chat-message-own" : "") + '"><div class="chat-message-meta">' +
    esc(item.cua_toi ? "Bạn" : item.nguoi_gui) + " · " + esc(time(item.gui_luc)) +
    '</div><div class="chat-bubble">' + (item.noi_dung ? "<p>" + esc(item.noi_dung) + "</p>" : "") +
    (item.anh_url ? '<button type="button" class="chat-image" data-chat-image aria-label="Phóng to ảnh" aria-expanded="false">' +
      photo(item.anh_url, "Ảnh trong tin nhắn") + "</button>" : "") + "</div></li>";
}

function threadMarkup() {
  return '<div class="chat-scroll" data-chat-scroll>' +
    '<button type="button" class="text-btn chat-older" data-chat-older hidden>Xem tin nhắn trước</button>' +
    '<p class="chat-empty" data-chat-empty>Chưa có tin nhắn.</p>' +
    '<ol class="chat-messages" role="log" aria-label="Tin nhắn" aria-relevant="additions"></ol></div>' +
    '<form class="chat-composer"><textarea name="noi_dung" rows="2" maxlength="2000" aria-label="Tin nhắn" ' +
    'placeholder="Viết tin nhắn…"></textarea>' + errorBox +
    '<div class="chat-send-row"><input type="file" name="anh" accept="image/jpeg,image/png,image/webp" hidden>' +
    '<button type="button" class="btn secondary" data-chat-attach>Đính kèm ảnh</button>' +
    '<button type="submit" class="btn primary">Gửi</button></div>' +
    '<div class="chat-attachment" data-chat-attachment hidden><span></span>' +
    '<button type="button" class="text-btn" data-chat-remove aria-label="Bỏ ảnh đính kèm">Bỏ ảnh</button></div></form>';
}

export function mountChat(account) {
  const staff = staffRoles.includes(account?.vai_tro);
  document.body.insertAdjacentHTML("beforeend",
    '<div class="shop-chat" id="shop-chat">' +
    '<button type="button" class="chat-launcher" aria-label="Tin nhắn" aria-controls="chat-panel" aria-expanded="false">' +
    '<span class="chat-symbol" aria-hidden="true"></span><span class="chat-launcher-label">Chat với Mộc</span></button>' +
    '<section class="chat-panel" id="chat-panel" aria-labelledby="chat-title" hidden>' +
    '<header class="chat-header"><button type="button" data-chat-back aria-label="Về danh sách trò chuyện" hidden>←</button>' +
    '<h2 id="chat-title">Tin nhắn</h2><button type="button" data-chat-close aria-label="Đóng tin nhắn">×</button></header>' +
    '<p class="chat-notice" role="status" hidden></p><div class="chat-content"></div></section></div>');
  const root = $("#shop-chat");
  const panel = $("#chat-panel", root);
  const launcher = $(".chat-launcher", root);
  const body = $(".chat-content", root);
  const notice = $(".chat-notice", root);
  const back = $("[data-chat-back]", root);
  let view;

  function status(message = "") {
    if (notice.textContent !== message) notice.textContent = message;
    notice.hidden = !message;
  }

  function show(title, markup, canGoBack = false) {
    $("#chat-title", root).textContent = title;
    back.hidden = !canGoBack;
    body.innerHTML = markup;
    status();
  }

  function showInbox() {
    const current = view = { kind: "inbox", rooms: [], next: 0 };
    show("Tin nhắn khách hàng", '<div class="chat-inbox chat-scroll"></div>');
    return loadInbox(current);
  }

  async function loadInbox(current, more = false) {
    if (current.loading) return;
    current.loading = true;
    try {
      const page = await get("chat", { limit: pageSize, offset: more ? current.next : 0 });
      if (current !== view) return;
      const rooms = more ? new Map(current.rooms.map(room => [room.hoi_thoai_id, room])) : new Map();
      page.items.forEach(room => rooms.set(room.hoi_thoai_id, room));
      current.rooms = [...rooms.values()];
      current.next = page.offset + page.items.length;
      const canLoad = current.next < page.total;
      const content = current.rooms.length ? current.rooms.map(room =>
        '<button type="button" class="chat-conversation" data-chat-room="' + esc(room.hoi_thoai_id) + '">' +
        '<span><strong>' + esc(room.tieu_de) + "</strong><small>" + esc(room.email_khach) + "</small>" +
        '<span class="chat-preview">' + esc(room.tin_cuoi) + '</span></span><small class="chat-list-time">' +
        esc(time(room.cap_nhat_luc)) + "</small></button>").join("") : '<p class="chat-empty">Chưa có cuộc trò chuyện.</p>';
      const markup = content + (canLoad ?
        '<button type="button" class="text-btn chat-older" data-chat-more-room>Xem thêm cuộc trò chuyện</button>' : "");
      if (markup !== current.markup) {
        $(".chat-inbox", body).innerHTML = markup;
        current.markup = markup;
      }
      status();
    } catch (error) {
      if (current === view) status(error.message);
    } finally {
      current.loading = false;
    }
  }

  async function loadMessages(current, older = false) {
    if (!current.roomId || current.loading) return;
    current.loading = true;
    try {
      const initial = !current.last;
      const params = older ? { before: current.first } : { after: current.last };
      const page = await get("chat/" + current.roomId + "/messages", params);
      if (current !== view) return;
      const list = $(".chat-messages", body);
      const scroll = $("[data-chat-scroll]", body);
      if (initial || older) $("[data-chat-older]", body).hidden = !page.con_tin;
      if (page.items.length) {
        const follow = initial || scroll.scrollHeight - scroll.scrollTop - scroll.clientHeight < 90;
        const oldHeight = scroll.scrollHeight;
        const first = page.items[0].tin_nhan_id;
        if (initial || older) current.first = first;
        if (!older) current.last = page.items.at(-1).tin_nhan_id;
        $("[data-chat-empty]", body).hidden = true;
        list.insertAdjacentHTML(older ? "afterbegin" : "beforeend", page.items.map(messageMarkup).join(""));
        if (older) scroll.scrollTop += scroll.scrollHeight - oldHeight;
        else if (follow) scroll.scrollTop = scroll.scrollHeight;
      }
      status();
    } catch (error) {
      if (current === view) status(error.message);
    } finally {
      current.loading = false;
    }
  }

  async function findCustomerThread(current) {
    if (current.finding) return;
    current.finding = true;
    try {
      const page = await get("chat", { limit: 1 });
      if (current !== view || current.roomId) return;
      current.roomId = page.items[0]?.hoi_thoai_id;
      status();
      await loadMessages(current);
    } catch (error) {
      if (current === view) status(error.message);
    } finally {
      current.finding = false;
    }
  }

  function showThread(room) {
    const current = view = { kind: "thread", roomId: room?.hoi_thoai_id };
    show(room?.tieu_de || "Mộc Fashion", threadMarkup(), staff);
    const form = $(".chat-composer", body);
    const input = form.elements.anh;
    const attachment = $("[data-chat-attachment]", form);
    const updateAttachment = () => {
      attachment.hidden = !input.files.length;
      $("span", attachment).textContent = input.files[0]?.name || "";
    };
    $("[data-chat-attach]", form).addEventListener("click", () => input.click());
    input.addEventListener("change", updateAttachment);
    $("[data-chat-remove]", form).addEventListener("click", () => {
      input.value = "";
      updateAttachment();
      $("[data-chat-attach]", form).focus();
    });
    bindForm(form, async data => {
      const text = String(data.get("noi_dung") || "").trim();
      const image = data.get("anh");
      if (!text && !image?.size) throw new Error("Hãy nhập tin nhắn hoặc đính kèm ảnh.");
      if (image?.size > 5 * 1024 * 1024) throw new Error("Ảnh tối đa 5 MB.");
      const payload = new FormData();
      if (current.roomId) payload.set("hoi_thoai_id", current.roomId);
      if (text) payload.set("noi_dung", text);
      if (image?.size) payload.set("anh", image);
      const sent = await post("chat/send", payload);
      if (view !== current) return;
      current.roomId = sent.hoi_thoai_id;
      form.reset();
      updateAttachment();
      const scroll = $("[data-chat-scroll]", body);
      scroll.scrollTop = scroll.scrollHeight;
      // Đọc theo con trỏ cũ để lấy cả những tin nhắn đến trong lúc gửi.
      await loadMessages(current);
    });
    return current.roomId ? loadMessages(current) : findCustomerThread(current);
  }

  function update() {
    if (panel.hidden || document.hidden) return;
    if (view?.kind === "inbox" && view.next <= pageSize) loadInbox(view);
    if (view?.kind === "thread" && view.roomId) loadMessages(view);
  }

  function openPanel() {
    panel.hidden = false;
    launcher.setAttribute("aria-expanded", "true");
    if (!view) {
      if (!account) {
        view = { kind: "guest" };
        show("Nhắn với Mộc Fashion", '<div class="chat-empty">' + link("Đăng nhập để nhắn tin",
          "/login/" + queryString({ next: location.pathname + location.search + location.hash }), "btn primary") + "</div>");
      } else if (staff) showInbox();
      else showThread();
    } else if (view.kind === "thread" && !view.roomId) findCustomerThread(view);
    else update();
    ($(".chat-composer textarea", root) || $("[data-chat-close]", root)).focus();
  }

  function closePanel() {
    panel.hidden = true;
    launcher.setAttribute("aria-expanded", "false");
    launcher.focus();
  }

  launcher.addEventListener("click", () => panel.hidden ? openPanel() : closePanel());
  listen("[data-open-chat]", openPanel);
  listen("[data-chat-close]", closePanel, { root });
  listen("[data-chat-back]", showInbox, { root });
  listen("[data-chat-room]", button => showThread(view.rooms.find(room =>
    String(room.hoi_thoai_id) === button.dataset.chatRoom)), { root });
  listen("[data-chat-older]", () => loadMessages(view, true), { root });
  listen("[data-chat-more-room]", () => loadInbox(view, true), { root });
  listen("[data-chat-image]", button => {
    const expanded = button.classList.toggle("chat-image-expanded");
    button.setAttribute("aria-expanded", String(expanded));
    button.setAttribute("aria-label", expanded ? "Thu nhỏ ảnh" : "Phóng to ảnh");
  }, { root });
  root.addEventListener("keydown", event => {
    if (event.key === "Escape" && !panel.hidden) closePanel();
  });
  window.setInterval(update, 3500);
}
