/* Interactive demos and animated figures. All simulations run on the TS engine port (engine.js). */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";
  var COL = { G: "#12A150", Y: "#F0A500", R: "#E5484D", off: "#D3D8E2" };
  var COLT = { G: "#0E7F3F", Y: "#9A6900", R: "#C8323A" };   // the same colours, dark enough for text on white
  var HEAD = { N: [0, 1], S: [0, -1], E: [-1, 0], W: [1, 0] };      // heading of a vehicle waiting at light <side>
  var VEC = { N: [0, -1], E: [1, 0], S: [0, 1], W: [-1, 0] };
  function L(en, ar) { return Deck.L(en, ar); }
  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function S(tag, attrs, parent, text) {
    var e = document.createElementNS(NS, tag);
    if (attrs) for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    if (parent) parent.appendChild(e); return e;
  }
  function H(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html !== undefined) e.innerHTML = html; return e; }
  var fmt = TS.fmt;
  function stateName(s) { return s === "G" ? L("Green", "أخضر") : s === "Y" ? L("Yellow", "أصفر") : L("Red", "أحمر"); }
  function sideName(s) { return { N: L("North", "الشمال"), E: L("East", "الشرق"), S: L("South", "الجنوب"), W: L("West", "الغرب") }[s]; }
  function codeHL(cls, map) {   // map: {line: "hl"|"hl2"|...}
    var fig = $("figure.code." + cls); if (!fig) return;
    $$(".L", fig).forEach(function (l) {
      l.classList.remove("hl", "hl2", "hl3", "hl4");
      var n = l.getAttribute("data-l"); if (map && map[n]) l.classList.add(map[n]);
    });
    fig.classList.toggle("dimrest", !!map && Object.keys(map).length > 0);
  }
  function lines(arr, c) { var m = {}; arr.forEach(function (n) { m[n] = c || "hl"; }); return m; }
  function setPlay(btn, on) {
    if (!btn) return;
    btn.classList.toggle("on", on);
    btn.querySelector("use").setAttribute("href", on ? "#i-pause" : "#i-play");
    var en = btn.querySelector(".en"), ar = btn.querySelector(".ar");
    if (en && en.getAttribute("data-t") === null) { en.setAttribute("data-t", en.textContent); ar.setAttribute("data-t", ar.textContent); }
    if (en) { en.textContent = on ? "Pause" : en.getAttribute("data-t"); ar.textContent = on ? "إيقاف" : ar.getAttribute("data-t"); }
  }
  function onClick(root, attr, fn) {
    root.addEventListener("click", function (e) { var b = e.target.closest("[" + attr + "]"); if (b && root.contains(b)) fn(b.getAttribute(attr), b, e); });
  }

  /* ================================================================
     Vehicle sprite + grid view (used by the queue and tick demos)
     ================================================================ */
  function carSprite(parent, v, w, h, big) {
    var g = S("g", { "class": "veh" }, parent);
    var rot = S("g", { "class": "rot" }, g);
    rot.style.transition = "transform .6s cubic-bezier(.65,0,.35,1)";
    if (v.priority) {
      S("rect", { x: -w / 2, y: -h / 2, width: w, height: h, rx: h * 0.3, fill: "#FFFFFF", stroke: "#E5484D", "stroke-width": 1.5 }, rot);
      S("path", { d: "M-2 " + (-h * 0.28) + "v" + (h * 0.56) + "M" + (-h * 0.28 - 2) + " 0h" + (h * 0.56), stroke: "#E5484D", "stroke-width": big ? 3 : 2 }, rot);
      var bar = S("rect", { x: w * 0.12, y: -h / 2 + 1, width: w * 0.16, height: h - 2, rx: 2, fill: "#2442FF" }, rot);
      if (!Deck.reduced) bar.animate([{ fill: "#2442FF" }, { fill: "#E5484D" }], { duration: 500, iterations: Infinity, direction: "alternate" });
    } else {
      var hue = v.hue || "#2442FF";
      S("rect", { x: -w / 2, y: -h / 2, width: w, height: h, rx: h * 0.3, fill: hue }, rot);
      S("rect", { x: w * 0.12, y: -h / 2 + 2, width: w * 0.2, height: h - 4, rx: 2, fill: "rgba(255,255,255,.55)" }, rot);
      S("rect", { x: -w / 2 + 2, y: -h / 2 + 2, width: w * 0.16, height: h - 4, rx: 2, fill: "rgba(0,0,0,.25)" }, rot);
    }
    S("circle", { cx: w / 2 - 1, cy: -h / 2 + 3, r: big ? 2.2 : 1.4, fill: "#FFF6C8" }, rot);
    S("circle", { cx: w / 2 - 1, cy: h / 2 - 3, r: big ? 2.2 : 1.4, fill: "#FFF6C8" }, rot);
    var t = S("text", { x: 0, y: -h / 2 - (big ? 8 : 5), "text-anchor": "middle", "font-size": big ? 15 : 11, "font-weight": 700, fill: v.priority ? "#C8323A" : "#232A42", "class": "svgmono" }, g, v.name);
    t.style.fontFamily = "var(--mono)";
    return { g: g, rot: rot };
  }
  var HUES = ["#2442FF", "#7D8DFF", "#232A42", "#12A150", "#FF6A1A", "#FF6A1A", "#2442FF", "#F0A500"];

  function GridView(svg, city, o) {
    this.svg = svg; this.city = city; this.o = o; this.sprites = {}; this.lightEls = []; this.closedEls = [];
    svg.innerHTML = "";
    this.lStreets = S("g", {}, svg); this.lNodes = S("g", {}, svg); this.lVeh = S("g", {}, svg); this.lTop = S("g", {}, svg);
    this.draw();
  }
  GridView.prototype.node = function (p) { var o = this.o; return [o.ox + p[0] * o.sx, o.oy + p[1] * o.sy]; };
  GridView.prototype.draw = function () {
    var self = this, o = this.o, city = this.city;
    // roads (one band per neighbour pair) and the two one-way lanes
    city.streetList.forEach(function (st) {
      var a = self.node(st.start), b = self.node(st.end);
      if (st.start[0] + st.start[1] * 100 < st.end[0] + st.end[1] * 100) {
        S("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], stroke: "#DCE0E8", "stroke-width": o.lane * 2 + 12, "stroke-linecap": "round" }, self.lStreets);
        S("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], stroke: "rgba(255,255,255,.95)", "stroke-width": 1.2, "stroke-dasharray": "8 8" }, self.lStreets);
      }
    });
    city.crossList.forEach(function (c) {
      var p = self.node(c.position), R = o.R;
      S("rect", { x: p[0] - R, y: p[1] - R, width: 2 * R, height: 2 * R, rx: R * 0.35, fill: "#FFFFFF", stroke: "rgba(11,16,32,.16)" }, self.lNodes);
      S("text", { x: p[0], y: p[1] + R + (o.big ? 34 : 16), "text-anchor": "middle", "font-size": o.big ? 16 : 11, fill: "#5A6275", "font-family": "'IBM Plex Mono', Consolas, monospace" }, self.lNodes, fmt(c.position));
      TS.SIDES.forEach(function (s) {
        if (o.heads && o.heads.indexOf(s) < 0) {
          var d = VEC[s], q = [p[0] + d[0] * (R - 6), p[1] + d[1] * (R - 6)];
          var dot = S("circle", { cx: q[0], cy: q[1], r: o.big ? 4 : 3.2, fill: COL.off }, self.lNodes);
          self.lightEls.push({ c: c, s: s, el: dot, kind: "dot" });
        } else if (o.heads) {
          // a full 3-lamp head on the approach (used for the West light in the queue demo)
          var hx = p[0] - R - 64, hy = p[1] - R - 56;
          S("rect", { x: hx, y: hy, width: 80, height: 30, rx: 9, fill: "#FFFFFF", stroke: "rgba(11,16,32,.16)" }, self.lNodes);
          var lamps = ["R", "Y", "G"].map(function (k, i) { return S("circle", { cx: hx + 15 + i * 25, cy: hy + 15, r: 9, fill: COL.off }, self.lNodes); });
          S("line", { x1: hx + 40, y1: hy + 30, x2: hx + 40, y2: p[1] - R + 2, stroke: "rgba(11,16,32,.22)", "stroke-width": 2 }, self.lNodes);
          S("text", { x: hx + 40, y: hy - 8, "text-anchor": "middle", "font-size": 13, fill: "#5A6275" }, self.lNodes, "W");
          self.lightEls.push({ c: c, s: s, lamps: lamps, kind: "head" });
        } else {
          var d2 = VEC[s], q2 = [p[0] + d2[0] * (R - 5), p[1] + d2[1] * (R - 5)];
          var dot2 = S("circle", { cx: q2[0], cy: q2[1], r: 3.4, fill: COL.off }, self.lNodes);
          self.lightEls.push({ c: c, s: s, el: dot2, kind: "dot" });
        }
      });
    });
    this.updateLights();
  };
  GridView.prototype.updateLights = function () {
    this.lightEls.forEach(function (l) {
      var st = l.c.lights[l.s].state;
      if (l.kind === "dot") { l.el.setAttribute("fill", COL[st]); l.el.style.filter = "drop-shadow(0 0 4px " + COL[st] + ")"; }
      else l.lamps.forEach(function (lamp, i) {
        var on = ["R", "Y", "G"][i] === st; lamp.setAttribute("fill", on ? COL[st] : COL.off);
        lamp.style.filter = on ? "drop-shadow(0 0 8px " + COL[st] + ")" : "none";
      });
    });
  };
  GridView.prototype.updateClosed = function () {
    var self = this; this.closedEls.forEach(function (e) { e.remove(); }); this.closedEls = [];
    this.city.streetList.forEach(function (st) {
      if (!st.closed || !(st.start[0] + st.start[1] * 100 < st.end[0] + st.end[1] * 100)) return;
      var a = self.node(st.start), b = self.node(st.end), m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
      var g = S("g", {}, self.lTop); self.closedEls.push(g);
      S("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], stroke: "rgba(229,72,77,.35)", "stroke-width": self.o.lane * 2 + 12, "stroke-dasharray": "14 10" }, g);
      var sz = self.o.big ? 1 : 0.6;
      [-1, 0, 1].forEach(function (k) {
        var x = m[0] + k * 34 * sz, y = m[1];
        S("path", { d: "M" + (x - 9 * sz) + " " + (y + 12 * sz) + "L" + x + " " + (y - 14 * sz) + "L" + (x + 9 * sz) + " " + (y + 12 * sz) + "Z", fill: "#FF6A1A", stroke: "#fff", "stroke-width": 1 }, g);
      });
      if (self.o.big) S("text", { x: m[0], y: m[1] + 40, "text-anchor": "middle", "font-size": 14, "font-weight": 700, fill: "#C8323A" }, g, L("roadworks — closed", "أعمال طرق — مغلق"));
    });
  };
  GridView.prototype.posOf = function (v) {
    var o = this.o, city = this.city;
    if (v.street) {
      var st = v.street, a = this.node(st.start), b = this.node(st.end);
      var h = TS.directionTowards(st.start, st.end), d = VEC[h], rt = [-d[1], d[0]];
      var m = st.minutesLeftFor(v), tt = st.travelTime;
      var q = 0.15 + 0.7 * (tt - m + 0.5) / (tt + 0.5);
      var A = [a[0] + d[0] * o.R, a[1] + d[1] * o.R], B = [b[0] - d[0] * o.R, b[1] - d[1] * o.R];
      // vehicles on the same street are spread a little so they do not overlap
      var idx = 0; for (var i = 0; i < st.items.length; i++) if (st.items[i].vehicle === v) idx = i;
      q -= idx * 0.07;
      return { x: A[0] + (B[0] - A[0]) * q + rt[0] * o.lane, y: A[1] + (B[1] - A[1]) * q + rt[1] * o.lane, a: Math.atan2(d[1], d[0]) * 180 / Math.PI };
    }
    if (v.arrived) {
      var p0 = this.node(v.destination); return { x: p0[0], y: p0[1] + o.R + (o.big ? 60 : 30), a: 0, arrived: true };
    }
    // waiting: find the light and index
    var pos = v.currentPosition(), c = city.getCrossroad(pos);
    for (var k = 0; k < 4; k++) {
      var s = TS.SIDES[k], qi = c.lights[s].queue.indexOf(v);
      if (qi >= 0) {
        var p = this.node(pos), hd = HEAD[s], r2 = [-hd[1], hd[0]];
        var dist = o.R + o.gap * (qi + 0.6);
        return { x: p[0] - hd[0] * dist + r2[0] * o.lane, y: p[1] - hd[1] * dist + r2[1] * o.lane, a: Math.atan2(hd[1], hd[0]) * 180 / Math.PI, q: qi };
      }
    }
    var pp = this.node(pos); return { x: pp[0], y: pp[1], a: 0 };
  };
  GridView.prototype.update = function () {
    var self = this, o = this.o;
    this.city.vehicleList.forEach(function (v) {
      var sp = self.sprites[v.name];
      if (!sp) {
        if (v.arrived) return;
        sp = self.sprites[v.name] = carSprite(self.lVeh, v, o.car[0], o.car[1], o.big);
        var p0 = self.posOf(v); sp.g.style.transition = "none"; sp.g.style.opacity = "0";
        sp.g.style.transform = "translate(" + (p0.x - (o.big ? 60 : 30) * HEAD.W[0]) + "px," + p0.y + "px)";
        sp.rot.style.transform = "rotate(" + p0.a + "deg)"; sp.a = p0.a;
        void sp.g.getBoundingClientRect(); sp.g.style.transition = "";
      }
      var p = self.posOf(v);
      if (p.arrived) {
        if (!sp.done) {
          sp.done = true; sp.g.style.transform = "translate(" + p.x + "px," + p.y + "px)"; sp.g.style.opacity = "0";
          var ok = S("text", { x: p.x, y: p.y, "text-anchor": "middle", "font-size": o.big ? 16 : 11, "font-weight": 800, fill: "#0E7F3F" }, self.lTop, "✓ " + v.name);
          ok.animate([{ opacity: 0, transform: "translateY(0)" }, { opacity: 1, offset: 0.2 }, { opacity: 0, transform: "translateY(-30px)" }], { duration: 1800, easing: "ease-out" }).onfinish = function () { ok.remove(); };
          setTimeout(function () { sp.g.remove(); }, 900);
        }
        return;
      }
      sp.g.style.opacity = "1";
      sp.g.style.transform = "translate(" + p.x + "px," + p.y + "px)";
      var a = p.a; while (a - sp.a > 180) a -= 360; while (a - sp.a < -180) a += 360; sp.a = a;
      sp.rot.style.transform = "rotate(" + a + "deg)";
    });
    this.updateLights(); this.updateClosed();
  };
  GridView.prototype.reset = function (city) {
    this.city = city; this.sprites = {}; this.lightEls = []; this.closedEls = [];
    this.svg.innerHTML = ""; this.lStreets = S("g", {}, this.svg); this.lNodes = S("g", {}, this.svg); this.lVeh = S("g", {}, this.svg); this.lTop = S("g", {}, this.svg);
    this.draw();
  };

  /* ================================================================
     Living city canvas (title + closing slides): the engine running live
     ================================================================ */
  function CityCanvas(canvas, slideId) {
    var ctx = canvas.getContext("2d"), W = canvas.width, H = canvas.height;
    var g = (canvas.getAttribute("data-grid") || "15x8").split("x").map(Number), gw = g[0], gh = g[1];
    var mx = 70, my = 60, sx = (W - 2 * mx) / (gw - 1), sy = (H - 2 * my) / (gh - 1);
    var city, seq = 0, lastTick = 0, interval = 800, raf = 0, drawn = {};
    function P(p) { return [mx + p[0] * sx, my + p[1] * sy]; }
    var bg = document.createElement("canvas"); bg.width = W; bg.height = H;
    (function () {
      var b = bg.getContext("2d");
      b.strokeStyle = "rgba(11,16,32,.075)"; b.lineWidth = 14; b.lineCap = "round";
      for (var y = 0; y < gh; y++) { b.beginPath(); b.moveTo(P([0, y])[0], P([0, y])[1]); b.lineTo(P([gw - 1, y])[0], P([gw - 1, y])[1]); b.stroke(); }
      for (var x = 0; x < gw; x++) { b.beginPath(); b.moveTo(P([x, 0])[0], P([x, 0])[1]); b.lineTo(P([x, gh - 1])[0], P([x, gh - 1])[1]); b.stroke(); }
      b.fillStyle = "rgba(11,16,32,.07)";
      for (var j = 0; j < gh; j++) for (var i = 0; i < gw; i++) { var p = P([i, j]); b.fillRect(p[0] - 9, p[1] - 9, 18, 18); }
    })();
    function rnd(n) { return Math.floor(Math.random() * n); }
    function spawn() {
      var a = [rnd(gw), rnd(gh)], b = [rnd(gw), rnd(gh)];
      if (a[0] === b[0] && a[1] === b[1]) return;
      try { var v = city.addVehicle("v" + (seq++), a, b, Math.random() < 0.07); v.hue = Math.random() < 0.5 ? "c" : "b"; } catch (e) {}
    }
    function reset() { city = new TS.City(gw, gh); drawn = {}; seq = 0; for (var i = 0; i < 90; i++) spawn(); }
    function step() {
      var act = city.activeVehicles().length;
      for (var i = act; i < 95; i++) spawn();
      city.tick();
      if (city.vehicleList.length > 900) {   // the register only grows (audit A1): start a fresh city
        var keep = city; reset(); keep = null;
      }
    }
    function target(v, f) {
      if (v.street) {
        var st = v.street, a = P(st.start), b = P(st.end), m = st.minutesLeftFor(v), tt = st.travelTime;
        var q = Math.min(1, (tt - m + f) / tt); var d = VEC[TS.directionTowards(st.start, st.end)];
        var ox = -d[1] * 5, oy = d[0] * 5;
        return [a[0] + (b[0] - a[0]) * q + ox, a[1] + (b[1] - a[1]) * q + oy];
      }
      var pos = v.currentPosition(), c = city.getCrossroad(pos), p = P(pos);
      for (var k = 0; k < 4; k++) {
        var s = TS.SIDES[k], qi = c.lights[s].queue.indexOf(v);
        if (qi >= 0) { var hd = HEAD[s], dist = 13 + qi * 7; return [p[0] - hd[0] * dist - hd[1] * 5, p[1] - hd[1] * dist + hd[0] * 5]; }
      }
      return p;
    }
    function frame(t) {
      if (!lastTick) lastTick = t;
      var f = (t - lastTick) / interval;
      if (f >= 1) { step(); lastTick = t; f = 0; }
      draw(f);
      raf = requestAnimationFrame(frame);
    }
    function draw(f) {
      ctx.clearRect(0, 0, W, H); ctx.drawImage(bg, 0, 0);
      // lights
      for (var i = 0; i < city.crossList.length; i++) {
        var c = city.crossList[i], p = P(c.position);
        var ns = c.lights.N.state, ew = c.lights.E.state;
        ctx.fillStyle = COL[ns]; ctx.globalAlpha = .75;
        ctx.fillRect(p[0] - 2, p[1] - 12, 4, 4); ctx.fillRect(p[0] - 2, p[1] + 8, 4, 4);
        ctx.fillStyle = COL[ew];
        ctx.fillRect(p[0] - 12, p[1] - 2, 4, 4); ctx.fillRect(p[0] + 8, p[1] - 2, 4, 4);
      }
      ctx.globalAlpha = 1;
      var seen = {};
      for (var k = 0; k < city.vehicleList.length; k++) {
        var v = city.vehicleList[k]; if (v.arrived) continue;
        seen[v.name] = 1;
        var tg = target(v, f), d = drawn[v.name];
        if (!d) d = drawn[v.name] = { x: tg[0], y: tg[1], tr: [] };
        d.x += (tg[0] - d.x) * 0.22; d.y += (tg[1] - d.y) * 0.22;
        d.tr.push(d.x, d.y); if (d.tr.length > 28) d.tr.splice(0, 2);
        var col = v.priority ? (Math.floor(performance.now() / 220) % 2 ? "229,72,77" : "36,66,255") : (v.hue === "c" ? "255,106,26" : "36,66,255");
        if (d.tr.length > 4) {
          ctx.lineWidth = 2.4; ctx.lineCap = "round";
          for (var s = 2; s < d.tr.length; s += 2) {
            ctx.strokeStyle = "rgba(" + col + "," + (s / d.tr.length * 0.55) + ")";
            ctx.beginPath(); ctx.moveTo(d.tr[s - 2], d.tr[s - 1]); ctx.lineTo(d.tr[s], d.tr[s + 1]); ctx.stroke();
          }
        }
        ctx.fillStyle = "rgba(" + col + ",.18)"; ctx.beginPath(); ctx.arc(d.x, d.y, 7, 0, 6.283); ctx.fill();
        ctx.fillStyle = "rgba(" + col + ",1)"; ctx.beginPath(); ctx.arc(d.x, d.y, 2.6, 0, 6.283); ctx.fill();
      }
      ctx.globalCompositeOperation = "source-over";
      for (var n in drawn) if (!seen[n]) delete drawn[n];
    }
    function startLoop() { if (raf || Deck.reduced || Deck.print) { draw(0.5); return; } lastTick = 0; raf = requestAnimationFrame(frame); }
    function stopLoop() { cancelAnimationFrame(raf); raf = 0; }
    reset(); for (var i = 0; i < 6; i++) step(); for (var w = 0; w < 10; w++) draw(0.5);
    return { start: startLoop, stop: stopLoop, still: function () { stopLoop(); for (var i = 0; i < 4; i++) step(); for (var w = 0; w < 12; w++) draw(0.5); } };
  }
  $$("canvas.citycanvas").forEach(function (cv) {
    var sl = cv.closest(".slide"), cc = CityCanvas(cv, sl.id);
    Deck.on(sl.id, { enter: cc.start, leave: cc.stop, print: cc.still, motion: function (r) { if (r) cc.stop(); else if (Deck.isActive(sl.id)) cc.start(); } });
  });

  /* ================================================================
     Slide 4 — city model explorer
     ================================================================ */
  (function () {
    var svg = $("#citySvg"); if (!svg) return;
    var W = 4, Hh = 3, ox = 110, sx = 175, oy = 70, sy = 135, sel = [1, 1];
    function P(x, y) { return [ox + x * sx, oy + y * sy]; }
    var defs = S("defs", {}, svg);
    var mk = S("marker", { id: "cmArrow", viewBox: "0 0 10 10", refX: 8, refY: 5, markerWidth: 5, markerHeight: 5, orient: "auto" }, defs);
    S("path", { d: "M0,0 L10,5 L0,10 z", fill: "#2442FF" }, mk);
    var lanes = S("g", {}, svg), nodes = S("g", {}, svg), laneEls = [];
    for (var y = 0; y < Hh; y++) for (var x = 0; x < W; x++) {
      [[1, 0], [0, 1]].forEach(function (d) {
        var x2 = x + d[0], y2 = y + d[1]; if (x2 >= W || y2 >= Hh) return;
        var a = P(x, y), b = P(x2, y2), off = 7, R = 26;
        S("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], stroke: "#DCE0E8", "stroke-width": 30, "stroke-linecap": "round" }, lanes);
        // street a→b on its right-hand lane, and b→a on the other lane
        var l1 = S("line", { x1: a[0] + d[0] * R + (d[0] ? 0 : -off), y1: a[1] + d[1] * R + (d[0] ? off : 0), x2: b[0] - d[0] * R + (d[0] ? 0 : -off), y2: b[1] - d[1] * R + (d[0] ? off : 0), stroke: "#2442FF", "stroke-width": 2.4, "marker-end": "url(#cmArrow)", "class": "flowdash" }, lanes);
        var l2 = S("line", { x1: b[0] - d[0] * R + (d[0] ? 0 : off), y1: b[1] - d[1] * R + (d[0] ? -off : 0), x2: a[0] + d[0] * R + (d[0] ? 0 : off), y2: a[1] + d[1] * R + (d[0] ? -off : 0), stroke: "#2442FF", "stroke-width": 2.4, "marker-end": "url(#cmArrow)", "class": "flowdash" }, lanes);
        laneEls.push({ from: [x, y], to: [x2, y2], el: l1 }, { from: [x2, y2], to: [x, y], el: l2 });
      });
    }
    var nodeEls = [];
    for (var j = 0; j < Hh; j++) for (var i = 0; i < W; i++) (function (i, j) {
      var p = P(i, j), g = S("g", { "class": "cr", tabindex: 0 }, nodes);
      S("rect", { x: p[0] - 24, y: p[1] - 24, width: 48, height: 48, rx: 12, fill: "#FFFFFF", stroke: "rgba(11,16,32,.16)", "stroke-width": 1.5 }, g);
      [["N", 0, -16, "#12A150"], ["S", 0, 16, "#12A150"], ["E", 16, 0, "#E5484D"], ["W", -16, 0, "#E5484D"]].forEach(function (l) { S("circle", { cx: p[0] + l[1], cy: p[1] + l[2], r: 4, fill: l[3] }, g); });
      S("text", { x: p[0], y: p[1] + 44, "text-anchor": "middle", "font-size": 14, fill: "#5A6275", "font-family": "'IBM Plex Mono', Consolas, monospace" }, g, "(" + i + "," + j + ")");
      g.addEventListener("click", function () { sel = [i, j]; render(); });
      nodeEls.push({ p: [i, j], g: g });
    })(i, j);
    S("path", { d: "M40 18 H120", stroke: "#0B1020", "stroke-width": 2, "marker-end": "url(#cmArrow)" }, svg);
    S("text", { x: 126, y: 23, "font-size": 14, fill: "#0B1020", "font-weight": 700 }, svg, "x → East");
    S("path", { d: "M22 40 V120", stroke: "#0B1020", "stroke-width": 2, "marker-end": "url(#cmArrow)" }, svg);
    S("text", { x: 8, y: 140, "font-size": 14, fill: "#0B1020", "font-weight": 700 }, svg, "y ↓");
    var info = $("#cityInfo");
    function render() {
      nodeEls.forEach(function (n) { n.g.classList.toggle("sel", n.p[0] === sel[0] && n.p[1] === sel[1]); });
      var out = [];
      laneEls.forEach(function (l) {
        var mine = l.from[0] === sel[0] && l.from[1] === sel[1];
        l.el.setAttribute("stroke", mine ? "#7D8DFF" : "#C3C9D6"); l.el.setAttribute("stroke-width", mine ? 3.4 : 2);
        if (mine) out.push(TS.directionTowards(l.from, l.to));
      });
      var order = TS.SIDES.filter(function (s) { return out.indexOf(s) >= 0; });
      var missing = TS.SIDES.filter(function (s) { return out.indexOf(s) < 0; });
      info.innerHTML = "<b class='ltr'>" + L("Crossroad ", "التقاطع ") + "(" + sel[0] + "," + sel[1] + ")</b> · " +
        L("4 lights (N, E, S, W), each with its own queue · ", "4 إشارات (ش، ق، ج، غ) لكل منها طابور · ") +
        "<b class='c-cyan'>" + order.length + "</b> " + L("outgoing streets: ", "شوارع خارجة: ") + order.map(sideName).join(L(", ", "، ")) +
        (missing.length ? "<br><span class='mute'>" + L("No street towards ", "لا شارع نحو ") + missing.map(sideName).join(L(", ", "، ")) + L(" — edge of the city.", " — طرف المدينة.") + "</span>" : "<br><span class='mute'>" + L("An inner crossroad: streets on all four sides.", "تقاطع داخلي: شوارع في الجهات الأربع.") + "</span>");
    }
    render();
    Deck.on("s-city", { lang: render });
  })();

  /* ================================================================
     Slide 5 — interactive class diagram
     ================================================================ */
  (function () {
    var box = $("#uml"); if (!box) return;
    var CLS = [
      { id: "Side", kind: "enum", x: 6, y: 6, w: 200, hd: "rgba(35,42,66,.10)", f: ["NORTH · EAST · SOUTH · WEST"], m: [], file: "side.py", lines: 64,
        en: "The four sides of a crossroad and the four driving directions; helpers such as direction_towards() (x first, then y).", ar: "الجهات الأربع للتقاطع واتجاهات القيادة الأربعة، مع دوال مساعدة مثل direction_towards() (x أولاً ثم y)." },
      { id: "LightState", kind: "enum", x: 6, y: 94, w: 200, hd: "rgba(35,42,66,.10)", f: ["GREEN · YELLOW · RED"], m: [], file: "traffic_light.py", lines: 79,
        en: "The three colours. NEXT_STATE maps Green → Yellow → Red → Green.", ar: "الألوان الثلاثة. القاموس NEXT_STATE يربط أخضر ← أصفر ← أحمر ← أخضر." },
      { id: "City", x: 330, y: 0, w: 300, hd: "rgba(36,66,255,.32)", f: ["width, height, minute", "crossroads: {(x,y): Crossroad}", "streets: {(a,b): Street}", "vehicles: {name: Vehicle}"], m: ["add_vehicle()  plan_route()", "set_roadworks()  set_street()", "replan_all_routes()  tick()"], file: "city.py", lines: 264,
        en: "The root object. Builds the grid, owns every crossroad and one-way street, keeps the register of all vehicles and runs tick() — one simulated minute.", ar: "الكائن الجذر. يبني الشبكة، ويملك كل تقاطع وشارع باتجاه واحد، ويحفظ سجل كل المركبات، وينفّذ tick() — دقيقة محاكاة واحدة." },
      { id: "find_shortest_path", kind: "function", x: 676, y: 6, w: 290, hd: "rgba(125,141,255,.22)", f: ["(city, start, goal)", "→ (path, total_minutes)"], m: ["heapq · visited set · early exit"], file: "shortest_path.py", lines: 56,
        en: "Dijkstra with a binary heap. A plain function, separate from the model, so it can be tested on its own.", ar: "ديكسترا مع كومة ثنائية. دالة مستقلة عن النموذج، لذلك يمكن اختبارها وحدها." },
      { id: "Crossroad", x: 6, y: 212, w: 290, hd: "rgba(36,66,255,.22)", f: ["position", "lights: {Side: TrafficLight}", "streets_out: {Side: Street}"], m: ["tick()  release_vehicles()", "_choose_street()"], file: "crossroad.py", lines: 111,
        en: "Exactly four lights; releases vehicles from the front of each queue onto their next street. A priority vehicle may pass without a slot.", ar: "أربع إشارات بالضبط؛ يُطلق المركبات من مقدمة كل طابور إلى شارعها التالي. ويمكن لمركبة الأولوية العبور دون دور." },
      { id: "TrafficLight", x: 6, y: 420, w: 300, hd: "rgba(240,165,0,.20)", f: ["state: LightState", "flow_per_minute, queue_capacity", "minutes_in_state, queue: [Vehicle]"], m: ["tick()  release_limit()", "add_to_queue()"], file: "traffic_light.py", lines: 79,
        en: "A state machine with fixed durations (3/1/5). release_limit() hides the rule green = flow, yellow = flow // 2, red = 0.", ar: "آلة حالات بمدد ثابتة (3/1/5). الدالة release_limit() تُخفي القاعدة: الأخضر = التدفق، الأصفر = flow // 2، الأحمر = 0." },
      { id: "Street", x: 340, y: 290, w: 280, hd: "rgba(36,66,255,.22)", f: ["start, end, travel_time", "capacity, closed", "vehicles: [VehicleOnStreet]"], m: ["can_enter()  enter()", "advance()  first_finished_vehicle()"], file: "street.py", lines: 65,
        en: "A one-way road. Vehicles cannot overtake: only the front one can leave. closed only stops vehicles from entering.", ar: "طريق باتجاه واحد. لا تجاوز: الأمامية وحدها تغادر. والإغلاق يمنع الدخول فقط." },
      { id: "VehicleOnStreet", kind: "dataclass", x: 360, y: 520, w: 250, hd: "rgba(18,161,80,.2)", f: ["vehicle", "minutes_left"], m: [], file: "street.py", lines: 65,
        en: "A small dataclass: which vehicle, and how many minutes until it reaches the end of the street.", ar: "صنف بيانات صغير: أي مركبة، وكم دقيقة بقيت حتى تصل نهاية الشارع." },
      { id: "Vehicle", kind: "dataclass", x: 676, y: 196, w: 290, hd: "rgba(18,161,80,.2)", f: ["name, start, destination", "priority: bool", "route, planned_path", "travel / driving / waiting_time", "arrived, street"], m: ["tick(driving)  next_stop()"], file: "vehicle.py", lines: 84,
        en: "A dataclass with the trip state. Every minute it counts itself as driving or waiting — the data behind every experiment.", ar: "صنف بيانات يحمل حالة الرحلة. في كل دقيقة يحتسب نفسه قيادةً أو انتظاراً — وهي بيانات كل التجارب." }
    ];
    var LINKS = [
      ["City", "Crossroad", "1..*", "comp"], ["City", "Street", "*", "comp"], ["City", "Vehicle", L("register", "السجل"), "agg"], ["City", "find_shortest_path", "uses", "dep"],
      ["Crossroad", "TrafficLight", "4", "comp"], ["Crossroad", "Street", "out 0..4", "assoc"], ["TrafficLight", "Vehicle", "queue 0..50", "agg"],
      ["Street", "VehicleOnStreet", "*", "comp"], ["VehicleOnStreet", "Vehicle", "1", "assoc"], ["TrafficLight", "LightState", "", "dep"], ["Crossroad", "Side", "", "dep"]
    ];
    var PRIN = [
      { id: "comp", en: "Composition", ar: "التركيب", cls: ["City", "Crossroad", "TrafficLight", "Street", "VehicleOnStreet"],
        ten: "The city is built from parts that live and die with it: City → Crossroad → 4 TrafficLights; City → Street → VehicleOnStreet.", tar: "المدينة مبنية من أجزاء تعيش بعيشها: City ← Crossroad ← 4 إشارات؛ City ← Street ← VehicleOnStreet." },
      { id: "enc", en: "Encapsulation", ar: "التغليف", cls: ["TrafficLight", "Street", "Crossroad"],
        ten: "Rules live inside the object that owns the data: release_limit(), can_enter(), the private _choose_street().", tar: "القواعد داخل الكائن الذي يملك البيانات: release_limit() وcan_enter() والدالة الخاصة _choose_street()." },
      { id: "sm", en: "State machine (Enum)", ar: "آلة حالات (Enum)", cls: ["TrafficLight", "LightState"],
        ten: "LightState + NEXT_STATE + fixed durations: the light changes colour when minutes_in_state exceeds the duration.", tar: "LightState مع NEXT_STATE ومدد ثابتة: يتغير لون الإشارة عندما تتجاوز minutes_in_state المدة." },
      { id: "dc", en: "Dataclasses", ar: "أصناف البيانات", cls: ["Vehicle", "VehicleOnStreet"],
        ten: "@dataclass for plain records: fields with defaults, no boilerplate.", tar: "@dataclass للسجلات البسيطة: حقول بقيم افتراضية دون شيفرة متكررة." },
      { id: "sep", en: "Separation of concerns", ar: "فصل المسؤوليات", cls: ["find_shortest_path", "City"],
        ten: "Routing is a pure function of the city: the model does not know how routes are computed.", tar: "التوجيه دالة نقية على المدينة: النموذج لا يعرف كيف تُحسب المسارات." }
    ];
    var svg = S("svg", { "class": "links" }, box);
    var defs = S("defs", {}, svg);
    var dia = S("marker", { id: "umlDia", viewBox: "0 0 16 10", refX: 1, refY: 5, markerWidth: 14, markerHeight: 9, orient: "auto-start-reverse" }, defs);
    S("path", { d: "M1 5 L8 1 L15 5 L8 9 Z", fill: "#9AA2B5" }, dia);
    var dia2 = S("marker", { id: "umlDiaO", viewBox: "0 0 16 10", refX: 1, refY: 5, markerWidth: 14, markerHeight: 9, orient: "auto-start-reverse" }, defs);
    S("path", { d: "M1 5 L8 1 L15 5 L8 9 Z", fill: "#FFFFFF", stroke: "#9AA2B5", "stroke-width": 1.4 }, dia2);
    var arr = S("marker", { id: "umlArr", viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: "auto" }, defs);
    S("path", { d: "M0 0 L10 5 L0 10", fill: "none", stroke: "#9AA2B5", "stroke-width": 1.6 }, arr);
    var els = {};
    CLS.forEach(function (c) {
      var d = H("div", "cls"); d.style.left = c.x + "px"; d.style.top = c.y + "px"; d.style.width = c.w + "px"; d.style.setProperty("--hd", c.hd);
      var kind = c.kind ? "«" + c.kind + "»" : "";
      d.innerHTML = '<div class="hd"><span>' + c.id + "</span><small>" + kind + "</small></div>" +
        '<div class="bd">' + c.f.map(Deck.esc).join("<br>") + "</div>" + (c.m.length ? '<div class="bd m">' + c.m.map(Deck.esc).join("<br>") + "</div>" : "");
      d.addEventListener("click", function () { select(c.id); });
      box.appendChild(d); els[c.id] = d;
    });
    var linkEls = [];
    function edgePoint(r, tx, ty) {
      var cx = r.x + r.w / 2, cy = r.y + r.h / 2, dx = tx - cx, dy = ty - cy;
      var sx = dx ? (r.w / 2) / Math.abs(dx) : Infinity, sy = dy ? (r.h / 2) / Math.abs(dy) : Infinity, s = Math.min(sx, sy);
      return [cx + dx * s, cy + dy * s];
    }
    function layoutLinks() {
      svg.querySelectorAll("path.lk,text").forEach(function (e) { e.remove(); }); linkEls = [];
      LINKS.forEach(function (lk) {
        var a = els[lk[0]], b = els[lk[1]];
        var ra = { x: a.offsetLeft, y: a.offsetTop, w: a.offsetWidth, h: a.offsetHeight }, rb = { x: b.offsetLeft, y: b.offsetTop, w: b.offsetWidth, h: b.offsetHeight };
        var pa = edgePoint(ra, rb.x + rb.w / 2, rb.y + rb.h / 2), pb = edgePoint(rb, ra.x + ra.w / 2, ra.y + ra.h / 2);
        var p = S("path", { d: "M" + pa[0] + " " + pa[1] + " L" + pb[0] + " " + pb[1], "class": "lk" }, svg);
        if (lk[3] === "comp") p.setAttribute("marker-start", "url(#umlDia)");
        if (lk[3] === "agg") p.setAttribute("marker-start", "url(#umlDiaO)");
        if (lk[3] === "dep") { p.setAttribute("stroke-dasharray", "6 5"); p.setAttribute("marker-end", "url(#umlArr)"); }
        if (lk[2]) { var t = S("text", { x: pb[0] + (pa[0] - pb[0]) * 0.22 + 6, y: pb[1] + (pa[1] - pb[1]) * 0.22 - 6 }, svg, lk[2]); }
        linkEls.push({ a: lk[0], b: lk[1], el: p });
      });
    }
    var chips = $("#oopChips"), info = $("#umlInfo"), selected = "City", prin = null;
    function renderChips() {
      chips.innerHTML = "";
      PRIN.forEach(function (p) {
        var c = H("span", "oopchip" + (prin === p.id ? " on" : ""), Deck.esc(L(p.en, p.ar)));
        c.addEventListener("click", function () { prin = prin === p.id ? null : p.id; selected = null; render(); });
        chips.appendChild(c);
      });
    }
    function select(id) { selected = id; prin = null; render(); }
    function render() {
      renderChips();
      var hiSet = null;
      if (prin) { PRIN.forEach(function (p) { if (p.id === prin) hiSet = p.cls; }); }
      CLS.forEach(function (c) {
        var on = selected === c.id || (hiSet && hiSet.indexOf(c.id) >= 0);
        els[c.id].classList.toggle("sel", !!on);
        els[c.id].classList.toggle("dim", !!(hiSet && hiSet.indexOf(c.id) < 0) || !!(selected && !on && !isLinked(selected, c.id)));
      });
      linkEls.forEach(function (l) {
        var on = selected ? (l.a === selected || l.b === selected) : hiSet ? (hiSet.indexOf(l.a) >= 0 && hiSet.indexOf(l.b) >= 0) : false;
        l.el.classList.toggle("on", on);
      });
      if (prin) {
        var p = PRIN.filter(function (x) { return x.id === prin; })[0];
        info.innerHTML = "<span class='tag violet'>" + L("OOP principle", "مبدأ كائني") + "</span><h3 style='font-size:28px'>" + Deck.esc(L(p.en, p.ar)) + "</h3><p class='lead' style='font-size:20px'>" + Deck.esc(L(p.ten, p.tar)) + "</p><p class='cap'>" + p.cls.map(function (c) { return "<code>" + c + "</code>"; }).join(" ") + "</p>";
      } else if (selected) {
        var c = CLS.filter(function (x) { return x.id === selected; })[0];
        info.innerHTML = "<div style='display:flex;gap:8px;flex-wrap:wrap'><span class='tag blue'>" + (c.kind || "class") + "</span><span class='tag cyan ltr'>" + c.file + " · " + c.lines + L(" lines", " سطراً") + "</span></div>" +
          "<h3 class='ltr' style='font-size:30px;font-family:var(--mono)'>" + c.id + "</h3><p class='lead' style='font-size:20px'>" + Deck.esc(L(c.en, c.ar)) + "</p>" +
          "<p class='cap'>" + L("Related: ", "مرتبط بـ: ") + LINKS.filter(function (l) { return l[0] === c.id || l[1] === c.id; }).map(function (l) { return "<code>" + (l[0] === c.id ? l[1] : l[0]) + "</code>"; }).join(" ") + "</p>";
      }
    }
    function isLinked(a, b) { return LINKS.some(function (l) { return (l[0] === a && l[1] === b) || (l[1] === a && l[0] === b); }); }
    var laid = false;
    Deck.on("s-oop", {
      enter: function () { if (!laid) { layoutLinks(); laid = true; } render(); },
      lang: function () { render(); }, print: function () { layoutLinks(); laid = true; selected = "City"; render(); }
    });
    render();
  })();

  /* ================================================================
     Slide 6 — traffic light demo
     ================================================================ */
  var LightDemo = (function () {
    var svg = $("#lightSvg"); if (!svg) return null;
    var slide = $("#s-light"), flow = 2, minute = 0, ns, ew, timer = null;
    function fresh() { ns = new TS.TrafficLight("G", flow, 50, 0); ew = new TS.TrafficLight("R", flow, 50, 1); minute = 0; }
    // timeline (minutes 1..18 precomputed with the same class)
    var TL = { ns: [], ew: [] };
    (function () { var a = new TS.TrafficLight("G", 2, 50, 0), b = new TS.TrafficLight("R", 2, 50, 1); for (var m = 1; m <= 18; m++) { a.tick(); b.tick(); TL.ns.push(a.state); TL.ew.push(b.state); } })();
    var tl = $("#phaseTl"), hdrs = [], cells = { ns: [], ew: [] };
    tl.appendChild(H("span", "l", L("min", "د")));
    for (var m = 1; m <= 18; m++) { var h = H("span", "h", String(m)); tl.appendChild(h); hdrs.push(h); }
    ["ns", "ew"].forEach(function (ax) {
      tl.appendChild(H("span", "l", ax === "ns" ? "N/S" : "E/W"));
      for (var m = 1; m <= 18; m++) {
        var st = TL[ax][m - 1], c = H("span", "cell " + st + (TL.ns[m - 1] === "R" && TL.ew[m - 1] === "R" ? " allred" : ""), st);
        tl.appendChild(c); cells[ax].push(c);
      }
    });
    // intersection drawing
    var C = 270;
    S("rect", { x: 0, y: 0, width: 540, height: 560, fill: "transparent" }, svg);
    S("rect", { x: C - 60, y: 0, width: 120, height: 560, fill: "#DCE0E8" }, svg);
    S("rect", { x: 0, y: C - 60, width: 540, height: 120, fill: "#DCE0E8" }, svg);
    S("rect", { x: C - 60, y: C - 60, width: 120, height: 120, fill: "#E9ECF1" }, svg);
    S("line", { x1: C, y1: 0, x2: C, y2: C - 70, stroke: "rgba(255,255,255,.95)", "stroke-dasharray": "14 12", "stroke-width": 2 }, svg);
    S("line", { x1: C, y1: C + 70, x2: C, y2: 560, stroke: "rgba(255,255,255,.95)", "stroke-dasharray": "14 12", "stroke-width": 2 }, svg);
    S("line", { x1: 0, y1: C, x2: C - 70, y2: C, stroke: "rgba(255,255,255,.95)", "stroke-dasharray": "14 12", "stroke-width": 2 }, svg);
    S("line", { x1: C + 70, y1: C, x2: 540, y2: C, stroke: "rgba(255,255,255,.95)", "stroke-dasharray": "14 12", "stroke-width": 2 }, svg);
    // stop lines
    [["M" + (C - 60) + " " + (C - 66) + "H" + C], ["M" + C + " " + (C + 66) + "H" + (C + 60)], ["M" + (C - 66) + " " + C + "V" + (C + 60)], ["M" + (C + 66) + " " + (C - 60) + "V" + C]].forEach(function (d) { S("path", { d: d[0], stroke: "#FFFFFF", "stroke-width": 5 }, svg); });
    var flowNS = S("path", { d: "M" + (C - 30) + " 30 V530 M" + (C + 30) + " 530 V30", stroke: "#12A150", "stroke-width": 3, "class": "flowdash", fill: "none", opacity: 0 }, svg);
    var flowEW = S("path", { d: "M30 " + (C + 30) + " H510 M510 " + (C - 30) + " H30", stroke: "#12A150", "stroke-width": 3, "class": "flowdash", fill: "none", opacity: 0 }, svg);
    var carLayer = S("g", {}, svg);
    var waitLayer = S("g", {}, svg);
    // light heads: N light controls traffic arriving from the north, etc.
    var heads = {};
    [["N", C - 150, 40, "v"], ["S", C + 112, 420, "v"], ["W", 30, C + 110, "h"], ["E", 420, C - 150, "h"]].forEach(function (h) {
      var g = S("g", {}, svg), x = h[1], y = h[2], vert = h[3] === "v";
      S("rect", { x: x, y: y, width: vert ? 40 : 100, height: vert ? 100 : 40, rx: 12, fill: "#0B1020", stroke: "rgba(11,16,32,.2)" }, g);
      var lamps = ["R", "Y", "G"].map(function (k, i) { return S("circle", { cx: vert ? x + 20 : x + 20 + i * 30, cy: vert ? y + 20 + i * 30 : y + 20, r: 11, fill: "#2A3147" }, g); });
      S("text", { x: vert ? x + 20 : x + 50, y: vert ? y - 10 : y - 10, "text-anchor": "middle", "font-size": 15, "font-weight": 800, fill: "#5A6275" }, g, h[0]);
      heads[h[0]] = lamps;
    });
    var centre = S("text", { x: C, y: C + 8, "text-anchor": "middle", "font-size": 22, "font-weight": 800, fill: "#0B1020", "font-family": "'IBM Plex Mono', Consolas, monospace" }, svg, "");
    var releaseTxt = S("text", { x: C, y: 548, "text-anchor": "middle", "font-size": 15, fill: "#5A6275" }, svg, "");
    // lanes for crossing cars: [start, end, rotation]
    var LANES = { N: [[C - 30, -30], [C - 30, 590], 90], S: [[C + 30, 590], [C + 30, -30], -90], W: [[-30, C + 30], [570, C + 30], 0], E: [[570, C - 30], [-30, C - 30], 180] };
    function crossCars(side, n) {
      if (Deck.reduced || Deck.print) return;
      for (var i = 0; i < n; i++) (function (i) {
        var ln = LANES[side], g = S("g", {}, carLayer);
        S("rect", { x: -16, y: -9, width: 32, height: 18, rx: 6, fill: i ? "#7D8DFF" : "#2442FF" }, g);
        S("rect", { x: 4, y: -7, width: 7, height: 14, rx: 2, fill: "rgba(255,255,255,.55)" }, g);
        var a = g.animate([{ transform: "translate(" + ln[0][0] + "px," + ln[0][1] + "px) rotate(" + ln[2] + "deg)" }, { transform: "translate(" + ln[1][0] + "px," + ln[1][1] + "px) rotate(" + ln[2] + "deg)" }],
          { duration: 1500, delay: i * 380, easing: "cubic-bezier(.45,.05,.55,.95)", fill: "both" });
        a.onfinish = function () { g.remove(); };
      })(i);
    }
    function waiting() {
      waitLayer.innerHTML = "";
      [["N", ns], ["S", ns], ["W", ew], ["E", ew]].forEach(function (x) {
        if (x[1].state === "G") return;
        var ln = LANES[x[0]];
        for (var i = 0; i < 2; i++) {
          var hd = HEAD[x[0]], d = 92 + i * 40, px = C - hd[0] * d + (ln[0][0] === C - 30 || ln[0][0] === C + 30 ? ln[0][0] - C : 0), py = C - hd[1] * d + (ln[0][1] === C - 30 || ln[0][1] === C + 30 ? ln[0][1] - C : 0);
          var g = S("g", { transform: "translate(" + px + "," + py + ") rotate(" + ln[2] + ")" }, waitLayer);
          S("rect", { x: -16, y: -9, width: 32, height: 18, rx: 6, fill: "#C3C9D6" }, g);
          S("rect", { x: 4, y: -7, width: 7, height: 14, rx: 2, fill: "rgba(255,255,255,.35)" }, g);
        }
      });
    }
    function describe(l) {
      if (l.minutesInState === 0) return L("not started", "لم تبدأ");
      return L("minute ", "الدقيقة ") + l.minutesInState + L(" of ", " من ") + TS.DUR[l.state];
    }
    var RL = { G: 52, Y: 54, R: 55 };
    function render(changed) {
      $("#lMin").textContent = minute;
      [["NS", ns], ["EW", ew]].forEach(function (x) {
        var box = $("#ax" + x[0]), st = $("#st" + x[0]);
        box.className = "axisbox " + x[1].state; st.className = "st " + x[1].state; st.textContent = stateName(x[1].state);
        $("#rd" + x[0]).innerHTML = describe(x[1]) + "<br>release_limit() → <b>" + x[1].releaseLimit() + "</b> <span class='mute'>(" + L("line ", "السطر ") + RL[x[1].state] + ")</span>";
      });
      ["N", "S"].forEach(function (s) { paint(heads[s], ns.state); }); ["E", "W"].forEach(function (s) { paint(heads[s], ew.state); });
      flowNS.setAttribute("opacity", ns.state === "R" ? 0 : ns.state === "Y" ? 0.45 : 0.9); flowNS.setAttribute("stroke", COL[ns.state]);
      flowEW.setAttribute("opacity", ew.state === "R" ? 0 : ew.state === "Y" ? 0.45 : 0.9); flowEW.setAttribute("stroke", COL[ew.state]);
      var allRed = minute > 0 && ns.state === "R" && ew.state === "R";
      $("#lAllRed").classList.toggle("on", allRed);
      centre.textContent = minute ? "t = " + minute : "t = 0";
      releaseTxt.textContent = minute ? L("released this minute per light: N/S ", "المُطلق هذه الدقيقة لكل إشارة: ش/ج ") + ns.releaseLimit() + L(" · E/W ", " · ق/غ ") + ew.releaseLimit() : L("press +1 minute", "اضغط +1 دقيقة");
      var pos = minute ? ((minute - 1) % 18) + 1 : 0;
      hdrs.forEach(function (h, i) { h.classList.toggle("now", i + 1 === pos); });
      ["ns", "ew"].forEach(function (ax) { cells[ax].forEach(function (c, i) { c.classList.toggle("past", i + 1 < pos); c.classList.toggle("now", i + 1 === pos); }); });
      var map = {};
      if (minute) { [44, 45].forEach(function (n) { map[n] = "hl"; }); if (changed) { map[46] = "hl"; map[47] = "hl"; } }
      map[RL[ns.state]] = "hl2"; map[RL[ew.state]] = map[RL[ew.state]] ? "hl2" : "hl4";
      codeHL("lightcode", map);
      waiting();
    }
    function paint(lamps, st) {
      lamps.forEach(function (lp, i) { var on = ["R", "Y", "G"][i] === st; lp.setAttribute("fill", on ? COL[st] : "#2A3147"); lp.style.filter = on ? "drop-shadow(0 0 10px " + COL[st] + ")" : "none"; });
    }
    function step() {
      var a = ns.state, b = ew.state;
      minute++; ns.tick(); ew.tick();
      render(a !== ns.state || b !== ew.state);
      crossCars("N", ns.releaseLimit()); crossCars("S", ns.releaseLimit()); crossCars("W", ew.releaseLimit()); crossCars("E", ew.releaseLimit());
    }
    function gotoMinute(m) { fresh(); for (var i = 0; i < m; i++) { minute++; ns.tick(); ew.tick(); } render(true); }
    function stop() { clearInterval(timer); timer = null; setPlay($("[data-l=play]", slide), false); }
    function setFlow(f) { flow = f; var m = minute; $$("[data-l^=flow]", slide).forEach(function (b) { b.classList.toggle("on", b.getAttribute("data-l") === "flow" + f); }); gotoMinute(m); }
    onClick(slide, "data-l", function (a) {
      if (a === "step") { stop(); step(); }
      else if (a === "back") { stop(); gotoMinute(Math.max(0, minute - 1)); }
      else if (a === "reset") { stop(); fresh(); render(false); }
      else if (a === "play") { if (timer) stop(); else { step(); timer = setInterval(step, 1300); setPlay($("[data-l=play]", slide), true); } }
      else if (a === "flow2") setFlow(2); else if (a === "flow1") setFlow(1);
    });
    fresh(); render(false);
    Deck.on("s-light", { leave: stop, lang: function () { render(false); }, print: function () { gotoMinute(6); } });
    return { goto: function (m, f) { stop(); if (f) { flow = f; $$("[data-l^=flow]", slide).forEach(function (b) { b.classList.toggle("on", b.getAttribute("data-l") === "flow" + f); }); } gotoMinute(m); } };
  })();

  /* ================================================================
     Slide 7 — queue & priority demo (3×1 city, real engine)
     ================================================================ */
  var QueueDemo = (function () {
    var svg = $("#queueSvg"); if (!svg) return null;
    var slide = $("#s-queue"), city, view, nC = 0, nA = 0, timer = null, logItems = [];
    var O = { ox: 300, sx: 460, oy: 160, sy: 0, R: 40, gap: 46, lane: 13, car: [40, 22], big: true, heads: ["W"] };
    function fresh() {
      city = new TS.City(3, 1); nC = 0; nA = 0; logItems = [];
      city.listener = onEvent;
      if (view) view.reset(city); else view = new GridView(svg, city, O);
      S("text", { x: 30, y: 280, "font-size": 14, fill: "#6B7386" }, svg, L("Vehicles start at (0,0) and drive East; each waits at the West light (opposite its first move).", "تبدأ المركبات عند (0,0) وتتجه شرقاً؛ وتنتظر كلٌّ منها عند إشارة الغرب (المقابلة لحركتها الأولى)."));
      render(); codeHL("qcode", null);
    }
    function nm(v) { return v.name; }
    function onEvent(ev) {
      var v = ev.v, t = ev.t, msg = null, cls = "", hl = null;
      if (t === "added") { msg = v.priority ? L(nm(v) + " joins the FRONT of the West-light queue (index 0)", "دخلت " + nm(v) + " مقدمة طابور إشارة الغرب (الموضع 0)") : L(nm(v) + " joins the back of the queue", "انضمت " + nm(v) + " إلى آخر الطابور"); cls = v.priority ? "r" : "b";
        if (!ev.route) { msg += L(" — no open route yet", " — لا مسار مفتوح حالياً"); cls = "a"; } }
      else if (t === "released") { msg = L(nm(v) + " released onto " + ev.street.name() + " (" + stateName(ev.colour) + " slot)", "انطلقت " + nm(v) + " إلى " + ev.street.name() + " (دور " + stateName(ev.colour) + ")"); cls = "g"; hl = { 82: "hl2", 83: "hl2", 87: "hl2", 88: "hl2" }; }
      else if (t === "priority_passed") { msg = L(nm(v) + " passed on " + stateName(ev.colour) + " WITHOUT a slot (priority)", "عبرت " + nm(v) + " عند " + stateName(ev.colour) + " دون دور (أولوية)"); cls = "x"; hl = { 70: "hl3", 89: "hl3", 90: "hl3" }; }
      else if (t === "held") { msg = L(fmt(ev.at) + " " + stateName(ev.colour) + ": no free slot — " + nm(v) + " and the queue wait", fmt(ev.at) + " " + stateName(ev.colour) + ": لا دور متاح — " + nm(v) + " والطابور ينتظرون"); cls = "a"; hl = { 70: "hl4", 71: "hl4" }; }
      else if (t === "blocked") { msg = L(nm(v) + " has NO open route — it blocks " + ev.behind + " vehicle(s) behind it (A3)", "المركبة " + nm(v) + " بلا مسار مفتوح — تحجز " + ev.behind + " مركبة خلفها (A3)"); cls = "r"; hl = { 73: "hl3", 74: "hl3", 75: "hl3" }; }
      else if (t === "joined") { msg = L(nm(v) + " reached " + fmt(ev.at) + ", joins its West light", "وصلت " + nm(v) + " إلى " + fmt(ev.at) + " وانضمت إلى إشارة الغرب"); cls = "b"; }
      else if (t === "arrived") { msg = L(nm(v) + " arrived at " + fmt(ev.at) + " — " + v.travelTime + " min (driving " + v.drivingTime + ", waiting " + v.waitingTime + ")", "وصلت " + nm(v) + " إلى " + fmt(ev.at) + " — " + v.travelTime + " د (قيادة " + v.drivingTime + "، انتظار " + v.waitingTime + ")"); cls = "g"; }
      if (!msg) return;
      if (t === "held" && logItems.length && logItems[0].t === "held" && logItems[0].m === city.minute && logItems[0].at === fmt(ev.at)) return;
      logItems.unshift({ t: t, m: city.minute, msg: msg, cls: cls, at: fmt(ev.at) });
      if (hl) lastHL = hl;
    }
    var lastHL = null;
    function renderLog() {
      var box = $("#qLog"); box.innerHTML = "";
      logItems.slice(0, 7).forEach(function (it, i) {
        var e = H("div", "e " + it.cls); if (i > 2) e.style.animation = "none";
        e.innerHTML = "<span class='m'>" + L("min ", "د ") + it.m + "</span><span>" + Deck.esc(it.msg) + "</span>"; box.appendChild(e);
      });
      if (!logItems.length) box.innerHTML = "<div class='e' style='color:var(--dim)'>" + L("Add vehicles, then press +1 minute.", "أضف مركبات ثم اضغط +1 دقيقة.") + "</div>";
    }
    function qhtml(light) {
      if (!light.queue.length) return "<span class='mute'>[ ]</span>";
      var front = light.queue[0], blocked = front && front.status && front.status.k === "no_route";
      return "[ " + light.queue.map(function (v, i) { return "<span class='it" + (v.priority ? " p" : "") + (i === 0 && blocked ? " blk" : "") + "'>" + v.name + "</span>"; }).join("") + " ]";
    }
    function render() {
      view.update();
      $("#q0").innerHTML = qhtml(city.getCrossroad([0, 0]).lights.W);
      $("#q1").innerHTML = qhtml(city.getCrossroad([1, 0]).lights.W);
      var l = city.getCrossroad([0, 0]).lights.W;
      $("#qState").innerHTML = L("minute ", "الدقيقة ") + "<b>" + city.minute + "</b> · " + L("West lights: ", "إشارات الغرب: ") + "<b style='color:" + COLT[l.state] + "'>" + stateName(l.state) + "</b> · release_limit() = <b>" + l.releaseLimit() + "</b>" +
        "<br>" + L("roadworks (1,0)–(2,0): ", "أعمال الطرق (1,0)–(2,0): ") + "<b>" + (city.getStreet([1, 0], [2, 0]).closed ? L("closed", "مغلق") : L("open", "مفتوح")) + "</b>";
      $("[data-q=works]", slide).classList.toggle("on", city.getStreet([1, 0], [2, 0]).closed);
      renderLog();
    }
    function add(dest, prio, name) {
      var q = city.getCrossroad([0, 0]).lights.W.queue.length;
      if (q >= 6) { logItems.unshift({ t: "x", m: city.minute, msg: L("Demo limit: 6 vehicles shown at this light (engine limit is 50).", "حدّ العرض: 6 مركبات عند هذه الإشارة (حدّ المحرك 50)."), cls: "a" }); render(); return; }
      var n = name || (prio ? "A" + (++nA) : "C" + (++nC));
      var v = city.addVehicle(n, [0, 0], dest, prio); v.hue = HUES[(nC + nA) % HUES.length];
      codeHL("qcode", null); render();
    }
    function step() { lastHL = null; city.tick(); codeHL("qcode", lastHL); render(); }
    function stop() { clearInterval(timer); timer = null; setPlay($("[data-q=play]", slide), false); }
    function works() { var st = city.getStreet([1, 0], [2, 0]); var msgs = city.setRoadworks([1, 0], [2, 0], !st.closed);
      logItems.unshift({ t: "w", m: city.minute, msg: (!st.closed ? L("Road (1,0)–(2,0) reopened", "أُعيد فتح الطريق (1,0)–(2,0)") : L("Road (1,0)–(2,0) closed — routes replanned", "أُغلق الطريق (1,0)–(2,0) — أُعيد تخطيط المسارات")) + (msgs.length ? " (" + msgs.length + ")" : ""), cls: "a" }); render(); }
    function scenario(s) {
      stop(); fresh();
      if (s === "A2") {
        add([2, 0], false); add([2, 0], false); add([2, 0], true, "A1"); add([2, 0], true, "A2"); nA = 2;
        logItems.unshift({ t: "x", m: 0, msg: L("A2: A1 was added before A2, yet A2 is in front — LIFO among priority vehicles", "A2: أُضيفت A1 قبل A2 ومع ذلك A2 في المقدمة — آخر من يدخل أول من يخرج بين مركبات الأولوية"), cls: "r" });
        codeHL("qcode", null);
      } else if (s === "A3") {
        city.setRoadworks([1, 0], [2, 0], true);
        add([2, 0], false, "X"); add([1, 0], false, "Y");
        logItems.unshift({ t: "x", m: 0, msg: L("A3: X → (2,0) has no route; Y → (1,0) has an open road but waits behind X", "A3: المركبة X ← (2,0) بلا مسار؛ وY ← (1,0) طريقها مفتوح لكنها تنتظر خلف X"), cls: "r" });
      }
      render();
    }
    onClick(slide, "data-q", function (a) {
      if (a === "car1") add([1, 0], false); else if (a === "car2") add([2, 0], false); else if (a === "amb") add([2, 0], true);
      else if (a === "works") works(); else if (a === "step") { stop(); step(); }
      else if (a === "play") { if (timer) stop(); else { step(); timer = setInterval(step, 1300); setPlay($("[data-q=play]", slide), true); } }
      else if (a === "reset") { stop(); fresh(); } else if (a === "sA2") scenario("A2"); else if (a === "sA3") scenario("A3");
    });
    fresh();
    var seeded = false;
    Deck.on("s-queue", {
      enter: function () { if (!seeded && !city.vehicleList.length) { seeded = true; add([1, 0], false); add([2, 0], false); add([2, 0], false); } },
      leave: stop, lang: function () { var m = city.minute; render(); },
      print: function () { scenario("A2"); }
    });
    return { scenario: scenario };
  })();

  /* ================================================================
     Slide 8 — Dijkstra step-by-step
     ================================================================ */
  var DijkstraDemo = (function () {
    var svg = $("#djSvg"); if (!svg) return null;
    var slide = $("#s-dijkstra"), GW = 6, GH = 4, ox = 90, sx = 144, oy = 62, sy = 112;
    var start = [0, 0], goal = [5, 3], mode = "start", trace = [], k = 0, timer = null, finished = false;
    var WEIGHTS = {}; // "a|b" → 1..4 or 0 (closed)
    var PRESET = [[[1, 0], [2, 0], 3], [[1, 1], [2, 1], 2], [[2, 1], [3, 1], 4], [[3, 0], [3, 1], 2], [[1, 2], [2, 2], 2], [[3, 2], [4, 2], 3], [[4, 1], [4, 2], 2], [[2, 2], [2, 3], 3], [[4, 3], [5, 3], 2], [[0, 2], [0, 3], 2], [[3, 3], [4, 3], 3], [[5, 1], [5, 2], 3]];
    function ek(a, b) { var s = [TS.key(a), TS.key(b)].sort(); return s[0] + "|" + s[1]; }
    function P(p) { return [ox + p[0] * sx, oy + p[1] * sy]; }
    function preset() { WEIGHTS = {}; PRESET.forEach(function (w) { WEIGHTS[ek(w[0], w[1])] = w[2]; }); }
    var lEdges = S("g", {}, svg), lTree = S("g", {}, svg), lPath = S("g", {}, svg), lNodes = S("g", {}, svg), lTop = S("g", {}, svg);
    lTree.style.pointerEvents = lPath.style.pointerEvents = lTop.style.pointerEvents = "none";
    var edgeEls = {}, nodeEls = {};
    var defs = S("defs", {}, svg);
    var gr = S("linearGradient", { id: "djGrad", x1: 0, x2: 1, y1: 0, y2: 0 }, defs);
    S("stop", { offset: 0, "stop-color": "#12A150" }, gr); S("stop", { offset: 1, "stop-color": "#7D8DFF" }, gr);
    for (var y = 0; y < GH; y++) for (var x = 0; x < GW; x++) {
      [[1, 0], [0, 1]].forEach(function (d) {
        var a = [x, y], b = [x + d[0], y + d[1]]; if (b[0] >= GW || b[1] >= GH) return;
        var pa = P(a), pb = P(b), g = S("g", { "class": "edge" }, lEdges), id = ek(a, b);
        var vis = S("line", { x1: pa[0], y1: pa[1], x2: pb[0], y2: pb[1], stroke: "#C9CFDB", "stroke-width": 5, "stroke-linecap": "round", "class": "vis" }, g);
        S("line", { x1: pa[0], y1: pa[1], x2: pb[0], y2: pb[1], "class": "hit" }, g);
        var mx = (pa[0] + pb[0]) / 2, my = (pa[1] + pb[1]) / 2;
        var badge = S("rect", { x: mx - 14, y: my - 12, width: 28, height: 24, rx: 8, fill: "#FFFFFF", stroke: "#9AA2B5" }, g);
        var txt = S("text", { x: mx, y: my + 5, "text-anchor": "middle", "font-size": 14, "font-weight": 800, fill: "#3B4357", "font-family": "'IBM Plex Mono', Consolas, monospace" }, g, "1");
        g.addEventListener("click", function () { cycle(a, b); });
        edgeEls[id] = { a: a, b: b, vis: vis, badge: badge, txt: txt };
      });
    }
    for (var j = 0; j < GH; j++) for (var i = 0; i < GW; i++) (function (p) {
      var c = P(p), g = S("g", { "class": "node" }, lNodes);
      var ring = S("circle", { cx: c[0], cy: c[1], r: 27, fill: "none", stroke: "transparent", "stroke-width": 4 }, g);
      var circ = S("circle", { cx: c[0], cy: c[1], r: 21, fill: "#FFFFFF", stroke: "#9AA2B5", "stroke-width": 2 }, g);
      var dist = S("text", { x: c[0], y: c[1] + 6, "text-anchor": "middle", "font-size": 16, "font-weight": 800, fill: "#0B1020", "font-family": "'IBM Plex Mono', Consolas, monospace" }, g, "∞");
      S("text", { x: c[0] + 26, y: c[1] - 22, "font-size": 11.5, fill: "#6B7386", "font-family": "'IBM Plex Mono', Consolas, monospace" }, g, "(" + p[0] + "," + p[1] + ")");
      var tag = S("text", { x: c[0], y: c[1] + 44, "text-anchor": "middle", "font-size": 12, "font-weight": 800, fill: "#0E7F3F", "letter-spacing": "1" }, g, "");
      g.addEventListener("click", function () { setNode(p); });
      nodeEls[TS.key(p)] = { p: p, ring: ring, circ: circ, dist: dist, tag: tag };
    })([i, j]);
    var car = S("g", { opacity: 0 }, lTop);
    S("circle", { r: 12, fill: "rgba(18,161,80,.25)" }, car); S("circle", { r: 6, fill: "#12A150" }, car);
    function cityModel() {
      var c = new TS.City(GW, GH);
      for (var id in edgeEls) { var e = edgeEls[id], w = WEIGHTS[id] === undefined ? 1 : WEIGHTS[id]; if (w === 0) c.setRoadworks(e.a, e.b, true); else c.setStreet(e.a, e.b, w); }
      return c;
    }
    function compute(keepEnd) {
      trace = []; TS.findShortestPath(cityModel(), start, goal, function (ev) { trace.push(ev); });
      k = keepEnd ? trace.length - 1 : 0; finished = keepEnd; render();
    }
    function cycle(a, b) {
      var id = ek(a, b), w = WEIGHTS[id] === undefined ? 1 : WEIGHTS[id];
      WEIGHTS[id] = w === 0 ? 1 : w === 4 ? 0 : w + 1;
      compute(finished || k > 0);
    }
    function setNode(p) {
      if (mode === "start") { if (TS.same(p, goal)) return; start = p; setMode("goal"); }
      else { if (TS.same(p, start)) return; goal = p; }
      stop(); compute(false);
    }
    function setMode(m) { mode = m; $$("[data-dj^=m]", slide).forEach(function (b) { b.classList.toggle("on", b.getAttribute("data-dj") === "m" + m); }); }
    var LINES = { init: [26], pop: [28, 29], skip: [30, 31], visit: [32, 37], goal: [34, 35], closed: [38, 39, 40], relax: [42, 43, 44, 45, 46], nobetter: [42, 43], noroute: [48, 49], done: [48] };
    // In Arabic, keep code fragments such as (0,0) or distances = {...} left-to-right.
    function isoLtr(h) { return Deck.lang === "ar" ? h.replace(/[ -~→≥]*[A-Za-z0-9][ -~→≥]*/g, function (m) { var t = m.trim(); return t ? m.replace(t, "<bdi dir='ltr'>" + t + "</bdi>") : m; }) : h; }
    function msgFor(ev) {
      var p = ev.p ? fmt(ev.p) : "", n = ev.n ? fmt(ev.n) : "";
      switch (ev.t) {
        case "init": return L("distances = {" + fmt(start) + ": 0}; heap = [(0, " + fmt(start) + ")]", "distances = {" + fmt(start) + ": 0}؛ الكومة = [(0, " + fmt(start) + ")]");
        case "pop": return L("heappop → (" + ev.d + ", " + p + ") — the smallest entry", "heappop ← (" + ev.d + ", " + p + ") — أصغر عنصر");
        case "skip": return L(p + " already finished — old, longer entry skipped", p + " منتهية مسبقاً — تُتجاوز المدخلة القديمة الأطول");
        case "visit": return L(p + " is final at distance " + ev.d + "; look at its neighbours", "المسافة إلى " + p + " نهائية = " + ev.d + "؛ نفحص جيرانها");
        case "goal": return L("Goal " + p + " popped: " + ev.d + " min is final — stop early", "سُحب الهدف " + p + ": " + ev.d + " د نهائية — توقف مبكر");
        case "closed": return L("Street " + p + " → " + n + " is closed — skipped", "الشارع " + p + " ← " + n + " مغلق — يُتجاوز");
        case "relax": return L(n + ": " + ev.nd + " is better → update and push (" + ev.nd + ", " + n + ")", n + ": " + ev.nd + " أفضل ← تحديث ودفع (" + ev.nd + "، " + n + ")");
        case "nobetter": return L(n + ": " + ev.nd + " ≥ " + ev.old + " — no change", n + ": " + ev.nd + " ≥ " + ev.old + " — لا تغيير");
        case "noroute": return L("Goal never reached → ([], None): no route", "لم يُبلغ الهدف ← ([], None): لا مسار");
        case "done": return L("Route " + ev.path.map(fmt).join("→") + " · " + ev.minutes + " min", "المسار " + ev.path.map(fmt).join("←") + " · " + ev.minutes + " د");
      }
      return "";
    }
    function render() {
      var ev = trace[k] || trace[0];
      for (var id in edgeEls) {
        var e = edgeEls[id], w = WEIGHTS[id] === undefined ? 1 : WEIGHTS[id];
        e.txt.textContent = w === 0 ? "✕" : String(w);
        e.txt.setAttribute("fill", w === 0 ? "#E5484D" : w > 1 ? "#A06D00" : "#3B4357");
        e.badge.setAttribute("stroke", w === 0 ? "#E5484D" : w > 1 ? "#F0A500" : "#9AA2B5");
        e.vis.setAttribute("stroke", w === 0 ? "rgba(229,72,77,.45)" : "#C9CFDB");
        e.vis.setAttribute("stroke-dasharray", w === 0 ? "8 8" : "none");
        e.vis.setAttribute("stroke-width", 4 + (w > 0 ? w : 0));
      }
      var inHeap = {}; (ev.heap || []).forEach(function (h) { inHeap[h[1] + "," + h[2]] = 1; });
      for (var nk in nodeEls) {
        var n = nodeEls[nk], vis = ev.visited && ev.visited[nk], d = ev.dist ? ev.dist[nk] : undefined;
        var curr = ev.p && TS.key(ev.p) === nk, nb = ev.n && TS.key(ev.n) === nk;
        n.dist.textContent = d === undefined ? "∞" : String(d);
        n.circ.setAttribute("fill", vis ? "#DDE3FF" : "#FFFFFF");
        n.circ.setAttribute("stroke", curr ? "#7D8DFF" : nb ? (ev.t === "relax" ? "#12A150" : ev.t === "closed" ? "#E5484D" : "#5A6275") : inHeap[nk] ? "#F0A500" : "#9AA2B5");
        n.circ.setAttribute("r", curr ? 24 : 21);
        n.ring.setAttribute("stroke", TS.key(start) === nk ? "#12A150" : TS.key(goal) === nk ? "#FF6A1A" : "transparent");
        n.tag.textContent = TS.key(start) === nk ? L("START", "البداية") : TS.key(goal) === nk ? L("GOAL", "الهدف") : "";
        n.tag.setAttribute("fill", TS.key(start) === nk ? "#0E7F3F" : "#D9540F");
        n.circ.style.filter = curr ? "drop-shadow(0 0 10px #7D8DFF)" : "none";
      }
      // shortest-path tree (previous pointers)
      lTree.innerHTML = "";
      if (ev.prev) for (var pk in ev.prev) {
        var from = P(ev.prev[pk]), to = P(pk.split(",").map(Number));
        S("line", { x1: from[0], y1: from[1], x2: to[0], y2: to[1], stroke: "rgba(36,66,255,.5)", "stroke-width": 2.5 }, lTree);
      }
      lPath.innerHTML = ""; car.setAttribute("opacity", 0);
      if (ev.t === "done") drawPath(ev.path);
      // heap
      var hb = $("#djHeap"); hb.innerHTML = "";
      (ev.heap || []).forEach(function (h, i) { var s = H("span", "hi" + (i === 0 ? " top" : ""), "(" + h[0] + ", (" + h[1] + "," + h[2] + "))"); if (i > 14) return; hb.appendChild(s); });
      if (!(ev.heap || []).length) hb.innerHTML = "<span class='mute'>[ ]</span>";
      $("#djMsg").innerHTML = "<span class='mute' style='font-size:13px'>" + L("step ", "الخطوة ") + (k + 1) + " / " + trace.length + "</span><br>" + isoLtr(Deck.esc(msgFor(ev)));
      codeHL("djcode", lines(LINES[ev.t] || [], ev.t === "relax" || ev.t === "done" ? "hl2" : ev.t === "closed" || ev.t === "noroute" ? "hl3" : ev.t === "goal" ? "hl4" : "hl"));
    }
    var pathAnim = null;
    function drawPath(path) {
      var pts = path.map(P), d = "M" + pts.map(function (p) { return p[0] + " " + p[1]; }).join(" L");
      S("path", { d: d, fill: "none", stroke: "rgba(18,161,80,.25)", "stroke-width": 18, "stroke-linecap": "round", "stroke-linejoin": "round" }, lPath);
      var pe = S("path", { d: d, fill: "none", stroke: "url(#djGrad)", "stroke-width": 7, "stroke-linecap": "round", "stroke-linejoin": "round" }, lPath);
      if (Deck.reduced || Deck.print) return;
      var len = pe.getTotalLength(); pe.style.strokeDasharray = len; pe.animate([{ strokeDashoffset: len }, { strokeDashoffset: 0 }], { duration: 900, easing: "cubic-bezier(.22,1,.36,1)" });
      car.setAttribute("opacity", 1);
      if (pathAnim) cancelAnimationFrame(pathAnim);
      var t0 = performance.now(), dur = Math.max(1600, path.length * 330);
      (function f(t) {
        var q = ((t - t0) % (dur + 600)) / dur; if (q > 1) q = 1;
        var pt = pe.getPointAtLength(q * len); car.setAttribute("transform", "translate(" + pt.x + "," + pt.y + ")");
        if (lPath.contains(pe) && Deck.isActive("s-dijkstra")) pathAnim = requestAnimationFrame(f);
      })(t0);
    }
    function step() { if (k < trace.length - 1) { k++; render(); } else stop(); if (k === trace.length - 1) finished = true; }
    function stop() { clearInterval(timer); timer = null; setPlay($("[data-dj=play]", slide), false); }
    onClick(slide, "data-dj", function (a) {
      if (a === "mstart") setMode("start"); else if (a === "mgoal") setMode("goal");
      else if (a === "step") { stop(); step(); }
      else if (a === "end") { stop(); k = trace.length - 1; finished = true; render(); }
      else if (a === "reset") { stop(); preset(); start = [0, 0]; goal = [5, 3]; setMode("start"); compute(false); }
      else if (a === "play") { if (timer) stop(); else { if (k >= trace.length - 1) k = 0; timer = setInterval(step, 520); setPlay($("[data-dj=play]", slide), true); } }
    });
    preset(); compute(false);
    Deck.on("s-dijkstra", { leave: stop, lang: render, print: function () { stop(); k = trace.length - 1; finished = true; render(); }, enter: function () { if (finished) render(); } });
    return { finish: function () { stop(); k = trace.length - 1; finished = true; render(); } };
  })();

  /* ================================================================
     Slide 9 — City.tick() phase by phase (4×2 city, real engine)
     ================================================================ */
  var TickDemo = (function () {
    var svg = $("#tickSvg"); if (!svg) return null;
    var slide = $("#s-tick"), city, view, ph = 0, timer = null, log = [];
    var O = { ox: 110, sx: 180, oy: 95, sy: 150, R: 20, gap: 17, lane: 7, car: [24, 13], big: false };
    var PRE = [["V1", [0, 0], [3, 1], false], ["V2", [3, 0], [0, 1], false], ["V3", [1, 1], [2, 0], false], ["A1", [0, 1], [3, 0], true], ["V4", [2, 1], [0, 0], false], ["V5", [3, 1], [1, 0], false], ["V6", [1, 0], [3, 0], false]];
    var CODE = { 0: [207, 208, 209, 210], 1: [212, 213, 214], 2: [216, 217, 218], 3: [220, 221, 222] };
    var COLS = { 0: "hl", 1: "hl4", 2: "hl", 3: "hl2" };
    function fresh() {
      city = new TS.City(4, 2); ph = 0; log = [];
      PRE.forEach(function (p, i) { var v = city.addVehicle(p[0], p[1], p[2], p[3]); v.hue = HUES[i % HUES.length]; });
      city.listener = function (ev) {
        var v = ev.v;
        if (ev.t === "released") log.unshift({ c: "g", m: L(v.name + " → " + ev.street.name(), v.name + " ← " + ev.street.name()) });
        else if (ev.t === "priority_passed") log.unshift({ c: "x", m: L(v.name + " passes on " + stateName(ev.colour) + " (priority, no slot)", v.name + " تعبر عند " + stateName(ev.colour) + " (أولوية دون دور)") });
        else if (ev.t === "joined") log.unshift({ c: "b", m: L(v.name + " reaches " + fmt(ev.at) + " → " + sideName(ev.side) + " light", v.name + " تصل " + fmt(ev.at) + " ← إشارة " + sideName(ev.side)) });
        else if (ev.t === "arrived") log.unshift({ c: "g", m: L("✓ " + v.name + " arrived at " + fmt(ev.at) + " (" + v.travelTime + " min)", "✓ وصلت " + v.name + " إلى " + fmt(ev.at) + " (" + v.travelTime + " د)") });
      };
      if (view) view.reset(city); else view = new GridView(svg, city, O);
      render();
    }
    function where(v) {
      if (v.arrived) return "<span class='c-green'>✓ " + L("arrived", "وصلت") + "</span>";
      if (v.street) return "<span class='ltr'>" + v.street.name() + "</span>";
      var c = city.getCrossroad(v.currentPosition());
      for (var i = 0; i < 4; i++) { var s = TS.SIDES[i], q = c.lights[s].queue.indexOf(v); if (q >= 0) return "<span class='ltr'>" + fmt(c.position) + " " + s + " #" + q + "</span>"; }
      return "";
    }
    function render(justRan) {
      view.update();
      $$(".fstep", slide).forEach(function (f) {
        var p = +f.getAttribute("data-ph");
        f.classList.toggle("on", justRan !== undefined && p === justRan);
        f.classList.toggle("done", justRan !== undefined && p < justRan);
      });
      $("#tkMin").innerHTML = L("minute ", "الدقيقة ") + "<b>" + city.minute + "</b> · N/S <b style='color:" + COLT[city.crossList[0].lights.N.state] + "'>" + stateName(city.crossList[0].lights.N.state) + "</b> · E/W <b style='color:" + COLT[city.crossList[0].lights.E.state] + "'>" + stateName(city.crossList[0].lights.E.state) + "</b>";
      var caps = [L("Phase 0 done: minute " + city.minute + " counted for every vehicle", "انتهت المرحلة 0: احتُسبت الدقيقة " + city.minute + " لكل مركبة"),
                  L("Phase 1 done: lights moved on one minute", "انتهت المرحلة 1: تقدّمت الإشارات دقيقة"),
                  L("Phase 2 done: streets advanced", "انتهت المرحلة 2: تقدّمت الشوارع"),
                  L("Phase 3 done: queues released — minute complete", "انتهت المرحلة 3: أُطلقت الطوابير — اكتملت الدقيقة")];
      $("#tkCap").textContent = justRan === undefined ? L("Minute " + city.minute + " — press “Next phase”", "الدقيقة " + city.minute + " — اضغط «المرحلة التالية»") : caps[justRan];
      var lb = $("#tkLog"); lb.innerHTML = "";
      log.slice(0, 7).forEach(function (it, i) { var e = H("div", "e " + it.c); if (i > 2) e.style.animation = "none"; e.textContent = it.m; lb.appendChild(e); });
      var t = "<tr><th>" + L("vehicle", "المركبة") + "</th><th>" + L("where", "الموقع") + "</th><th class='n'>" + L("trip", "الرحلة") + "</th><th class='n'>" + L("drive", "قيادة") + "</th><th class='n'>" + L("wait", "انتظار") + "</th></tr>";
      city.vehicleList.forEach(function (v) {
        t += "<tr><td class='ltr' style='font-family:var(--mono);color:" + (v.priority ? "#C8323A" : "#232A42") + "'>" + v.name + "</td><td>" + where(v) + "</td><td class='n'>" + v.travelTime + "</td><td class='n'>" + v.drivingTime + "</td><td class='n'>" + v.waitingTime + "</td></tr>";
      });
      $("#tkTable").innerHTML = t;
      codeHL("tickcode", justRan === undefined ? null : lines(CODE[justRan], COLS[justRan]));
    }
    function next() {
      var p = ph;
      if (p === 0) { if (!city.activeVehicles().length) { fresh(); return; } city.phaseCount(); log.unshift({ c: "", m: L("minute " + city.minute + ": " + city.vehicleList.filter(function (v) { return !v.arrived && v.street && v.street.minutesLeftFor(v) >= 0 && city.isDriving(v); }).length + " counted as driving, others as waiting", "الدقيقة " + city.minute + ": احتُسبت المركبات قيادةً أو انتظاراً") }); }
      else if (p === 1) { city.phaseLights(); var l = city.crossList[0].lights; log.unshift({ c: "a", m: L("lights: N/S " + stateName(l.N.state) + " " + l.N.minutesInState + "/" + TS.DUR[l.N.state] + " · E/W " + stateName(l.E.state) + " " + l.E.minutesInState + "/" + TS.DUR[l.E.state], "الإشارات: ش/ج " + stateName(l.N.state) + " " + l.N.minutesInState + "/" + TS.DUR[l.N.state] + " · ق/غ " + stateName(l.E.state) + " " + l.E.minutesInState + "/" + TS.DUR[l.E.state]) }); }
      else if (p === 2) city.phaseStreets();
      else city.phaseRelease();
      ph = (ph + 1) % 4;
      render(p);
    }
    function stop() { clearInterval(timer); timer = null; setPlay($("[data-tk=play]", slide), false); }
    onClick(slide, "data-tk", function (a) {
      if (a === "next") { stop(); next(); }
      else if (a === "reset") { stop(); fresh(); }
      else if (a === "play") { if (timer) stop(); else { next(); timer = setInterval(next, 1000); setPlay($("[data-tk=play]", slide), true); } }
    });
    fresh();
    Deck.on("s-tick", { leave: stop, lang: function () { render(); }, print: function () { fresh(); for (var i = 0; i < 11; i++) next(); } });
    return {};
  })();

  /* ================================================================
     Charts (numbers from results.json, embedded at build time)
     ================================================================ */
  function vchart(el, cfg) {
    // cfg: {groups:[{label, sub, bars:[{segs:[{v,color}], top, tip}]}], max, ticks:[...], unit, refs:[{v,label,color}], fmt}
    el.innerHTML = "";
    var W = el.clientWidth || 800, Hh = el.clientHeight || 400, ml = 58, mr = 24, mt = 34, mb = cfg.mb || 56;
    var svg = S("svg", { viewBox: "0 0 " + W + " " + Hh, width: W, height: Hh }, el);
    var pw = W - ml - mr, ph = Hh - mt - mb;
    function Y(v) { return mt + ph - v / cfg.max * ph; }
    cfg.ticks.forEach(function (t) {
      S("line", { x1: ml, x2: W - mr, y1: Y(t), y2: Y(t), "class": t ? "gl" : "ax" }, svg);
      S("text", { x: ml - 10, y: Y(t) + 5, "text-anchor": "end", "class": "lbl" }, svg, (cfg.tfmt || String)(t));
    });
    if (cfg.unit) S("text", { x: ml - 10, y: mt - 14, "text-anchor": "end", "class": "lbl" }, svg, cfg.unit);
    var gw = pw / cfg.groups.length, k = 0;
    cfg.groups.forEach(function (g, gi) {
      var nb = g.bars.length, bw = Math.min(cfg.bw || 70, (gw * 0.72) / nb), x0 = ml + gi * gw + (gw - bw * nb - (nb - 1) * 8) / 2;
      g.bars.forEach(function (b, bi) {
        var x = x0 + bi * (bw + 8), acc = 0, grp = S("g", {}, svg);
        b.segs.forEach(function (s) {
          var r = S("rect", { x: x, y: Y(acc + s.v), width: bw, height: Math.max(1.5, Y(acc) - Y(acc + s.v)), rx: 5, fill: s.color, "class": "bar" }, grp);
          r.style.transitionDelay = (k * 0.09) + "s";
          if (s.label) { var tl = S("text", { x: x + bw / 2, y: (Y(acc) + Y(acc + s.v)) / 2 + 5, "text-anchor": "middle", "class": "val vl", fill: "#FFFFFF" }, grp, s.label); tl.style.fill = "#FFFFFF"; tl.style.fontSize = "13px"; }
          acc += s.v;
        });
        k++;
        if (b.top) S("text", { x: x + bw / 2, y: Y(acc) - 10, "text-anchor": "middle", "class": "val vl" }, grp, b.top);
        if (b.top2) S("text", { x: x + bw / 2, y: Y(acc) - 32, "text-anchor": "middle", "class": "vl", "font-size": 13, "font-weight": 700, fill: "#F0A500", "font-family": "'IBM Plex Mono', Consolas, monospace" }, grp, b.top2);
        if (b.tip) { grp.style.cursor = "pointer"; grp.addEventListener("mousemove", function (e) { Deck.tip(b.tip(), e); }); grp.addEventListener("mouseleave", function () { Deck.tip(null); }); }
      });
      S("text", { x: ml + gi * gw + gw / 2, y: Hh - mb + 24, "text-anchor": "middle", "class": "lbl2", direction: Deck.lang === "ar" ? "rtl" : "ltr" }, svg, g.label);
      if (g.sub) S("text", { x: ml + gi * gw + gw / 2, y: Hh - mb + 44, "text-anchor": "middle", "class": "lbl", direction: Deck.lang === "ar" ? "rtl" : "ltr" }, svg, g.sub);
    });
    (cfg.refs || []).forEach(function (r) {
      S("line", { x1: ml, x2: W - mr, y1: Y(r.v), y2: Y(r.v), stroke: r.color, "stroke-width": 2, "stroke-dasharray": "7 6", "class": "vl" }, svg);
      S("text", { x: ml + 10, y: Y(r.v) - 8, "text-anchor": "start", fill: r.color, "font-size": 14, "font-weight": 700, "class": "vl" }, svg, r.label);
    });
    return svg;
  }
  function hchart(el, rows, max, ticks, unit) {
    el.innerHTML = "";
    var W = el.clientWidth || 600, Hh = el.clientHeight || 220, ml = 150, mr = 70, mt = 14, mb = 30;
    var svg = S("svg", { viewBox: "0 0 " + W + " " + Hh, width: W, height: Hh }, el);
    var pw = W - ml - mr, rh = (Hh - mt - mb) / rows.length;
    function X(v) { return ml + v / max * pw; }
    ticks.forEach(function (t) { S("line", { x1: X(t), x2: X(t), y1: mt, y2: Hh - mb, "class": t ? "gl" : "ax" }, svg); S("text", { x: X(t), y: Hh - 8, "text-anchor": "middle", "class": "lbl" }, svg, t + (t === ticks[ticks.length - 1] ? " " + unit : "")); });
    rows.forEach(function (r, i) {
      var y = mt + i * rh + rh * 0.2, h = rh * 0.6, g = S("g", {}, svg);
      var b = S("rect", { x: ml, y: y, width: X(r.v) - ml, height: h, rx: 8, fill: r.color, "class": "hbarx" }, g); b.style.transitionDelay = (i * 0.15) + "s";
      S("text", { x: ml - 12, y: y + h / 2 + 6, "text-anchor": "end", "class": "lbl2" }, g, r.label);
      S("text", { x: X(r.v) + 10, y: y + h / 2 + 6, "class": "val vl" }, g, r.text);
      if (r.tip) { g.addEventListener("mousemove", function (e) { Deck.tip(r.tip(), e); }); g.addEventListener("mouseleave", function () { Deck.tip(null); }); }
    });
  }
  function f2(v) { return Number(v).toFixed(2); }
  var CHARTS = {
    chE1: function (el) {
      vchart(el, { max: 12, ticks: [0, 2, 4, 6, 8, 10, 12], unit: L("min", "د"), bw: 92, mb: 62,
        groups: RESULTS.E1_load_5x5.map(function (r) {
          return { label: r.vehicles + L(" vehicles", " مركبة"), sub: L("clear ", "إخلاء ") + r.minutes_to_clear + L(" min", " د"),
            bars: [{ segs: [{ v: r.avg_driving, color: "#2442FF", label: f2(r.avg_driving) }, { v: r.avg_waiting, color: "#FF6A1A", label: f2(r.avg_waiting) }], top: f2(r.avg_trip), top2: r.waiting_share_pct.toFixed(1) + " %",
              tip: function () { return "<b>" + r.vehicles + "</b> " + L("vehicles", "مركبة") + "<br>" + L("avg trip ", "متوسط الرحلة ") + "<b>" + f2(r.avg_trip) + "</b><br><span style='color:#AEBBFF'>" + L("driving ", "القيادة ") + "<b>" + f2(r.avg_driving) + "</b></span><br><span style='color:#FFB98A'>" + L("waiting ", "الانتظار ") + "<b>" + f2(r.avg_waiting) + "</b></span><br>" + L("waiting share ", "نسبة الانتظار ") + "<b>" + r.waiting_share_pct.toFixed(1) + " %</b><br>" + L("minutes to clear ", "دقائق الإخلاء ") + "<b>" + r.minutes_to_clear + "</b>"; } }] };
        }) });
    },
    chE2: function (el) {
      var e = RESULTS.E2_priority_5x5_80;
      hchart(el, [
        { label: L("priority", "ذات أولوية"), v: e.priority_avg_wait, color: "#E5484D", text: f2(e.priority_avg_wait) + L(" min", " د"), tip: function () { return e.priority_vehicles + L(" priority vehicles", " مركبة ذات أولوية") + "<br>" + L("avg wait ", "متوسط الانتظار ") + "<b>" + f2(e.priority_avg_wait) + "</b> · " + L("median ", "الوسيط ") + "<b>" + e.priority_median_wait + "</b>"; } },
        { label: L("regular", "عادية"), v: e.regular_avg_wait, color: "#2442FF", text: f2(e.regular_avg_wait) + L(" min", " د"), tip: function () { return e.regular_vehicles + L(" regular vehicles", " مركبة عادية") + "<br>" + L("avg wait ", "متوسط الانتظار ") + "<b>" + f2(e.regular_avg_wait) + "</b> · " + L("median ", "الوسيط ") + "<b>" + e.regular_median_wait + "</b>"; } }
      ], 6, [0, 1, 2, 3, 4, 5, 6], L("min", "د"));
    },
    chE3: function (el) {
      var e = RESULTS.E3_roadworks_5x5_60, o = e.open, c = e.closed_centre;
      var M = [["avg_trip", L("avg trip", "متوسط الرحلة")], ["avg_driving", L("driving", "القيادة")], ["avg_waiting", L("waiting", "الانتظار")], ["minutes_to_clear", L("to clear", "الإخلاء")]];
      vchart(el, { max: 20, ticks: [0, 5, 10, 15, 20], unit: L("min", "د"), bw: 58,
        groups: M.map(function (m) {
          function tp() { return "<b>" + m[1] + "</b><br>" + L("open ", "مفتوحة ") + "<b>" + o[m[0]] + "</b> → " + L("closed ", "مغلق ") + "<b>" + c[m[0]] + "</b>"; }
          return { label: m[1], bars: [{ segs: [{ v: o[m[0]], color: "#2442FF" }], top: String(o[m[0]]), tip: tp }, { segs: [{ v: c[m[0]], color: "#F0A500" }], top: String(c[m[0]]), tip: tp }] };
        }) });
    },
    chE4: function (el) {
      vchart(el, { max: 12, ticks: [0, 2, 4, 6, 8, 10, 12], unit: "ms", bw: 90,
        groups: RESULTS.E4_dijkstra.map(function (r) {
          return { label: r.grid.replace("x", "×"), sub: r.crossroads + "/" + r.streets,
            bars: [{ segs: [{ v: r.median_ms, color: "#7D8DFF" }], top: r.median_ms.toFixed(3),
              tip: function () { return "<b>" + r.grid.replace("x", "×") + "</b>: " + r.crossroads + L(" crossroads, ", " تقاطعاً، ") + r.streets + L(" streets", " شارعاً") + "<br>" + L("path ", "المسار ") + r.path_length + L(" nodes, ", " عقدة، ") + r.minutes + L(" min", " د") + "<br>" + L("median ", "الوسيط ") + "<b>" + r.median_ms.toFixed(3) + " ms</b>"; } }] };
        }) });
    },
    chE5: function (el) {
      vchart(el, { max: 1.2, ticks: [0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2], unit: "ms", bw: 70, tfmt: function (t) { return t.toFixed(1); },
        refs: [{ v: 0.60, label: L("live room median 0.60", "وسيط الغرفة الحية 0.60"), color: "#12A150" }, { v: 1.06, label: L("live room p95 1.06", "p95 الغرفة الحية 1.06"), color: "#F0A500" }],
        groups: RESULTS.E5_tick_7x5.map(function (r) {
          return { label: String(r.vehicles),
            bars: [{ segs: [{ v: r.median_tick_ms, color: "#232A42" }], top: r.median_tick_ms.toFixed(3),
              tip: function () { return "<b>" + r.vehicles + "</b> " + L("vehicles", "مركبة") + "<br>" + L("median tick ", "وسيط الخطوة ") + "<b>" + r.median_tick_ms.toFixed(3) + " ms</b>"; } }] };
        }) });
    }
  };
  function chartSlide(id, ids) {
    function build() { ids.forEach(function (c) { var el = document.getElementById(c); if (el) { CHARTS[c](el); el.classList.remove("go"); } }); }
    function go() { requestAnimationFrame(function () { requestAnimationFrame(function () { ids.forEach(function (c) { var el = document.getElementById(c); if (el) el.classList.add("go"); }); }); }); }
    Deck.on(id, {
      enter: function () { build(); go(); },
      leave: function () { Deck.tip(null); },
      lang: function () { if (Deck.isActive(id)) { build(); ids.forEach(function (c) { document.getElementById(c).classList.add("go"); }); } },
      print: function () { build(); ids.forEach(function (c) { document.getElementById(c).classList.add("go"); }); }
    });
  }
  chartSlide("s-e1", ["chE1", "chE2"]); chartSlide("s-perf", ["chE3", "chE4", "chE5"]);

  /* ================================================================
     Slide 13 — audit cards with deep links into the demos
     ================================================================ */
  (function () {
    var grid = $("#auditGrid"); if (!grid) return;
    var A = [
      { id: "A1", k: "res", en: "Arrived vehicles are never removed from the register.", ar: "لا تُحذف المركبات الواصلة من السجل أبداً.",
        den: "City.vehicles keeps every vehicle ever added (city.py:28); arrival only sets arrived = True (city.py:250). Every tick still loops over all of them. Reproduced: a vehicle from (0,0) to (1,0) in a 2×1 city has arrived after 8 ticks; the register still has 1 entry. Effect: memory and per-tick work grow with the total number of vehicles ever created. The web app copes: the shared live city is renewed when the register reaches 2000 vehicles, and broadcasts include only the 30 newest arrived vehicles.",
        dar: "يحفظ City.vehicles كل مركبة أُضيفت (city.py:28)، والوصول يضبط arrived = True فقط (city.py:250)، وتستمر كل خطوة بالمرور عليها جميعاً. أُعيد الإنتاج: مركبة من (0,0) إلى (1,0) في مدينة 2×1 تصل بعد 8 خطوات ويبقى في السجل مدخل واحد. الأثر: تنمو الذاكرة والعمل في كل خطوة مع عدد كل المركبات التي أُنشئت. تطبيق الويب يتعامل معها: تتجدد المدينة الحية عند بلوغ السجل 2000 مركبة، ويتضمن البث أحدث 30 مركبة واصلة فقط." },
      { id: "A2", k: "lim", en: "A later ambulance overtakes an earlier one at the same light.", ar: "الإسعاف اللاحق يتقدم على السابق عند الإشارة نفسها.", demo: ["s-queue", "A2"],
        den: "TrafficLight.add_to_queue puts a priority vehicle at index 0 (traffic_light.py:69), so a second ambulance goes in front of the first. Reproduced: adding A1 then A2 at the same light gives the queue ['A2', 'A1']. Among priority vehicles the queue is last-in-first-out; with one ambulance at a time nothing changes.",
        dar: "تضع الدالة TrafficLight.add_to_queue مركبة الأولوية في الموضع 0 (traffic_light.py:69)، فتتقدم سيارة الإسعاف الثانية على الأولى. أُعيد الإنتاج: إضافة A1 ثم A2 عند الإشارة نفسها تعطي الطابور ['A2', 'A1']. بين مركبات الأولوية يصبح الطابور «آخر من يدخل أول من يخرج»؛ ومع سيارة إسعاف واحدة لا يتغير شيء." },
      { id: "A3", k: "lim", en: "A front vehicle with no open route blocks the whole queue behind it.", ar: "المركبة الأمامية بلا مسار مفتوح تحجز الطابور كله خلفها.", demo: ["s-queue", "A3"],
        den: "Crossroad._release_from_light stops the whole queue when the front vehicle has no open route (crossroad.py:75). Reproduced: in a 3×1 city with road (1,0)–(2,0) closed, X (0,0)→(2,0) has no route and waits at the West light of (0,0); Y (0,0)→(1,0), whose road is open, is still waiting behind it after 12 minutes. It clears as soon as a route reopens.",
        dar: "توقف الدالة Crossroad._release_from_light الطابور كله عندما لا تجد المركبة الأمامية مساراً مفتوحاً (crossroad.py:75). أُعيد الإنتاج: في مدينة 3×1 مع إغلاق الطريق (1,0)–(2,0)، لا تجد X (0,0)←(2,0) مساراً فتنتظر عند إشارة الغرب في (0,0)؛ وY (0,0)←(1,0) طريقها مفتوح لكنها تبقى خلفها بعد 12 دقيقة. ويزول الحجز فور إعادة فتح مسار." },
      { id: "A4", k: "des", en: "Vehicles already on a closed street finish driving it.", ar: "المركبات الموجودة على شارع أُغلق تُكمل قيادتها عليه.",
        den: "Street.advance does not look at closed (street.py:40-44); closed only stops vehicles entering (can_enter) and Dijkstra skips closed streets. Reproduced: with travel time 3, a vehicle on (0,0)→(1,0) when that road is closed still reaches (1,0) and continues. A sensible model of roadworks starting at the entrance.",
        dar: "الدالة Street.advance لا تنظر إلى closed (street.py:40-44)؛ فالإغلاق يمنع الدخول فقط (can_enter) وديكسترا يتجاوز الشوارع المغلقة. أُعيد الإنتاج: بزمن قطع 3، المركبة على (0,0)←(1,0) عند إغلاقه تصل (1,0) وتكمل. نموذج معقول لأعمال طرق تبدأ عند المدخل." },
      { id: "A5", k: "des", en: "One all-red minute every 9 minutes.", ar: "دقيقة حمراء في كل الاتجاهات كل 9 دقائق.", demo: ["s-light", 9],
        den: "Green 3 + Yellow 1 = 4 minutes, but Red = 5 (traffic_light.py:22-24). With N/S starting green and E/W starting red one minute in, minutes 9, 18, 27 … are red in every direction — like an all-red clearance interval; only priority vehicles move then.",
        dar: "أخضر 3 + أصفر 1 = 4 دقائق، لكن الأحمر 5 (traffic_light.py:22-24). ومع بدء الشمال/الجنوب بالأخضر والشرق/الغرب بالأحمر بعد دقيقة، تكون الدقائق 9 و18 و27 … حمراء في كل الاتجاهات — مثل فترة إخلاء شاملة؛ ولا تتحرك حينها إلا مركبات الأولوية." },
      { id: "A6", k: "des", en: "Yellow releases flow // 2 — with flow 1 that is 0.", ar: "الأصفر يُطلق flow // 2 — ومع التدفق 1 يساوي 0.", demo: ["s-light", 4, 1],
        den: "release_limit returns flow_per_minute // 2 on yellow (traffic_light.py:54). With the default flow 2 this is 1 vehicle; with flow 1 it is 0, so such a light releases nothing on yellow.",
        dar: "تعيد release_limit القيمة flow_per_minute // 2 عند الأصفر (traffic_light.py:54). مع التدفق الافتراضي 2 تكون مركبة واحدة، ومع التدفق 1 تكون 0، فلا تُطلق تلك الإشارة شيئاً عند الأصفر." },
      { id: "A7", k: "des", en: "Dijkstra weights are travel time only — waiting is ignored.", ar: "أوزان ديكسترا هي زمن القطع فقط — الانتظار مُهمَل.", demo: ["s-dijkstra"],
        den: "The edge weight is the street travel time only (shortest_path.py:6, :42). Queues and red lights are not part of the cost, so the planned route is the shortest driving route, not always the fastest trip. The module docstring states this explicitly; the web app shows “Dijkstra (travel time only)”.",
        dar: "وزن الحافة هو زمن قطع الشارع فقط (shortest_path.py:6 و:42). الطوابير والإشارات الحمراء ليست جزءاً من الكلفة، فالمسار المخطط هو أقصر مسار قيادة وليس دائماً أسرع رحلة. وتنص على ذلك وثيقة الوحدة صراحة، ويعرض تطبيق الويب «ديكسترا (زمن القطع فقط)»." },
      { id: "A8", k: "des", en: "Fixed tick order: no vehicle crosses two streets in one minute.", ar: "ترتيب ثابت للخطوة: لا تعبر مركبة شارعين في دقيقة.", demo: ["s-tick"],
        den: "City.tick (city.py:205-224): count → lights → streets → release. A released vehicle only advances in step 2 of the next minute, so no vehicle can cross two streets in one minute; a vehicle that reaches the end of a street in step 2 can be released in step 3 of the same minute.",
        dar: "City.tick (city.py:205-224): العدّ ← الإشارات ← الشوارع ← الإطلاق. المركبة المُطلقة لا تتقدم إلا في الخطوة 2 من الدقيقة التالية، فلا تعبر مركبة شارعين في دقيقة؛ والمركبة التي تبلغ نهاية شارع في الخطوة 2 يمكن إطلاقها في الخطوة 3 من الدقيقة نفسها." }
    ];
    var KIND = { res: ["orange", "Resource", "موارد"], lim: ["red", "Limitation", "قيد"], des: ["blue", "Design note", "ملاحظة تصميم"] };
    var modal = $("#auditModal"), body = $("#auditBody"), open = null;
    function render() {
      grid.innerHTML = "";
      A.forEach(function (a, i) {
        var c = H("div", "acard glass card hov frag zoom " + a.k);
        c.classList.add("vis");
        c.innerHTML = "<div style='display:flex;justify-content:space-between;align-items:center'><span class='id'>" + a.id + "</span><span class='tag " + KIND[a.k][0] + "'>" + L(KIND[a.k][1], KIND[a.k][2]) + "</span></div><p>" + Deck.esc(L(a.en, a.ar)) + "</p><span class='go'>" + (a.demo ? "▶ " + L("details + live demo", "تفاصيل + عرض حي") : L("details", "التفاصيل")) + "</span>";
        c.classList.remove("frag", "zoom");
        c.style.animation = "stgIn .8s cubic-bezier(.22,1,.36,1) both"; c.style.animationDelay = (0.25 + i * 0.07) + "s";
        c.addEventListener("click", function () { show(a); });
        grid.appendChild(c);
      });
      if (open) show(open);
    }
    function show(a) {
      open = a;
      body.innerHTML = "<div style='display:flex;gap:12px;align-items:center'><span class='id' style='font-family:var(--mono);font-size:40px;font-weight:800;color:var(--" + (a.k === "res" ? "orange" : a.k === "lim" ? "red" : "blue") + ")'>" + a.id + "</span><span class='tag " + KIND[a.k][0] + "'>" + L(KIND[a.k][1], KIND[a.k][2]) + "</span></div>" +
        "<h3>" + Deck.esc(L(a.en, a.ar)) + "</h3><p>" + Deck.esc(L(a.den, a.dar)) + "</p>" +
        (a.demo ? "<div><button class='btn pri' data-am='try'>" + L("Try it in the live demo", "جرّبها في العرض الحي") + " <svg style='transform:" + (Deck.lang === "ar" ? "scaleX(-1)" : "none") + "'><use href='#i-arrow'/></svg></button></div>" : "") +
        "<p class='cap'>" + L("Source: web/docs/ENGINE-AUDIT.md — reproduced on the unchanged engine, 11 December 2026.", "المصدر: web/docs/ENGINE-AUDIT.md — أُعيد إنتاجها على المحرك دون تغيير، 11 كانون الأول 2026.") + "</p>";
      modal.classList.add("open");
    }
    function close() { modal.classList.remove("open"); open = null; }
    modal.addEventListener("click", function (e) {
      var b = e.target.closest("[data-am]");
      if (!b) { if (e.target === modal) close(); return; }
      if (b.getAttribute("data-am") === "close") close();
      else if (b.getAttribute("data-am") === "try" && open && open.demo) {
        var d = open.demo; close();
        Deck.go(Deck.indexOf(d[0]));
        setTimeout(function () {
          if (d[0] === "s-queue" && QueueDemo) QueueDemo.scenario(d[1]);
          if (d[0] === "s-light" && LightDemo) LightDemo.goto(d[1], d[2] || 2);
        }, 120);
      }
    });
    render();
    Deck.on("s-audit", { lang: render, leave: close, escape: close, enter: render });
  })();

  /* ================================================================
     Slide 14 — architecture with flowing packets
     ================================================================ */
  (function () {
    var svg = $("#archSvg"); if (!svg) return;
    var info = $("#archInfo"), sel = "fastapi", raf = 0, packets = [];
    var LAY = {
      browser: { en: "<b>Browsers</b> — React 19.3, TypeScript, Vite, Tailwind, zustand, three.js 0.187 with React Three Fiber. The live client (<code>live/client.ts</code>) sends intents over WebSocket and draws every state it receives; private sandboxes use the REST client.", ar: "<b>المتصفحات</b> — React 19.3 وTypeScript وVite وTailwind وzustand وthree.js 0.187 مع React Three Fiber. عميل المدينة الحية (<code>live/client.ts</code>) يرسل النوايا عبر WebSocket ويرسم كل حالة يستلمها؛ والمدن الخاصة تستخدم عميل REST." },
      edge: { en: "<b>Railway edge</b> — HTTPS with a Let's Encrypt certificate for <code>*.up.railway.app</code>, WebSocket over <code>wss://</code>. Docker build from <code>web/Dockerfile</code>, 1 replica, region europe-west4.", ar: "<b>حافة Railway</b> — HTTPS بشهادة Let's Encrypt للنطاق <code>*.up.railway.app</code>، وWebSocket عبر <code>wss://</code>. بناء Docker من <code>web/Dockerfile</code>، نسخة واحدة، منطقة europe-west4." },
      fastapi: { en: "<b>One FastAPI process</b> (Uvicorn, Pydantic 2): <code>main.py</code> 482 lines (REST), <code>live.py</code> 607 (LiveRoom over WebSocket), <code>simulation.py</code> 418, <code>engine.py</code> 144, plus validation, presets and scenarios. Only the server clock moves the shared city.", ar: "<b>عملية FastAPI واحدة</b> (Uvicorn وPydantic 2): <code>main.py</code> 482 سطراً (REST)، و<code>live.py</code> 607 (الغرفة الحية عبر WebSocket)، و<code>simulation.py</code> 418، و<code>engine.py</code> 144، مع التحقق والإعدادات والسيناريوهات. ساعة الخادم وحدها تُقدّم المدينة المشتركة." },
      engine: { en: "<b>The original engine</b> — <code>TrafficSim/*.py</code>, 13 modules, imported by <code>engine.py</code> and never edited: 25 of 25 files identical by SHA-256 before and after; its 59 tests pass.", ar: "<b>المحرك الأصلي</b> — <code>TrafficSim/*.py</code>، 13 وحدة، يستوردها <code>engine.py</code> ولا تُعدَّل أبداً: 25 من 25 ملفاً متطابقة ببصمة SHA-256 قبل العمل وبعده؛ واختباراته الـ 59 ناجحة." }
    };
    function box(g, x, y, w, h, title, sub, color) {
      S("rect", { x: x, y: y, width: w, height: h, rx: 16, fill: "#FFFFFF", stroke: "rgba(11,16,32,.16)", "stroke-width": 1.5, "class": "box" }, g);
      S("rect", { x: x, y: y, width: 5, height: h, rx: 2, fill: color }, g);
      S("text", { x: x + 20, y: y + 30, "font-size": 18, "font-weight": 700, fill: "#0B1020" }, g, title);
      if (sub) sub.split("\n").forEach(function (s, i) { S("text", { x: x + 20, y: y + 54 + i * 20, "font-size": 13.5, fill: "#5A6275", "font-family": "'IBM Plex Mono', Consolas, monospace" }, g, s); });
    }
    var layers = {};
    function lay(id) { var g = S("g", { "class": "lay" }, svg); g.addEventListener("click", function () { sel = id; render(); }); layers[id] = g; return g; }
    var gB = lay("browser"); box(gB, 20, 40, 270, 140, "Phone (guest)", "React · three.js\nLiveClient (WS)", "#7D8DFF"); box(gB, 20, 230, 270, 140, "Laptop (host / sandbox)", "React · R3F · zustand\nREST client", "#7D8DFF");
    var gE = lay("edge"); box(gE, 380, 130, 220, 160, "Railway edge", "HTTPS · WSS\nLet's Encrypt\n1 replica", "#232A42");
    var gF = lay("fastapi"); S("rect", { x: 690, y: 20, width: 440, height: 380, rx: 20, fill: "rgba(36,66,255,.06)", stroke: "rgba(36,66,255,.45)", "stroke-dasharray": "6 6", "class": "box" }, gF);
    S("text", { x: 710, y: 50, "font-size": 18, "font-weight": 700, fill: "#2442FF" }, gF, "FastAPI process");
    box(gF, 710, 70, 195, 100, "main.py", "REST · 482", "#2442FF"); box(gF, 915, 70, 195, 100, "live.py", "LiveRoom · 607", "#12A150");
    box(gF, 710, 185, 195, 100, "simulation.py", "418", "#2442FF"); box(gF, 915, 185, 195, 100, "engine.py", "imports · 144", "#F0A500");
    S("text", { x: 710, y: 320, "font-size": 13.5, fill: "#5A6275", "font-family": "'IBM Plex Mono', Consolas, monospace" }, gF, "validation · presets · scenarios");
    S("text", { x: 710, y: 345, "font-size": 13.5, fill: "#5A6275", "font-family": "'IBM Plex Mono', Consolas, monospace" }, gF, "ENGINE_LOCK · clock task");
    var gO = lay("engine"); box(gO, 1210, 110, 210, 200, "TrafficSim/", "13 modules\nunchanged\n25/25 SHA-256\n59 tests OK", "#FF6A1A");
    S("path", { d: "M1388 130 v-10 a12 12 0 0 1 24 0 v10", fill: "none", stroke: "#FF6A1A", "stroke-width": 3 }, gO); S("rect", { x: 1382, y: 130, width: 36, height: 26, rx: 5, fill: "#FF6A1A" }, gO);
    var paths = {
      p1: "M290 110 C340 110 340 180 380 190", p2: "M290 300 C340 300 340 240 380 240",
      p3: "M600 190 C650 190 650 120 915 120", p4: "M600 240 C650 240 650 120 710 120",
      p5: "M1012 170 L1012 185", p6: "M1110 235 C1160 235 1160 210 1210 210", p7: "M807 170 L807 185", p8: "M905 235 L915 235"
    };
    var pe = {};
    for (var k in paths) pe[k] = S("path", { d: paths[k], fill: "none", stroke: "rgba(11,16,32,.16)", "stroke-width": 2, "stroke-dasharray": "4 6" }, svg);
    var ROUTES = [
      { seq: ["p1", "p3", "p5", "p6"], color: "#2442FF" }, { seq: ["p2", "p4", "p7", "p8", "p6"], color: "#2442FF" },
      { seq: ["p6", "p5", "p3", "p1"], color: "#12A150", rev: true }, { seq: ["p3", "p2"], color: "#12A150", rev: true }
    ];
    function spawn() {
      var r = ROUTES[Math.floor(Math.random() * ROUTES.length)];
      var c = S("circle", { r: 6, fill: r.color, "class": "packet", style: "color:" + r.color }, svg);
      packets.push({ el: c, r: r, i: 0, t: 0 });
    }
    var last = 0, acc = 0;
    function frame(t) {
      var dt = last ? Math.min(50, t - last) : 16; last = t; acc += dt;
      if (acc > 420) { acc = 0; if (packets.length < 14) spawn(); }
      packets = packets.filter(function (p) {
        var path = pe[p.r.seq[p.i]], len = path.getTotalLength();
        p.t += dt * 0.42;
        if (p.t > len) { p.i++; p.t = 0; if (p.i >= p.r.seq.length) { p.el.remove(); return false; } return true; }
        var q = p.r.rev ? len - p.t : p.t, pt = path.getPointAtLength(q);
        p.el.setAttribute("cx", pt.x); p.el.setAttribute("cy", pt.y); return true;
      });
      raf = requestAnimationFrame(frame);
    }
    function render() {
      for (var id in layers) layers[id].classList.toggle("sel", id === sel);
      info.innerHTML = L(LAY[sel].en, LAY[sel].ar);
    }
    render();
    Deck.on("s-arch", {
      enter: function () { if (!raf && !Deck.reduced) { last = 0; raf = requestAnimationFrame(frame); } },
      leave: function () { cancelAnimationFrame(raf); raf = 0; packets.forEach(function (p) { p.el.remove(); }); packets = []; },
      lang: render
    });
  })();

  /* ================================================================
     Slide 16 — sequence diagram of one live action
     ================================================================ */
  (function () {
    var svg = $("#seqSvg"); if (!svg) return;
    var slide = $("#s-live"), k = 0, timer = null;
    var X = { phone: 110, live: 390, engine: 650, others: 890 };
    var defs = S("defs", {}, svg);
    ["#2442FF", "#232A42", "#7D8DFF", "#12A150", "#F0A500"].forEach(function (c, i) {
      var m = S("marker", { id: "sqA" + i, viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: "auto" }, defs); S("path", { d: "M0 0 L10 5 L0 10 z", fill: c }, m);
    });
    [["phone", "Guest phone", "#7D8DFF"], ["live", "LiveRoom (live.py)", "#12A150"], ["engine", "Original engine", "#FF6A1A"], ["others", "7 other browsers", "#232A42"]].forEach(function (h) {
      S("rect", { x: X[h[0]] - 95, y: 12, width: 190, height: 42, rx: 12, fill: "#FFFFFF", stroke: h[2] }, svg);
      S("text", { x: X[h[0]], y: 39, "text-anchor": "middle", "font-size": 15, "font-weight": 700, fill: "#0B1020" }, svg, h[1]);
      S("line", { x1: X[h[0]], x2: X[h[0]], y1: 54, y2: 548, stroke: "rgba(11,16,32,.16)", "stroke-dasharray": "5 7", "stroke-width": 1.5 }, svg);
    });
    var MSG = [
      { a: "phone", b: "live", y: 100, c: 0, t: "action add_vehicle {id}", en: "A guest taps “send a car”: the phone sends an intent with a unique action id over the WebSocket.", ar: "يضغط ضيف «أرسل سيارة»: يرسل الهاتف نيةً بمعرّف إجراء فريد عبر WebSocket." },
      { a: "live", b: "live", y: 150, c: 1, t: "dedupe · guest limits · validate", en: "LiveRoom checks the id (a retry gets the stored answer), the guest's limits (6 on the way, 1.5 s apart) and the input.", ar: "تتحقق LiveRoom من المعرّف (الإعادة تتلقى الرد المحفوظ)، ومن حدود الضيف (6 على الطريق، و1.5 ثانية بين مركبتين)، ومن المدخلات." },
      { a: "live", b: "engine", y: 210, c: 2, t: "City.add_vehicle()  [ENGINE_LOCK]", en: "Only then the original engine is called, under one lock, so actions and ticks never interleave.", ar: "عندها فقط يُستدعى المحرك الأصلي تحت قفل واحد، فلا تتداخل الإجراءات مع الخطوات." },
      { a: "engine", b: "live", y: 262, c: 2, dash: true, t: "vehicle + Dijkstra route", en: "The engine plans the route with Dijkstra and returns the new vehicle.", ar: "يخطط المحرك المسار بديكسترا ويعيد المركبة الجديدة." },
      { a: "live", b: "phone", y: 318, c: 3, t: "ack — 91 ms", en: "The guest gets an acknowledgement — 91 ms measured in production.", ar: "يتلقى الضيف تأكيداً — 91 ms مقيسة في الإنتاج." },
      { a: "live", b: "others", y: 372, c: 3, t: "feed + state — median 100 ms (max 103)", en: "Everyone else receives the feed entry and the new state: the vehicle was visible on the 7 other clients after a median of 100 ms.", ar: "يتلقى الآخرون سطر النشاط والحالة الجديدة: ظهرت المركبة لدى العملاء السبعة الآخرين بوسيط 100 ms." },
      { a: "live", b: "engine", y: 438, c: 4, t: "clock task: City.tick() every 1/speed s", en: "Independently, the server clock ticks the city — at 1× that is one tick per second.", ar: "وبشكل مستقل، تُقدّم ساعة الخادم المدينة — بسرعة 1× خطوة كل ثانية." },
      { a: "live", b: "both", y: 500, c: 3, t: "state (version n+1) → everyone", en: "Each new state carries a version and goes to everyone — 5 broadcasts in 5 s at 1×, about 53 KB each. Browsers drop older versions.", ar: "تحمل كل حالة جديدة رقم إصدار وتُرسل إلى الجميع — 5 بثّات في 5 ثوانٍ بسرعة 1×، نحو 53 KB لكل منها. وتتجاهل المتصفحات الإصدارات الأقدم." }
    ];
    var COLS = ["#2442FF", "#232A42", "#7D8DFF", "#12A150", "#F0A500"];
    var els = MSG.map(function (m, i) {
      var g = S("g", { "class": "msg" }, svg), col = COLS[m.c], line;
      if (m.a === m.b) {
        line = S("path", { d: "M" + X.live + " " + (m.y - 14) + " h70 v28 h-66", fill: "none", stroke: col, "stroke-width": 2.2, "marker-end": "url(#sqA" + m.c + ")" }, g);
        S("text", { x: X.live + 82, y: m.y + 5, "font-size": 14, fill: col, "font-family": "'IBM Plex Mono', Consolas, monospace" }, g, m.t);
      } else if (m.b === "both") {
        line = S("line", { x1: X.live, y1: m.y, x2: X.others - 6, y2: m.y, stroke: col, "stroke-width": 2.2, "marker-end": "url(#sqA" + m.c + ")" }, g);
        S("line", { x1: X.live, y1: m.y, x2: X.phone + 6, y2: m.y, stroke: col, "stroke-width": 2.2, "marker-end": "url(#sqA" + m.c + ")" }, g);
        S("text", { x: (X.live + X.others) / 2, y: m.y - 10, "text-anchor": "middle", "font-size": 14, fill: col, "font-family": "'IBM Plex Mono', Consolas, monospace" }, g, m.t);
      } else {
        var dir = X[m.b] > X[m.a] ? 1 : -1;
        line = S("line", { x1: X[m.a], y1: m.y, x2: X[m.b] - dir * 6, y2: m.y, stroke: col, "stroke-width": 2.2, "marker-end": "url(#sqA" + m.c + ")", "stroke-dasharray": m.dash ? "7 6" : "none" }, g);
        S("text", { x: (X[m.a] + X[m.b]) / 2, y: m.y - 10, "text-anchor": "middle", "font-size": 14, fill: col, "font-family": "'IBM Plex Mono', Consolas, monospace" }, g, m.t);
      }
      S("circle", { cx: 24, cy: m.y, r: 13, fill: "#FFFFFF", stroke: col }, g);
      S("text", { x: 24, y: m.y + 5, "text-anchor": "middle", "font-size": 13, "font-weight": 800, fill: col }, g, String(i + 1));
      return { g: g, m: m, col: col };
    });
    function packet(i) {
      if (Deck.reduced || Deck.print) return;
      var m = MSG[i], col = COLS[m.c], targets = m.b === "both" ? ["others", "phone"] : [m.b];
      targets.forEach(function (tg) {
        var c = S("circle", { r: 7, fill: col, style: "filter:drop-shadow(0 0 8px " + col + ")" }, svg);
        var x1 = X[m.a], x2 = m.a === m.b ? X.live + 70 : X[tg];
        c.animate([{ transform: "translate(" + x1 + "px," + m.y + "px)" }, { transform: "translate(" + x2 + "px," + m.y + "px)" }], { duration: 650, easing: "cubic-bezier(.22,1,.36,1)", fill: "forwards" }).onfinish = function () { c.remove(); };
      });
    }
    function render() {
      els.forEach(function (e, i) { e.g.classList.toggle("on", i < k); e.g.classList.toggle("cur", i === k - 1); });
      var m = MSG[k - 1];
      $("#seqCap").innerHTML = m ? "<b style='color:" + COLS[m.c] + "'>" + k + ".</b> " + Deck.esc(L(m.en, m.ar)) : "<span class='mute'>" + L("Press “Next message” to follow one action from a phone to every screen.", "اضغط «الرسالة التالية» لتتبّع إجراء واحد من الهاتف إلى كل الشاشات.") + "</span>";
    }
    function step() { if (k < MSG.length) { k++; render(); packet(k - 1); } else stop(); }
    function stop() { clearInterval(timer); timer = null; setPlay($("[data-sq=play]", slide), false); }
    onClick(slide, "data-sq", function (a) {
      if (a === "step") { stop(); step(); }
      else if (a === "reset") { stop(); k = 0; render(); }
      else if (a === "play") { if (timer) stop(); else { if (k >= MSG.length) k = 0; render(); step(); timer = setInterval(step, 1500); setPlay($("[data-sq=play]", slide), true); } }
    });
    render();
    Deck.on("s-live", { leave: stop, lang: render, print: function () { k = MSG.length; render(); } });
  })();

  /* ================================================================
     Slide 17 — duplicate action ids (behaviour of live.py:376-380)
     ================================================================ */
  (function () {
    var slide = $("#s-guard"); if (!slide) return;
    var answers = {}, applied = 0, nextId = 7, lastId = null, log = [];
    function render() {
      var box = $("#ddLog"); box.innerHTML = "";
      log.slice(0, 5).forEach(function (it, i) { var e = H("div", "e " + it.c); if (i > 1) e.style.animation = "none"; e.textContent = it.m; box.appendChild(e); });
      if (!log.length) box.innerHTML = "<div class='e' style='color:var(--dim)'>" + L("Send an action, then retry it with the same id.", "أرسل إجراءً ثم أعده بالمعرّف نفسه.") + "</div>";
      $("#ddCount").innerHTML = L("vehicles applied: ", "المركبات المطبّقة: ") + "<b>" + applied + "</b> · " + L("stored answers: ", "الردود المحفوظة: ") + "<b>" + Object.keys(answers).length + "</b>";
      var b = $("[data-dd=send] .en", slide), ba = $("[data-dd=send] .ar", slide);
      b.textContent = "Send action id=a" + nextId; ba.textContent = "أرسل الإجراء id=a" + nextId;
    }
    function send(id, retry) {
      var key = "guest:" + id;
      log.unshift({ c: "b", m: (retry ? L("→ retry  ", "← إعادة  ") : "→ ") + "{type: action, id: " + id + ", add_vehicle}" });
      if (answers[key]) log.unshift({ c: "a", m: L("← same stored answer (live.py:378-379) — nothing applied twice", "→ الرد المحفوظ نفسه (live.py:378-379) — لا يُطبَّق شيء مرتين") });
      else { applied++; answers[key] = "ok"; log.unshift({ c: "g", m: L("← ok: vehicle added; answer stored under " + key, "→ تم: أُضيفت المركبة؛ وحُفظ الرد باسم " + key) }); }
      render();
    }
    onClick(slide, "data-dd", function (a) {
      if (a === "send") { lastId = "a" + nextId; nextId++; send(lastId, false); }
      else if (a === "retry") { if (lastId) send(lastId, true); }
      else if (a === "reset") { answers = {}; applied = 0; nextId = 7; lastId = null; log = []; render(); }
    });
    render();
    Deck.on("s-guard", { lang: render, print: function () { lastId = "a7"; nextId = 8; send("a7", false); send("a7", true); } });
  })();

  Deck.start();
})();
