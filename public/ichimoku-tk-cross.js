(function () {
  "use strict";
  var e = React.createElement;
  var useState = React.useState;
  var useEffect = React.useEffect;
  var useMemo = React.useMemo;

  var SL = String.fromCharCode(47);
  var SVG_NS = "http:" + SL + SL + "www.w3.org" + SL + "2000" + SL + "svg";

  var CSS = [
    ".tk-wrap{max-width:1280px;margin:0 auto;padding:22px 18px 54px}",
    ".tk-top{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:14px;margin-bottom:16px}",
    ".tk-h1{margin:0;font-size:25px;font-weight:800;letter-spacing:-.02em;color:#ffffff}",
    ".tk-sub{margin:4px 0 0;font-size:13px;color:#94a3b8}",
    ".tk-schem{background:#0b1120;border:1px solid #1e293b;border-radius:12px;padding:8px 12px;display:flex;align-items:center;gap:10px}",
    ".tk-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-bottom:14px}",
    "@media(max-width:780px){.tk-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}}",
    ".tk-kpi{background:#0b1120;border:1px solid #1e293b;border-radius:11px;padding:12px 14px}",
    ".tk-klbl{font-size:11px;color:#94a3b8;text-transform:uppercase;letter-spacing:.05em;font-weight:700}",
    ".tk-kval{font-size:22px;font-weight:800;margin-top:3px;color:#f8fafc}",
    ".tk-study{background:#091122;border:1px solid #1d4ed8;border-radius:10px;padding:10px 14px;font-size:12.5px;color:#bfdbfe;margin-bottom:14px}",
    ".tk-insp{background:#0b1120;border:1px solid #1e293b;border-radius:12px;padding:15px 18px;margin-bottom:14px;display:grid;grid-template-columns:1.25fr 1fr;gap:18px}",
    "@media(max-width:860px){.tk-insp{grid-template-columns:1fr}}",
    ".tk-insp h3{margin:0 0 6px;font-size:16px;color:#ffffff}",
    ".tk-clist{margin:0;padding-left:18px;font-size:12.5px;color:#cbd5e1}",
    ".tk-clist li{margin-bottom:4px}",
    ".tk-inv{margin-top:8px;font-size:12px;color:#fda4af;font-weight:600}",
    ".tk-bar{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px}",
    ".tk-pills{display:flex;flex-wrap:wrap;gap:6px}",
    ".tk-pill{border:1px solid #1e293b;background:#0b1120;color:#94a3b8;font-size:12px;font-weight:700;padding:6px 12px;border-radius:999px;cursor:pointer}",
    ".tk-pill.on,.tk-pill:hover{background:#f8fafc;color:#050811;border-color:#f8fafc}",
    ".tk-sizer{display:flex;flex-wrap:wrap;gap:8px;align-items:center}",
    ".tk-inp{background:#0b1120;color:#f8fafc;border:1px solid #334155;border-radius:8px;padding:6px 10px;font-size:12px;width:110px}",
    ".tk-tbox{overflow-x:auto;background:#0b1120;border:1px solid #1e293b;border-radius:12px}",
    ".tk-tbl{width:100%;border-collapse:collapse;font-size:12.5px;white-space:nowrap;background-color:#0b1120!important}",
    ".tk-tbl th{background-color:#111827!important;color:#94a3b8!important;font-size:11px;text-transform:uppercase;letter-spacing:.04em;padding:10px;text-align:left;border-bottom:1px solid #1e293b!important}",
    ".tk-tbl th.num,.tk-tbl td.num{text-align:right}",
    ".tk-tbl td{background-color:#0b1120!important;padding:10px;border-bottom:1px solid #162033!important;color:#f8fafc}",
    ".tk-row{cursor:pointer}",
    ".tk-row:hover td{background-color:#111a2e!important}",
    ".tk-row.sel td{background-color:#13213c!important}"
  ].join("\n");

  function stageBadge(st) {
    var isConf = st === "CONFIRMED";
    return {
      display: "inline-flex",
      alignItems: "center",
      justifyContent: "center",
      padding: "2px 10px",
      borderRadius: "999px",
      fontSize: "11px",
      fontWeight: 800,
      background: isConf ? "rgba(16,185,129,0.20)" : "rgba(56,189,248,0.20)",
      color: isConf ? "#34d399" : "#38bdf8",
      border: isConf ? "1px solid rgba(52,211,153,0.55)" : "1px solid rgba(56,189,248,0.55)"
    };
  }

  function HeaderTkCrossSvg() {
    return e("div", { className: "tk-schem" },
      e("svg", { width: 460, height: 150, viewBox: "0 0 460 150", xmlns: SVG_NS },
        e("polygon", { points: "18,124 115,116 215,106 320,94 442,80 442,112 320,124 215,134 115,140 18,144", fill: "rgba(16,185,129,0.18)", stroke: "#10b981", strokeWidth: "1.2" }),
        e("polyline", { fill: "none", stroke: "#f59e0b", strokeWidth: "2.0", points: "26,88 95,82 165,78 235,72 310,64" }),
        e("polyline", { fill: "none", stroke: "#38bdf8", strokeWidth: "2.2", points: "26,98 95,90 165,83 235,66 310,46" }),
        e("circle", { cx: 205, cy: 75, r: 5.5, fill: "rgba(52,211,153,0.25)", stroke: "#34d399", strokeWidth: "1.8" }),
        e("line", { x1: 205, y1: 50, x2: 205, y2: 74, stroke: "#34d399", strokeWidth: "1.8" }),
        e("rect", { x: 200, y: 54, width: 10, height: 15, fill: "#10b981", stroke: "#34d399" }),
        e("line", { x1: 255, y1: 38, x2: 255, y2: 62, stroke: "#34d399", strokeWidth: "1.8" }),
        e("rect", { x: 250, y: 42, width: 10, height: 15, fill: "#10b981" }),
        e("text", { x: 14, y: 16, fill: "#cbd5e1", fontSize: "10", fontWeight: "700", fontFamily: "Consolas,monospace" }, "BULLISH TK CROSS ABOVE CLOUD (STRONG BUY)"),
        e("text", { x: 218, y: 74, fill: "#34d399", fontSize: "10", fontWeight: "800", fontFamily: "Consolas,monospace" }, "TENKAN > KIJUN CROSS"),
        e("text", { x: 322, y: 48, fill: "#38bdf8", fontSize: "9.5", fontFamily: "Consolas,monospace" }, "TENKAN (9)"),
        e("text", { x: 322, y: 66, fill: "#fbbf24", fontSize: "9.5", fontFamily: "Consolas,monospace" }, "KIJUN (26)"),
        e("text", { x: 335, y: 104, fill: "#6ee7b7", fontSize: "9.5", fontFamily: "Consolas,monospace" }, "BULLISH KUMO BELOW")
      )
    );
  }

  function TkCrossApp() {
    var stData = useState(null), data = stData[0], setData = stData[1];
    var stStage = useState("ALL"), stageFilt = stStage[0], setStageFilt = stStage[1];
    var stSel = useState(0), selIdx = stSel[0], setSelIdx = stSel[1];
    var stCap = useState(function () { return localStorage.getItem("ss_cap") || "100000"; }), cap = stCap[0], setCap = stCap[1];
    var stRisk = useState(function () { return localStorage.getItem("ss_risk") || "1.0"; }), risk = stRisk[0], setRisk = stRisk[1];

    useEffect(function () {
      fetch("/ichimoku_tk_cross.json?v=" + Date.now(), { cache: "no-store" })
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (d) { if (d) setData(d); })
        .catch(function () {});
    }, new Array());

    var allSetups = (data && Array.isArray(data.setups)) ? data.setups : new Array();
    var rows = useMemo(function () {
      if (stageFilt === "ALL") return allSetups;
      return allSetups.filter(function (s) { return s.stage === stageFilt; });
    }, [allSetups, stageFilt]);

    var active = rows[selIdx] || rows[0] || null;
    var study = (data && data.study) || { trades: 0, win_rate: 0, avg_net_pct: 0, profit_factor: 0 };
    var summ = (data && data.summary) || { total: 0, confirmed: 0, developing: 0 };

    function calcQty(s) {
      var cNum = parseFloat(cap || "0");
      var rNum = parseFloat(risk || "0");
      var perShareRisk = Math.max(Number(s.entry) - Number(s.mid_stop), 0.01);
      if (cNum <= 0 || rNum <= 0) return 0;
      return Math.floor((cNum * (rNum / 100.0)) / perShareRisk);
    }

    return e("div", { className: "tk-wrap" },
      e("style", null, CSS),
      e("div", { className: "tk-top" },
        e("div", null,
          e("h1", { className: "tk-h1" }, "Bullish TK Cross Above Cloud (Strong Buy)"),
          e("p", { className: "tk-sub" }, "Tenkan-sen (9) x Kijun-sen (26) Bullish Crossover Strictly Above Kumo Cloud | " + (data ? (data.updated_ist + " (" + data.session_mode + ")") : "Syncing..."))
        ),
        e(HeaderTkCrossSvg)
      ),

      e("div", { className: "tk-kpis" },
        e("div", { className: "tk-kpi" },
          e("div", { className: "tk-klbl" }, "Total Setups"),
          e("div", { className: "tk-kval" }, String(summ.total || 0))
        ),
e("div", { className: "tk-kpi" },
e("div", { className: "tk-klbl" }, "Confirmed TK Crosses"),
e("div", { className: "tk-kval", style: { color: "#34d399" } }, String(summ.confirmed || 0))
),
e("div", { className: "tk-kpi" },
e("div", { className: "tk-klbl" }, "Developing Coils"),
e("div", { className: "tk-kval", style: { color: "#38bdf8" } }, String(summ.developing || 0))
),
e("div", { className: "tk-kpi" },
e("div", { className: "tk-klbl" }, "2Y Walk-Forward Win Rate"),
e("div", { className: "tk-kval", style: { color: "#fbbf24" } }, study.win_rate + "% (" + study.trades + ")")
)
),
e("div", { className: "tk-study" },
"2-Year Zero-Lookahead Walk-Forward Study: ",
e("b", null, study.trades + " trades"),
" | Win Rate: ",
e("b", null, study.win_rate + "%"),
" | Avg Net Return: ",
e("b", null, (study.avg_net_pct >= 0 ? "+" : "") + study.avg_net_pct + "%"),
" | Profit Factor: ",
e("b", null, String(study.profit_factor)),
" (next-day open fill, +4.2% partial + BE trail, 20-bar hold, 0.45% NSE cost)"
),
active && e("div", { className: "tk-insp" },
e("div", null,
e("h3", null, active.ticker + " (" + active.sector + ") ? TK Cross & Kumo Level Map"),
e("ul", { className: "tk-clist" },
(active.present_confirmations || new Array()).map(function (cItem, idx) {
return e("li", { key: "p-" + idx }, cItem);
})
),
e("div", { className: "tk-inv" }, active.invalidation)
),
e("div", { style: { display: "grid", gridTemplateColumns: "repeat(2,minmax(0,1fr))", gap: "8px", fontSize: "12.5px", fontFamily: "Consolas,monospace" } },
e("div", { style: { background: "#111827", padding: "9px 11px", borderRadius: "8px" } }, "Tenkan (9): Rs " + Number(active.tenkan).toLocaleString("en-IN")),
e("div", { style: { background: "#111827", padding: "9px 11px", borderRadius: "8px" } }, "Kijun (26): Rs " + Number(active.kijun).toLocaleString("en-IN")),
e("div", { style: { background: "#111827", padding: "9px 11px", borderRadius: "8px" } }, "Kumo Top: Rs " + Number(active.kumo_top).toLocaleString("en-IN")),
e("div", { style: { background: "#111827", padding: "9px 11px", borderRadius: "8px" } }, "TK Spread: " + (active.tk_spread_pct >= 0 ? "+" : "") + active.tk_spread_pct + "%"),
e("div", { style: { background: "#111827", padding: "9px 11px", borderRadius: "8px", color: "#34d399" } }, "Entry: Rs " + Number(active.entry).toLocaleString("en-IN")),
e("div", { style: { background: "#111827", padding: "9px 11px", borderRadius: "8px", color: "#38bdf8" } }, "Target: Rs " + Number(active.target).toLocaleString("en-IN") + " (1:" + active.rr_ratio + ")")
)
),
e("div", { className: "tk-bar" },
e("div", { className: "tk-pills" },
[["ALL", "All Setups (" + allSetups.length + ")"], ["CONFIRMED", "Confirmed (" + (summ.confirmed || 0) + ")"], ["DEVELOPING", "Developing (" + (summ.developing || 0) + ")"]].map(function (t) {
return e("button", {
key: t[0],
type: "button",
className: "tk-pill" + (stageFilt === t[0] ? " on" : ""),
onClick: function () { setStageFilt(t[0]); setSelIdx(0); }
}, t[1]);
})
),
e("div", { className: "tk-sizer" },
e("span", { style: { fontSize: "12px", color: "#94a3b8" } }, "Capital Rs:"),
e("input", {
className: "tk-inp",
value: cap,
onChange: function (ev) { setCap(ev.target.value); localStorage.setItem("ss_cap", ev.target.value); }
}),
e("span", { style: { fontSize: "12px", color: "#94a3b8" } }, "Risk %:"),
e("input", {
className: "tk-inp",
style: { width: "68px" },
value: risk,
onChange: function (ev) { setRisk(ev.target.value); localStorage.setItem("ss_risk", ev.target.value); }
})
)
),
e("div", { className: "tk-tbox" },
e("table", { className: "tk-tbl" },
e("thead", null,
e("tr", null,
e("th", null, "Ticker"),
e("th", null, "Sector"),
e("th", null, "Stage"),
e("th", { className: "num" }, "Score"),
e("th", { className: "num" }, "RS Rank"),
e("th", { className: "num" }, "Close"),
e("th", { className: "num" }, "Tenkan (9)"),
e("th", { className: "num" }, "Kijun (26)"),
e("th", { className: "num" }, "Kumo Top"),
e("th", { className: "num" }, "Entry"),
e("th", { className: "num" }, "Stop"),
e("th", { className: "num" }, "Target"),
e("th", { className: "num" }, "Net R:R"),
e("th", { className: "num" }, "Qty")
)
),
e("tbody", null,
rows.length === 0
? e("tr", null, e("td", { colSpan: 14, style: { padding: "22px", textAlign: "center", color: "#94a3b8" } }, "No setups match the selected filter."))
: rows.map(function (s, idx) {
var isSel = active && active.ticker === s.ticker;
return e("tr", {
key: s.ticker,
className: "tk-row" + (isSel ? " sel" : ""),
onClick: function () { setSelIdx(idx); }
},
e("td", null, e("a", { href: "https://www.tradingview.com/chart/?symbol=NSE%3A" + encodeURIComponent(s.ticker), target: "_blank", rel: "noopener noreferrer", onClick: function (ev) { ev.stopPropagation(); }, style: { fontWeight: 800, color: "#38bdf8", textDecoration: "none" } }, s.ticker)),
e("td", null, s.sector),
e("td", null, e("span", { style: stageBadge(s.stage) }, s.stage)),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", fontWeight: 800 } }, String(s.signal_score)),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace" } }, String(s.rs_rank)),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace" } }, "Rs " + Number(s.close).toLocaleString("en-IN")),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace" } }, "Rs " + Number(s.tenkan).toLocaleString("en-IN")),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace" } }, "Rs " + Number(s.kijun).toLocaleString("en-IN")),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace" } }, "Rs " + Number(s.kumo_top).toLocaleString("en-IN")),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", color: "#34d399", fontWeight: 700 } }, "Rs " + Number(s.entry).toLocaleString("en-IN")),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", color: "#fb7185" } }, "Rs " + Number(s.mid_stop).toLocaleString("en-IN")),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", color: "#38bdf8", fontWeight: 700 } }, "Rs " + Number(s.target).toLocaleString("en-IN")),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", fontWeight: 800 } }, "1:" + s.rr_ratio),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", fontWeight: 800, color: "#fbbf24" } }, String(calcQty(s)))
);
})
)
)
)
);
}
var rootEl = document.getElementById("root");
if (rootEl && window.ReactDOM) {
if (ReactDOM.createRoot) {
ReactDOM.createRoot(rootEl).render(e(TkCrossApp));
} else {
ReactDOM.render(e(TkCrossApp), rootEl);
}
}
})();
