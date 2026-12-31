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
    ".gc-top{display:grid;grid-template-columns:minmax(0,1fr) 460px;align-items:center;gap:18px;margin-bottom:16px}",
    "@media(max-width:940px){.gc-top{grid-template-columns:1fr}}",
    ".gc-h1{margin:0;font-size:26px;font-weight:800;letter-spacing:-.02em;color:#ffffff}",
    ".gc-stamp{margin:6px 0 0;font-size:12px;color:#94a3b8;font-family:Consolas,monospace}",
    ".gc-schem{background:#0b1120;border:1px solid #1e293b;border-radius:12px;padding:8px 10px;width:460px;max-width:100%;box-sizing:border-box}",
    ".gc-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-bottom:14px}",
    "@media(max-width:780px){.gc-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}}",
    ".gc-kpi{background:#0b1120;border:1px solid #1e293b;border-radius:11px;padding:12px 14px}",
    ".gc-klbl{font-size:11px;color:#94a3b8;text-transform:uppercase;letter-spacing:.05em;font-weight:700}",
    ".gc-kval{font-size:22px;font-weight:800;margin-top:3px;color:#f8fafc}",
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
    ".gc-tbox{overflow-x:auto;background:#0b1120;border:1px solid #1e293b;border-radius:12px;margin-bottom:18px}",
    ".gc-tbl{width:100%;border-collapse:collapse;font-size:12.5px;white-space:nowrap;background-color:#0b1120!important}",
    ".gc-tbl th{background-color:#111827!important;color:#94a3b8!important;font-size:11px;text-transform:uppercase;letter-spacing:.04em;padding:10px;text-align:left;border-bottom:1px solid #1e293b!important}",
    ".gc-tbl th.num,.gc-tbl td.num{text-align:right}",
    ".gc-tbl td{background-color:#0b1120!important;padding:10px;border-bottom:1px solid #162033!important;color:#f8fafc}",
    ".gc-row{cursor:pointer}",
    ".gc-row:hover td{background-color:#111a2e!important}",
    ".gc-row.sel td{background-color:#13213c!important}",
    ".gc-trk{background:#0b1120;border:1px solid #1e293b;border-radius:12px;padding:15px 18px}",
    ".gc-trk-hdr{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px}",
    ".gc-trk-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin-bottom:12px}",
    "@media(max-width:780px){.gc-trk-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}}",
    ".gc-tk{background:#111827;border:1px solid #1f2937;border-radius:9px;padding:9px 12px}"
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
      e("svg", { width: 460, height: 150, viewBox: "0 0 460 150", style: { width: "100%", maxWidth: "460px", height: "auto", display: "block" }, xmlns: SVG_NS },
        e("text", { x: 14, y: 16, fill: "#cbd5e1", fontSize: "10", fontWeight: "700", fontFamily: "Consolas,monospace" }, "NEAR GOLDEN CROSS (EMA-50 x EMA-200 CONVERGENCE)"),
        e("path", { fill: "none", stroke: "#64748b", strokeWidth: "2.0", d: "M 18 106 Q 140 108 260 100 T 388 88" }),
        e("path", { fill: "none", stroke: "#fbbf24", strokeWidth: "2.3", d: "M 18 128 Q 95 118 148 105 T 275 74 T 388 52" }),
        e("circle", { cx: 148, cy: 105, r: 6.5, fill: "rgba(251,191,36,0.22)", stroke: "#fbbf24", strokeWidth: "1.8" }),
        e("polyline", { fill: "none", stroke: "#38bdf8", strokeWidth: "1.8", points: "22,134 86,112 148,92 216,44 252,58 282,73 332,44 382,28" }),
        e("line", { x1: 282, y1: 50, x2: 282, y2: 75, stroke: "#34d399", strokeWidth: "2.0" }),
        e("rect", { x: 277, y: 54, width: 10, height: 16, fill: "#10b981", stroke: "#34d399" }),
        e("rect", { x: 262, y: 135, width: 9, height: 10, fill: "#ef4444" }),
        e("rect", { x: 277, y: 123, width: 10, height: 22, fill: "#34d399" }),
        e("text", { x: 112, y: 124, fill: "#fbbf24", fontSize: "9.5", fontWeight: "800", fontFamily: "Consolas,monospace" }, "EMA GOLDEN CROSS"),
        e("text", { x: 294, y: 40, fill: "#34d399", fontSize: "9.5", fontWeight: "800", fontFamily: "Consolas,monospace" }, "RSI(2) REVERSAL"),
        e("text", { x: 394, y: 55, fill: "#fbbf24", fontSize: "9.5", fontWeight: "700", fontFamily: "Consolas,monospace" }, "EMA-50"),
        e("text", { x: 394, y: 91, fill: "#94a3b8", fontSize: "9.5", fontWeight: "700", fontFamily: "Consolas,monospace" }, "EMA-200")
      )
    );
  }

  function GoldenCrossApp() {
    var stData = useState(null), data = stData[0], setData = stData[1];
    var stLedger = useState(null), ledger = stLedger[0], setLedger = stLedger[1];
    var stStage = useState("ALL"), stageFilt = stStage[0], setStageFilt = stStage[1];
    var stSel = useState(0), selIdx = stSel[0], setSelIdx = stSel[1];
    var stCap = useState(function () { return localStorage.getItem("ss_cap") || "100000"; }), cap = stCap[0], setCap = stCap[1];
    var stRisk = useState(function () { return localStorage.getItem("ss_risk") || "1.0"; }), risk = stRisk[0], setRisk = stRisk[1];

    useEffect(function () {
      var ts = Date.now();
      fetch("/fresh_golden_cross.json?v=" + ts, { cache: "no-store" })
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (d) { if (d) setData(d); })
        .catch(function () {});
      fetch("/pattern_ledger.json?v=" + ts, { cache: "no-store" })
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (d) { if (d) setLedger(d); })
        .catch(function () {});
    }, new Array());

    var allSetups = (data && Array.isArray(data.setups)) ? data.setups : new Array();
    var rows = useMemo(function () {
      if (stageFilt === "ALL") return allSetups;
      return allSetups.filter(function (s) { return s.stage === stageFilt; });
    }, [allSetups, stageFilt]);

    var gcTrades = useMemo(function () {
      var tr = (ledger && Array.isArray(ledger.trades)) ? ledger.trades : new Array();
      return tr.filter(function (t) { return t.pattern === "Fresh Golden Cross"; });
    }, [ledger]);

    var gcPerf = useMemo(function () {
      var bp = (ledger && ledger.by_pattern) || {};
      if (bp["Fresh Golden Cross"]) return bp["Fresh Golden Cross"];
      var closed = gcTrades.filter(function (t) { return t.status === "CLOSED"; });
      var wins = closed.filter(function (t) { return Number(t.net_return_pct || 0) > 0; }).length;
      var avg = closed.length ? (closed.reduce(function (a, b) { return a + Number(b.net_return_pct || 0); }, 0) / closed.length) : 0;
      return {
        total: gcTrades.length,
        closed: closed.length,
        open: gcTrades.filter(function (t) { return t.status === "OPEN" || t.status === "PENDING"; }).length,
        win_rate: closed.length ? Math.round((wins / closed.length) * 1000) / 10 : 0,
        avg_net_pct: Math.round(avg * 100) / 100
      };
    }, [ledger, gcTrades]);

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
          e("h1", { className: "gc-h1" }, "Near Golden Cross"),
          e("div", { className: "gc-stamp" }, data ? (data.updated_ist + " (" + data.session_mode + ")") : "Syncing...")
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
e("div", { className: "gc-kval", style: { color: "#fbbf24" } }, study.win_rate + "%")
)
),
active && e("div", { className: "gc-insp" },
e("div", null,
e("h3", null, active.ticker + " (" + active.sector + ") - Near Golden Cross Level Map"),
e("ul", { className: "gc-clist" },
(active.present_confirmations || new Array()).map(function (cItem, idx) {
return e("li", { key: "p-" + idx }, cItem);
})
),
e("div", { className: "gc-inv" }, active.invalidation)
),
e("div", { style: { display: "grid", gridTemplateColumns: "repeat(2,minmax(0,1fr))", gap: "8px", fontSize: "12.5px", fontFamily: "Consolas,monospace" } },
e("div", { style: { background: "#111827", padding: "9px 11px", borderRadius: "8px" } }, "EMA-50: Rs " + Number(active.ema50).toLocaleString("en-IN") + " (" + (active.spread_pct >= 0 ? "+" : "") + active.spread_pct + "%)"),
e("div", { style: { background: "#111827", padding: "9px 11px", borderRadius: "8px" } }, "EMA-200: Rs " + Number(active.ema200).toLocaleString("en-IN") + " | RSI(2): " + active.rsi2),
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
e("th", { className: "num" }, "EMA-50"),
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
e("td", null, e("a", { href: "https://www.tradingview.com/chart/?symbol=NSE%3A" + encodeURIComponent(s.ticker), target: "_blank", rel: "noopener noreferrer", onClick: function (ev) { ev.stopPropagation(); }, style: { fontWeight: 800, color: "#38bdf8", textDecoration: "none" } }, s.ticker)),
e("td", null, s.sector),
e("td", null, e("span", { style: stageBadge(s.stage) }, s.stage)),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", fontWeight: 800 } }, String(s.signal_score)),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace" } }, "Rs " + Number(s.turnover_cr).toLocaleString("en-IN") + " Cr"),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", color: "#34d399" } }, "+" + s.prior_run_pct + "%"),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", color: "#fbbf24" } }, "-" + s.pullback_pct + "%"),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace" } }, s.vol_ratio + "x"),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace" } }, "Rs " + Number(s.ema50).toLocaleString("en-IN")),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", color: "#34d399", fontWeight: 700 } }, "Rs " + Number(s.entry).toLocaleString("en-IN")),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", color: "#fb7185" } }, "Rs " + Number(s.mid_stop).toLocaleString("en-IN")),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", color: "#38bdf8", fontWeight: 700 } }, "Rs " + Number(s.target).toLocaleString("en-IN")),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", fontWeight: 800 } }, "1:" + s.rr_ratio),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", fontWeight: 800, color: "#fbbf24" } }, String(calcQty(s)))
);
})
)
)
),
e("div", { className: "gc-trk" },
        e("div", { className: "gc-trk-hdr" },
          e("div", { style: { fontSize: "15px", fontWeight: 800, color: "#ffffff" } }, "Performance Tracker - Near Golden Cross"),
          e("a", { href: "/pattern-tracker.html", style: { fontSize: "12px", fontWeight: 700, color: "#38bdf8", textDecoration: "none" } }, "Open Full Ledger ->")
        ),
        gcTrades.length === 0
          ? e("div", { style: { fontSize: "12.5px", color: "#94a3b8", padding: "6px 2px" } }, "Forward ledger initialized. Stocks appearing in Golden Cross Pullback are tracked automatically here.")
          : e("div", { style: { overflowX: "auto" } },
              e("table", { className: "gc-tbl" },
                e("thead", null,
                  e("tr", null,
                    e("th", null, "Ticker"),
                    e("th", null, "Stage"),
                    e("th", null, "Signal Date"),
                    e("th", { className: "num" }, "Appeared Price"),
                    e("th", { className: "num" }, "CMP"),
                    e("th", null, "Target Achieved"),
                    e("th", { className: "num" }, "% vs SMA-20"),
                    e("th", { className: "num" }, "% vs SMA-50"),
                    e("th", { className: "num" }, "% vs SMA-200")
                  )
                ),
                e("tbody", null,
                  gcTrades.map(function (tr, i) {
                    function fmtPct(v) {
                      if (v == null || isNaN(Number(v))) return "-";
                      var n = Number(v);
                      return (n >= 0 ? "+" : "") + n.toFixed(2) + "%";
                    }
                    function pctColor(v) {
                      if (v == null || isNaN(Number(v))) return "#94a3b8";
                      return Number(v) >= 0 ? "#34d399" : "#fb7185";
                    }
                    var isAch = (tr.target_achieved === true) || (tr.outcome === "TARGET") || (tr.target != null && Number(tr.last_close || 0) >= Number(tr.target));
                    var gapTgt = (tr.target != null && Number(tr.last_close || 0) > 0) ? (((Number(tr.target) - Number(tr.last_close)) / Number(tr.last_close)) * 100.0) : null;
                    var tgtBadgeStyle = isAch
                      ? { display: "inline-block", padding: "3px 8px", borderRadius: "6px", fontSize: "11px", fontWeight: 800, color: "#34d399", background: "rgba(16,185,129,0.14)", border: "1px solid rgba(52,211,153,0.4)" }
                      : { display: "inline-block", padding: "3px 8px", borderRadius: "6px", fontSize: "11px", fontWeight: 700, color: "#fbbf24", background: "rgba(245,158,11,0.12)", border: "1px solid rgba(245,158,11,0.35)" };
                    var tgtLabel = isAch ? "ACHIEVED" : ("NOT ACHIEVED" + (gapTgt != null && isFinite(gapTgt) ? (" (" + (gapTgt >= 0 ? "+" : "") + gapTgt.toFixed(1) + "%)") : ""));
                    return e("tr", { key: "tr-" + i },
                      e("td", null, e("a", { href: "https://www.tradingview.com/chart/?symbol=NSE%3A" + encodeURIComponent(tr.ticker), target: "_blank", rel: "noopener noreferrer", onClick: function (ev) { ev.stopPropagation(); }, style: { fontWeight: 800, color: "#38bdf8", textDecoration: "none" } }, tr.ticker)),
                      e("td", null, e("span", { style: stageBadge(tr.stage || "DEVELOPING") }, tr.stage || "-")),
                      e("td", { style: { fontFamily: "Consolas,monospace" } }, tr.signal_date || "-"),
                      e("td", { className: "num", style: { fontFamily: "Consolas,monospace" } }, "Rs " + Number(tr.signal_price || tr.last_close || 0).toLocaleString("en-IN")),
                      e("td", { className: "num", style: { fontFamily: "Consolas,monospace", fontWeight: 700 } }, "Rs " + Number(tr.last_close || 0).toLocaleString("en-IN")),
                      e("td", null, e("span", { style: tgtBadgeStyle }, tgtLabel)),
                      e("td", { className: "num", style: { fontFamily: "Consolas,monospace", color: pctColor(tr.pct_vs_sma20) } }, fmtPct(tr.pct_vs_sma20)),
                      e("td", { className: "num", style: { fontFamily: "Consolas,monospace", color: pctColor(tr.pct_vs_sma50) } }, fmtPct(tr.pct_vs_sma50)),
                      e("td", { className: "num", style: { fontFamily: "Consolas,monospace", color: pctColor(tr.pct_vs_sma200) } }, fmtPct(tr.pct_vs_sma200))
                    );
                  })
                )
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
