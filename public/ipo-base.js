(function () {
  "use strict";

  var T = {
    bg: "#070b12", surface: "#0e1522", surfaceAlt: "#141e30",
    border: "#1c2a42", borderHi: "#2f466b", text: "#f8fafc",
    sub: "#94a3b8", muted: "#64748b", cyan: "#38bdf8",
    cyanBg: "rgba(56,189,248,0.14)", green: "#10b981",
    greenBg: "rgba(16,185,129,0.15)", amber: "#f59e0b",
    amberBg: "rgba(245,158,11,0.15)", rose: "#f43f5e",
    roseBg: "rgba(244,63,94,0.15)", violet: "#818cf8",
    violetBg: "rgba(129,140,248,0.15)"
  };

  var S = {
    data: null, err: "", tf: "1D", tab: "ALL_1Y",
    act: "ALL", ipoType: "ALL", capCat: "ALL",
    sec: "All Sectors", st: "ALL", day: "ALL",
    iss: "ALL", q: "", sort: "ACTION", pick: null,
    sumCat: "ALL", histSym: ""
  };

  function h(tag, css, props, kids) {
    var n = document.createElement(tag);
    if (css) n.style.cssText = css;
    if (props) {
      Object.keys(props).forEach(function (k) {
        if (k === "text") n.textContent = props[k];
        else if (k.indexOf("on") === 0) n[k] = props[k];
        else n.setAttribute(k, props[k]);
      });
    }
    if (kids) {
      kids.forEach(function (c) {
        if (c !== null && c !== undefined) n.appendChild(typeof c === "string" ? document.createTextNode(c) : c);
      });
    }
    return n;
  }

  function makeDropdown(label, val, options, onChange) {
    var sel = h("select", "background:" + T.bg + ";color:" + T.text + ";border:1px solid " + T.borderHi + ";border-radius:8px;padding:6px 10px;font-size:12px;font-weight:700;cursor:pointer;outline:none;", {
      onchange: function (ev) { onChange(ev.target.value); }
    }, options.map(function (o) { return h("option", null, { value: o.v, text: o.t }); }));
    sel.value = val;
    return h("label", "display:inline-flex;flex-direction:column;gap:4px;", null, [
      h("span", "font-size:9.5px;font-weight:800;letter-spacing:0.07em;color:" + T.muted + ";text-transform:uppercase;", { text: label }),
      sel
    ]);
  }

  function tvUrl(sym) { return "https://www." + "tradingview.com/chart/?symbol=NSE%3A" + encodeURIComponent(String(sym || "").trim().toUpperCase()); }
  function inr(v) {
    return "Rs " + Number(v || 0).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  function actionStyle(af) {
    if (af === "BUY") return { c: T.green, bg: T.greenBg, bdr: "rgba(16,185,129,0.45)" };
    if (af === "WATCH") return { c: T.amber, bg: T.amberBg, bdr: "rgba(245,158,11,0.45)" };
    return { c: T.rose, bg: T.roseBg, bdr: "rgba(244,63,94,0.45)" };
  }

  function statusLabel(st) {
    if (st === "BREAKING_OUT") return { t: "BREAKING OUT", c: T.cyan, bg: T.cyanBg };
    if (st === "READY") return { t: "READY PIVOT", c: T.green, bg: T.greenBg };
    if (st === "FORMING") return { t: "BASE FORMING", c: T.amber, bg: T.amberBg };
    if (st === "NEW_LISTING") return { t: "NEW LISTING", c: T.violet, bg: T.violetBg };
    if (st === "WATCHLIST") return { t: "PULLBACK >15%", c: T.sub, bg: T.surfaceAlt };
    return { t: "INVALIDATED", c: T.rose, bg: T.roseBg };
  }

  function getCohortList() {
    if (!S.data) return [];
    var rec = S.tf === "1H" ? (S.data.recent_1h || []) : (S.data.recent_1d || []);
    var yng = S.data.young_ipos || [];
    if (S.tab === "RECENT") return rec;
    if (S.tab === "YOUNG") return yng;
    return rec.concat(yng);
  }

  function applyFilters(list) {
    var q = S.q.trim().toUpperCase();
    var actRank = { BUY: 0, WATCH: 1, AVOID: 2 };
    var stRank = { BREAKING_OUT: 0, READY: 1, FORMING: 2, NEW_LISTING: 3, WATCHLIST: 4, FAILED: 5 };
    return list.filter(function (x) {
      var af = x.action_flag || "WATCH";
      if (q && x.symbol.toUpperCase().indexOf(q) === -1) return false;
      if (S.act !== "ALL" && af !== S.act) return false;
      if (S.ipoType !== "ALL" && (x.ipo_type || "Main Board") !== S.ipoType) return false;
      if (S.capCat !== "ALL" && (x.cap_category || "Small Cap") !== S.capCat) return false;
      if (S.sec !== "All Sectors" && (x.sector || "Industrials & Other") !== S.sec) return false;
      if (S.st !== "ALL" && x.status !== S.st) return false;
      if (S.day === "NEW_1_4" && (x.listing_days < 1 || x.listing_days > 4)) return false;
      if (S.day === "D1_15" && (x.listing_days < 1 || x.listing_days > 15)) return false;
      if (S.day === "D16_30" && (x.listing_days < 16 || x.listing_days > 30)) return false;
      if (S.day === "D31_45" && (x.listing_days < 31 || x.listing_days > 45)) return false;
      if (S.day === "D46_60" && (x.listing_days < 46 || x.listing_days > 60)) return false;
      if (S.day === "GT_60" && x.listing_days <= 60) return false;
      if (S.day === "GT_100" && x.listing_days <= 100) return false;
      if (S.day === "GT_200" && x.listing_days <= 200) return false;
      if (S.iss !== "ALL") {
        if (x.issue_gain_pct === null || x.issue_gain_pct === undefined || !(x.issue_price && x.issue_price > 0)) return false;
        var absG = Math.abs(Number(x.issue_gain_pct));
        if (S.iss === "P0_10" && !(absG >= 0 && absG <= 10)) return false;
        if (S.iss === "P11_20" && !(absG > 10 && absG <= 20)) return false;
        if (S.iss === "P21_30" && !(absG > 20 && absG <= 30)) return false;
        if (S.iss === "GT_30" && !(absG > 30)) return false;
      }
      return true;
    }).slice().sort(function (a, b) {
      if (S.sort === "NEWEST") return a.listing_days - b.listing_days;
      if (S.sort === "GAIN") return (b.issue_gain_pct || -999) - (a.issue_gain_pct || -999);
      if (S.sort === "DEPTH") return b.base_depth_pct - a.base_depth_pct;
      if (S.sort === "VOL") return (a.vol_contraction || 9) - (b.vol_contraction || 9);
      var ra = actRank[a.action_flag || "WATCH"];
      var rb = actRank[b.action_flag || "WATCH"];
      if (ra !== rb) return ra - rb;
      var sa = stRank[a.status] !== undefined ? stRank[a.status] : 9;
      var sb = stRank[b.status] !== undefined ? stRank[b.status] : 9;
      return sa !== sb ? sa - sb : a.listing_days - b.listing_days;
    });
  }

  function renderSummaryAndHistory(container) {
    var allIssued = ((S.data.recent_1d || []).concat(S.data.young_ipos || [])).filter(function (x) {
      return (x.issue_price || 0) > 0 && x.issue_gain_pct !== null && x.issue_gain_pct !== undefined;
    });

    var tot = allIssued.length;
    var wCnt = allIssued.filter(function (it) { return Number(it.issue_gain_pct) >= 0; }).length;
    var lCnt = tot - wCnt;
    var wPct = tot > 0 ? Math.round((wCnt / tot) * 1000) / 10 : 0;
    var lPct = tot > 0 ? Math.round((100 - wPct) * 10) / 10 : 0;

    var filteredWL = allIssued.filter(function (x) {
      var isW = Number(x.issue_gain_pct) >= 0;
      if (S.sumCat === "Winner" && !isW) return false;
      if (S.sumCat === "Loser" && isW) return false;
      return true;
    }).slice().sort(function (a, b) { return Number(b.issue_gain_pct) - Number(a.issue_gain_pct); });

    // 1. Winner vs Loser Pie Chart Card (No Month-Wise / Week-Wise Filter)
    var r = 64, cx = 85, cy = 85, circ = 2 * Math.PI * r;
    var wDash = (wPct / 100) * circ;
    var lDash = (lPct / 100) * circ;

    var pieBox = h("div", "display:flex;align-items:center;gap:24px;flex-wrap:wrap;");
    var svgWrap = h("div", "position:relative;width:170px;height:170px;flex-shrink:0;");
    svgWrap.innerHTML =
      '<svg width="170" height="170" viewBox="0 0 170 170">' +
      '<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '" fill="none" stroke="' + T.surfaceAlt + '" stroke-width="22"></circle>' +
      '<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '" fill="none" stroke="' + T.rose + '" stroke-width="22" stroke-dasharray="' + lDash.toFixed(1) + ' ' + circ.toFixed(1) + '" stroke-dashoffset="-' + wDash.toFixed(1) + '" transform="rotate(-90 ' + cx + ' ' + cy + ')"></circle>' +
      '<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '" fill="none" stroke="' + T.green + '" stroke-width="22" stroke-dasharray="' + wDash.toFixed(1) + ' ' + circ.toFixed(1) + '" transform="rotate(-90 ' + cx + ' ' + cy + ')"></circle>' +
      '</svg>';
    svgWrap.appendChild(h("div", "position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;", null, [
      h("div", "font-size:21px;font-weight:900;color:" + T.green, { text: wPct.toFixed(1) + "%" }),
      h("div", "font-size:10px;font-weight:800;letter-spacing:0.06em;color:" + T.muted, { text: "WINNERS" })
    ]));
    pieBox.appendChild(svgWrap);

    var catCards = h("div", "display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;flex:1;", null, [
      { id: "Winner", title: "Winner (>= Issue Price)", cnt: wCnt, pct: wPct, c: T.green, bg: T.greenBg },
      { id: "Loser", title: "Loser (< Issue Price)", cnt: lCnt, pct: lPct, c: T.rose, bg: T.roseBg }
    ].map(function (cc) {
      var isSel = S.sumCat === cc.id;
      return h("div", "background:" + (isSel ? cc.bg : T.bg) + ";border:1px solid " + (isSel ? cc.c : T.border) + ";border-left:4px solid " + cc.c + ";border-radius:12px;padding:16px 18px;cursor:pointer;display:flex;justify-content:space-between;align-items:center;", {
        onclick: function () { S.sumCat = (S.sumCat === cc.id ? "ALL" : cc.id); render(); }
      }, [
        h("div", null, null, [
          h("div", "font-size:14px;font-weight:800;color:" + cc.c, { text: cc.title }),
          h("div", "font-size:12px;color:" + T.sub + ";margin-top:4px;", { text: cc.cnt + " of " + tot + " IPOs (Click to filter)" })
        ]),
        h("div", "font-size:26px;font-weight:900;color:" + cc.c, { text: cc.pct.toFixed(1) + "%" })
      ]);
    }));
    pieBox.appendChild(catCards);

    container.appendChild(h("div", "background:" + T.surface + ";border:1px solid " + T.border + ";border-radius:14px;padding:20px;margin-bottom:16px;", null, [
      h("div", "margin-bottom:16px;", null, [
h("h2", "margin:0;font-size:18px;font-weight:800;", { text: "IPO Winner vs Loser Summary" }),
h("div", "font-size:12px;color:" + T.sub + ";margin-top:3px;", { text: "Winner = Current Price >= Issue Price | Loser = Current Price < Issue Price" })
]),
pieBox
]));
// 2. IPO Performance History Tracker (No Dropdown, No Hardcoded Stock, No Benchmarks)
var querySym = String(S.histSym || "").trim().toUpperCase();
var selStock = null;
if (querySym) {
for (var si = 0; si < allIssued.length; si++) {
if (allIssued[si].symbol.toUpperCase() === querySym) { selStock = allIssued[si]; break; }
}
if (!selStock) {
for (var sj = 0; sj < allIssued.length; sj++) {
if (allIssued[sj].symbol.toUpperCase().indexOf(querySym) !== -1) { selStock = allIssued[sj]; break; }
}
}
}
var dlId = "ipo-hist-datalist";
var dataListEl = h("datalist", null, { id: dlId }, allIssued.slice().sort(function (a, b) {
return a.symbol.localeCompare(b.symbol);
}).map(function (st) {
return h("option", null, { value: st.symbol });
}));
var searchCapsule = h("div", "display:inline-flex;align-items:center;gap:8px;background:" + T.bg + ";border:1px solid " + T.borderHi + ";border-radius:999px;padding:6px 14px;", null, [
h("span", "font-size:10px;font-weight:800;letter-spacing:0.06em;color:" + T.cyan, { text: "SEARCH" }),
h("input", "background:transparent;border:none;outline:none;color:" + T.text + ";font-size:12px;font-weight:800;width:210px;text-transform:uppercase;", {
type: "text",
list: dlId,
value: S.histSym,
placeholder: "Type IPO name / ticker...",
oninput: function (ev) {
S.histSym = ev.target.value;
var b = document.getElementById("ipo-hist-body");
if (b && window._ipoUpdateHist) window._ipoUpdateHist();
}
}),
S.histSym ? h("button", "background:none;border:none;color:" + T.muted + ";font-size:13px;font-weight:800;cursor:pointer;padding:0 2px;", {
text: "x",
onclick: function () { S.histSym = ""; render(); }
}) : null,
dataListEl
]);
var histHeader = h("div", "display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;", null, [
h("div", "display:flex;align-items:center;gap:12px;flex-wrap:wrap;", null, [
h("h3", "margin:0;font-size:17px;font-weight:800;", { text: "IPO Performance History Tracker" }),
searchCapsule
]),
selStock ? h("div", "display:flex;align-items:center;gap:10px;flex-wrap:wrap;font-size:12px;font-weight:700;color:" + T.sub, null, [h("span", null, {
text: selStock.symbol + " | Listed: " + selStock.listing_date + " (Day " + selStock.listing_days + ") | Issue: Rs " + selStock.issue_price + " | Close: " + inr(selStock.close) }), h("a", "background:" + T.cyanBg + ";color:" + T.cyan + ";border:1px solid rgba(56,189,248,0.4);border-radius:6px;padding:3px 9px;font-size:11px;font-weight:800;text-decoration:none;", { href: tvUrl(selStock.symbol), target: "_blank", rel: "noopener noreferrer", text: "TradingView Chart" })]) : null
]);
var histBodyDiv = h("div", null, { id: "ipo-hist-body" }); var histPanel = h("div", "background:" + T.surface + ";border:1px solid " + T.border + ";border-radius:14px;padding:20px;margin-bottom:16px;", null, [histHeader, histBodyDiv]); window._ipoUpdateHist = function () { histBodyDiv.innerHTML = ""; var qS = String(S.histSym || "").trim().toUpperCase(); var st = null; for (var i = 0; i < allIssued.length; i++) { if (allIssued[i].symbol.toUpperCase() === qS) { st = allIssued[i]; break; } } if (!st && qS) { for (var j = 0; j < allIssued.length; j++) { if (allIssued[j].symbol.toUpperCase().indexOf(qS) !== -1) { st = allIssued[j]; break; } } } if (!st) { if (qS) { histBodyDiv.appendChild(h("div", "padding:14px;text-align:center;color:" + T.muted + ";font-size:12px;", { text: "No matching IPO found for " + qS })); } return; } var hzList = [{ k: "1D", t: "1 Day" }, { k: "1W", t: "1 Week" }, { k: "1M", t: "1 Month" }, { k: "3M", t: "3 Month" }, { k: "6M", t: "6 Month" }, { k: "1Y", t: "1 Year" }]; var phM = st.perf_history || {}; var issBadge = h("div", "display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-top:14px;padding:10px 14px;background:" + T.bg + ";border:1px solid " + T.border + ";border-radius:10px;font-size:12px;", null, [h("span", "font-weight:800;color:" + T.text, { text: st.symbol + "  |  Listed " + st.listing_date + " (Day " + st.listing_days + ")" }), h("span", "font-weight:800;color:" + (Number(st.issue_gain_pct) >= 0 ? T.green : T.rose), { text: "Issue Rs " + st.issue_price + "  ->  Close " + inr(st.close) + " (" + (Number(st.issue_gain_pct) >= 0 ? "+" : "") + Number(st.issue_gain_pct).toFixed(1) + "% Since Issue)" })]); histBodyDiv.appendChild(issBadge); var rWrap = h("div", "display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:10px;margin-top:12px;"); hzList.forEach(function (hz) { var v = phM[hz.k]; var hv = v !== null && v !== undefined && !isNaN(Number(v)); var nv = hv ? Number(v) : 0; var cl = !hv ? T.muted : (nv >= 0 ? T.green : T.rose); var wb = hv ? Math.min(100, Math.max(4, Math.abs(nv) * 1.4)) : 0; rWrap.appendChild(h("div", "display:grid;grid-template-columns:85px 1fr 76px;align-items:center;gap:10px;padding:10px 12px;background:" + T.bg + ";border:1px solid " + T.border + ";border-radius:8px;", null, [h("span", "font-size:12px;font-weight:800;color:" + T.sub, { text: hz.t }), h("div", "height:11px;background:" + T.bg + ";border-radius:5px;overflow:hidden;", null, [hv ? h("div", "width:" + wb.toFixed(1) + "%;height:100%;background:" + cl + ";border-radius:5px;") : null]), h("span", "text-align:right;font-size:12px;font-weight:800;color:" + cl, { text: hv ? ((nv >= 0 ? "+" : "") + nv.toFixed(2) + "%") : "N/A" })])); }); histBodyDiv.appendChild(rWrap); }; window._ipoUpdateHist();
container.appendChild(histPanel);
// 3. Filtered Winner / Loser Stocks Grid
var wlTableWrap = h("div", "background:" + T.surface + ";border:1px solid " + T.border + ";border-radius:14px;padding:18px;", null, [
h("div", "display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;", null, [
h("h3", "margin:0;font-size:16px;font-weight:800;", { text: (S.sumCat === "ALL" ? "All Issue-Priced IPOs" : S.sumCat + " IPOs") + " (" + filteredWL.length + ")" }),
S.sumCat !== "ALL" ? h("button", "background:" + T.surfaceAlt + ";color:" + T.sub + ";border:1px solid " + T.borderHi + ";border-radius:8px;padding:4px 10px;font-size:11px;font-weight:700;cursor:pointer;", {
text: "Show Both Categories",
onclick: function () { S.sumCat = "ALL"; render(); }
}) : null
])
]);
var wlGrid = h("div", "display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:10px;");
filteredWL.forEach(function (wItem) {
var isWin = Number(wItem.issue_gain_pct) >= 0;
var cCol = isWin ? T.green : T.rose;
var cBg = isWin ? T.greenBg : T.roseBg;
wlGrid.appendChild(h("div", "background:" + T.bg + ";border:1px solid " + T.border + ";border-left:3px solid " + cCol + ";border-radius:10px;padding:11px 13px;cursor:pointer;", {
onclick: function () { S.histSym = wItem.symbol; render(); }
}, [
h("div", "display:flex;justify-content:space-between;align-items:center;", null, [
h("span", "font-weight:800;font-size:14px;", { text: wItem.symbol }),
h("span", "background:" + cBg + ";color:" + cCol + ";border-radius:6px;padding:2px 8px;font-size:10px;font-weight:900;", { text: isWin ? "WINNER" : "LOSER" })
]),
h("div", "font-size:11px;color:" + T.muted + ";margin-top:3px;", { text: "Listed: " + wItem.listing_date + " | Issue Rs " + wItem.issue_price }),
h("div", "display:flex;justify-content:space-between;align-items:center;margin-top:6px;font-size:12px;font-weight:800;", null, [
h("span", null, { text: inr(wItem.close) }),
h("span", "color:" + cCol, { text: (isWin ? "+" : "") + Number(wItem.issue_gain_pct).toFixed(1) + "%" })
])
]));
});
wlTableWrap.appendChild(wlGrid);
container.appendChild(wlTableWrap);
}
function render() {
var root = document.getElementById("root");
if (!root) return;
var activeTag = document.activeElement && document.activeElement.getAttribute("data-focus-id");
var selStart = document.activeElement && document.activeElement.selectionStart;
root.innerHTML = "";
if (S.err) {
root.appendChild(h("div", "padding:32px;color:" + T.rose, { text: S.err }));
return;
}
if (!S.data) {
root.appendChild(h("div", "padding:32px;color:" + T.sub, { text: "Loading Post-IPO Trading Opportunity Terminal..." }));
return;
}
var allCohort = getCohortList();
var rows = applyFilters(allCohort);
var recCount = (S.data.recent_1d || []).length;
var yngCount = (S.data.young_ipos || []).length;
var buyCnt = 0, watchCnt = 0, avoidCnt = 0, newCnt = 0;
var secCounts = {};
allCohort.forEach(function (x) {
var af = x.action_flag || "WATCH";
if (af === "BUY") buyCnt++;
else if (af === "WATCH") watchCnt++;
else avoidCnt++;
if (x.status === "NEW_LISTING") newCnt++;
var sc = x.sector || "Industrials & Other";
secCounts[sc] = (secCounts[sc] || 0) + 1;
});
var wrap = h("div", "background:" + T.bg + ";min-height:100vh;padding:20px 24px 52px;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;color:" + T.text + ";font-variant-numeric:tabular-nums;");
var container = h("div", "max-width:1380px;margin:0 auto;");
var header = h("div", "background:linear-gradient(135deg," + T.surface + " 0%,#0b111d 100%);border:1px solid " + T.border + ";border-radius:14px;padding:20px 22px;margin-bottom:16px;");
var tfToggle = h("div", "display:inline-flex;background:" + T.bg + ";border:1px solid " + T.border + ";border-radius:8px;padding:2px;", null, ["1D", "1H"].map(function (tf) {
var on = S.tf === tf;
return h("button", "background:" + (on ? T.cyan : "transparent") + ";color:" + (on ? "#06101d" : T.sub) + ";border:none;border-radius:6px;padding:3px 11px;font-size:11px;font-weight:800;cursor:pointer;", {
text: tf,
onclick: function () { S.tf = tf; render(); }
});
}));
header.appendChild(h("div", "display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:16px;", null, [
h("div", null, null, [
h("div", "display:flex;align-items:center;gap:10px;flex-wrap:wrap;", null, [
h("span", "font-size:11px;font-weight:800;letter-spacing:0.1em;color:" + T.cyan, { text: "NSE PRIMARY MARKET DESK" }),
h("span", "background:" + T.greenBg + ";color:" + T.green + ";border:1px solid rgba(16,185,129,0.35);border-radius:999px;padding:2px 10px;font-size:11px;font-weight:700;", { text: "BUY / WATCH / AVOID Signals" }),
tfToggle
]),
h("h1", "margin:8px 0 4px;font-size:24px;font-weight:800;letter-spacing:-0.01em;", { text: "Post-IPO Trading Opportunity Tracker (1-Year Cohort)" }),
h("p", "margin:0;font-size:13px;color:" + T.sub, { text: "Tracks all NSE IPOs listed within 12 months with live NSE prices, Issue Price return, Shallow Base structure, and BUY / WATCH / AVOID action flags." })
]),
h("div", "display:flex;flex-direction:column;align-items:flex-end;gap:8px;", null, [
h("div", "text-align:right;font-size:11px;color:" + T.muted + ";font-family:monospace;", null, [
h("div", null, { text: "SYNCED: " + (S.data.updated_at || "-") }),
h("div", null, { text: "INDEXED: " + ((S.data.universe_counts && S.data.universe_counts.total_listings_indexed) || 0) + " NSE EQUITIES" })
]),
h("input", "background:" + T.bg + ";border:1px solid " + T.borderHi + ";border-radius:8px;padding:7px 12px;color:" + T.text + ";font-size:12px;width:220px;", {
type: "text",
value: S.q,
"data-focus-id": "top-search",
placeholder: "Search IPO ticker...",
oninput: function (ev) {
var pos = ev.target.selectionStart;
S.q = ev.target.value;
render();
var el = document.querySelector("[data-focus-id='top-search']");
if (el) { el.focus(); if (typeof pos === "number") el.setSelectionRange(pos, pos); }
}
})
])
]));
var kpiGrid = h("div", "display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:10px;margin-top:16px;", null, [
{ l: "ALL 1Y IPOS", v: String(recCount + yngCount), c: T.text },
{ l: "BUY SIGNALS", v: String(buyCnt), c: T.green },
{ l: "WATCH SETUPS", v: String(watchCnt), c: T.amber },
{ l: "AVOID / WEAK", v: String(avoidCnt), c: T.rose },
{ l: "RECENT <= 2M", v: String(recCount), c: T.cyan },
{ l: "NEW LISTINGS", v: String(newCnt), c: T.violet }
].map(function (k) {
return h("div", "background:" + T.bg + ";border:1px solid " + T.border + ";border-radius:10px;padding:10px 14px;", null, [
h("div", "font-size:10px;font-weight:700;letter-spacing:0.06em;color:" + T.muted, { text: k.l }),
h("div", "font-size:22px;font-weight:800;color:" + k.c + ";margin-top:3px;", { text: k.v })
]);
}));
header.appendChild(kpiGrid);
var cohortTabs = [
{ id: "ALL_1Y", t: "All 1Y IPOs (" + (recCount + yngCount) + ")" },
{ id: "RECENT", t: "Recent <= 2M (" + recCount + ")" },
{ id: "YOUNG", t: "2M - 12M (" + yngCount + ")" },
{ id: "SUMMARY", t: "Summary & History" },
{ id: "RULES", t: "Signal Rules" }
].map(function (tab) {
var on = S.tab === tab.id;
return h("button", "background:" + (on ? T.cyanBg : T.surfaceAlt) + ";color:" + (on ? T.cyan : T.sub) + ";border:1px solid " + (on ? T.cyan : T.border) + ";border-radius:8px;padding:7px 14px;font-size:12px;font-weight:700;cursor:pointer;", {
text: tab.t,
onclick: function () { S.tab = tab.id; render(); }
});
});
header.appendChild(h("div", "display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;margin-top:16px;padding-top:14px;border-top:1px solid " + T.border, null, [
h("div", "display:flex;gap:8px;flex-wrap:wrap;", null, cohortTabs),
S.tab !== "SUMMARY" && S.tab !== "RULES"
? h("span", "font-size:12px;color:" + T.sub + ";font-weight:700;", { text: "Showing " + rows.length + " of " + allCohort.length + " IPOs" })
: null
]));
container.appendChild(header);
if (S.tab === "SUMMARY") {
renderSummaryAndHistory(container);
} else if (S.tab === "RULES") {
var ruleCards = [
{ t: "BUY Flag (Actionable Entry)", c: T.green, d: "Triggered when a multi-day post-IPO stock breaks out above its post-IPO high on >= 1.50x volume surge, or coils tightly within 3.5% of pivot with volume dry-up <= 0.75x above 10-EMA on a constructive candle." },
{ t: "WATCH Flag (Forming / New Listing)", c: T.amber, d: "Assigned to shallow bases (<= 15% pullback) carving their right side (Day 5+) and newly listed IPOs (Day 1-4) establishing initial support." },
{ t: "AVOID Flag (Broken / Deep Pullback)", c: T.rose, d: "Assigned when price breaks below base low support or suffers a > 15% drawdown creating heavy overhead supply." },
{ t: "Trade Execution Levels", c: T.cyan, d: "Click any IPO card to inspect Breakout Pivot, Invalidation Stop below base support, and 2.0R Swing Target." }
].map(function (r) {
return h("div", "background:" + T.bg + ";border:1px solid " + T.border + ";border-radius:10px;padding:16px;", null, [
h("div", "font-weight:800;color:" + r.c + ";margin-bottom:6px;font-size:14px;", { text: r.t }),
h("div", "font-size:12px;color:" + T.sub + ";line-height:1.6;", { text: r.d })
]);
});
container.appendChild(h("div", "background:" + T.surface + ";border:1px solid " + T.border + ";border-radius:14px;padding:22px;", null, [
h("h2", "margin-top:0;font-size:18px;", { text: "BUY / WATCH / AVOID Classification Rules" }),
h("div", "display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px;margin-top:14px;", null, ruleCards)
]));
} else {
var panel = h("div", "background:" + T.surface + ";border:1px solid " + T.border + ";border-radius:14px;padding:18px;");
var typeCnts = { "Main Board": 0, "SME": 0 };
var capCnts = { "Large Cap": 0, "Mid Cap": 0, "Small Cap": 0 };
allCohort.forEach(function (x) {
var tp = x.ipo_type || "Main Board";
var cp = x.cap_category || "Small Cap";
typeCnts[tp] = (typeCnts[tp] || 0) + 1;
capCnts[cp] = (capCnts[cp] || 0) + 1;
});
var typePills = [
{ id: "ALL", t: "All Types (" + allCohort.length + ")" },
{ id: "Main Board", t: "Main Board (" + (typeCnts["Main Board"] || 0) + ")" },
{ id: "SME", t: "SME (" + (typeCnts["SME"] || 0) + ")" }
].map(function (p) {
var on = S.ipoType === p.id;
return h("button", "background:" + (on ? T.cyan : T.bg) + ";color:" + (on ? "#06101d" : T.sub) + ";border:1px solid " + (on ? T.cyan : T.border) + ";border-radius:999px;padding:4px 11px;font-size:11px;font-weight:700;cursor:pointer;", {
text: p.t,
onclick: function () { S.ipoType = p.id; render(); }
});
});
var capPills = [
{ id: "ALL", t: "All Caps (" + allCohort.length + ")" },
{ id: "Large Cap", t: "Large Cap (" + (capCnts["Large Cap"] || 0) + ")" },
{ id: "Mid Cap", t: "Mid Cap (" + (capCnts["Mid Cap"] || 0) + ")" },
{ id: "Small Cap", t: "Small Cap (" + (capCnts["Small Cap"] || 0) + ")" }
].map(function (p) {
var on = S.capCat === p.id;
return h("button", "background:" + (on ? T.violet : T.bg) + ";color:" + (on ? "#06101d" : T.sub) + ";border:1px solid " + (on ? T.violet : T.border) + ";border-radius:999px;padding:4px 11px;font-size:11px;font-weight:700;cursor:pointer;", {
text: p.t,
onclick: function () { S.capCat = p.id; render(); }
});
});
panel.appendChild(h("div", "display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:14px;", null, [
h("div", "display:flex;align-items:center;gap:6px;flex-wrap:wrap;", null, [
h("span", "font-size:10px;font-weight:800;letter-spacing:0.07em;color:" + T.muted + ";margin-right:2px;", { text: "IPO TYPE" })
].concat(typePills)),
h("div", "display:flex;align-items:center;gap:6px;flex-wrap:wrap;", null, [
h("span", "font-size:10px;font-weight:800;letter-spacing:0.07em;color:" + T.muted + ";margin-right:2px;", { text: "CATEGORY" })
].concat(capPills))
]));
var secOpts = [{ v: "All Sectors", t: "All Sectors" }].concat(
Object.keys(secCounts).sort(function (a, b) { return secCounts[b] - secCounts[a]; }).map(function (sc) {
return { v: sc, t: sc + " (" + secCounts[sc] + ")" };
})
);
var filterBar = h("div", "display:flex;align-items:flex-end;gap:12px;flex-wrap:wrap;margin-bottom:16px;padding-bottom:14px;border-bottom:1px solid " + T.border, null, [
makeDropdown("Action Signal", S.act, [
{ v: "ALL", t: "All Signals (" + allCohort.length + ")" },
{ v: "BUY", t: "BUY (" + buyCnt + ")" },
{ v: "WATCH", t: "WATCH (" + watchCnt + ")" },
{ v: "AVOID", t: "AVOID (" + avoidCnt + ")" }
], function (v) { S.act = v; render(); }),
makeDropdown("Sector", S.sec, secOpts, function (v) { S.sec = v; render(); }),
makeDropdown("Base Stage", S.st, [
{ v: "ALL", t: "All Base Stages" },
{ v: "BREAKING_OUT", t: "Breaking Out (Vol Surge)" },
{ v: "READY", t: "Ready Pivot (<=3.5% Coil)" },
{ v: "FORMING", t: "Base Forming (<=15% Depth)" },
{ v: "WATCHLIST", t: "Pullback >15%" },
{ v: "FAILED", t: "Invalidated (Broke Low)" }
], function (v) { S.st = v; render(); }),
makeDropdown("Listing Age", S.day, [
{ v: "ALL", t: "All Listing Days" },
{ v: "NEW_1_4", t: "New Listing (Day 1 - 4)" },
{ v: "D1_15", t: "1 to 15 Days" },
{ v: "D16_30", t: "16 to 30 Days" },
{ v: "D31_45", t: "31 to 45 Days" },
{ v: "D46_60", t: "46 to 60 Days" },
{ v: "GT_60", t: "More than 60 Days" },
{ v: "GT_100", t: "More than 100 Days" },
{ v: "GT_200", t: "More than 200 Days" }
], function (v) { S.day = v; render(); }),
makeDropdown("Issue Perf", S.iss, [
{ v: "ALL", t: "All Issue Performance" },
{ v: "P0_10", t: "0% to 10% (Above / Below)" },
{ v: "P11_20", t: "11% to 20% (Above / Below)" },
{ v: "P21_30", t: "21% to 30% (Above / Below)" },
{ v: "GT_30", t: "More than 30% (Above / Below)" }
], function (v) { S.iss = v; render(); }),
makeDropdown("Sort By", S.sort, [
{ v: "ACTION", t: "Signal Priority (BUY > WATCH)" },
{ v: "NEWEST", t: "Newest Listed (Day 1 First)" },
{ v: "GAIN", t: "Highest % Gain vs Issue" },
{ v: "DEPTH", t: "Shallowest Base Depth" },
{ v: "VOL", t: "Tightest Volume Dry-Up" }
], function (v) { S.sort = v; render(); }),
h("button", "background:" + T.surfaceAlt + ";color:" + T.sub + ";border:1px solid " + T.borderHi + ";border-radius:8px;padding:6px 12px;font-size:11px;font-weight:700;cursor:pointer;height:31px;", {
text: "Reset",
onclick: function () {
S.act = "ALL"; S.ipoType = "ALL"; S.capCat = "ALL"; S.sec = "All Sectors"; S.st = "ALL"; S.day = "ALL"; S.iss = "ALL"; S.q = ""; S.sort = "ACTION";
render();
}
})
]);
panel.appendChild(filterBar);
if (rows.length === 0) {
panel.appendChild(h("div", "padding:36px 20px;text-align:center;color:" + T.sub + ";background:" + T.bg + ";border-radius:10px;border:1px dashed " + T.border, { text: "No IPO stocks match the active filter combination." }));
} else {
var grid = h("div", "display:grid;grid-template-columns:repeat(auto-fill,minmax(275px,1fr));gap:12px;");
rows.forEach(function (item) {
var af = item.action_flag || "WATCH";
var aStyle = actionStyle(af);
var sInfo = statusLabel(item.status);
var hasIssue = item.issue_price && item.issue_price > 0;
var gainStr = (hasIssue && item.issue_gain_pct !== null && item.issue_gain_pct !== undefined)
? ((item.issue_gain_pct >= 0 ? "+" : "") + item.issue_gain_pct.toFixed(1) + "% vs Issue")
: (item.sector || "NSE Equity");
var gainColor = (item.issue_gain_pct || 0) >= 0 ? T.green : T.rose;
var card = h("div", "background:" + T.bg + ";border:1px solid " + T.border + ";border-top:3px solid " + aStyle.c + ";border-radius:12px;padding:14px;cursor:pointer;", {
onclick: function () { S.pick = item; render(); }
}, [
h("div", "display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:8px;", null, [
h("div", null, null, [
h("div", "display:flex;align-items:center;gap:6px;flex-wrap:wrap;", null, [
h("span", "font-weight:800;font-size:15px;letter-spacing:0.01em;", { text: item.symbol }),
h("span", "font-size:10px;color:" + T.muted + ";background:" + T.surfaceAlt + ";padding:1px 6px;border-radius:4px;", { text: (item.cap_category || "Small Cap") + " | " + (item.ipo_type || "Main Board") })
]),
h("div", "font-size:11px;color:" + (hasIssue ? gainColor : T.muted) + ";font-weight:600;margin-top:2px;", {
text: hasIssue ? ("Issue Rs " + item.issue_price + " | " + gainStr) : gainStr
})
]),
h("span", "background:" + T.surfaceAlt + ";color:" + T.sub + ";border:1px solid " + T.border + ";border-radius:6px;padding:2px 8px;font-size:11px;font-weight:700;", {
text: "Day " + item.listing_days
})
]),
h("div", "display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;gap:6px;", null, [
h("div", "display:flex;align-items:center;gap:5px;flex-wrap:wrap;", null, [
h("span", "background:" + aStyle.bg + ";color:" + aStyle.c + ";border:1px solid " + aStyle.bdr + ";border-radius:6px;padding:2px 8px;font-size:10px;font-weight:900;letter-spacing:0.05em;", { text: af }),
h("span", "background:" + sInfo.bg + ";color:" + sInfo.c + ";border-radius:6px;padding:2px 7px;font-size:10px;font-weight:700;", { text: sInfo.t })
]),
h("div", "display:flex;align-items:center;gap:7px;", null, [h("a", "background:" + T.surfaceAlt + ";color:" + T.cyan + ";border:1px solid " + T.borderHi + ";border-radius:6px;padding:2px 7px;font-size:10px;font-weight:800;text-decoration:none;", { href: tvUrl(item.symbol), target: "_blank", rel: "noopener noreferrer", text: "TV Chart", onclick: function (ev) { ev.stopPropagation(); } }), h("span", "font-size:14px;font-weight:800;", { text: inr(item.close) })])
]),
h("div", "display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px;font-size:11px;padding-top:9px;border-top:1px solid " + T.border, null, [
h("div", null, null, [
h("div", "color:" + T.muted + ";font-size:9px;font-weight:700;", { text: "PIVOT" }),
h("div", "font-weight:700;color:" + T.cyan, { text: item.pivot.toFixed(1) })
]),
h("div", null, null, [
h("div", "color:" + T.muted + ";font-size:9px;font-weight:700;", { text: "STOP" }),
h("div", "font-weight:700;color:" + T.rose, { text: item.stop.toFixed(1) })
]),
h("div", null, null, [
h("div", "color:" + T.muted + ";font-size:9px;font-weight:700;", { text: "TARGET 2R" }),
h("div", "font-weight:700;color:" + T.green, { text: item.target.toFixed(1) })
])
])
]);
grid.appendChild(card);
});
panel.appendChild(grid);
}
container.appendChild(panel);
}
container.appendChild(h("div", "margin-top:14px;font-size:11px;color:" + T.muted + ";text-align:center;", { text: "Educational screening only. Not investment advice or SEBI-registered advisory." }));
wrap.appendChild(container);
root.appendChild(wrap);
if (activeTag) {
var restored = root.querySelector("[data-focus-id='" + activeTag + "']");
if (restored) {
restored.focus();
if (typeof selStart === "number") restored.setSelectionRange(selStart, selStart);
}
}
if (S.pick) {
var p = S.pick;
var pAf = p.action_flag || "WATCH";
var pStyle = actionStyle(pAf);
var cells = [
{ k: "ACTION SIGNAL", v: pAf + " (" + statusLabel(p.status).t + ")", c: pStyle.c },
{ k: "CURRENT CLOSE", v: inr(p.close), c: T.text },
{ k: "IPO ISSUE PRICE", v: p.issue_price > 0 ? inr(p.issue_price) : "N/A", c: T.sub },
{ k: "BREAKOUT PIVOT", v: inr(p.pivot), c: T.cyan },
{ k: "INVALIDATION STOP", v: inr(p.stop), c: T.rose },
{ k: "SWING TARGET (2.0R)", v: inr(p.target), c: T.green }
].map(function (c) {
return h("div", "background:" + T.bg + ";border:1px solid " + T.border + ";border-radius:8px;padding:10px 12px;", null, [
h("div", "font-size:10px;color:" + T.muted + ";font-weight:700;", { text: c.k }),
h("div", "font-size:14px;font-weight:800;color:" + c.c + ";margin-top:3px;", { text: c.v })
]);
});
var modal = h("div", "background:" + T.surface + ";border:1px solid " + T.borderHi + ";border-radius:14px;padding:22px;max-width:460px;width:100%;color:" + T.text, {
onclick: function (ev) { ev.stopPropagation(); }
}, [
h("div", "display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;", null, [
h("h3", "margin:0;font-size:18px;font-weight:800;", { text: p.symbol + " - Trade Plan" }),
h("button", "border:none;background:none;color:" + T.sub + ";font-size:20px;cursor:pointer;", { text: "x", onclick: function () { S.pick = null; render(); } })
]),
h("div", "font-size:12px;color:" + T.sub + ";margin-bottom:14px;", { text: "Sector: " + (p.sector || "NSE") + " | Listed: " + p.listing_date + " (Day " + p.listing_days + ") | Base Depth: " + p.base_depth_pct + "%" }),
h("div", "display:grid;grid-template-columns:1fr 1fr;gap:10px;", null, cells), h("a", "display:block;text-align:center;margin-top:14px;background:" + T.cyan + ";color:#06101d;border-radius:8px;padding:9px 14px;font-size:12px;font-weight:800;text-decoration:none;", { href: tvUrl(p.symbol), target: "_blank", rel: "noopener noreferrer", text: "Open " + p.symbol + " on TradingView" })
]);
root.appendChild(h("div", "position:fixed;inset:0;background:rgba(3,7,14,0.8);display:flex;align-items:center;justify-content:center;padding:16px;z-index:999;", {
onclick: function () { S.pick = null; render(); }
}, [modal]));
}
}
fetch("ipo_base_data.json?t=" + Date.now())
.then(function (r) { if (!r.ok) throw new Error("Unable to load ipo_base_data.json"); return r.json(); })
.then(function (j) { S.data = j; render(); })
.catch(function (e) { S.err = e.message || "Error loading data"; render(); });
})();rn
