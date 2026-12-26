(function () {
  "use strict";
  var e = React.createElement;
  var useState = React.useState;
  var useEffect = React.useEffect;
  var useMemo = React.useMemo;

  var SL = String.fromCharCode(47);
  var SVG_NS = "http:" + SL + SL + "www.w3.org" + SL + "2000" + SL + "svg";

  var CSS = [
    ".gc-wrap{max-width:1280px;margin:0 auto;padding:22px 18px 54px}",
    ".gc-top{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:14px;margin-bottom:16px}",
    ".gc-h1{margin:0;font-size:25px;font-weight:800;letter-spacing:-.02em;color:#ffffff}",
    ".gc-sub{margin:4px 0 0;font-size:13px;color:#94a3b8}",
    ".gc-schem{background:#0b1120;border:1px solid #1e293b;border-radius:12px;padding:8px 12px;display:flex;align-items:center;gap:10px}",
    ".gc-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-bottom:14px}",
    "@media(max-width:780px){.gc-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}}",
    ".gc-kpi{background:#0b1120;border:1px solid #1e293b;border-radius:11px;padding:12px 14px}",
    ".gc-klbl{font-size:11px;color:#94a3b8;text-transform:uppercase;letter-spacing:.05em;font-weight:700}",
    ".gc-kval{font-size:22px;font-weight:800;margin-top:3px;color:#f8fafc}",
    ".gc-study{background:#091122;border:1px solid #1d4ed8;border-radius:10px;padding:10px 14px;font-size:12.5px;color:#bfdbfe;margin-bottom:14px}",
    ".gc-insp{background:#0b1120;border:1px solid #1e293b;border-radius:12px;padding:15px 18px;margin-bottom:14px;display:grid;grid-template-columns:1.25fr 1fr;gap:18px}",
    "@media(max-width:860px){.gc-insp{grid-template-columns:1fr}}",
    ".gc-insp h3{margin:0 0 6px;font-size:16px;color:#ffffff}",
    ".gc-clist{margin:0;padding-left:18px;font-size:12.5px;color:#cbd5e1}",
    ".gc-clist li{margin-bottom:4px}",
    ".gc-inv{margin-top:8px;font-size:12px;color:#fda4af;font-weight:600}",
    ".gc-bar{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px}",
    ".gc-pills{display:flex;flex-wrap:wrap;gap:6px}",
    ".gc-pill{border:1px solid #1e293b;background:#0b1120;color:#94a3b8;font-size:12px;font-weight:700;padding:6px 12px;border-radius:999px;cursor:pointer}",
    ".gc-pill.on,.gc-pill:hover{background:#f8fafc;color:#050811;border-color:#f8fafc}",
    ".gc-sizer{display:flex;flex-wrap:wrap;gap:8px;align-items:center}",
    ".gc-inp{background:#0b1120;color:#f8fafc;border:1px solid #334155;border-radius:8px;padding:6px 10px;font-size:12px;width:110px}",
    ".gc-tbox{overflow-x:auto;background:#0b1120;border:1px solid #1e293b;border-radius:12px}",
    ".gc-tbl{width:100%;border-collapse:collapse;font-size:12.5px;white-space:nowrap;background-color:#0b1120!important}",
    ".gc-tbl th{background-color:#111827!important;color:#94a3b8!important;font-size:11px;text-transform:uppercase;letter-spacing:.04em;padding:10px;text-align:left;border-bottom:1px solid #1e293b!important}",
    ".gc-tbl th.num,.gc-tbl td.num{text-align:right}",
    ".gc-tbl td{background-color:#0b1120!important;padding:10px;border-bottom:1px solid #162033!important;color:#f8fafc}",
    ".gc-row{cursor:pointer}",
    ".gc-row:hover td{background-color:#111a2e!important}",
    ".gc-row.sel td{background-color:#13213c!important}"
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

  function HeaderGoldenCrossSvg() {
    return e("div", { className: "gc-schem" },
      e("svg", { width: 460, height: 150, viewBox: "0 0 460 150", xmlns: SVG_NS },
        e("polyline", { fill: "none", stroke: "#64748b", strokeWidth: "2.0", points: "18,122 115,115 215,107 320,99 405,92" }),
        e("polyline", { fill: "none", stroke: "#fbbf24", strokeWidth: "2.2", points: "18,136 105,119 185,99 275,80 355,65 405,55" }),
        e("circle", { cx: 148, cy: 112, r: 5.5, fill: "rgba(251,191,36,0.25)", stroke: "#fbbf24", strokeWidth: "1.8" }),
        e("polyline", { fill: "none", stroke: "#38bdf8", strokeWidth: "1.8", points: "26,128 106,100 192,48 242,60 278,76 326,48 386,32" }),
        e("line", { x1: 278, y1: 52, x2: 278, y2: 78, stroke: "#34d399", strokeWidth: "2.0" }),
        e("rect", { x: 273, y: 56, width: 10, height: 16, fill: "#10b981", stroke: "#34d399" }),
        e("rect", { x: 272, y: 124, width: 12, height: 22, fill: "#34d399" }),
        e("rect", { x: 252, y: 136, width: 10, height: 10, fill: "#ef4444" }),
        e("text", { x: 14, y: 16, fill: "#cbd5e1", fontSize: "10", fontWeight: "700", fontFamily: "Consolas,monospace" }, "GOLDEN CROSS (50 > 200) + RSI(2) DIP + VOL REVERSAL"),
        e("text", { x: 158, y: 126, fill: "#fbbf24", fontSize: "9.5", fontWeight: "800", fontFamily: "Consolas,monospace" }, "GOLDEN CROSS"),
        e("text", { x: 290, y: 42, fill: "#34d399", fontSize: "9.5", fontWeight: "800", fontFamily: "Consolas,monospace" }, "VOL REVERSAL"),
        e("text", { x: 410, y: 58, fill: "#fbbf24", fontSize: "9.5", fontFamily: "Consolas,monospace" }, "SMA-50"),
        e("text", { x: 410, y: 95, fill: "#94a3b8", fontSize: "9.5", fontFamily: "Consolas,monospace" }, "SMA-200")
      )
    );
  }

  function GoldenCrossApp() {
    var stData = useState(null), data = stData[0], setData = stData[1];
    var stStage = useState("ALL"), stageFilt = stStage[0], setStageFilt = stStage[1];
    var stSel = useState(0), selIdx = stSel[0], setSelIdx = stSel[1];
    var stCap = useState(function () { return localStorage.getItem("ss_cap") || "100000"; }), cap = stCap[0], setCap = stCap[1];
    var stRisk = useState(function () { return localStorage.getItem("ss_risk") || "1.0"; }), risk = stRisk[0], setRisk = stRisk[1];

    useEffect(function () {
      fetch("/golden_cross_swing.json?v=" + Date.now(), { cache: "no-store" })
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

    return e("div", { className: "gc-wrap" },
      e("style", null, CSS),
      e("div", { className: "gc-top" },
        e("div", null,
          e("h1", { className: "gc-h1" }, "Golden Cross & RSI(2) Pullback Snapback"),
          e("p", { className: "gc-sub" }, "High-Liquidity (>= Rs 25 Cr/d) Golden Cross Leaders (SMA-50 > 200) After 3D Profit-Booking Dip & RSI(2) Reversal | " + (data ? (data.updated_ist + " (" + data.session_mode + ")") : "Syncing..."))
        ),
        e(HeaderGoldenCrossSvg)
      ),

      e("div", { className: "gc-kpis" },
        e("div", { className: "gc-kpi" },
          e("div", { className: "gc-klbl" }, "Total Liquid Setups"),
          e("div", { className: "gc-kval" }, String(summ.total || 0))
        ),
        e("div", { className: "gc-kpi" },
          e("div", { className: "gc-klbl" }, "Confirmed Reversals"),
          e("div", { className: "gc-kval", style: { color: "#34d399" } }, String(summ.confirmed || 0))
        ),
        e("div", { className: "gc-kpi" },
          e("div", { className: "gc-klbl" }, "Developing Coils"),
          e("div", { className: "gc-kval", style: { color: "#38bdf8" } }, String(summ.developing || 0))
        ),
        e("div", { className: "gc-kpi" },
          e("div", { className: "gc-klbl" }, "5Y Walk-Forward Study"),
          e("div", { className: "gc-kval", style: { color: "#fbbf24" } }, study.win_rate + "% (" + study.profit_factor + " PF)")
        )
      ),

      e("div", { className: "gc-study" },
        "5-Year Zero-Lookahead Walk-Forward Study (2021-2026): ",
        e("b", null, study.trades + " trades"),
        " | Win Rate: ",
        e("b", null, study.win_rate + "%"),
        " | Avg Net Return: ",
        e("b", null, (study.avg_net_pct >= 0 ? "+" : "") + study.avg_net_pct + "%"),
        " | Profit Factor: ",
        e("b", null, String(study.profit_factor)),
        " (next-day open fill, 50% lock at Close > SMA-10 + BE trail, 50% runner to +9.5%, 0.45% NSE cost)"
      ),

      active && e("div", { className: "gc-insp" },
        e("div", null,
          e("h3", null, active.ticker + " (" + active.sector + ") - Golden Cross & RSI(2) Snapback Level Map"),
          e("ul", { className: "gc-clist" },
            (active.present_confirmations || new Array()).map(function (cItem, idx) {
              return e("li", { key: "p-" + idx }, cItem);
            })
          ),
          e("div", { className: "gc-inv" }, active.invalidation)
        ),
e("div", { style: { display: "grid", gridTemplateColumns: "repeat(2,minmax(0,1fr))", gap: "8px", fontSize: "12.5px", fontFamily: "Consolas,monospace" } },
e("div", { style: { background: "#111827", padding: "9px 11px", borderRadius: "8px" } }, "SMA-50: Rs " + Number(active.sma50).toLocaleString("en-IN")),
e("div", { style: { background: "#111827", padding: "9px 11px", borderRadius: "8px" } }, "RSI(2): " + active.rsi2 + " | SMA-10: Rs " + Number(active.sma10).toLocaleString("en-IN")),
e("div", { style: { background: "#111827", padding: "9px 11px", borderRadius: "8px" } }, "Prior Run: +" + active.prior_run_pct + "% | PB: -" + active.pullback_pct + "%"),
e("div", { style: { background: "#111827", padding: "9px 11px", borderRadius: "8px" } }, "Turnover: Rs " + Number(active.turnover_cr).toLocaleString("en-IN") + " Cr/d"),
e("div", { style: { background: "#111827", padding: "9px 11px", borderRadius: "8px", color: "#34d399" } }, "Entry: Rs " + Number(active.entry).toLocaleString("en-IN")),
e("div", { style: { background: "#111827", padding: "9px 11px", borderRadius: "8px", color: "#38bdf8" } }, "Target: Rs " + Number(active.target).toLocaleString("en-IN") + " (1:" + active.rr_ratio + ")")
)
),
e("div", { className: "gc-bar" },
e("div", { className: "gc-pills" },
[["ALL", "All Setups (" + allSetups.length + ")"], ["CONFIRMED", "Confirmed (" + (summ.confirmed || 0) + ")"], ["DEVELOPING", "Developing (" + (summ.developing || 0) + ")"]].map(function (t) {
return e("button", {
key: t[0],
type: "button",
className: "gc-pill" + (stageFilt === t[0] ? " on" : ""),
onClick: function () { setStageFilt(t[0]); setSelIdx(0); }
}, t[1]);
})
),
e("div", { className: "gc-sizer" },
e("span", { style: { fontSize: "12px", color: "#94a3b8" } }, "Capital Rs:"),
e("input", {
className: "gc-inp",
value: cap,
onChange: function (ev) { setCap(ev.target.value); localStorage.setItem("ss_cap", ev.target.value); }
}),
e("span", { style: { fontSize: "12px", color: "#94a3b8" } }, "Risk %:"),
e("input", {
className: "gc-inp",
style: { width: "68px" },
value: risk,
onChange: function (ev) { setRisk(ev.target.value); localStorage.setItem("ss_risk", ev.target.value); }
})
)
),
e("div", { className: "gc-tbox" },
e("table", { className: "gc-tbl" },
e("thead", null,
e("tr", null,
e("th", null, "Ticker"),
e("th", null, "Sector"),
e("th", null, "Stage"),
e("th", { className: "num" }, "Score"),
e("th", { className: "num" }, "Turnover"),
e("th", { className: "num" }, "Prior Run"),
e("th", { className: "num" }, "Pullback"),
e("th", { className: "num" }, "Vol Ratio"),
e("th", { className: "num" }, "SMA-50"),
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
className: "gc-row" + (isSel ? " sel" : ""),
onClick: function () { setSelIdx(idx); }
},
e("td", { style: { fontWeight: 800, color: "#38bdf8" } }, s.ticker),
e("td", null, s.sector),
e("td", null, e("span", { style: stageBadge(s.stage) }, s.stage)),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", fontWeight: 800 } }, String(s.signal_score)),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace" } }, "Rs " + Number(s.turnover_cr).toLocaleString("en-IN") + " Cr"),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", color: "#34d399" } }, "+" + s.prior_run_pct + "%"),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", color: "#fbbf24" } }, "-" + s.pullback_pct + "%"),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace" } }, s.vol_ratio + "x"),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace" } }, "Rs " + Number(s.sma50).toLocaleString("en-IN")),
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
ReactDOM.createRoot(rootEl).render(e(GoldenCrossApp));
} else {
ReactDOM.render(e(GoldenCrossApp), rootEl);
}
}
})();
