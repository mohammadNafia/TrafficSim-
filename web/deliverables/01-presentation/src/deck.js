/* Deck runtime: navigation, fragments, tabs, transitions, language, notes, presenter view, overview,
   live counter, print mode. Demos register hooks with Deck.on(id, {enter, leave, lang, print, motion, escape});
   id is a slide id or the id of an element inside a slide (e.g. a tab pane). Hooks inside a tab pane only
   receive enter/leave while their pane is shown. */
var Deck = (function () {
  "use strict";
  var STUDENTS = {
    en: ["Mohammed Nafea Nadhem", "Mohammed Baqir", "Karrar Ahmed Obais", "Mustafa Lazim Saiwan"],
    ar: ["محمد نافع ناظم", "محمد باقر", "كرار احمد عبيس", "مصطفى لازم صيوان"]
  };
  var LIVE_URL = "https://trafficsim-web-production.up.railway.app/api/live";
  var root = document.documentElement;
  var stage = document.getElementById("stage");
  var slides = Array.prototype.slice.call(document.querySelectorAll("#stage > .slide"));
  var N = slides.length, cur = 0, scale = 1;
  var params = new URLSearchParams(location.search);
  var isPresenter = params.has("presenter");
  var isPrint = params.has("print");
  var lang = params.get("lang") || safeGet("ts-pres-lang") || "en";
  if (lang !== "ar") lang = "en";
  var hooks = {}, entered = {};
  var channel = null, presWin = null, applyingRemote = false;
  try { channel = new BroadcastChannel("trafficsim-presentation"); } catch (e) { channel = null; }
  var reduced = params.has("reduced") || (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  if (safeGet("ts-pres-reduced") === "1") reduced = true;
  if (params.get("reduced") === "0") reduced = false;
  root.classList.toggle("reduced", !!reduced);

  function safeGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function safeSet(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  function L(en, ar) { return lang === "ar" ? ar : en; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }

  slides.forEach(function (s, i) {
    var pg = s.querySelector(".pg"); if (pg) pg.textContent = String(i + 1).padStart(2, "0") + " / " + N;
    s.setAttribute("aria-roledescription", "slide");
    s.setAttribute("aria-label", (i + 1) + " / " + N);
    s.setAttribute("aria-hidden", "true");
  });

  /* split the title into letters for the cinematic reveal */
  document.querySelectorAll("[data-split]").forEach(function (h) {
    var i = 0;
    h.querySelectorAll(".w").forEach(function (w) {
      var t = w.textContent, g = w.classList.contains("accent"); w.textContent = "";
      t.split("").forEach(function (c) { var s = document.createElement("span"); s.className = "ch"; s.style.setProperty("--i", i++); s.textContent = c; w.appendChild(s); });
      if (g) w.classList.add("accent");
    });
  });

  function slideOf(id) { var e = document.getElementById(id); return e ? (e.classList.contains("slide") ? e : e.closest(".slide")) : null; }
  function on(id, h) {
    var s = slideOf(id); if (!s) return;
    var el = document.getElementById(id);
    (hooks[s.id] = hooks[s.id] || []).push({ h: h, pane: el.classList.contains("pane") ? el : el.closest(".pane") });
  }
  function run(r, name, arg) { if (typeof r.h[name] === "function") { try { r.h[name](arg); } catch (e) { console.error(e); } } }
  function call(i, name, arg, pane) {
    (hooks[slides[i].id] || []).forEach(function (r) {
      if (pane !== undefined) { if (r.pane === pane) run(r, name, arg); return; }
      if (name === "enter" && r.pane && !r.pane.classList.contains("on")) return;
      run(r, name, arg);
    });
  }

  /* ---------- tabs inside a slide (each tab is also a step for → / ←) ---------- */
  function tabsOf(i) {
    var s = slides[i]; return { btns: Array.prototype.slice.call(s.querySelectorAll(".tabs [data-tab]")), panes: Array.prototype.slice.call(s.querySelectorAll(".pane")) };
  }
  function curTab(i) { var t = tabsOf(i); for (var k = 0; k < t.panes.length; k++) if (t.panes[k].classList.contains("on")) return k; return 0; }
  function setTab(i, k, fromRemote) {
    var t = tabsOf(i); if (!t.panes.length) return;
    k = Math.max(0, Math.min(t.panes.length - 1, k));
    var old = curTab(i), active = slides[i].classList.contains("active");
    t.panes.forEach(function (p, j) { p.classList.toggle("on", j === k); p.setAttribute("aria-hidden", j === k ? "false" : "true"); });
    t.btns.forEach(function (b, j) { b.classList.toggle("on", j === k); b.setAttribute("aria-selected", j === k ? "true" : "false"); });
    var bar = slides[i].querySelector(".tabs .ind"), on = t.btns[k];
    if (bar && on) { bar.style.width = on.offsetWidth + "px"; bar.style.transform = "translateX(" + on.offsetLeft + "px)"; }
    if (active && old !== k) { call(i, "leave", undefined, t.panes[old]); call(i, "enter", true, t.panes[k]); countUps(t.panes[k]); }
    if (active && i === cur && !fromRemote) send({ type: "go", n: cur, f: fragState(cur).shown, t: k });
  }
  slides.forEach(function (s, i) {
    s.addEventListener("click", function (e) {
      var b = e.target.closest(".tabs [data-tab]"); if (!b) return;
      setTab(i, parseInt(b.getAttribute("data-tab"), 10)); setFrags(i, 0); e.stopPropagation();
    });
  });

  /* ---------- language ---------- */
  function setLang(l, fromRemote) {
    var shown = slides[cur] && slides[cur].classList.contains("active") ? fragState(cur).shown : null;
    lang = l; root.lang = l;
    if (shown !== null && !isPrint) setFrags(cur, shown);
    // Direction is set per slide / panel, not on <html>: an RTL root makes the scaled stage scroll in some Chrome builds.
    var d = l === "ar" ? "rtl" : "ltr";
    slides.forEach(function (s) { s.dir = d; });
    ["notes", "help", "pside", "hud", "overview"].forEach(function (id) { var e = document.getElementById(id); if (e) e.dir = d; });
    root.classList.toggle("lang-ar", l === "ar"); root.classList.toggle("lang-en", l !== "ar");
    if (!isPresenter) safeSet("ts-pres-lang", l);
    document.getElementById("bLang").textContent = l === "ar" ? "English" : "العربية";
    document.getElementById("bNotes").textContent = l === "ar" ? "الملاحظات" : "Notes";
    document.getElementById("bPres").textContent = l === "ar" ? "نافذة المقدّم" : "Presenter";
    document.title = l === "ar" ? "TrafficSim — مناقشة المشروع" : "TrafficSim — Project defence";
    renderNotes(); renderLive(); parallax();
    for (var i = 0; i < N; i++) call(i, "lang", l);
    if (!fromRemote) send({ type: "lang", lang: l });
  }

  /* ---------- fragments ---------- */
  function frags(i) { return Array.prototype.slice.call(slides[i].querySelectorAll(".frag")).filter(function (f) { var p = f.closest(".pane"); return visibleInLang(f) && (!p || p.classList.contains("on")); }); }
  function visibleInLang(f) { var a = f.closest(".en, .ar"); if (!a) return true; return a.classList.contains(lang); }
  function fragState(i) { var fs = frags(i), n = 0; fs.forEach(function (f) { if (f.classList.contains("vis")) n++; }); return { list: fs, shown: n }; }
  function setFrags(i, n) {
    var fs = frags(i);
    slides[i].querySelectorAll(".frag").forEach(function (f) { f.classList.remove("cur"); if (!visibleInLang(f)) f.classList.add("vis"); });
    fs.forEach(function (f, k) { f.classList.toggle("vis", k < n); });
    if (n > 0 && fs[n - 1]) fs[n - 1].classList.add("cur");
    renderDots();
  }
  function renderDots() {
    var box = document.getElementById("fragdots"); var st = fragState(cur); var h = "";
    if (st.list.length) for (var k = 0; k < st.list.length; k++) h += '<i class="' + (k < st.shown ? "on" : "") + '"></i>';
    box.innerHTML = h;
  }
  function next() {
    var st = fragState(cur);
    if (st.shown < st.list.length) { setFrags(cur, st.shown + 1); send({ type: "go", n: cur, f: st.shown + 1, t: curTab(cur) }); return; }
    var tb = tabsOf(cur), k = curTab(cur);
    if (tb.panes.length && k < tb.panes.length - 1) { setTab(cur, k + 1, true); setFrags(cur, 0); send({ type: "go", n: cur, f: 0, t: k + 1 }); return; }
    go(cur + 1);
  }
  function prev() {
    var st = fragState(cur);
    if (st.shown > 0) { setFrags(cur, st.shown - 1); send({ type: "go", n: cur, f: st.shown - 1, t: curTab(cur) }); return; }
    var k = curTab(cur);
    if (k > 0) { setTab(cur, k - 1, true); setFrags(cur, frags(cur).length); send({ type: "go", n: cur, f: fragState(cur).shown, t: k - 1 }); return; }
    go(cur - 1, false, true);
  }

  /* ---------- navigation ---------- */
  var leaveTimer = {};
  function go(n, fromRemote, fromBack, fragN, tabN) {
    n = Math.max(0, Math.min(N - 1, n));
    if (n === cur && slides[cur].classList.contains("active")) {
      if (typeof tabN === "number" && tabN !== curTab(cur)) setTab(cur, tabN, true);
      if (typeof fragN === "number") setFrags(cur, fragN);
      return;
    }
    var old = cur, dir = n >= old ? 1 : -1; if (lang === "ar") dir = -dir;
    var a = slides[old], b = slides[n];
    if (old !== n && a.classList.contains("active")) {
      a.classList.remove("active", "t-in"); a.classList.add("leaving", "t-out"); a.style.setProperty("--dir", dir);
      a.setAttribute("aria-hidden", "true");
      clearTimeout(leaveTimer[old]);
      leaveTimer[old] = setTimeout(function () { a.classList.remove("leaving", "t-out"); }, 650);
      call(old, "leave");
    }
    cur = n;
    clearTimeout(leaveTimer[n]); b.classList.remove("leaving", "t-out");
    b.style.setProperty("--dir", dir);
    // going back opens the last tab; going forward the first
    if (tabsOf(n).panes.length) setTab(n, typeof tabN === "number" ? tabN : (fromBack ? tabsOf(n).panes.length - 1 : 0), true);
    b.classList.add("active"); b.classList.remove("t-in"); void b.offsetWidth; b.classList.add("t-in");
    b.removeAttribute("aria-hidden");
    // going back shows the previous slide complete; going forward starts it with no fragment shown
    setFrags(n, typeof fragN === "number" ? fragN : (fromBack ? frags(n).length : 0));
    document.getElementById("progress").style.width = ((cur + 1) / N * 100) + "%";
    document.getElementById("counter").innerHTML = "<b>" + String(cur + 1).padStart(2, "0") + "</b> / " + N;
    try { history.replaceState(null, "", location.pathname + location.search + "#" + (cur + 1)); } catch (e) {}
    parallax(); countUps(b); renderNotes(); renderNext(); livePolling();
    call(n, "enter", !entered[n]); entered[n] = true;
    if (tabsOf(n).panes.length) requestAnimationFrame(function () { setTab(n, curTab(n), true); });   // place the tab indicator
    if (!fromRemote) send({ type: "go", n: cur, f: fragState(cur).shown, t: curTab(cur) });
  }
  function parallax() {
    var au = document.getElementById("aurora"); if (!au) return;
    var k = (lang === "ar" ? 1 : -1) * cur * 26;
    au.style.transform = "translate3d(" + k + "px," + (Math.sin(cur * 0.9) * 30) + "px,0)";
  }

  /* ---------- count-up numbers ---------- */
  function fmtNum(v, dec, sep) {
    var s = v.toFixed(dec);
    if (sep) { var p = s.split("."); p[0] = p[0].replace(/\B(?=(\d{3})+(?!\d))/g, " "); s = p.join("."); }
    return s;
  }
  function countUps(slide) {
    slide.querySelectorAll("[data-count]").forEach(function (el) {
      var target = parseFloat(el.getAttribute("data-count")), dec = parseInt(el.getAttribute("data-dec") || "0", 10), sep = el.hasAttribute("data-sep");
      var small = el.querySelector("small"); var smallHtml = small ? small.outerHTML : "";
      function put(v) { el.innerHTML = fmtNum(v, dec, sep) + smallHtml; }
      if (reduced || isPrint) { put(target); return; }
      var t0 = performance.now(), dur = 1400;
      (function f(t) {
        var k = Math.min(1, (t - t0) / dur); k = 1 - Math.pow(1 - k, 3);
        put(target * k); if (k < 1 && el.closest(".slide.active")) requestAnimationFrame(f); else put(target);
      })(t0);
    });
  }

  /* ---------- notes ---------- */
  function renderNotes() {
    var box = document.getElementById("notes"); var s = slides[cur]; if (!s) return;
    var who = STUDENTS[lang][parseInt(s.getAttribute("data-speaker") || "0", 10)];
    var src = s.querySelector("aside.notes ul." + lang);
    box.innerHTML = "<h2>" + (lang === "ar" ? "ملاحظات المتحدث — الشريحة " : "Speaker notes — slide ") + (cur + 1) + "</h2>" +
      '<div class="spk">' + (lang === "ar" ? "المتحدث المقترح: " : "Suggested speaker: ") + esc(who) + "</div>" +
      "<ul>" + (src ? src.innerHTML : "") + "</ul>";
  }

  /* ---------- scaling ---------- */
  function fit() {
    if (isPrint) { stage.style.transform = "none"; return; }
    var vp = document.getElementById("viewport");
    var notesOn = root.classList.contains("notes-on") && !isPresenter;
    vp.style.bottom = notesOn ? document.getElementById("notes").offsetHeight + "px" : "";
    var w = vp.clientWidth, h = vp.clientHeight;
    scale = Math.min(w / 1600, h / 900);
    stage.style.transform = "translate(" + ((w - 1600 * scale) / 2) + "px," + ((h - 900 * scale) / 2) + "px) scale(" + scale + ")";
    renderNext();
  }
  window.addEventListener("resize", fit);

  /* ---------- clones (presenter preview + overview) ---------- */
  function cloneSlide(i) {
    var c = slides[i].cloneNode(true);
    c.classList.add("active"); c.classList.remove("t-in", "t-out", "leaving"); c.removeAttribute("id");
    c.querySelectorAll("[id]").forEach(function (e) { e.removeAttribute("id"); });
    c.querySelectorAll(".frag").forEach(function (f) { f.classList.add("vis"); });
    var src = slides[i].querySelectorAll("canvas"), dst = c.querySelectorAll("canvas");
    for (var k = 0; k < src.length; k++) { try { dst[k].getContext("2d").drawImage(src[k], 0, 0); } catch (e) {} }
    return c;
  }
  function renderNext() {
    if (!isPresenter) return;
    var box = document.getElementById("pnext"); box.innerHTML = "";
    if (cur + 1 >= N) return;
    var c = cloneSlide(cur + 1); box.appendChild(c);
    c.style.transform = "scale(" + (box.clientWidth / 1600) + ")";
  }
  function openOverview() {
    var ov = document.getElementById("overview"), grid = ov.querySelector(".grid");
    grid.innerHTML = "";
    slides.forEach(function (s, i) {
      var th = document.createElement("div"); th.className = "th" + (i === cur ? " cur" : ""); th.style.setProperty("--i", i);
      var holder = document.createElement("div"); holder.className = "clone"; holder.appendChild(cloneSlide(i));
      var title = s.querySelector("h2, h1"); if (title) { title = title.cloneNode(true); title.querySelectorAll(lang === "ar" ? ".en" : ".ar").forEach(function (e) { e.remove(); }); } var lab = document.createElement("div"); lab.className = "lab";
      lab.innerHTML = "<b>" + String(i + 1).padStart(2, "0") + "</b><span>" + esc(title ? title.textContent.trim().slice(0, 60) : "") + "</span>";
      th.appendChild(holder); th.appendChild(lab);
      th.addEventListener("click", function () { closeOverview(); go(i); });
      grid.appendChild(th);
    });
    ov.classList.add("open");
    requestAnimationFrame(function () {
      grid.querySelectorAll(".th").forEach(function (th) { th.querySelector(".clone").style.transform = "scale(" + (th.clientWidth / 1600) + ")"; });
    });
  }
  function closeOverview() { var ov = document.getElementById("overview"); ov.classList.remove("open"); ov.querySelector(".grid").innerHTML = ""; }
  function overviewOpen() { return document.getElementById("overview").classList.contains("open"); }

  /* ---------- deck ↔ presenter sync ---------- */
  function send(msg) {
    if (applyingRemote) return;
    msg.src = isPresenter ? "presenter" : "deck";
    if (channel) { try { channel.postMessage(msg); } catch (e) {} }
    try {
      if (isPresenter && window.opener && !window.opener.closed) window.opener.postMessage(msg, "*");
      if (!isPresenter && presWin && !presWin.closed) presWin.postMessage(msg, "*");
    } catch (e) {}
  }
  function receive(msg) {
    if (!msg || typeof msg !== "object" || msg.src === (isPresenter ? "presenter" : "deck")) return;
    applyingRemote = true;
    try {
      if (msg.type === "go" && typeof msg.n === "number") go(msg.n, true, false, typeof msg.f === "number" ? msg.f : undefined, typeof msg.t === "number" ? msg.t : undefined);
      if (msg.type === "lang" && (msg.lang === "en" || msg.lang === "ar") && msg.lang !== lang) setLang(msg.lang, true);
      if (msg.type === "hello" && !isPresenter) { applyingRemote = false; send({ type: "go", n: cur, f: fragState(cur).shown, t: curTab(cur) }); send({ type: "lang", lang: lang }); }
    } finally { applyingRemote = false; }
  }
  if (channel) channel.onmessage = function (e) { receive(e.data); };
  window.addEventListener("message", function (e) { receive(e.data); });
  function openPresenter() {
    if (isPresenter) return;
    var url = location.href.split("#")[0].split("?")[0] + "?presenter=1&lang=" + lang + "#" + (cur + 1);
    presWin = window.open(url, "trafficsim-presenter", "width=1280,height=800");
    if (!presWin) alert(L("The browser blocked the window. Allow pop-ups, or press N for notes.", "منع المتصفح فتح النافذة. اسمح بالنوافذ المنبثقة أو استخدم N لعرض الملاحظات."));
  }

  /* ---------- live counter (join slide) ---------- */
  var liveTimer = null, liveData = null, liveFailed = false, liveTime = null;
  var demoIndex = slides.indexOf(slideOf("demo"));
  function livePolling() {
    var want = cur === demoIndex && !isPrint;
    if (want && !liveTimer) { fetchLive(); liveTimer = setInterval(fetchLive, 5000); }
    if (!want && liveTimer) { clearInterval(liveTimer); liveTimer = null; }
  }
  function fetchLive() {
    if (!window.fetch) { liveFailed = true; renderLive(); return; }
    var ctrl = window.AbortController ? new AbortController() : null;
    var to = setTimeout(function () { if (ctrl) ctrl.abort(); }, 4500);
    fetch(LIVE_URL, { cache: "no-store", signal: ctrl ? ctrl.signal : undefined })
      .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
      .then(function (d) { clearTimeout(to); var prev = liveData; liveData = d; liveFailed = false; liveTime = new Date(); renderLive(prev); })
      .catch(function () { clearTimeout(to); liveFailed = true; renderLive(); });
  }
  function bump(id, val) {
    var e = document.getElementById(id); if (!e) return;
    if (e.textContent !== val) { e.textContent = val; if (!reduced && e.animate) e.animate([{ transform: "scale(1.18)", filter: "brightness(1.6)" }, { transform: "none", filter: "none" }], { duration: 600, easing: "cubic-bezier(.34,1.56,.64,1)" }); }
  }
  function renderLive() {
    var box = document.getElementById("live"); if (!box) return;
    var st = document.getElementById("liveState"), note = document.getElementById("liveNote");
    box.classList.toggle("on", !!liveData && !liveFailed); box.classList.toggle("off", liveFailed);
    if (isPrint) {
      st.textContent = L("Live panel", "اللوحة الحية");
      note.textContent = L("During the talk this panel shows, live from /api/live, how many people are online, the simulated minute and the room name.",
                           "أثناء العرض تُظهر هذه اللوحة مباشرةً من ‎/api/live‎ عدد المتصلين ودقيقة المحاكاة واسم الغرفة.");
      return;
    }
    if (liveFailed) {
      st.textContent = L("Offline", "غير متصل بالإنترنت");
      note.textContent = L("The server cannot be reached right now — scan the QR code during the live demo.", "لا يمكن الوصول إلى الخادم الآن — امسحوا رمز QR أثناء العرض الحي.");
      bump("liveOnline", "—"); bump("liveMinute", "—"); document.getElementById("liveRoom").textContent = "—"; return;
    }
    if (!liveData) { st.textContent = L("Connecting to the live city…", "جارٍ الاتصال بالمدينة الحية…"); note.textContent = ""; return; }
    st.textContent = liveData.playing === false ? L("Live city is paused", "المدينة الحية متوقفة مؤقتاً") : L("Live city is running", "المدينة الحية تعمل");
    bump("liveOnline", typeof liveData.online === "number" ? String(liveData.online) : "—");
    bump("liveMinute", typeof liveData.minute === "number" ? String(liveData.minute) : "—");
    document.getElementById("liveRoom").textContent = liveData.name ? String(liveData.name) : "—";
    var t = liveTime ? liveTime.toLocaleTimeString(lang === "ar" ? "ar-IQ-u-nu-latn" : "en-GB") : "";
    note.textContent = L("Read from /api/live every 5 s · last update ", "يُقرأ من ‎/api/live‎ كل 5 ثوانٍ · آخر تحديث ") + t;
  }

  /* ---------- lightbox ---------- */
  function openLightbox(img, cap) {
    var lb = document.getElementById("lightbox"); lb.querySelector("img").src = img.src; lb.querySelector("img").alt = img.alt;
    lb.querySelector(".cap").textContent = cap || ""; lb.classList.add("open");
  }
  document.getElementById("lightbox").addEventListener("click", function () { this.classList.remove("open"); });
  stage.addEventListener("click", function (e) {
    var f = e.target.closest("[data-zoom]"); if (!f) return;
    var img = f.querySelector("img"); var cap = f.querySelector("figcaption .lang-" + lang) || f.querySelector("figcaption ." + lang);
    openLightbox(img, cap ? cap.textContent : ""); e.stopPropagation();
  });

  /* ---------- input ---------- */
  function toggleNotes() { root.classList.toggle("notes-on"); fit(); }
  function toggleFull() {
    if (!document.fullscreenElement) { if (root.requestFullscreen) root.requestFullscreen().catch(function () {}); }
    else if (document.exitFullscreen) document.exitFullscreen();
  }
  function toggleHelp(force) {
    var h = document.getElementById("help"); var open = typeof force === "boolean" ? force : !h.classList.contains("open");
    h.classList.toggle("open", open);
  }
  function toggleReduced() { reduced = !reduced; root.classList.toggle("reduced", reduced); safeSet("ts-pres-reduced", reduced ? "1" : "0"); for (var i = 0; i < N; i++) call(i, "motion", reduced); }
  var typed = "";
  document.addEventListener("keydown", function (e) {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    var k = e.key;
    if (document.getElementById("help").classList.contains("open")) { if (k === "Escape" || k === "?") { toggleHelp(false); e.preventDefault(); } return; }
    if (document.getElementById("lightbox").classList.contains("open")) { if (k === "Escape") document.getElementById("lightbox").classList.remove("open"); return; }
    if (overviewOpen()) { if (k === "Escape" || k === "o" || k === "O") closeOverview(); return; }
    if (e.target && /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return;
    if (k === "Escape") { call(cur, "escape"); return; }
    if (/^[0-9]$/.test(k)) { typed += k; return; }
    if (k === "Enter" && typed) { var n = parseInt(typed, 10); typed = ""; if (n >= 1 && n <= N) go(n - 1); e.preventDefault(); return; }
    typed = "";
    if (k === "ArrowRight" || k === "PageDown" || k === " " || k === "Spacebar" || k === "ArrowDown") { next(); e.preventDefault(); }
    else if (k === "ArrowLeft" || k === "PageUp" || k === "ArrowUp" || k === "Backspace") { prev(); e.preventDefault(); }
    else if (k === "Home") { go(0); e.preventDefault(); }
    else if (k === "End") { go(N - 1); e.preventDefault(); }
    else if (k === "l" || k === "L") setLang(lang === "ar" ? "en" : "ar");
    else if (k === "n" || k === "N") toggleNotes();
    else if (k === "f" || k === "F") toggleFull();
    else if (k === "p" || k === "P") openPresenter();
    else if (k === "o" || k === "O") openOverview();
    else if (k === "m" || k === "M") toggleReduced();
    else if (k === "?") toggleHelp(true);
    else if (k === "t" || k === "T") { if (isPresenter) t0 = Date.now(); }
  });
  // keep focus off buttons so Space always means "next" (buttons are still keyboard-reachable with Tab)
  document.addEventListener("mouseup", function (e) { var b = e.target.closest("button"); if (b) b.blur(); });
  var NONAV = "a,button,input,select,textarea,.ix,[data-zoom],.modal";
  document.getElementById("viewport").addEventListener("click", function (e) {
    if (e.target.closest(NONAV)) return;
    var sel = window.getSelection && String(window.getSelection()); if (sel) return;
    var r = this.getBoundingClientRect(), x = e.clientX - r.left;
    var back = lang === "ar" ? x > r.width * 2 / 3 : x < r.width / 3;
    if (back) prev(); else next();
  });
  var tx = null, ty = null;
  document.addEventListener("touchstart", function (e) {
    if (e.touches.length === 1 && !e.target.closest(".ix")) { tx = e.touches[0].clientX; ty = e.touches[0].clientY; } else tx = null;
  }, { passive: true });
  document.addEventListener("touchend", function (e) {
    if (tx === null) return;
    var dx = e.changedTouches[0].clientX - tx, dy = e.changedTouches[0].clientY - ty; tx = null;
    if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy)) { var fwd = dx < 0; if (lang === "ar") fwd = !fwd; if (fwd) next(); else prev(); }
  });
  document.getElementById("bLang").addEventListener("click", function () { setLang(lang === "ar" ? "en" : "ar"); });
  document.getElementById("bNotes").addEventListener("click", toggleNotes);
  document.getElementById("bPres").addEventListener("click", openPresenter);
  document.getElementById("bFull").addEventListener("click", toggleFull);
  document.getElementById("bOver").addEventListener("click", openOverview);
  document.getElementById("bHelp").addEventListener("click", function () { toggleHelp(true); });
  document.getElementById("help").addEventListener("click", function (e) { if (e.target === this) toggleHelp(false); });
  window.addEventListener("hashchange", function () { var n = parseInt(location.hash.slice(1), 10); if (n >= 1 && n <= N && n - 1 !== cur) go(n - 1); });
  // hide the control bar when the mouse is idle
  var idleT = null; var hud = document.getElementById("hud");
  function wake() { hud.classList.remove("idle"); clearTimeout(idleT); idleT = setTimeout(function () { hud.classList.add("idle"); }, 2600); }
  document.addEventListener("mousemove", wake); wake();

  /* ---------- presenter clock ---------- */
  var t0 = Date.now();
  if (isPresenter) {
    root.classList.add("presenter");
    setInterval(function () {
      var s = Math.floor((Date.now() - t0) / 1000);
      document.getElementById("pclock").textContent = String(Math.floor(s / 60)).padStart(2, "0") + ":" + String(s % 60).padStart(2, "0");
    }, 1000);
    document.getElementById("pside").addEventListener("click", function (e) {
      var b = e.target.closest("button"); if (!b) return; var a = b.getAttribute("data-act");
      if (a === "prev") prev(); else if (a === "next") next(); else if (a === "lang") setLang(lang === "ar" ? "en" : "ar"); else if (a === "reset") t0 = Date.now();
    });
  }

  /* ---------- tooltip helper (stage coordinates) ---------- */
  var tipEl = document.getElementById("tip");
  function tip(html, ev) {
    if (!html) { tipEl.classList.remove("on"); return; }
    var r = stage.getBoundingClientRect(); var s = r.width / 1600;
    var x = (ev.clientX - r.left) / s, y = (ev.clientY - r.top) / s;
    tipEl.innerHTML = html; tipEl.classList.add("on");
    var w = tipEl.offsetWidth, h = tipEl.offsetHeight;
    tipEl.style.left = Math.min(1600 - w - 10, Math.max(10, x + 16)) + "px";
    tipEl.style.top = Math.max(10, y - h - 14) + "px";
  }

  /* ---------- print / PDF: every slide, final state ---------- */
  function enterPrint() {
    root.classList.add("print");
    // a slide with tabs prints one page per tab: later panes move (with their ids) into copies of the slide
    slides.forEach(function (s, i) {
      var t = tabsOf(i); if (!t.panes.length) return;
      var after = s;
      t.panes.forEach(function (p, k) {
        p.classList.toggle("on", k === 0);
        if (k === 0) return;
        var page = s.cloneNode(false); page.removeAttribute("id"); page.classList.add("print-tab");
        var hd = s.querySelector(".sh"), body = s.querySelector(".panes"), ft = s.querySelector(".sf");
        if (hd) { var h2 = hd.cloneNode(true); h2.querySelectorAll("[id]").forEach(function (e) { e.removeAttribute("id"); }); page.appendChild(h2); }
        var nb = body.cloneNode(false); nb.removeAttribute("id"); page.appendChild(nb); p.classList.add("on"); nb.appendChild(p);
        if (ft) page.appendChild(ft.cloneNode(true));
        page.querySelectorAll(".tabs [data-tab]").forEach(function (b, j) { b.classList.toggle("on", j === k); });
        after.parentNode.insertBefore(page, after.nextSibling); after = page;
      });
      s.querySelectorAll(".tabs [data-tab]").forEach(function (b, j) { b.classList.toggle("on", j === 0); });
    });
    slides.forEach(function (s, i) {
      s.classList.add("active"); s.removeAttribute("aria-hidden");
      s.querySelectorAll(".frag").forEach(function (f) { f.classList.add("vis"); });
      countUps(s); call(i, "print");
    });
    document.querySelectorAll(".print-tab").forEach(function (pg) { pg.classList.add("active"); pg.querySelectorAll(".frag").forEach(function (f) { f.classList.add("vis"); }); countUps(pg); });
  }
  window.addEventListener("beforeprint", function () { if (!isPrint) { isPrint = true; enterPrint(); renderLive(); } });
  window.addEventListener("afterprint", function () { if (!params.has("print")) location.reload(); });

  /* shrink code blocks until every verbatim line fits (never wrap or cut code) */
  function fitCode() {
    document.querySelectorAll("#stage .code pre").forEach(function (pre) {
      pre.style.fontSize = "";
      var size = parseFloat(getComputedStyle(pre).fontSize);
      while ((pre.scrollWidth > pre.clientWidth + 1 || pre.scrollHeight > pre.clientHeight + 1) && size > 10) { size -= 0.5; pre.style.fontSize = size + "px"; }
    });
  }

  function start() {
    fitCode(); if (document.fonts && document.fonts.ready) document.fonts.ready.then(fitCode);
    if (params.has("notes")) root.classList.add("notes-on");
    setLang(lang, true);
    if (isPrint) { enterPrint(); renderLive(); root.classList.remove("init"); return; }
    var s0 = parseInt(location.hash.slice(1), 10);
    cur = s0 >= 1 && s0 <= N ? s0 - 1 : 0;
    slides[cur].classList.remove("active");
    go(cur, true);
    fit();
    if (isPresenter) send({ type: "hello" });
    requestAnimationFrame(function () { requestAnimationFrame(function () { root.classList.remove("init"); }); });
  }

  return {
    on: on, L: L, esc: esc, tip: tip, start: start, go: go, next: next,
    get lang() { return lang; }, get cur() { return cur; }, get reduced() { return reduced; }, get print() { return isPrint; },
    slides: slides, indexOf: function (id) { return slides.indexOf(slideOf(id)); },
    isActive: function (id) { var s = slideOf(id), e = document.getElementById(id), p = e && (e.classList.contains("pane") ? e : e.closest(".pane")); return !!s && slides[cur] === s && (!p || p.classList.contains("on")); },
    showTab: function (id) { var e = document.getElementById(id), p = e && (e.classList.contains("pane") ? e : e.closest(".pane")); if (!p) return; var i = slides.indexOf(slideOf(id)), k = tabsOf(i).panes.indexOf(p); if (k >= 0) setTab(i, k); }
  };
})();
