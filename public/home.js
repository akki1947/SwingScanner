(function () {
  "use strict";

  var CSS = [
    "*{box-sizing:border-box}",
    "html,body{margin:0;padding:0;width:100%;height:100%;background:#03060c;color:#f5f5f5;font-family:Inter,Segoe UI,Arial,sans-serif;overflow:hidden}",
    ".arena{position:relative;width:100vw;height:calc(100vh - 54px);background:radial-gradient(circle at 50% 44%,#0c1729 0%,#050912 58%,#020408 100%);overflow:hidden;user-select:none;touch-action:none}",
    ".hud{position:absolute;top:14px;right:18px;z-index:30;display:flex;flex-wrap:wrap;align-items:center;gap:8px}",
    ".side-bar{position:absolute;left:16px;top:50%;transform:translateY(-50%);z-index:30;display:flex;flex-direction:column;align-items:center;gap:5px;background:rgba(8,13,24,.78);border:1px solid rgba(148,163,184,.22);border-radius:999px;padding:8px 5px;backdrop-filter:blur(10px)}",
    ".side-lbl{font-size:9.5px;font-weight:800;letter-spacing:.1em;text-transform:uppercase;color:#94a3b8;padding:2px 0 4px}",
    ".side-bar .tbtn{width:32px;height:32px;padding:0;display:flex;align-items:center;justify-content:center;border-radius:50%;font-size:11.5px}",
    ".grp-pill{display:inline-flex;align-items:center;gap:3px;background:rgba(8,13,24,.78);border:1px solid rgba(148,163,184,.22);border-radius:999px;padding:3px;backdrop-filter:blur(10px)}",
    ".grp-lbl{font-size:11px;font-weight:700;color:#94a3b8;padding:0 7px}",
    ".tbtn{cursor:pointer;background:transparent;border:1px solid transparent;color:#cbd5e1;border-radius:999px;padding:4px 10px;font-size:11.5px;font-weight:700;transition:all .15s}",
    ".tbtn:hover,.tbtn.on{border-color:rgba(125,211,252,.45);background:rgba(56,189,248,.16);color:#fff}",
    ".micro-drop{position:absolute;border-radius:50%;pointer-events:none;background:radial-gradient(circle at 30% 28%,rgba(255,255,255,.72) 0%,rgba(165,243,252,.18) 28%,rgba(232,121,249,.12) 65%,rgba(56,189,248,.28) 100%);box-shadow:inset 0 0 6px rgba(255,255,255,.55),0 0 10px rgba(56,189,248,.18);opacity:.65}",
    ".orb{position:absolute;left:0;top:0;border-radius:50%;padding:10px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;cursor:grab;will-change:transform;backdrop-filter:blur(3px);-webkit-backdrop-filter:blur(3px);transition:box-shadow .25s}",
    ".orb:active{cursor:grabbing}",
    ".orb::before{content:'';position:absolute;top:7%;left:13%;width:44%;height:26%;border-radius:50%;background:radial-gradient(ellipse at center,rgba(255,255,255,.82) 0%,rgba(255,255,255,.28) 52%,rgba(255,255,255,0) 78%);transform:rotate(-26deg);pointer-events:none}",
    ".orb::after{content:'';position:absolute;bottom:8%;right:14%;width:34%;height:18%;border-radius:50%;background:radial-gradient(ellipse at center,rgba(186,230,253,.45) 0%,rgba(244,114,182,.22) 55%,rgba(255,255,255,0) 80%);transform:rotate(-24deg);pointer-events:none}",
    ".orb.bull{background:radial-gradient(circle at 50% 50%,rgba(255,255,255,.02) 44%,rgba(56,189,248,.11) 66%,rgba(52,211,153,.24) 84%,rgba(250,204,21,.22) 94%,rgba(167,139,250,.30) 100%);border:1.5px solid rgba(167,243,208,.72);box-shadow:inset 0 0 22px rgba(255,255,255,.24),inset -10px -12px 24px rgba(16,185,129,.28),inset 10px 10px 22px rgba(56,189,248,.24),0 8px 28px rgba(16,185,129,.20)}",
    ".orb.bear{background:radial-gradient(circle at 50% 50%,rgba(255,255,255,.02) 44%,rgba(244,114,182,.12) 66%,rgba(251,113,133,.25) 84%,rgba(251,146,60,.24) 94%,rgba(139,92,246,.30) 100%);border:1.5px solid rgba(253,164,175,.72);box-shadow:inset 0 0 22px rgba(255,255,255,.24),inset -10px -12px 24px rgba(244,63,94,.28),inset 10px 10px 22px rgba(232,121,249,.22),0 8px 28px rgba(244,63,94,.20)}",
    ".orb.flat{background:radial-gradient(circle at 50% 50%,rgba(255,255,255,.02) 44%,rgba(56,189,248,.12) 66%,rgba(129,140,248,.22) 84%,rgba(244,114,182,.20) 94%,rgba(45,212,191,.28) 100%);border:1.5px solid rgba(186,230,253,.70);box-shadow:inset 0 0 22px rgba(255,255,255,.24),inset -10px -12px 24px rgba(56,189,248,.25),inset 10px 10px 22px rgba(192,132,252,.22),0 8px 28px rgba(56,189,248,.18)}",
    ".orb.hero-idx{z-index:12;border-width:2.5px;border-color:rgba(255,255,255,.92);box-shadow:inset 0 0 30px rgba(255,255,255,.42),inset -14px -16px 32px rgba(56,189,248,.34),inset 14px 12px 28px rgba(244,114,182,.28),0 0 0 5px rgba(125,211,252,.14),0 0 48px rgba(56,189,248,.36)}",
    ".orb.hero-idx.bull{box-shadow:inset 0 0 30px rgba(255,255,255,.42),inset -14px -16px 32px rgba(16,185,129,.38),inset 14px 12px 28px rgba(250,204,21,.28),0 0 0 5px rgba(52,211,153,.18),0 0 52px rgba(16,185,129,.40)}",
    ".orb.hero-idx.bear{box-shadow:inset 0 0 30px rgba(255,255,255,.42),inset -14px -16px 32px rgba(244,63,94,.38),inset 14px 12px 28px rgba(251,146,60,.28),0 0 0 5px rgba(251,113,133,.18),0 0 52px rgba(244,63,94,.40)}",
    ".hero-badge{display:inline-block;padding:2px 8px;border-radius:999px;font-size:8.5px;font-weight:900;letter-spacing:.14em;text-transform:uppercase;background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.45);color:#fff;margin-bottom:3px;text-shadow:0 1px 4px rgba(0,0,0,.65)}",
    ".orb-cat{font-weight:800;letter-spacing:.10em;text-transform:uppercase;color:rgba(241,245,249,.82);margin-bottom:2px;text-shadow:0 1px 4px rgba(0,0,0,.75)}",
    ".orb-name{font-weight:900;letter-spacing:-.01em;color:#fff;line-height:1.12;text-shadow:0 2px 8px rgba(0,0,0,.85)}",
    ".hero-idx .orb-name{letter-spacing:.01em;text-shadow:0 0 14px rgba(255,255,255,.55),0 2px 8px rgba(0,0,0,.9)}",
    ".orb-price{font-family:ui-monospace,Consolas,monospace;font-weight:800;color:#f8fafc;margin-top:4px;text-shadow:0 1px 6px rgba(0,0,0,.85)}",
    ".orb-pct{font-family:ui-monospace,Consolas,monospace;font-weight:800;margin-top:2px;text-shadow:0 1px 6px rgba(0,0,0,.85)}",
    ".orb.bull .orb-pct{color:#6ee7b7}",
    ".orb.bear .orb-pct{color:#fda4af}",
    ".orb.flat .orb-pct{color:#7dd3fc}"
  ].join("\n");

  var stEl = document.createElement("style");
  stEl.textContent = CSS;
  document.head.appendChild(stEl);

  var arena = document.getElementById("bubbleArena");
  if (arena) {
    var hud = document.createElement("div");
    hud.className = "hud";
    hud.innerHTML = [
      '<div id="tfPills" class="grp-pill">',
      '<button type="button" class="tbtn on" data-tf="1d">1D %</button>',
      '<button type="button" class="tbtn" data-tf="10d">10D %</button>',
      '</div>'
    ].join("");
    arena.appendChild(hud);

    var side = document.createElement("div");
    side.id = "szPills";
    side.className = "side-bar";
    side.innerHTML = [
      '<span class="side-lbl">Size</span>',
      '<button type="button" class="tbtn" data-sz="0.78">S</button>',
      '<button type="button" class="tbtn on" data-sz="1.00">M</button>',
      '<button type="button" class="tbtn" data-sz="1.25">L</button>'
    ].join("");
    arena.appendChild(side);

    var drops = [
, [88, 22, 22], [81, 29, 11], [91, 34, 18], [86, 44, 10],
, [16, 82, 11], [9, 68, 9], [78, 80, 15], [83, 73, 10]
    ];
    drops.forEach(function (d) {
      var m = document.createElement("div");
      m.className = "micro-drop";
      m.style.left = d[0] + "%";
      m.style.top = d[1] + "%";
      m.style.width = d[2] + "px";
      m.style.height = d[2] + "px";
      arena.appendChild(m);
    });
  }

  var TF = "1d";
  var SIZE_MULT = 1.0;
  var ITEMS = new Array(0);
  var NODES = new Array(0);
  var DRAG_NODE = null;
  var DRAG_OFF_X = 0;
  var DRAG_OFF_Y = 0;
  var ANIM_ID = null;

  function isHeroIndex(it) {
    var sym = String(it.symbol || "").toUpperCase();
    var nm = String(it.name || "").toUpperCase();
    return sym === "^NSEI" || sym === "^BSESN" || nm === "NIFTY 50" || nm === "SENSEX" || nm === "BSE SENSEX";
  }

  function fmtInrPrice(it) {
    var p = Number(it.price || 0);
    if (it.symbol === "^INDIAVIX") return p.toFixed(2);
    return "Rs " + p.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  function getPct(it) {
    return TF === "10d" ? Number(it.pct_10d || 0) : Number(it.pct_1d || 0);
  }

  function moodClass(it) {
    var raw = getPct(it);
    var eff = it.invert ? -raw : raw;
    if (eff > 0.05) return "bull";
    if (eff < -0.05) return "bear";
    return "flat";
  }

  function calcRadius(it, arenaW, arenaH) {
    var n = Math.max(ITEMS.length, 5);
    var area = arenaW * arenaH;
    var idealR = Math.sqrt((area * 0.40) / (n * Math.PI));
    var mag = Math.min(Math.abs(getPct(it)), 8);
    var scale = 0.82 + Math.sqrt(mag) * 0.13;
    var heroMult = isHeroIndex(it) ? 1.28 : 0.94;
    var rawR = Math.round(idealR * scale * heroMult * SIZE_MULT);
    if (isHeroIndex(it)) return Math.max(68, Math.min(126, rawR));
    return Math.max(44, Math.min(92, rawR));
  }

  function applyTypography(el, r, hero) {
    var kids = el.children;
    kids.item(0).style.fontSize = Math.max(8, Math.round(r * (hero ? 0.105 : 0.115))) + "px";
    kids.item(1).style.fontSize = Math.max(13, Math.round(r * (hero ? 0.215 : 0.19))) + "px";
    kids.item(2).style.fontSize = Math.max(12, Math.round(r * (hero ? 0.175 : 0.16))) + "px";
    kids.item(3).style.fontSize = Math.max(12, Math.round(r * (hero ? 0.175 : 0.16))) + "px";
  }

  function buildArena() {
    var box = document.getElementById("bubbleArena");
    if (!box) return;
    if (ANIM_ID) { cancelAnimationFrame(ANIM_ID); ANIM_ID = null; }
    var oldOrbs = box.querySelectorAll(".orb");
    for (var z = 0; z < oldOrbs.length; z++) oldOrbs.item(z).remove();
    NODES = new Array(0);
    if (!ITEMS.length) return;

    var W = box.clientWidth || window.innerWidth || 1000;
    var H = box.clientHeight || (window.innerHeight - 54) || 600;
    var count = ITEMS.length;

    ITEMS.forEach(function (it, idx) {
      var hero = isHeroIndex(it);
      var r = calcRadius(it, W, H);
      var sym = String(it.symbol || "").toUpperCase();
      var cx, cy;
      if (sym === "^NSEI" || String(it.name || "").toUpperCase() === "NIFTY 50") {
        cx = W * 0.5 - r * 1.12;
        cy = H * 0.48;
      } else if (sym === "^BSESN" || String(it.name || "").toUpperCase().indexOf("SENSEX") >= 0) {
        cx = W * 0.5 + r * 1.12;
        cy = H * 0.48;
      } else {
        var angle = (idx / count) * Math.PI * 2;
        cx = W * 0.5 + Math.cos(angle) * Math.min(W * 0.28, 280);
        cy = H * 0.5 + Math.sin(angle) * Math.min(H * 0.24, 175);
      }

      var el = document.createElement("div");
      el.className = "orb " + moodClass(it) + (hero ? " hero-idx" : "");
      el.style.width = (r * 2) + "px";
      el.style.height = (r * 2) + "px";

      var cCat = document.createElement("div");
      if (hero) {
        cCat.className = "hero-badge";
        cCat.textContent = "BENCHMARK";
      } else {
        cCat.className = "orb-cat";
        cCat.textContent = it.category || "";
      }

      var cName = document.createElement("div");
      cName.className = "orb-name";
      cName.textContent = it.name;

      var cPrice = document.createElement("div");
      cPrice.className = "orb-price";
      cPrice.textContent = fmtInrPrice(it);

      var pct = getPct(it);
      var cPct = document.createElement("div");
      cPct.className = "orb-pct";
      cPct.textContent = (pct >= 0 ? "+" : "") + pct.toFixed(2) + "%";

      el.appendChild(cCat);
      el.appendChild(cName);
      el.appendChild(cPrice);
      el.appendChild(cPct);
      applyTypography(el, r, hero);
      box.appendChild(el);

      var node = {
        el: el,
        hero: hero,
        r: r,
        x: cx,
        y: cy,
        vx: (Math.random() - 0.5) * 0.8,
        vy: (Math.random() - 0.5) * 0.8
      };

      el.addEventListener("pointerdown", function (ev) {
        DRAG_NODE = node;
        var rect = box.getBoundingClientRect();
        DRAG_OFF_X = (ev.clientX - rect.left) - node.x;
        DRAG_OFF_Y = (ev.clientY - rect.top) - node.y;
        el.setPointerCapture(ev.pointerId);
      });
      el.addEventListener("pointermove", function (ev) {
        if (DRAG_NODE !== node) return;
        var rect = box.getBoundingClientRect();
        var nx = (ev.clientX - rect.left) - DRAG_OFF_X;
        var ny = (ev.clientY - rect.top) - DRAG_OFF_Y;
        node.vx = (nx - node.x) * 0.25;
        node.vy = (ny - node.y) * 0.25;
        node.x = Math.max(node.r + 8, Math.min(W - node.r - 8, nx));
        node.y = Math.max(node.r + 8, Math.min(H - node.r - 8, ny));
      });
      el.addEventListener("pointerup", function () {
        if (DRAG_NODE === node) DRAG_NODE = null;
      });
      NODES.push(node);
    });

    function tick() {
      var curW = box.clientWidth || W;
      var curH = box.clientHeight || H;
      var centerX = curW * 0.5;
      var centerY = curH * 0.49;
      for (var i = 0; i < NODES.length; i++) {
        var a = NODES.slice(i, i + 1).pop();
        if (DRAG_NODE !== a) {
          var pull = a.hero ? 0.00075 : 0.00032;
          a.vx += (centerX - a.x) * pull;
          a.vy += (centerY - a.y) * pull;
          a.vx += (Math.random() - 0.5) * 0.032;
          a.vy += (Math.random() - 0.5) * 0.032;
          a.vx *= 0.985;
          a.vy *= 0.985;
          a.x += a.vx;
          a.y += a.vy;
        }
        if (a.x - a.r < 64) { a.x = a.r + 64; a.vx = Math.abs(a.vx) * 0.8; }
        if (a.x + a.r > curW - 10) { a.x = curW - a.r - 10; a.vx = -Math.abs(a.vx) * 0.8; }
        if (a.y - a.r < 10) { a.y = a.r + 10; a.vy = Math.abs(a.vy) * 0.8; }
        if (a.y + a.r > curH - 10) { a.y = curH - a.r - 10; a.vy = -Math.abs(a.vy) * 0.8; }
      }
      for (var i = 0; i < NODES.length; i++) {
        for (var j = i + 1; j < NODES.length; j++) {
          var n1 = NODES.slice(i, i + 1).pop();
          var n2 = NODES.slice(j, j + 1).pop();
          var dx = n2.x - n1.x;
          var dy = n2.y - n1.y;
          var dist = Math.hypot(dx, dy) || 0.01;
          var minDist = n1.r + n2.r + 16;
          if (dist < minDist) {
            var overlap = (minDist - dist) * 0.5;
            var nx = dx / dist;
            var ny = dy / dist;
            if (DRAG_NODE !== n1) { n1.x -= nx * overlap; n1.y -= ny * overlap; }
            if (DRAG_NODE !== n2) { n2.x += nx * overlap; n2.y += ny * overlap; }
            var dvx = n2.vx - n1.vx;
            var dvy = n2.vy - n1.vy;
            var imp = (dvx * nx + dvy * ny) * 0.65;
            if (imp < 0) {
              if (DRAG_NODE !== n1) { n1.vx += imp * nx; n1.vy += imp * ny; }
              if (DRAG_NODE !== n2) { n2.vx -= imp * nx; n2.vy -= imp * ny; }
            }
          }
        }
      }
      for (var k = 0; k < NODES.length; k++) {
        var nd = NODES.slice(k, k + 1).pop();
        nd.el.style.transform = "translate3d(" + (nd.x - nd.r).toFixed(1) + "px," + (nd.y - nd.r).toFixed(1) + "px,0)";
      }
      ANIM_ID = requestAnimationFrame(tick);
    }
    ANIM_ID = requestAnimationFrame(tick);
  }

  function updateValuesInPlace(newItems) {
    if (!NODES.length || NODES.length !== newItems.length) {
      ITEMS = newItems;
      buildArena();
      return;
    }
    ITEMS = newItems;
    var box = document.getElementById("bubbleArena");
    var W = box ? box.clientWidth : 1000;
    var H = box ? box.clientHeight : 600;
    ITEMS.forEach(function (it, idx) {
      var hero = isHeroIndex(it);
      var nd = NODES.slice(idx, idx + 1).pop();
      var r = calcRadius(it, W, H);
      nd.r = r;
      nd.hero = hero;
      nd.el.className = "orb " + moodClass(it) + (hero ? " hero-idx" : "");
      nd.el.style.width = (r * 2) + "px";
      nd.el.style.height = (r * 2) + "px";
      var pct = getPct(it);
      var kids = nd.el.children;
      kids.item(2).textContent = fmtInrPrice(it);
      kids.item(3).textContent = (pct >= 0 ? "+" : "") + pct.toFixed(2) + "%";
      applyTypography(nd.el, r, hero);
    });
  }

  function mergeQuotes(baseArr, liveArr) {
    if (!baseArr || !baseArr.length) return liveArr || new Array(0);
    if (!liveArr || !liveArr.length) return baseArr;
    var bySym = {};
    liveArr.forEach(function (it) { bySym[it.symbol] = it; });
    return baseArr.map(function (b) { return bySym[b.symbol] ? bySym[b.symbol] : b; });
  }

  function loadQuotes() {
    if (document.visibilityState === "hidden") return;
    fetch("/results.json?v=" + Date.now(), { cache: "no-store" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (store) {
        var baseArr = (store && store.market_bubbles) ? store.market_bubbles : new Array(0);
        if (baseArr.length && !ITEMS.length) {
          updateValuesInPlace(baseArr);
        }
        return fetch("/api/live-quotes?v=" + Date.now(), { cache: "no-store" })
          .then(function (r2) { return r2.ok ? r2.json() : null; })
          .then(function (liveData) {
            var liveArr = (liveData && liveData.bubbles) ? liveData.bubbles : new Array(0);
            var merged = mergeQuotes(baseArr, liveArr);
            if (merged.length) updateValuesInPlace(merged);
          })
          .catch(function () {
            if (baseArr.length) updateValuesInPlace(baseArr);
          });
      })
      .catch(function () {});
  }

  document.querySelectorAll("#tfPills .tbtn").forEach(function (btn) {
    btn.onclick = function () {
      TF = btn.getAttribute("data-tf");
      document.querySelectorAll("#tfPills .tbtn").forEach(function (b) { b.classList.remove("on"); });
      btn.classList.add("on");
      updateValuesInPlace(ITEMS);
    };
  });

  document.querySelectorAll("#szPills .tbtn").forEach(function (btn) {
    btn.onclick = function () {
      SIZE_MULT = Number(btn.getAttribute("data-sz") || 1.0);
      document.querySelectorAll("#szPills .tbtn").forEach(function (b) { b.classList.remove("on"); });
      btn.classList.add("on");
      updateValuesInPlace(ITEMS);
    };
  });

  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState === "visible") loadQuotes();
  });

  loadQuotes();
  setInterval(loadQuotes, 30000);
})();
