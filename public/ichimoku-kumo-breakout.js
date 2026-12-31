(function () {
  "use strict";
  var e = React.createElement;
  var useState = React.useState;
  var useEffect = React.useEffect;
  var useMemo = React.useMemo;

  var SL = String.fromCharCode(47);
  var SVG_NS = "http:" + SL + SL + "www.w3.org" + SL + "2000" + SL + "svg";

  var CSS = [
    ".kb-wrap{max-width:1280px;margin:0 auto;padding:22px 18px 54px}",
    ".kb-top{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:14px;margin-bottom:16px}",
    ".kb-h1{margin:0;font-size:25px;font-weight:800;letter-spacing:-.02em;color:#ffffff}",
    ".kb-sub{margin:4px 0 0;font-size:13px;color:#94a3b8}",
    ".kb-schem{background:#0b1120;border:1px solid #1e293b;border-radius:12px;padding:8px 12px;display:flex;align-items:center;gap:10px}",
    ".kb-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-bottom:14px}",
    "@media(max-width:780px){.kb-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}}",
    ".kb-kpi{background:#0b1120;border:1px solid #1e293b;border-radius:11px;padding:12px 14px}",
    ".kb-klbl{font-size:11px;color:#94a3b8;text-transform:uppercase;letter-spacing:.05em;font-weight:700}",
    ".kb-kval{font-size:22px;font-weight:800;margin-top:3px;color:#f8fafc}",
    ".kb-study{background:#091122;border:1px solid #1d4ed8;border-radius:10px;padding:10px 14px;font-size:12.5px;color:#bfdbfe;margin-bottom:14px}",
    ".kb-insp{background:#0b1120;border:1px solid #1e293b;border-radius:12px;padding:15px 18px;margin-bottom:14px;display:grid;grid-template-columns:1.25fr 1fr;gap:18px}",
    "@media(max-width:860px){.kb-insp{grid-template-columns:1fr}}",
    ".kb-insp h3{margin:0 0 6px;font-size:16px;color:#ffffff}",
    ".kb-clist{margin:0;padding-left:18px;font-size:12.5px;color:#cbd5e1}",
    ".kb-clist li{margin-bottom:4px}",
    ".kb-inv{margin-top:8px;font-size:12px;color:#fda4af;font-weight:600}",
    ".kb-bar{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px}",
    ".kb-pills{display:flex;flex-wrap:wrap;gap:6px}",
    ".kb-pill{border:1px solid #1e293b;background:#0b1120;color:#94a3b8;font-size:12px;font-weight:700;padding:6px 12px;border-radius:999px;cursor:pointer}",
    ".kb-pill.on,.kb-pill:hover{background:#f8fafc;color:#050811;border-color:#f8fafc}",
    ".kb-sizer{display:flex;flex-wrap:wrap;gap:8px;align-items:center}",
    ".kb-inp{background:#0b1120;color:#f8fafc;border:1px solid #334155;border-radius:8px;padding:6px 10px;font-size:12px;width:110px}",
    ".kb-tbox{overflow-x:auto;background:#0b1120;border:1px solid #1e293b;border-radius:12px}",
    ".kb-tbl{width:100%;border-collapse:collapse;font-size:12.5px;white-space:nowrap;background-color:#0b1120!important}",
    ".kb-tbl th{background-color:#111827!important;color:#94a3b8!important;font-size:11px;text-transform:uppercase;letter-spacing:.04em;padding:10px;text-align:left;border-bottom:1px solid #1e293b!important}",
    ".kb-tbl th.num,.kb-tbl td.num{text-align:right}",
    ".kb-tbl td{background-color:#0b1120!important;padding:10px;border-bottom:1px solid #162033!important;color:#f8fafc}",
    ".kb-row{cursor:pointer}",
    ".kb-row:hover td{background-color:#111a2e!important}",
    ".kb-row.sel td{background-color:#13213c!important}"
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

  function HeaderIchimokuSvg() {
    return e("div", { className: "kb-schem" },
      e("svg", { width: 460, height: 150, viewBox: "0 0 460 150", xmlns: SVG_NS },
        e("polygon", { points: "20,115 95,105 170,92 250,76 340,62 440,42 440,78 340,94 250,108 170,122 95,132 20,138", fill: "rgba(16,185,129,0.18)", stroke: "#10b981", strokeWidth: "1.2" }),
        e("polyline", { fill: "none", stroke: "#38bdf8", strokeWidth: "1.8", points: "30,118 85,110 140,96 195,82 250,68 305,54" }),
        e("polyline", { fill: "none", stroke: "#f59e0b", strokeWidth: "1.8", points: "30,126 85,119 140,108 195,96 250,84 305,72" }),
        e("line", { x1: 60, y1: 112, x2: 60, y2: 132, stroke: "#ef4444", strokeWidth: "1.5" }),
        e("rect", { x: 56, y: 116, width: 8, height: 12, fill: "#ef4444" }),
        e("line", { x1: 115, y1: 100, x2: 115, y2: 122, stroke: "#10b981", strokeWidth: "1.5" }),
        e("rect", { x: 111, y: 104, width: 8, height: 14, fill: "#10b981" }),
        e("line", { x1: 170, y1: 82, x2: 170, y2: 104, stroke: "#10b981", strokeWidth: "1.5" }),
        e("rect", { x: 166, y: 86, width: 8, height: 13, fill: "#10b981" }),
        e("line", { x1: 225, y1: 72, x2: 225, y2: 92, stroke: "#94a3b8", strokeWidth: "1.5" }),
        e("rect", { x: 221, y: 78, width: 8, height: 9, fill: "#94a3b8" }),
        e("line", { x1: 280, y1: 48, x2: 280, y2: 76, stroke: "#34d399", strokeWidth: "1.8" }),
        e("rect", { x: 275, y: 52, width: 10, height: 19, fill: "#10b981", stroke: "#34d399" }),
        e("circle", { cx: 280, cy: 52, r: 4, fill: "#34d399" }),
        e("text", { x: 14, y: 16, fill: "#cbd5e1", fontSize: "10", fontWeight: "700", fontFamily: "Consolas,monospace" }, "ICHIMOKU KUMO BREAKOUT + KIJUN SUPPORT"),
        e("text", { x: 294, y: 48, fill: "#34d399", fontSize: "10", fontWeight: "800", fontFamily: "Consolas,monospace" }, "KUMO BREAKOUT"),
        e("text", { x: 355, y: 66, fill: "#6ee7b7", fontSize: "9.5", fontFamily: "Consolas,monospace" }, "BULLISH KUMO"),
        e("text", { x: 222, y: 106, fill: "#fbbf24", fontSize: "9.5", fontFamily: "Consolas,monospace" }, "KIJUN (26)")
      )
    );
  }

  function KumoBreakoutApp() {
    var stData = useState(null), data = stData[0], setData = stData[1];
    var stStage = useState("ALL"), stageFilt = stStage[0], setStageFilt = stStage[1];
    var stSel = useState(0), selIdx = stSel[0], setSelIdx = stSel[1];
    var stCap = useState(function () { return localStorage.getItem("ss_cap") || "100000"; }), cap = stCap[0], setCap = stCap[1];
    var stRisk = useState(function () { return localStorage.getItem("ss_risk") || "1.0"; }), risk = stRisk[0], setRisk = stRisk[1];

    useEffect(function () {
      fetch("/ichimoku_kumo_breakout.json?v=" + Date.now(), { cache: "no-store" })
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

    return e("div", { className: "kb-wrap" },
      e("style", null, CSS),
      e("div", { className: "kb-top" },
        e("div", null,
          e("h1", { className: "kb-h1" }, "Bullish Kumo Cloud Breakout"),
e("p", { className: "kb-sub" }, "Ichimoku Kinko Hyo (9/26/52) Stage-2 Kumo Breakout & Kijun-sen Support Scanner | " + (data ? (data.updated_ist + " (" + data.session_mode + ")") : "Syncing..."))
),
e(HeaderIchimokuSvg)
),
e("div", { className: "kb-kpis" },
e("div", { className: "kb-kpi" },
e("div", { className: "kb-klbl" }, "Total Setups"),
e("div", { className: "kb-kval" }, String(summ.total || 0))
),
e("div", { className: "kb-kpi" },
e("div", { className: "kb-klbl" }, "Confirmed Breakouts"),
e("div", { className: "kb-kval", style: { color: "#34d399" } }, String(summ.confirmed || 0))
),
e("div", { className: "kb-kpi" },
e("div", { className: "kb-klbl" }, "Developing Coils"),
e("div", { className: "kb-kval", style: { color: "#38bdf8" } }, String(summ.developing || 0))
),
e("div", { className: "kb-kpi" },
e("div", { className: "kb-klbl" }, "2Y Walk-Forward Win Rate"),
e("div", { className: "kb-kval", style: { color: "#fbbf24" } }, study.win_rate + "% (" + study.trades + ")")
)
),
e("div", { className: "kb-study" },
"2-Year Zero-Lookahead Walk-Forward Study: ",
e("b", null, study.trades + " trades"),
" | Win Rate: ",
e("b", null, study.win_rate + "%"),
" | Avg Net Return: ",
e("b", null, (study.avg_net_pct >= 0 ? "+" : "") + study.avg_net_pct + "%"),
" | Profit Factor: ",
e("b", null, String(study.profit_factor)),
" (next-day open fill, +4.5% partial + BE trail, 20-bar hold, 0.45% NSE cost)"
),
active && e("div", { className: "kb-insp" },
e("div", null,
e("h3", null, active.ticker + " (" + active.sector + ") ? Kumo Cloud & Kijun Level Map"),
e("ul", { className: "kb-clist" },
(active.present_confirmations || new Array()).map(function (cItem, idx) {
return e("li", { key: "p-" + idx }, cItem);
})
),
e("div", { className: "kb-inv" }, active.invalidation)
),
e("div", { style: { display: "grid", gridTemplateColumns: "repeat(2,minmax(0,1fr))", gap: "8px", fontSize: "12.5px", fontFamily: "Consolas,monospace" } },
e("div", { style: { background: "#111827", padding: "9px 11px", borderRadius: "8px" } }, "Kumo Top: Rs " + Number(active.kumo_top).toLocaleString("en-IN")),
e("div", { style: { background: "#111827", padding: "9px 11px", borderRadius: "8px" } }, "Kumo Base: Rs " + Number(active.kumo_bottom).toLocaleString("en-IN")),
e("div", { style: { background: "#111827", padding: "9px 11px", borderRadius: "8px" } }, "Tenkan (9): Rs " + Number(active.tenkan).toLocaleString("en-IN")),
e("div", { style: { background: "#111827", padding: "9px 11px", borderRadius: "8px" } }, "Kijun (26): Rs " + Number(active.kijun).toLocaleString("en-IN")),
e("div", { style: { background: "#111827", padding: "9px 11px", borderRadius: "8px", color: "#34d399" } }, "Entry: Rs " + Number(active.entry).toLocaleString("en-IN")),
e("div", { style: { background: "#111827", padding: "9px 11px", borderRadius: "8px", color: "#38bdf8" } }, "Target: Rs " + Number(active.target).toLocaleString("en-IN") + " (1:" + active.rr_ratio + ")")
)
),
e("div", { className: "kb-bar" },
e("div", { className: "kb-pills" },
[["ALL", "All Setups (" + allSetups.length + ")"], ["CONFIRMED", "Confirmed (" + (summ.confirmed || 0) + ")"], ["DEVELOPING", "Developing (" + (summ.developing || 0) + ")"]].map(function (t) {
return e("button", {
key: t[0],
type: "button",
className: "kb-pill" + (stageFilt === t[0] ? " on" : ""),
onClick: function () { setStageFilt(t[0]); setSelIdx(0); }
}, t[1]);
})
),
e("div", { className: "kb-sizer" },
e("span", { style: { fontSize: "12px", color: "#94a3b8" } }, "Capital Rs:"),
e("input", {
className: "kb-inp",
value: cap,
onChange: function (ev) { setCap(ev.target.value); localStorage.setItem("ss_cap", ev.target.value); }
}),
e("span", { style: { fontSize: "12px", color: "#94a3b8" } }, "Risk %:"),
e("input", {
className: "kb-inp",
style: { width: "68px" },
value: risk,
onChange: function (ev) { setRisk(ev.target.value); localStorage.setItem("ss_risk", ev.target.value); }
})
)
),
e("div", { className: "kb-tbox" },
e("table", { className: "kb-tbl" },
e("thead", null,
e("tr", null,
e("th", null, "Ticker"),
e("th", null, "Sector"),
e("th", null, "Stage"),
e("th", { className: "num" }, "Score"),
e("th", { className: "num" }, "RS Rank"),
e("th", { className: "num" }, "Close"),
e("th", { className: "num" }, "Kumo Top"),
e("th", { className: "num" }, "Kijun (26)"),
e("th", { className: "num" }, "Entry"),
e("th", { className: "num" }, "Stop"),
e("th", { className: "num" }, "Target"),
e("th", { className: "num" }, "Net R:R"),
e("th", { className: "num" }, "Qty")
)
),
e("tbody", null,
rows.length === 0
? e("tr", null, e("td", { colSpan: 13, style: { padding: "22px", textAlign: "center", color: "#94a3b8" } }, "No setups match the selected filter."))
: rows.map(function (s, idx) {
var isSel = active && active.ticker === s.ticker;
return e("tr", {
key: s.ticker,
className: "kb-row" + (isSel ? " sel" : ""),
onClick: function () { setSelIdx(idx); }
},
e("td", null, e("a", { href: "https://www.tradingview.com/chart/?symbol=NSE%3A" + encodeURIComponent(s.ticker), target: "_blank", rel: "noopener noreferrer", onClick: function (ev) { ev.stopPropagation(); }, style: { fontWeight: 800, color: "#38bdf8", textDecoration: "none" } }, s.ticker)),
e("td", null, s.sector),
e("td", null, e("span", { style: stageBadge(s.stage) }, s.stage)),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", fontWeight: 800 } }, String(s.signal_score)),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace" } }, String(s.rs_rank)),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace" } }, "Rs " + Number(s.close).toLocaleString("en-IN")),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace" } }, "Rs " + Number(s.kumo_top).toLocaleString("en-IN")),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace" } }, "Rs " + Number(s.kijun).toLocaleString("en-IN")),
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
ReactDOM.createRoot(rootEl).render(e(KumoBreakoutApp));
} else {
ReactDOM.render(e(KumoBreakoutApp), rootEl);
}
}
})();
