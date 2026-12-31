(function(){
  var e = React.createElement;
  var useState = React.useState;
  var useMemo = React.useMemo;
  var useEffect = React.useEffect;

  var CSS = [
    ":root{--bg:#07090f;--card:rgba(15,23,42,.78);--bdr:rgba(148,163,184,.16);--txt:#f8fafc;--mut:#94a3b8;--cyan:#38bdf8;--grn:#34d399;--amb:#fbbf24;--red:#f87171}",
    "*{box-sizing:border-box}",
    "body{font-family:Inter,Segoe UI,system-ui,sans-serif;background:radial-gradient(circle at 12% 0%,rgba(56,189,248,.11),transparent 42%),var(--bg);color:var(--txt)}",
    ".wrap{max-width:1320px;margin:0 auto;padding:24px 18px 56px}",
    ".hdr{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:16px;padding-bottom:18px;border-bottom:1px solid var(--bdr);margin-bottom:20px}",
    "h1{margin:0 0 10px;font-size:26px;font-weight:800;letter-spacing:-.02em}",
    ".meta{display:inline-block;font-size:12px;color:#cbd5e1;background:var(--card);border:1px solid var(--bdr);padding:7px 12px;border-radius:10px}",
    ".kpis{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px;margin-bottom:18px}",
    "@media(max-width:860px){.kpis{grid-template-columns:repeat(2,minmax(0,1fr))}}",
    ".kpi{background:var(--card);backdrop-filter:blur(12px);border:1px solid var(--bdr);border-radius:12px;padding:13px 15px}",
    ".kpi-l{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--mut);margin-bottom:4px}",
    ".kpi-v{font-size:22px;font-weight:800;font-variant-numeric:tabular-nums}",
    ".ctrls{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:14px}",
    ".sel-grp{display:flex;flex-wrap:wrap;gap:10px}",
    "select{background:#0f172a;color:#f8fafc;border:1px solid var(--bdr);border-radius:9px;padding:8px 12px;font-size:13px;font-weight:600}",
    ".tbl-wrap{background:var(--card);backdrop-filter:blur(12px);border:1px solid var(--bdr);border-radius:14px;overflow-x:auto}",
    "table.sc-tbl{width:100%;border-collapse:collapse;font-size:13px}",
    "table.sc-tbl th{text-align:left;padding:11px 10px;font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--mut);border-bottom:1px solid var(--bdr);white-space:nowrap}",
    "table.sc-tbl td{padding:11px 10px;border-bottom:1px solid rgba(148,163,184,.08);white-space:nowrap}",
    "table.sc-tbl tr:hover td{background:rgba(56,189,248,.06)}",
    ".num{text-align:right;font-variant-numeric:tabular-nums}",
    ".sym{color:var(--cyan);font-weight:800;text-decoration:none}",
    ".sc-hi{color:var(--grn);font-weight:800}",
    ".sc-md{color:var(--amb);font-weight:800}",
    ".st-CONFIRMED{background:rgba(16,185,129,.16);color:#6ee7b7;border:1px solid rgba(16,185,129,.35);padding:3px 8px;border-radius:6px;font-size:11px;font-weight:700}",
    ".st-DEVELOPING{background:rgba(56,189,248,.16);color:#7dd3fc;border:1px solid rgba(56,189,248,.35);padding:3px 8px;border-radius:6px;font-size:11px;font-weight:700}",
    ".pos{color:var(--grn);font-weight:700}",
    ".neg{color:var(--red);font-weight:700}"
  ].join("\n");

  function fmt(v){
    return (v === null || v === undefined || isNaN(v)) ? "-" : Number(v).toFixed(2);
  }

  function SmallCapHeaderSvg(){
    return e("svg", {
      viewBox: "0 0 460 150",
      width: "460",
      height: "150",
      style: {maxWidth: "100%", border: "1px solid rgba(148,163,184,.2)", borderRadius: "12px", background: "#0b1120", flexShrink: 0}
    },
      e("rect", {x: "292", y: "18", width: "150", height: "42", fill: "rgba(52,211,153,.16)"}),
      e("rect", {x: "292", y: "60", width: "150", height: "44", fill: "rgba(248,113,113,.14)"}),
      e("line", {x1: "16", y1: "18", x2: "442", y2: "18", stroke: "#34d399", "stroke-dasharray": "4 3"}),
      e("line", {x1: "16", y1: "60", x2: "442", y2: "60", stroke: "#38bdf8", "stroke-width": "1.6"}),
      e("line", {x1: "16", y1: "104", x2: "442", y2: "104", stroke: "#f87171", "stroke-dasharray": "4 3"}),
      e("line", {x1: "16", y1: "132", x2: "290", y2: "132", stroke: "#94a3b8", "stroke-width": "1.3"}),
      e("line", {x1: "145", y1: "62", x2: "145", y2: "130", stroke: "#f87171", "stroke-width": "1.6"}),
      e("rect", {x: "140", y: "70", width: "10", height: "52", rx: "1.5", fill: "#f87171"}),
      e("line", {x1: "171", y1: "76", x2: "171", y2: "128", stroke: "#34d399", "stroke-width": "1.6"}),
      e("rect", {x: "166", y: "82", width: "10", height: "40", rx: "1.5", fill: "#34d399"}),
      e("line", {x1: "197", y1: "64", x2: "197", y2: "102", stroke: "#34d399", "stroke-width": "1.6"}),
      e("rect", {x: "192", y: "68", width: "10", height: "28", rx: "1.5", fill: "#34d399"}),
      e("line", {x1: "223", y1: "62", x2: "223", y2: "90", stroke: "#34d399", "stroke-width": "1.6"}),
      e("rect", {x: "218", y: "66", width: "10", height: "18", rx: "1.5", fill: "#34d399"}),
      e("line", {x1: "248", y1: "61", x2: "248", y2: "80", stroke: "#fbbf24", "stroke-width": "1.6"}),
      e("rect", {x: "243", y: "64", width: "10", height: "12", rx: "1.5", fill: "#fbbf24"}),
      e("line", {x1: "274", y1: "28", x2: "274", y2: "64", stroke: "#34d399", "stroke-width": "1.8"}),
      e("rect", {x: "269", y: "32", width: "10", height: "28", rx: "1.5", fill: "#34d399"}),
      e("text", {x: "20", y: "13", fill: "#34d399", "font-size": "10", "font-weight": "700"}, "TP1 (+10%) / TP2 (+25%)"),
      e("text", {x: "20", y: "55", fill: "#38bdf8", "font-size": "10", "font-weight": "700"}, "Multi-Year Turnaround Ceiling"),
      e("text", {x: "20", y: "99", fill: "#f87171", "font-size": "10", "font-weight": "700"}, "Upper-Coil Stop"),
      e("text", {x: "20", y: "143", fill: "#94a3b8", "font-size": "10", "font-weight": "700"}, "Rs 100-1000 Cr Base Floor"),
      e("text", {x: "300", y: "87", fill: "#f8fafc", "font-size": "11", "font-weight": "700"}, "Small-Cap Turnaround")
    );
  }

  function App(){
    var stData = useState(null);
    var data = stData[0], setData = stData[1];
    var stStage = useState("ALL");
    var stage = stStage[0], setStage = stStage[1];
    var stSort = useState("score");
    var sortBy = stSort[0], setSortBy = stSort[1];

    useEffect(function(){
      fetch("/smallcap_turnaround_base.json?v=" + Date.now(), {cache: "no-store"})
        .then(function(r){ return r.json(); })
        .then(function(d){ setData(d); })
        .catch(function(){ setData({setups: new Array(), summary: {}, study: {}}); });
    }, new Array());

    var rows = (data && Array.isArray(data.setups)) ? data.setups : new Array();
    var sum = (data && data.summary) || {};
    var study = (data && data.study) || {};

    var filtered = useMemo(function(){
      var xs = rows.filter(function(r){ return stage === "ALL" || r.stage === stage; });
      xs.sort(function(a, b){
        if(sortBy === "years") return Number(b.base_weeks) - Number(a.base_weeks);
        if(sortBy === "rvol") return Number(b.rvol) - Number(a.rvol);
        if(sortBy === "rr") return Number(b.rr_ratio) - Number(a.rr_ratio);
        return Number(b.signal_score) - Number(a.signal_score);
      });
      return xs;
    }, [rows, stage, sortBy]);

    return e("div", null,
      e("style", null, CSS),
      e("div", {className: "wrap"},
        e("div", {className: "hdr"},
          e("div", null,
            e("h1", null, "Small-Cap Turnaround Base Screener"),
            e("div", {className: "meta"}, data ? ((data.updated_ist || "-") + " | " + (data.session_mode || "EOD")) : "Syncing...")
          ),
          e(SmallCapHeaderSvg)
        ),
        e("div", {className: "kpis"},
          e("div", {className: "kpi"}, e("div", {className: "kpi-l"}, "Active Setups"), e("div", {className: "kpi-v"}, String(sum.total || 0))),
          e("div", {className: "kpi"}, e("div", {className: "kpi-l"}, "Confirmed Breakout"), e("div", {className: "kpi-v", style: {color: "var(--grn)"}}, String(sum.confirmed || 0))),
          e("div", {className: "kpi"}, e("div", {className: "kpi-l"}, "Developing Coil"), e("div", {className: "kpi-v", style: {color: "var(--cyan)"}}, String(sum.developing || 0))),
          e("div", {className: "kpi"}, e("div", {className: "kpi-l"}, "5Y WF Win Rate"), e("div", {className: "kpi-v", style: {color: "var(--amb)"}}, study.trades > 0 ? (Number(study.win_rate).toFixed(1) + "%") : "-")),
          e("div", {className: "kpi"}, e("div", {className: "kpi-l"}, "5Y WF Avg Net"), e("div", {className: "kpi-v", style: {color: "var(--grn)"}}, study.trades > 0 ? ("+" + Number(study.avg_return_pct).toFixed(2) + "%") : "-"))
        ),
        e("div", {className: "ctrls"},
          e("div", {className: "sel-grp"},
            e("select", {value: stage, onChange: function(ev){ setStage(ev.target.value); }},
              e("option", {value: "ALL"}, "Stage: All Setups"),
              e("option", {value: "CONFIRMED"}, "Confirmed Breakout"),
              e("option", {value: "DEVELOPING"}, "Developing Coil")
            ),
e("select", {value: sortBy, onChange: function(ev){ setSortBy(ev.target.value); }},
e("option", {value: "score"}, "Sort: Signal Score"),
e("option", {value: "years"}, "Sort: Base Span (Years)"),
e("option", {value: "rvol"}, "Sort: Volume Surge (RVOL)"),
e("option", {value: "rr"}, "Sort: Net R:R")
)
)
),
e("div", {className: "tbl-wrap"},
e("table", {className: "sc-tbl"},
e("thead", null,
e("tr", null,
e("th", null, "Symbol"),
e("th", null, "Sector"),
e("th", {className: "num"}, "Score"),
e("th", {className: "num"}, "Base Span"),
e("th", {className: "num"}, "Depth %"),
e("th", {className: "num"}, "RVOL"),
e("th", {className: "num"}, "Ceiling"),
e("th", {className: "num"}, "Entry"),
e("th", {className: "num"}, "Stop Loss"),
e("th", {className: "num"}, "TP1 (50%)"),
e("th", {className: "num"}, "TP2"),
e("th", {className: "num"}, "Net R:R"),
e("th", null, "Status")
)
),
e("tbody", null,
!data
? e("tr", null, e("td", {colSpan: 13}, "Loading..."))
: filtered.length === 0
? e("tr", null, e("td", {colSpan: 13, style: {color: "#94a3b8", padding: "18px 12px"}}, "No active setups today."))
: filtered.map(function(r){
return e("tr", {key: r.ticker},
e("td", null, e("a", {className: "sym", href: "https://www.tradingview.com/chart/?symbol=NSE%3A" + encodeURIComponent(r.ticker), target: "_blank", rel: "noopener noreferrer" }, r.ticker)),
e("td", null, r.sector || "OTHER"),
e("td", {className: "num"}, e("span", {className: Number(r.signal_score) >= 80 ? "sc-hi" : "sc-md"}, String(r.signal_score))),
e("td", {className: "num pos"}, Number(r.base_years || 0).toFixed(1) + "y (" + r.base_weeks + "w)"),
e("td", {className: "num"}, Number(r.base_depth_pct || 0).toFixed(1) + "%"),
e("td", {className: "num pos"}, Number(r.rvol || 0).toFixed(2) + "x"),
e("td", {className: "num"}, fmt(r.box_top)),
e("td", {className: "num"}, fmt(r.entry)),
e("td", {className: "num neg"}, fmt(r.mid_stop)),
e("td", {className: "num pos"}, fmt(r.tp1)),
e("td", {className: "num pos"}, fmt(r.tp2)),
e("td", {className: "num"}, fmt(r.rr_ratio)),
e("td", null, e("span", {className: "st-" + r.stage}, r.stage))
);
})
)
)
)
)
);
}
var rootEl = document.getElementById("root");
if(ReactDOM.createRoot){
ReactDOM.createRoot(rootEl).render(e(App));
} else {
ReactDOM.render(e(App), rootEl);
}
})();