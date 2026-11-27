/* Tiện ích dùng chung: giao diện sáng/tối, định dạng số kiểu Việt Nam, gọi API, thông báo, biểu tượng SVG */
(function () {
  "use strict";

  const root = document.documentElement;

  function currentTheme() {
    if (root.dataset.theme) return root.dataset.theme;
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }

  const toggle = document.getElementById("themeToggle");
  if (toggle) {
    toggle.addEventListener("click", function () {
      const next = currentTheme() === "dark" ? "light" : "dark";
      root.dataset.theme = next;
      try { localStorage.setItem("theme", next); } catch (e) { /* trình duyệt chặn lưu trữ */ }
      document.dispatchEvent(new CustomEvent("themechange"));
    });
  }

  const nf = {};
  function fmt(x, digits) {
    if (x === null || x === undefined || Number.isNaN(x)) return "—";
    const d = digits === undefined ? 2 : digits;
    if (!nf[d]) nf[d] = new Intl.NumberFormat("vi-VN", { minimumFractionDigits: d, maximumFractionDigits: d });
    return nf[d].format(x);
  }
  function fmtAuto(x) {
    if (x === null || x === undefined || Number.isNaN(x)) return "—";
    const a = Math.abs(x);
    return fmt(x, a >= 100 ? 0 : a >= 10 ? 1 : 2);
  }
  const nfShort = {};
  function fmtShort(x, maxDigits) {
    if (x === null || x === undefined || Number.isNaN(x)) return "—";
    const d = maxDigits === undefined ? 2 : maxDigits;
    if (!nfShort[d]) nfShort[d] = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: d });
    return nfShort[d].format(x);
  }
  function pct(x, digits) { return fmt(x * 100, digits === undefined ? 1 : digits) + "%"; }

  async function api(url, options) {
    const res = await fetch(url, options);
    let data = null;
    try { data = await res.json(); } catch (e) { /* phản hồi không phải JSON */ }
    if (!res.ok) {
      const err = new Error((data && data.error) || "Không kết nối được máy chủ (mã " + res.status + ").");
      err.fields = data && data.fields;
      err.status = res.status;
      throw err;
    }
    return data;
  }

  let toastTimer;
  function toast(msg) {
    const el = document.getElementById("toast");
    if (!el) return;
    el.textContent = msg;
    el.classList.add("is-visible");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.classList.remove("is-visible"); }, 3200);
  }

  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  const PATHS = {
    check: '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
    alert: '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    bulb: '<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6"/><path d="M10 22h4"/>',
    info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>',
    lock: '<rect width="18" height="11" x="3" y="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    loader: '<path d="M21 12a9 9 0 1 1-6.219-8.56"/>',
    activity: '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
    target: '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    star: '<path d="M11.525 2.295a.53.53 0 0 1 .95 0l2.31 4.679a2.123 2.123 0 0 0 1.595 1.16l5.166.756a.53.53 0 0 1 .294.904l-3.736 3.638a2.123 2.123 0 0 0-.611 1.878l.882 5.14a.53.53 0 0 1-.771.56l-4.618-2.428a2.122 2.122 0 0 0-1.973 0L6.396 21.01a.53.53 0 0 1-.77-.56l.881-5.139a2.122 2.122 0 0 0-.611-1.879L2.16 9.795a.53.53 0 0 1 .294-.906l5.165-.755a2.122 2.122 0 0 0 1.597-1.16z"/>'
  };
  function icon(name, size, cls) {
    const s = size || 18;
    return '<svg class="icon ' + (cls || "") + '" width="' + s + '" height="' + s + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">' + (PATHS[name] || "") + "</svg>";
  }

  function cssVar(name) { return getComputedStyle(root).getPropertyValue(name).trim(); }

  window.U = { fmt: fmt, fmtAuto: fmtAuto, fmtShort: fmtShort, pct: pct, api: api, toast: toast, esc: esc, icon: icon, cssVar: cssVar };
})();
