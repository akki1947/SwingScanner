(function () {
  "use strict";
  if (window.__ssSnapLoaded) return;
  window.__ssSnapLoaded = true;

  var L = String.fromCharCode(60);
  var G = String.fromCharCode(62);
  var SL = String.fromCharCode(47);
  var SVG_NS = "http:" + SL + SL + "www.w3.org" + SL + "2000" + SL + "svg";
  var XHTML_NS = "http:" + SL + SL + "www.w3.org" + SL + "1999" + SL + "xhtml";

  var p = (location.pathname || "").toLowerCase();
  if (p.length > 1 && p.slice(-1) === "/") p = p.slice(0, -1);
  if (p && p.slice(-5) !== ".html" && p !== "/") p = p + ".html";

  var snapCss = [
    ".ss-snap-sep{width:1px;height:20px;background:#2a2e39;margin:0 4px;display:inline-block}",
    ".ss-cam-btn{display:inline-flex;align-items:center;justify-content:center;gap:6px;height:34px;padding:0 9px;border-radius:7px;border:1px solid transparent;background:transparent;color:#cbd5e1;cursor:pointer;font-family:inherit;font-size:12px;font-weight:600;transition:background .15s,color .15s,border-color .15s}",
    ".ss-cam-btn:hover,.ss-cam-btn.open{background:#2a2e39;color:#ffffff}",
    ".ss-cam-inline{border:1px solid #2a2e39;background:#131722;width:32px;height:32px;padding:0;border-radius:8px;color:#d1d4dc;flex-shrink:0}",
    ".ss-cam-inline:hover,.ss-cam-inline.open{background:#2a2e39;border-color:#434651;color:#ffffff}",
    "#ssSnapPop{position:fixed;top:56px;right:22px;width:276px;background:#1e222d;border:1px solid #2a2e39;border-radius:8px;box-shadow:0 14px 34px rgba(0,0,0,.74);padding:8px 0;z-index:9999;display:none;font-family:-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,sans-serif}",
    "#ssSnapPop.open{display:block}",
    ".ss-snap-hdr{padding:6px 16px 8px;font-size:11px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#787b86}",
    ".ss-snap-item{width:100%;display:flex;align-items:center;justify-content:space-between;padding:9px 16px;border:none;background:transparent;color:#d1d4dc;font-size:13.5px;font-weight:500;cursor:pointer;text-align:left}",
    ".ss-snap-item:hover{background:#2a2e39;color:#ffffff}",
    ".ss-snap-left{display:inline-flex;align-items:center;gap:11px}",
    ".ss-snap-key{font-size:12px;color:#787b86;font-family:ui-monospace,Consolas,monospace}",
    "#ssSnapToast{position:fixed;bottom:24px;left:50%;transform:translateX(-50%);background:#1e222d;border:1px solid #38bdf8;color:#f8fafc;padding:9px 18px;border-radius:999px;font-size:12.5px;font-weight:700;box-shadow:0 10px 28px rgba(0,0,0,.65);z-index:10000;opacity:0;pointer-events:none;transition:opacity .2s}",
    "#ssSnapToast.show{opacity:1}"
  ].join("\n");

  var sTag = document.createElement("style");
  sTag.textContent = snapCss;
  document.head.appendChild(sTag);

  function camSvgHtml(sz) {
    return (
      L + 'svg width="' + sz + '" height="' + sz + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"' + G +
      L + 'path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"' + SL + G +
      L + 'circle cx="12" cy="13" r="4"' + SL + G +
      L + SL + "svg" + G
    );
  }

  var pop = document.createElement("div");
  pop.id = "ssSnapPop";
  pop.innerHTML = [
    L + 'div id="ssSnapTitle" class="ss-snap-hdr"' + G + "CHART SNAPSHOT" + L + SL + "div" + G,
    L + 'button type="button" id="ssSnapDl" class="ss-snap-item"' + G +
      L + 'span class="ss-snap-left"' + G +
        L + 'svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"' + G +
          L + 'path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"' + SL + G +
          L + 'polyline points="7 10 12 15 17 10"' + SL + G +
          L + 'line x1="12" y1="15" x2="12" y2="3"' + SL + G +
        L + SL + "svg" + G +
        L + "span" + G + "Download image" + L + SL + "span" + G +
      L + SL + "span" + G +
      L + 'span class="ss-snap-key"' + G + "Ctrl + Alt + S" + L + SL + "span" + G +
    L + SL + "button" + G,
    L + 'button type="button" id="ssSnapCp" class="ss-snap-item"' + G +
      L + 'span class="ss-snap-left"' + G +
        L + 'svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"' + G +
          L + 'rect x="9" y="9" width="13" height="13" rx="2" ry="2"' + SL + G +
          L + 'path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"' + SL + G +
        L + SL + "svg" + G +
        L + "span" + G + "Copy image" + L + SL + "span" + G +
      L + SL + "span" + G +
      L + 'span class="ss-snap-key"' + G + "Ctrl + Shift + S" + L + SL + "span" + G +
    L + SL + "button" + G
  ].join("");
  document.body.appendChild(pop);

  var toast = document.createElement("div");
  toast.id = "ssSnapToast";
  document.body.appendChild(toast);
  function showToast(msg) {
    toast.textContent = msg;
    toast.classList.add("show");
    setTimeout(function () { toast.classList.remove("show"); }, 2400);
  }

  var ACTIVE_MODE = "AUTO";
  var ACTIVE_BTN = null;

  function closePop() {
    pop.classList.remove("open");
    if (ACTIVE_BTN) {
      ACTIVE_BTN.classList.remove("open");
      ACTIVE_BTN = null;
    }
  }

  function openMenuFor(btnEl, mode, titleText) {
    var wasSame = (ACTIVE_BTN === btnEl && pop.classList.contains("open"));
    closePop();
    if (wasSame) return;
    ACTIVE_MODE = mode;
    ACTIVE_BTN = btnEl;
    btnEl.classList.add("open");
    var hdr = document.getElementById("ssSnapTitle");
    if (hdr) hdr.textContent = titleText || "CHART SNAPSHOT";
    var r = btnEl.getBoundingClientRect();
    var topPos = Math.min(window.innerHeight - 130, Math.round(r.bottom + 8));
    var rightPos = Math.max(16, Math.round(window.innerWidth - r.right));
    pop.style.top = topPos + "px";
    pop.style.right = rightPos + "px";
    pop.classList.add("open");
  }

  document.addEventListener("click", function (ev) {
    if (!pop.contains(ev.target) && (!ACTIVE_BTN || !ACTIVE_BTN.contains(ev.target))) {
      closePop();
    }
  });

  function makeInlineCamBtn(mode, titleText, labelText) {
    var b = document.createElement("button");
    b.type = "button";
    b.className = "ss-cam-btn ss-cam-inline";
    b.setAttribute("data-snap-mode", mode);
    b.title = titleText;
    b.innerHTML = camSvgHtml(15) + (labelText ? (L + "span" + G + labelText + L + SL + "span" + G) : "");
    b.addEventListener("click", function (ev) {
      ev.stopPropagation();
      openMenuFor(b, mode, titleText);
    });
    return b;
  }

  function injectButtons() {
    var cats = document.getElementById("ssCats");
    if (cats && !document.getElementById("ssSnapBtn") && (p === "/home.html")) {
      var sep = document.createElement("span");
      sep.className = "ss-snap-sep";
      var topBtn = document.createElement("button");
      topBtn.id = "ssSnapBtn";
      topBtn.type = "button";
      topBtn.className = "ss-cam-btn";
      topBtn.title = "Take a snapshot";
      topBtn.innerHTML = camSvgHtml(18);
      topBtn.addEventListener("click", function (ev) {
        ev.stopPropagation();
        openMenuFor(topBtn, "AUTO", "CHART SNAPSHOT");
      });
      cats.appendChild(sep);
      cats.appendChild(topBtn);
    }

    // 1. Relative Rotation Quadrant Map header (.rrg-head on sector-pulse & indices-pulse)
    var rrgHeads = document.querySelectorAll(".rrg-head");
    for (var i = 0; i < rrgHeads.length; i++) {
      var rh = rrgHeads.item(i);
      if (!rh.querySelector('[data-snap-mode="RRG"]')) {
        rh.appendChild(makeInlineCamBtn("RRG", "QUADRANT MAP SNAPSHOT"));
      }
    }

    // 2. Indices Pulse Table toolbar (.controls-right on indices-pulse)
    var paneHds = document.querySelectorAll(".pane-hd"); for (var k = 0; k < paneHds.length; k++) { var ph = paneHds.item(k); var pm = "PANE_" + k; if (!ph.querySelector("[data-snap-mode]")) { var bPane = makeInlineCamBtn(pm, (k === 0 ? "INDUSTRIES PULSE SNAPSHOT" : "SUBGROUPS PULSE SNAPSHOT")); bPane.style.marginLeft = "auto"; ph.appendChild(bPane); } } var srHead = document.querySelector(".sr-head-row"); if (srHead && !srHead.querySelector("[data-snap-mode]")) { srHead.appendChild(makeInlineCamBtn("RACE", "SECTOR TRAJECTORY SNAPSHOT")); } var siBar = document.querySelector(".si-bar"); if (siBar && !siBar.querySelector("[data-snap-mode]")) { siBar.appendChild(makeInlineCamBtn("INF", "SECTOR INFLECTION SNAPSHOT")); } var ctrlRight = document.querySelector(".controls-right");
    if (ctrlRight && !ctrlRight.querySelector('[data-snap-mode="TABLE"]')) {
      ctrlRight.appendChild(makeInlineCamBtn("TABLE", "INDICES PULSE SNAPSHOT"));
    }

    // 3. Sector Pulse Matrix header (.mtx-head on sector-pulse)
    var mtxHead = document.querySelector(".mtx-head");
    if (mtxHead && !mtxHead.querySelector('[data-snap-mode="TABLE"]')) {
      var pillsRow = mtxHead.querySelector(".pills");
      if (pillsRow) {
        pillsRow.appendChild(makeInlineCamBtn("TABLE", "SECTOR PULSE SNAPSHOT"));
      }
    }
  }

  injectButtons();
  var obs = new MutationObserver(injectButtons);
  obs.observe(document.body, { childList: true, subtree: true });

  function stampStr() {
    var d = new Date();
    var pad = function (n) { return n < 10 ? "0" + n : "" + n; };
    return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()) + "_" + pad(d.getHours()) + pad(d.getMinutes());
  }

  function addFooterBar(ctx, W, H, subtitle) {
    ctx.fillStyle = "#070b14";
    ctx.fillRect(0, H, W, 44);
    ctx.strokeStyle = "#1e293b";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(0, H);
    ctx.lineTo(W, H);
    ctx.stroke();
    ctx.textAlign = "left";
    ctx.font = "800 13px Inter,Segoe UI,sans-serif";
    ctx.fillStyle = "#f8fafc";
    ctx.fillText("SwingScanner  |  " + subtitle, 20, H + 22);
    ctx.textAlign = "right";
ctx.font = "600 12px Consolas,monospace";
ctx.fillStyle = "#94a3b8";
ctx.fillText("Presented by: Faiz Akram  |  " + new Date().toLocaleString("en-IN"), W - 20, H + 22);
}
function renderBubbleCanvas(arena) {
var rect = arena.getBoundingClientRect();
var W = Math.max(800, Math.round(rect.width));
var H = Math.max(500, Math.round(rect.height));
var dpr = 2;
var cv = document.createElement("canvas");
cv.width = W * dpr;
cv.height = (H + 44) * dpr;
var ctx = cv.getContext("2d");
ctx.scale(dpr, dpr);
var bg = ctx.createRadialGradient(W * 0.5, H * 0.44, 20, W * 0.5, H * 0.44, Math.max(W, H) * 0.72);
bg.addColorStop(0, "#0c1729");
bg.addColorStop(0.6, "#050912");
bg.addColorStop(1, "#020408");
ctx.fillStyle = bg;
ctx.fillRect(0, 0, W, H + 44);
var drops = arena.querySelectorAll(".micro-drop");
for (var m = 0; m < drops.length; m++) {
var dr = drops.item(m).getBoundingClientRect();
var mx = dr.left - rect.left + dr.width * 0.5;
var my = dr.top - rect.top + dr.height * 0.5;
var mr = dr.width * 0.5;
var mg = ctx.createRadialGradient(mx - mr * 0.3, my - mr * 0.3, 1, mx, my, mr);
mg.addColorStop(0, "rgba(255,255,255,0.7)");
mg.addColorStop(0.5, "rgba(165,243,252,0.22)");
mg.addColorStop(1, "rgba(56,189,248,0.28)");
ctx.beginPath();
ctx.arc(mx, my, mr, 0, Math.PI * 2);
ctx.fillStyle = mg;
ctx.fill();
}
var orbs = Array.prototype.slice.call(arena.querySelectorAll(".orb"));
orbs.sort(function (a, b) {
return (a.classList.contains("hero-idx") ? 1 : 0) - (b.classList.contains("hero-idx") ? 1 : 0);
});
orbs.forEach(function (el) {
var rct = el.getBoundingClientRect();
var cx = rct.left - rect.left + rct.width * 0.5;
var cy = rct.top - rect.top + rct.height * 0.5;
var r = rct.width * 0.5;
var isHero = el.classList.contains("hero-idx");
var isBull = el.classList.contains("bull");
var isBear = el.classList.contains("bear");
if (isHero) {
ctx.beginPath();
ctx.arc(cx, cy, r + 5, 0, Math.PI * 2);
ctx.strokeStyle = isBull ? "rgba(52,211,153,0.28)" : (isBear ? "rgba(251,113,133,0.28)" : "rgba(125,211,252,0.26)");
ctx.lineWidth = 4;
ctx.stroke();
}
var g = ctx.createRadialGradient(cx, cy, r * 0.38, cx, cy, r);
g.addColorStop(0, "rgba(255,255,255,0.02)");
if (isBull) {
g.addColorStop(0.66, "rgba(56,189,248,0.12)");
g.addColorStop(0.86, "rgba(52,211,153,0.26)");
g.addColorStop(1, "rgba(167,139,250,0.32)");
} else if (isBear) {
g.addColorStop(0.66, "rgba(244,114,182,0.13)");
g.addColorStop(0.86, "rgba(251,113,133,0.27)");
g.addColorStop(1, "rgba(139,92,246,0.32)");
} else {
g.addColorStop(0.66, "rgba(56,189,248,0.12)");
g.addColorStop(0.86, "rgba(129,140,248,0.24)");
g.addColorStop(1, "rgba(45,212,191,0.30)");
}
ctx.beginPath();
ctx.arc(cx, cy, r, 0, Math.PI * 2);
ctx.fillStyle = g;
ctx.fill();
ctx.lineWidth = isHero ? 2.4 : 1.5;
ctx.strokeStyle = isHero ? "rgba(255,255,255,0.92)" : (isBull ? "rgba(167,243,208,0.75)" : (isBear ? "rgba(253,164,175,0.75)" : "rgba(186,230,253,0.72)"));
ctx.stroke();
ctx.save();
ctx.translate(cx - r * 0.42, cy - r * 0.56);
ctx.rotate(-0.45);
var sg = ctx.createRadialGradient(0, 0, 1, 0, 0, r * 0.36);
sg.addColorStop(0, "rgba(255,255,255,0.82)");
sg.addColorStop(0.6, "rgba(255,255,255,0.22)");
sg.addColorStop(1, "rgba(255,255,255,0)");
ctx.fillStyle = sg;
ctx.beginPath();
ctx.ellipse(0, 0, r * 0.36, r * 0.18, 0, 0, Math.PI * 2);
ctx.fill();
ctx.restore();
var kids = el.children;
var catTxt = kids.item(0) ? kids.item(0).textContent : "";
var nmTxt = kids.item(1) ? kids.item(1).textContent : "";
var prTxt = kids.item(2) ? kids.item(2).textContent : "";
var pcTxt = kids.item(3) ? kids.item(3).textContent : "";
ctx.textAlign = "center";
ctx.textBaseline = "middle";
ctx.font = "800 " + Math.max(8, Math.round(r * 0.11)) + "px Inter,Segoe UI,sans-serif";
ctx.fillStyle = isHero ? "#ffffff" : "rgba(241,245,249,0.82)";
ctx.fillText(catTxt, cx, cy - r * 0.36);
ctx.font = "900 " + Math.max(13, Math.round(r * (isHero ? 0.215 : 0.19))) + "px Inter,Segoe UI,sans-serif";
ctx.fillStyle = "#ffffff";
ctx.fillText(nmTxt, cx, cy - r * 0.08);
ctx.font = "800 " + Math.max(12, Math.round(r * (isHero ? 0.175 : 0.16))) + "px Consolas,monospace";
ctx.fillStyle = "#f8fafc";
ctx.fillText(prTxt, cx, cy + r * 0.20);
ctx.fillStyle = isBull ? "#6ee7b7" : (isBear ? "#fda4af" : "#7dd3fc");
ctx.fillText(pcTxt, cx, cy + r * 0.44);
});
addFooterBar(ctx, W, H, "Market Pulse Snapshot");
return Promise.resolve(cv);
}
function renderRrgSvgCanvas(rrgBox) {
var svgEl = rrgBox.querySelector("svg:not([viewBox=\"0 0 24 24\"])");
if (!svgEl) return renderElementDomCanvas(rrgBox, "Relative Rotation Quadrant Map");
var rect = svgEl.getBoundingClientRect();
var W = Math.max(860, Math.round(rect.width || 860));
var H = Math.max(460, Math.round(rect.height || 520));
var cloneSvg = svgEl.cloneNode(true);
cloneSvg.setAttribute("xmlns", SVG_NS);
cloneSvg.setAttribute("width", W);
cloneSvg.setAttribute("height", H);
var xml = new XMLSerializer().serializeToString(cloneSvg);
var titleEl = rrgBox.querySelector(".rrg-title");
var heading = titleEl ? titleEl.textContent : "Relative Rotation Quadrant Map";
return new Promise(function (resolve) {
var img = new Image();
img.onload = function () {
var dpr = 2;
var topPad = 48;
var cv = document.createElement("canvas");
cv.width = W * dpr;
cv.height = (H + topPad + 44) * dpr;
var ctx = cv.getContext("2d");
ctx.scale(dpr, dpr);
ctx.fillStyle = "#060911";
ctx.fillRect(0, 0, W, H + topPad + 44);
ctx.textAlign = "left";
ctx.font = "800 16px Inter,Segoe UI,sans-serif";
ctx.fillStyle = "#f8fafc";
ctx.fillText(heading, 20, 30);
ctx.drawImage(img, 0, topPad, W, H);
addFooterBar(ctx, W, H + topPad, "RRG Quadrant Map");
resolve(cv);
};
img.onerror = function () {
resolve(renderElementDomCanvas(rrgBox, heading));
};
img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(xml);
});
}
function renderElementDomCanvas(targetEl, subtitle) {
var rect = targetEl.getBoundingClientRect();
var W = Math.max(960, Math.round(rect.width));
var H = Math.max(420, Math.round(rect.height + 36));
var clone = targetEl.cloneNode(true);
// Strip inline snapshot buttons & ensure every nested SVG has explicit xmlns for valid XHTML
var btns = clone.querySelectorAll(".ss-cam-btn");
for (var b = 0; b < btns.length; b++) btns.item(b).remove();
var svgs = clone.querySelectorAll("svg");
for (var s = 0; s < svgs.length; s++) {
svgs.item(s).setAttribute("xmlns", SVG_NS);
}
var styles = "";
var sheets = document.querySelectorAll("style");
for (var i = 0; i < sheets.length; i++) {
styles += sheets.item(i).textContent + "\n";
}
var wrapHtml =
L + 'div xmlns="' + XHTML_NS + '" style="background:#050811;color:#f8fafc;padding:20px;font-family:Segoe UI,Arial,sans-serif"' + G +
L + "style" + G + styles + L + SL + "style" + G +
clone.outerHTML +
L + SL + "div" + G;
var svgStr =
L + 'svg xmlns="' + SVG_NS + '" width="' + W + '" height="' + H + '"' + G +
L + 'foreignObject width="100%" height="100%"' + G +
wrapHtml +
L + SL + "foreignObject" + G +
L + SL + "svg" + G;
return new Promise(function (resolve) {
var img = new Image();
img.onload = function () {
var dpr = 2;
var cv = document.createElement("canvas");
cv.width = W * dpr;
cv.height = (H + 44) * dpr;
var ctx = cv.getContext("2d");
ctx.scale(dpr, dpr);
ctx.fillStyle = "#050811";
ctx.fillRect(0, 0, W, H + 44);
ctx.drawImage(img, 0, 0, W, H);
addFooterBar(ctx, W, H, subtitle || document.title);
resolve(cv);
};
img.onerror = function () {
var cv = document.createElement("canvas");
cv.width = 1200;
cv.height = 240;
var ctx = cv.getContext("2d");
ctx.fillStyle = "#050811";
ctx.fillRect(0, 0, 1200, 240);
addFooterBar(ctx, 1200, 196, subtitle || document.title);
resolve(cv);
};
img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svgStr);
});
}
function captureCanvas(mode) {
var arena = document.getElementById("bubbleArena");
if (arena) return renderBubbleCanvas(arena);
if (mode === "RRG") {
var rrg = document.querySelector(".rrg-box");
if (rrg) return renderRrgSvgCanvas(rrg);
}
if (mode === "TABLE") {
var tbl = document.querySelector(".matrix-box") || document.querySelector(".sp-grid") || document.getElementById("root");
if (tbl) return renderElementDomCanvas(tbl, document.title);
}
if (mode && mode.indexOf("PANE_") === 0) { var pIdx = Number(mode.split("_")[1] || 0); var panes = document.querySelectorAll(".pane"); if (panes.item(pIdx)) return renderElementDomCanvas(panes.item(pIdx), pIdx === 0 ? "Industries Pulse" : "Subgroups Pulse"); } if (mode === "RACE" && document.getElementById("srPaperCard")) return renderElementDomCanvas(document.getElementById("srPaperCard"), "Sector Trajectory (Rs 100 Index)"); if (mode === "INF" && document.querySelector(".si-shell")) return renderElementDomCanvas(document.querySelector(".si-shell"), "Sector Inflection & Conviction"); var rootEl = document.getElementById("root") || document.querySelector(".wrap") || document.body;
return renderElementDomCanvas(rootEl, document.title);
}
function getFilePrefix(mode) {
if (p === "/home.html") return "Market_Pulse";
if (mode === "RRG") return (p === "/sector-pulse.html") ? "Sector_RRG_Map" : "Indices_RRG_Map";
if (p === "/sector-pulse.html") return "Sector_Pulse";
if (p === "/indices-pulse.html") return "Indices_Pulse"; if (p === "/sector-race.html") return "Sector_Trajectory"; if (p === "/sector-inflection.html") return "Sector_Inflection";
if (mode === "PANE_0") return "Industries_Pulse"; if (mode === "PANE_1") return "Subgroups_Pulse"; return "Industry_Pulse";
}
function downloadSnap() {
var mode = ACTIVE_MODE;
closePop();
captureCanvas(mode).then(function (cv) {
var a = document.createElement("a");
a.download = "SwingScanner_" + getFilePrefix(mode) + "_" + stampStr() + ".png";
a.href = cv.toDataURL("image/png");
document.body.appendChild(a);
a.click();
a.remove();
showToast("Snapshot downloaded");
});
}
function copySnap() {
var mode = ACTIVE_MODE;
closePop();
captureCanvas(mode).then(function (cv) {
if (!navigator.clipboard || !window.ClipboardItem) {
showToast("Clipboard image unsupported - downloading instead");
downloadSnap();
return;
}
cv.toBlob(function (blob) {
if (!blob) return;
navigator.clipboard.write([new ClipboardItem({ "image/png": blob })])
.then(function () { showToast("Snapshot copied to clipboard"); })
.catch(function () { showToast("Copy blocked - downloading instead"); downloadSnap(); });
}, "image/png");
});
}
var dlBtn = document.getElementById("ssSnapDl");
var cpBtn = document.getElementById("ssSnapCp");
if (dlBtn) dlBtn.addEventListener("click", downloadSnap);
if (cpBtn) cpBtn.addEventListener("click", copySnap);
document.addEventListener("keydown", function (ev) {
if (ev.ctrlKey && ev.altKey && (ev.key === "s" || ev.key === "S")) {
ev.preventDefault();
ACTIVE_MODE = "AUTO";
downloadSnap();
} else if (ev.ctrlKey && ev.shiftKey && (ev.key === "s" || ev.key === "S")) {
ev.preventDefault();
ACTIVE_MODE = "AUTO";
copySnap();
} else if (ev.key === "Escape") {
closePop();
}
});
})();
