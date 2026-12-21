import { esc, label } from "./ui.js";

const sandboxProviders = ["MOMO", "VNPAY", "ZALOPAY", "SHOPEEPAY"];

export const isSimulatedPayment = code => code?.startsWith("DEMO_");

function providerChoice(code, method, selected) {
  const enabled = method && method.co_the_bat_dau !== false;
  const state = !method ? "Chưa cấu hình sandbox" : !enabled ? "Cần cấu hình trang thanh toán" :
    (isSimulatedPayment(code) ? "Giao dịch thử nghiệm" : label(method.phuong_thuc));
  const attrs = enabled ? " required" + (code === selected ? " checked" : "") : " disabled";
  return '<label class="payment-option"><input type="radio" name="nha_cung_cap" value="' + esc(code) + '"' +
    attrs + '><span><strong>' + esc(label(code)) + "</strong>" +
    (state ? "<small>" + esc(state) + "</small>" : "") + "</span></label>";
}

export function paymentChoices(methods, { selected = "", hidden = false } = {}) {
  const available = new Map(methods.map(method => [method.nha_cung_cap, method]));
  const demo = methods.filter(method => isSimulatedPayment(method.nha_cung_cap));
  const sandboxCodes = [...new Set([...sandboxProviders, ...available.keys()])].filter(code => !isSimulatedPayment(code));
  return '<fieldset class="payment-options" data-payment-options' + (hidden ? " hidden disabled" : "") + '>' +
    '<legend>Chọn cổng thanh toán</legend><div class="payment-options-grid">' +
    sandboxCodes.map(code => providerChoice(code, available.get(code), selected)).join("") + "</div>" +
    (demo.length ? '<p class="payment-options-group">Thanh toán mô phỏng</p><div class="payment-options-grid">' +
      demo.map(method => providerChoice(method.nha_cung_cap, method, selected)).join("") + "</div>" : "") +
    "</fieldset>";
}
