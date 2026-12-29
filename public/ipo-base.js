(function () {
  "use strict";

  var T = {
    bg: "#080c14",
    surface: "#0f1724",
    surfaceAlt: "#162032",
    border: "#1e2d45",
    borderHi: "#32496d",
    text: "#f8fafc",
    sub: "#94a3b8",
    muted: "#64748b",
    cyan: "#38bdf8",
    cyanBg: "rgba(56,189,248,0.14)",
    green: "#10b981",
    greenBg: "rgba(16,185,129,0.15)",
    amber: "#f59e0b",
    amberBg: "rgba(245,158,11,0.15)",
    rose: "#f43f5e",
    roseBg: "rgba(244,63,94,0.15)",
    violet: "#818cf8",
    violetBg: "rgba(129,140,248,0.15)"
  };

  var S = {
    data: null,
    err: "",
    tf: "1D",
    tab: "ALL_1Y",
    act: "ALL",
    st: "ALL",
    q: "",
    sort: "ACTION",
    pick: null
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
      if (S.st !== "ALL" && x.status !== S.st) return false;
      return true;
    }).slice().sort(function (a, b) {
      if (S.sort === "NEWEST") return a.calendar_days - b.calendar_days;
      if (S.sort === "GAIN") return (b.issue_gain_pct || -999) - (a.issue_gain_pct || -999);
      if (S.sort === "DEPTH") return b.base_depth_pct - a.base_depth_pct;
      var ra = actRank[a.action_flag || "WATCH"];
      var rb = actRank[b.action_flag || "WATCH"];
      if (ra !== rb) return ra - rb;
      var sa = stRank[a.status] !== undefined ? stRank[a.status] : 9;
      var sb = stRank[b.status] !== undefined ? stRank[b.status] : 9;
      return sa !== sb ? sa - sb : a.calendar_days - b.calendar_days;
    });
  }

  function render() {
    var root = document.getElementById("root");
    if (!root) return;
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
    allCohort.forEach(function (x) {
      var af = x.action_flag || "WATCH";
      if (af === "BUY") buyCnt++;
      else if (af === "WATCH") watchCnt++;
      else avoidCnt++;
      if (x.status === "NEW_LISTING") newCnt++;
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
        h("p", "margin:0;font-size:13px;color:" + T.sub, { text: "Tracks all NSE IPOs listed within 12 months with Issue Price return, Shallow Base structure, and BUY / WATCH / AVOID action flags." })
      ]),
      h("div", "display:flex;flex-direction:column;align-items:flex-end;gap:8px;", null, [
        h("div", "text-align:right;font-size:11px;color:" + T.muted + ";font-family:monospace;", null, [
          h("div", null, { text: "SYNCED: " + (S.data.updated_at || "-") }),
          h("div", null, { text: "INDEXED: " + ((S.data.universe_counts && S.data.universe_counts.total_listings_indexed) || 0) + " NSE EQUITIES" })
        ]),
        h("input", "background:" + T.bg + ";border:1px solid " + T.borderHi + ";border-radius:8px;padding:7px 12px;color:" + T.text + ";font-size:12px;width:220px;", {
          type: "text",
          value: S.q,
          placeholder: "Search IPO ticker...",
          oninput: function (ev) { S.q = ev.target.value; render(); }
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
      { id: "RULES", t: "Signal Rules" }
    ].map(function (tab) {
      var on = S.tab === tab.id;
      return h("button", "background:" + (on ? T.cyanBg : T.surfaceAlt) + ";color:" + (on ? T.cyan : T.sub) + ";border:1px solid " + (on ? T.cyan : T.border) + ";border-radius:8px;padding:7px 13px;font-size:12px;font-weight:700;cursor:pointer;", {
        text: tab.t,
        onclick: function () { S.tab = tab.id; render(); }
      });
    });

    var actionPills = [
      { id: "ALL", t: "All Flags", c: T.text, bg: T.surfaceAlt },
      { id: "BUY", t: "BUY (" + buyCnt + ")", c: T.green, bg: T.greenBg },
      { id: "WATCH", t: "WATCH (" + watchCnt + ")", c: T.amber, bg: T.amberBg },
      { id: "AVOID", t: "AVOID (" + avoidCnt + ")", c: T.rose, bg: T.roseBg }
    ].map(function (ap) {
      var on = S.act === ap.id;
      return h("button", "background:" + (on ? ap.bg : "transparent") + ";color:" + (on ? ap.c : T.sub) + ";border:1px solid " + (on ? ap.c : T.border) + ";border-radius:999px;padding:5px 12px;font-size:11px;font-weight:800;cursor:pointer;", {
        text: ap.t,
        onclick: function () { S.act = ap.id; render(); }
      });
    });

    header.appendChild(h("div", "display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;margin-top:16px;padding-top:14px;border-top:1px solid " + T.border, null, [
      h("div", "display:flex;gap:8px;flex-wrap:wrap;", null, cohortTabs),
      h("div", "display:flex;gap:6px;flex-wrap:wrap;", null, actionPills)
    ]));
    container.appendChild(header);

    if (S.tab === "RULES") {
      var ruleCards = [
        { t: "BUY Flag (Actionable Entry)", c: T.green, d: "Triggered when a post-IPO stock breaks out above its post-IPO high on >= 1.50x volume surge, or coils tightly within 3.5% of pivot with volume dry-up <= 0.75x above 10-EMA." },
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

      var stPills = [
        { id: "ALL", t: "All Patterns" },
        { id: "BREAKING_OUT", t: "Breaking Out" },
        { id: "READY", t: "Ready" },
        { id: "FORMING", t: "Forming" },
        { id: "NEW_LISTING", t: "New Listing" },
        { id: "WATCHLIST", t: "Pullback >15%" }
      ].map(function (sp) {
        var on = S.st === sp.id;
        return h("button", "background:" + (on ? T.text : T.bg) + ";color:" + (on ? T.bg : T.sub) + ";border:1px solid " + (on ? T.text : T.border) + ";border-radius:999px;padding:4px 10px;font-size:11px;font-weight:700;cursor:pointer;", {
          text: sp.t,
          onclick: function () { S.st = sp.id; render(); }
        });
      });

      var sortSel = h("select", "background:" + T.bg + ";color:" + T.text + ";border:1px solid " + T.borderHi + ";border-radius:8px;padding:5px 10px;font-size:11px;font-weight:700;", {
        onchange: function (ev) { S.sort = ev.target.value; render(); }
      }, [
        h("option", null, { value: "ACTION", text: "Sort: BUY / WATCH / AVOID" }),
        h("option", null, { value: "NEWEST", text: "Sort: Newest Listed" }),
        h("option", null, { value: "GAIN", text: "Sort: Highest % vs Issue" }),
        h("option", null, { value: "DEPTH", text: "Sort: Shallowest Base" })
      ]);
      sortSel.value = S.sort;

      panel.appendChild(h("div", "display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:16px;", null, [
        h("div", "display:flex;gap:6px;flex-wrap:wrap;", null, stPills),
        h("div", "display:flex;align-items:center;gap:8px;", null, [
h("span", "font-size:11px;color:" + T.muted + ";font-weight:700;", { text: "Showing " + rows.length + " stocks" }),
sortSel
])
]));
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
h("div", "font-weight:800;font-size:15px;letter-spacing:0.01em;", { text: item.symbol }),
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
h("span", "font-size:14px;font-weight:800;", { text: inr(item.close) })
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
h("div", "font-size:12px;color:" + T.sub + ";margin-bottom:14px;", { text: "Listed: " + p.listing_date + " (Day " + p.listing_days + ") | Base Depth: " + p.base_depth_pct + "% | Vol Ratio: " + p.vol_contraction + "x" }),
h("div", "display:grid;grid-template-columns:1fr 1fr;gap:10px;", null, cells)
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