(function(){
  var e = React.createElement;
  var useState = React.useState;
  var useMemo = React.useMemo;
  var useEffect = React.useEffect;

  var CSS = [
    ":root{--bg:#060911;--card:#0d1322;--bdr:#1e293b;--txt:#f8fafc;--sub:#94a3b8;--dim:#64748b;--ind:#6366f1}",
    "*{box-sizing:border-box;margin:0;padding:0}",
    "body{background:radial-gradient(circle at 50% -10%,#162246 0%,var(--bg) 58%);color:var(--txt);font-family:Inter,Segoe UI,sans-serif;min-height:100vh;line-height:1.5}",
    ".shell{max-width:1220px;margin:0 auto;padding:18px 20px 64px}",
    ".toolbar{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:14px;margin:8px 0 18px}",
    ".ip-h1{font-size:24px;font-weight:800;letter-spacing:-.02em;color:#f8fafc}",
    ".date-badge{background:var(--card);border:1px solid var(--bdr);border-radius:10px;padding:7px 13px;font-family:ui-monospace,Consolas,monospace;font-size:12px;color:#cbd5e1}",
    ".controls-right{display:flex;flex-wrap:wrap;gap:10px;align-items:center}",
    ".seg{display:flex;background:#070b15;padding:3px;border-radius:9px;border:1px solid var(--bdr)}",
    ".seg-btn{padding:6px 13px;border-radius:7px;border:none;background:transparent;color:var(--sub);font-size:12px;font-weight:700;cursor:pointer}",
    ".seg-btn.active{background:var(--ind);color:#fff}",
    ".btn-csv{background:var(--card);border:1px solid var(--bdr);border-radius:9px;padding:7px 13px;color:#f8fafc;font-size:12px;font-weight:700;cursor:pointer;text-decoration:none}",
    ".btn-csv:hover{border-color:var(--ind);color:#a5b4fc}",
    ".matrix-box{background:var(--card);border:1px solid var(--bdr);border-radius:16px;overflow:hidden;box-shadow:0 24px 48px rgba(0,0,0,.45)}",
    "table.bm-tbl{width:100%;border-collapse:collapse}",
    "table.bm-tbl th{padding:13px 14px;font-size:11px;font-weight:800;text-transform:uppercase;letter-spacing:.07em;color:#cbd5e1;background:#080d1a;border-bottom:1px solid var(--bdr);text-align:center}",
    "table.bm-tbl th:first-child{text-align:left;padding-left:20px}",
    "table.bm-tbl td{padding:4px;border-bottom:1px solid #131b2e}",
    "table.bm-tbl td:first-child{padding:12px 16px 12px 20px}",
    "table.bm-tbl tr.row-clk{cursor:pointer;transition:background .12s}",
    "table.bm-tbl tr.row-clk:hover{background:rgba(56,189,248,.06)}",
    ".idx-row{display:flex;align-items:center;gap:8px;flex-wrap:wrap}",
    ".idx-name{font-size:14px;font-weight:700;color:#f8fafc}",
    ".idx-cnt{font-family:ui-monospace,Consolas,monospace;font-size:11px;color:var(--dim);margin-top:2px}",
    ".reg-b{font-size:9.5px;font-weight:800;letter-spacing:.05em;padding:2px 6px;border-radius:5px;text-transform:uppercase}",
    ".reg-LEADING{background:rgba(16,185,129,.2);color:#34d399;border:1px solid rgba(16,185,129,.4)}",
    ".reg-IMPROVING{background:rgba(56,189,248,.2);color:#38bdf8;border:1px solid rgba(56,189,248,.4)}",
    ".reg-WEAKENING{background:rgba(129,140,248,.2);color:#a5b4fc;border:1px solid rgba(129,140,248,.4)}",
    ".reg-LAGGING{background:rgba(244,63,94,.2);color:#fb7185;border:1px solid rgba(244,63,94,.4)}",
    ".heat-cell{border-radius:8px;padding:12px 8px;text-align:center;font-family:ui-monospace,Consolas,monospace;font-size:14px;font-weight:800}",
    ".rrg-box{margin-top:24px;background:var(--card);border:1px solid var(--bdr);border-radius:16px;padding:18px 20px}",
    ".rrg-head{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px}",
    ".rrg-title{font-size:13px;font-weight:800;letter-spacing:.07em;text-transform:uppercase;color:#f8fafc}",
    ".rrg-note{font-size:12px;color:#94a3b8}",
    ".comm-section{margin-top:24px;background:var(--card);border:1px solid var(--bdr);border-radius:16px;padding:20px 22px}",
    ".comm-hdr{font-size:13px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:#a5b4fc;margin-bottom:14px}",
    ".comm-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}",
    ".comm-card{background:#080d1a;border:1px solid #161e31;border-radius:12px;padding:14px 16px}",
    ".comm-lbl{font-size:11px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;margin-bottom:6px}",
    ".comm-txt{font-size:13px;color:#cbd5e1;line-height:1.5}",
    ".modal-bg{position:fixed;inset:0;background:rgba(2,6,23,.82);backdrop-filter:blur(6px);z-index:9999;display:flex;align-items:center;justify-content:center;padding:18px}",
    ".modal-card{background:#0f172a;border:1px solid rgba(56,189,248,.45);border-radius:14px;max-width:740px;width:100%;max-height:84vh;overflow:auto;padding:18px 20px}",
    ".modal-hd{display:flex;justify-content:space-between;align-items:center;gap:12px;padding-bottom:12px;border-bottom:1px solid rgba(148,163,184,.18);margin-bottom:12px}",
    ".close-btn{background:#1e293b;border:1px solid rgba(148,163,184,.25);color:#f8fafc;border-radius:8px;padding:5px 11px;font-weight:700;cursor:pointer}",
    "table.st-tbl{width:100%;border-collapse:collapse;font-size:12.5px}",
    "table.st-tbl th{color:#94a3b8;font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;padding:8px 6px;border-bottom:1px solid rgba(148,163,184,.18);text-align:right}",
    "table.st-tbl th:first-child{text-align:left}",
    "table.st-tbl td{padding:8px 6px;border-bottom:1px solid rgba(148,163,184,.08);text-align:right;font-variant-numeric:tabular-nums}",
    "table.st-tbl td:first-child{text-align:left}",
    ".pill-ret{display:inline-block;min-width:54px;text-align:right;padding:3px 7px;border-radius:6px;font-weight:700;font-size:12px}",
    ".stk-link{color:#38bdf8;font-weight:700;text-decoration:none}"
  ].join("\n");

  var REG_COLORS = {
    LEADING: "#34d399",
    IMPROVING: "#38bdf8",
    WEAKENING: "#a5b4fc",
    LAGGING: "#fb7185"
  };

  function cellStyle(pct){
    var p = Number(pct || 0);
    if(p >= 70) return {background: "rgba(16,185,129,.28)", color: "#6ee7b7"};
    if(p >= 55) return {background: "rgba(16,185,129,.16)", color: "#a7f3d0"};
    if(p >= 45) return {background: "rgba(245,158,11,.16)", color: "#fde68a"};
    if(p >= 30) return {background: "rgba(244,63,94,.16)", color: "#fecdd3"};
    return {background: "rgba(244,63,94,.28)", color: "#fda4af"};
  }

  function retStyle(val){
    var v = Number(val || 0);
    if(v > 0){
      var a = Math.min(0.36, 0.10 + Math.abs(v) * 0.025);
      return {background: "rgba(16,185,129," + a.toFixed(2) + ")", color: "#6ee7b7"};
    }
    if(v < 0){
      var b = Math.min(0.36, 0.10 + Math.abs(v) * 0.025);
      return {background: "rgba(239,68,68," + b.toFixed(2) + ")", color: "#fca5a5"};
    }
    return {background: "rgba(148,163,184,.12)", color: "#cbd5e1"};
  }

  function fmtPct1(v){
    var n = Number(v || 0);
    return (n > 0 ? "+" : "") + n.toFixed(1) + "%";
  }

  function RrgIndicesChart(props){
    var rows = props.rows;
    var onSelect = props.onSelect;
    var W = 960, H = 470, PAD_X = 64, PAD_Y = 56;
    var maxX = 4.0, maxY = 4.0;
    rows.forEach(function(r){
      maxX = Math.max(maxX, Math.abs(Number(r.rs30 || 0)) + 1.2, Math.abs(Number(r.rs30_t5 || 0)) + 1.2);
      maxY = Math.max(maxY, Math.abs(Number(r.rs10 || 0)) + 1.2, Math.abs(Number(r.rs10_t5 || 0)) + 1.2);
    });
    maxX = Math.ceil(maxX);
    maxY = Math.ceil(maxY);
    var cx = W / 2, cy = H / 2;
    var usableW = (W / 2) - PAD_X;
    var usableH = (H / 2) - PAD_Y;
    function toX(v){ return cx + (Number(v || 0) / maxX) * usableW; }
    function toY(v){ return cy - (Number(v || 0) / maxY) * usableH; }

    var sortedPts = rows.slice().sort(function(a, b){ return toY(a.rs10) - toY(b.rs10); });
    var placed = new Array();
    var nodes = sortedPts.map(function(r){
      var x1 = toX(r.rs30_t5), y1 = toY(r.rs10_t5);
      var x2 = toX(r.rs30), y2 = toY(r.rs10);
      var lbl = r.index_name;
      var lx = x2 + 10, ly = y2 + 4, anchor = "start";
      if(x2 > W - 140){ lx = x2 - 10; anchor = "end"; }
      for(var tries = 0; tries < 10; tries++){
        var clash = false;
        for(var k = 0; k < placed.length; k++){
          if(Math.abs(placed[k].x - lx) < 76 && Math.abs(placed[k].y - ly) < 16){ clash = true; break; }
        }
        if(!clash) break;
ly += (tries % 2 === 0 ? -15 : 15) * (Math.floor(tries / 2) + 1);
}
ly = Math.max(46, Math.min(H - 36, ly));
placed.push({x: lx, y: ly});
return {r: r, lbl: lbl, x1: x1, y1: y1, x2: x2, y2: y2, lx: lx, ly: ly, anchor: anchor};
});
var ticks = [-0.5, 0.5];
return e("div", null,
e("svg", {viewBox: "0 0 " + W + " " + H, style: {width: "100%", height: "auto", display: "block", background: "#05070c", borderRadius: "10px", border: "1px solid #1e293b"}},
e("rect", {x: cx, y: 0, width: cx, height: cy, fill: "rgba(16,185,129,.07)"}),
e("rect", {x: 0, y: 0, width: cx, height: cy, fill: "rgba(56,189,248,.06)"}),
e("rect", {x: cx, y: cy, width: cx, height: cy, fill: "rgba(129,140,248,.06)"}),
e("rect", {x: 0, y: cy, width: cx, height: cy, fill: "rgba(244,63,94,.07)"}),
ticks.map(function(f){
var gx = cx + f * usableW, gy = cy - f * usableH;
return e("g", {key: String(f)},
e("line", {x1: gx, y1: 36, x2: gx, y2: H - 30, stroke: "#1e293b", "stroke-dasharray": "3 4"}),
e("line", {x1: 42, y1: gy, x2: W - 42, y2: gy, stroke: "#1e293b", "stroke-dasharray": "3 4"}),
e("text", {x: gx, y: cy + 14, fill: "#64748b", "font-size": "10", "text-anchor": "middle"}, (f > 0 ? "+" : "") + (f * maxX).toFixed(1) + "%"),
e("text", {x: cx + 6, y: gy + 3, fill: "#64748b", "font-size": "10"}, (f > 0 ? "+" : "") + (f * maxY).toFixed(1) + "%")
);
}),
e("line", {x1: 24, y1: cy, x2: W - 24, y2: cy, stroke: "#475569", "stroke-width": "1.2"}),
e("line", {x1: cx, y1: 28, x2: cx, y2: H - 24, stroke: "#475569", "stroke-width": "1.2"}),
e("text", {x: W - 18, y: 22, fill: "#34d399", "font-size": "11.5", "font-weight": "800", "text-anchor": "end"}, "LEADING (30D+ / 10D+)"),
e("text", {x: W - 18, y: 36, fill: "#6ee7b7", "font-size": "10", "text-anchor": "end", opacity: "0.8"}, "Strong Trend & Momentum"),
e("text", {x: 18, y: 22, fill: "#38bdf8", "font-size": "11.5", "font-weight": "800", "text-anchor": "start"}, "IMPROVING (30D- / 10D+)"),
e("text", {x: 18, y: 36, fill: "#7dd3fc", "font-size": "10", "text-anchor": "start", opacity: "0.8"}, "Early Turnaround vs Nifty 50"),
e("text", {x: W - 18, y: H - 22, fill: "#a5b4fc", "font-size": "11.5", "font-weight": "800", "text-anchor": "end"}, "WEAKENING (30D+ / 10D-)"),
e("text", {x: W - 18, y: H - 9, fill: "#c7d2fe", "font-size": "10", "text-anchor": "end", opacity: "0.8"}, "30D Winner Cooling Off"),
e("text", {x: 18, y: H - 22, fill: "#fb7185", "font-size": "11.5", "font-weight": "800", "text-anchor": "start"}, "LAGGING (30D- / 10D-)"),
e("text", {x: 18, y: H - 9, fill: "#fda4af", "font-size": "10", "text-anchor": "start", opacity: "0.8"}, "Weak Trend & Momentum"),
e("text", {x: cx, y: 16, fill: "#94a3b8", "font-size": "10", "font-weight": "700", "text-anchor": "middle"}, "10D RS MOMENTUM (VS NIFTY 50)"),
e("text", {x: W - 26, y: cy - 6, fill: "#94a3b8", "font-size": "10", "font-weight": "700", "text-anchor": "end"}, "30D RS TREND ->"),
nodes.map(function(n){
var reg = n.r.regime || "LAGGING";
var col = REG_COLORS[reg] || "#e5e5e5";
var moved = Math.hypot(n.lx - n.x2, n.ly - n.y2) > 16;
return e("g", {key: n.r.index_name, style: {cursor: "pointer"}, onClick: function(){ onSelect(n.r); }},
e("line", {x1: n.x1, y1: n.y1, x2: n.x2, y2: n.y2, stroke: col, "stroke-width": "1.8", "stroke-opacity": "0.65"}),
e("circle", {cx: n.x1, cy: n.y1, r: "3.2", fill: col, "fill-opacity": "0.5"}),
moved ? e("line", {x1: n.x2, y1: n.y2, x2: n.lx + (n.anchor === "end" ? 3 : -3), y2: n.ly - 3, stroke: "#64748b", "stroke-width": "0.9", "stroke-dasharray": "2 2"}) : null,
e("circle", {cx: n.x2, cy: n.y2, r: "6.5", fill: col, stroke: "#05070c", "stroke-width": "1.5"}),
e("text", {x: n.lx, y: n.ly, fill: "#f8fafc", "font-size": "11.5", "font-weight": "700", "text-anchor": n.anchor}, n.lbl)
);
})
),
e("div", {style: {display: "flex", flexWrap: "wrap", justifyContent: "space-between", gap: "10px", marginTop: "10px", fontSize: "11.5px", color: "#94a3b8"}},
e("span", null, "How to read: Cohorts rotate clockwise from LAGGING -> IMPROVING -> LEADING -> WEAKENING."),
e("span", null, "Small dot = 5 trading days ago | Line = 5D rotation trail | Large dot = Today (click for stocks)")
)
);
}
function App(){
var stData = useState(null);
var data = stData[0], setData = stData[1];
var stMode = useState("pct");
var mode = stMode[0], setMode = stMode[1];
var stSel = useState(null);
var selected = stSel[0], setSelected = stSel[1];
useEffect(function(){
fetch("/breadth.json?v=" + Date.now(), {cache: "no-store"})
.then(function(r){ return r.json(); })
.then(function(d){ setData(d); })
.catch(function(){ setData({rows: new Array()}); });
}, new Array());
var rows = (data && Array.isArray(data.rows)) ? data.rows : new Array();
var comm = (data && data.commentary) || {};
function downloadCsv(){
if(!rows.length) return;
var lines = ["Index,Regime,Total,RS55_Pct,SMA20_Pct,SMA50_Pct,SMA100_Pct,SMA200_Pct,RS10,RS30"];
rows.forEach(function(r){
lines.push([r.index_name, r.regime || "-", r.total, r.pct.rs55, r.pct.sma20, r.pct.sma50, r.pct.sma100, r.pct.sma200, r.rs10 || 0, r.rs30 || 0].join(","));
});
var blob = new Blob([lines.join("\n")], {type: "text/csv"});
var a = document.createElement("a");
a.href = URL.createObjectURL(blob);
a.download = "nse_indices_pulse.csv";
a.click();
}
var cols = ["rs55", "sma20", "sma50", "sma100", "sma200"];
return e("div", null,
e("style", null, CSS),
e("div", {className: "shell"},
e("div", {className: "toolbar"},
e("div", null,
e("h1", {className: "ip-h1"}, "Indices Pulse & Participation Matrix"),
e("div", {className: "date-badge", style: {marginTop: "6px", display: "inline-block"}}, data ? ((data.updated_ist || "-") + " | " + (data.session_mode || "EOD") + " | " + (data.total_evaluated || 0) + " stocks") : "Syncing Market Breadth...")
),
e("div", {className: "controls-right"},
e("div", {className: "seg"},
e("button", {type: "button", className: "seg-btn" + (mode === "pct" ? " active" : ""), onClick: function(){ setMode("pct"); }}, "Per.(%)"),
e("button", {type: "button", className: "seg-btn" + (mode === "count" ? " active" : ""), onClick: function(){ setMode("count"); }}, "Count")
),
e("a", {className: "btn-csv", href: "/breadth-tracker.html"}, "Participation History"),
e("button", {type: "button", className: "btn-csv", onClick: downloadCsv}, "Export CSV")
)
),
e("main", {className: "matrix-box"},
e("div", {style: {overflowX: "auto"}},
e("table", {className: "bm-tbl"},
e("thead", null,
e("tr", null,
e("th", null, "Index / Sector (Click for Tickers)"),
e("th", null, "RS 55 > 0"),
e("th", null, "SMA 20"),
e("th", null, "SMA 50"),
e("th", null, "SMA 100"),
e("th", null, "SMA 200")
)
),
e("tbody", null,
!data
? e("tr", null, e("td", {colSpan: 6, style: {padding: "28px", textAlign: "center", color: "#94a3b8"}}, "Loading institutional breadth matrix..."))
: rows.map(function(r){
var reg = r.regime || "LAGGING";
return e("tr", {key: r.index_name, className: "row-clk", onClick: function(){ setSelected(r); }},
e("td", null,
e("div", {className: "idx-row"},
e("span", {className: "idx-name"}, r.index_name),
e("span", {className: "reg-b reg-" + reg}, reg)
),
e("div", {className: "idx-cnt"}, r.total + " stocks | 10D RS: " + (Number(r.rs10 || 0) >= 0 ? "+" : "") + Number(r.rs10 || 0).toFixed(2) + "%")
),
cols.map(function(k){
var pct = r.pct[k];
var val = mode === "pct" ? (pct + "%") : (r.count[k] + "/" + r.total);
return e("td", {key: k}, e("div", {className: "heat-cell", style: cellStyle(pct)}, val));
})
);
})
)
)
)
),
rows.length > 0
? e("section", {className: "rrg-box"},
e("div", {className: "rrg-head"},
e("span", {className: "rrg-title"}, "Relative Rotation Quadrant Map (30D RS vs 10D RS + 5-Day Trail)"),
e("span", {className: "rrg-note"}, "Small dot = 5 days ago | Large dot = Today | Click any dot for tickers")
),
e(RrgIndicesChart, {rows: rows, onSelect: setSelected})
)
: null,
comm.cap_flow
? e("section", {className: "comm-section"},
e("div", {className: "comm-hdr"}, "Institutional Breadth Intelligence"),
e("div", {className: "comm-grid"},
e("div", {className: "comm-card"}, e("div", {className: "comm-lbl", style: {color: "#38bdf8"}}, "Cap-Tier Liquidity Flow"), e("div", {className: "comm-txt"}, comm.cap_flow)),
e("div", {className: "comm-card"}, e("div", {className: "comm-lbl", style: {color: "#34d399"}}, "Rising Leaders"), e("div", {className: "comm-txt"}, comm.rising)),
e("div", {className: "comm-card"}, e("div", {className: "comm-lbl", style: {color: "#fbbf24"}}, "Ready to Rise (Inflection)"), e("div", {className: "comm-txt"}, comm.ready_to_rise)),
e("div", {className: "comm-card"}, e("div", {className: "comm-lbl", style: {color: "#fb7185"}}, "Lagging / Distribution"), e("div", {className: "comm-txt"}, comm.lagging))
)
)
: null
),
selected ? e("div", {className: "modal-bg", onClick: function(){ setSelected(null); }},
e("div", {className: "modal-card", onClick: function(ev){ ev.stopPropagation(); }},
e("div", {className: "modal-hd"},
e("div", null,
e("div", {style: {fontSize: "11px", color: "#38bdf8", fontWeight: 700, textTransform: "uppercase"}}, (selected.regime || "-") + " | >SMA20: " + selected.pct.sma20 + "% | >SMA50: " + selected.pct.sma50 + "% | >SMA200: " + selected.pct.sma200 + "%"),
e("h3", {style: {margin: "4px 0 0", fontSize: "19px", color: "#ffffff"}}, selected.index_name + " Top Movers")
),
e("button", {type: "button", className: "close-btn", onClick: function(){ setSelected(null); }}, "Close")
),
e("table", {className: "st-tbl"},
e("thead", null,
e("tr", null,
e("th", null, "Ticker"),
e("th", null, "Close"),
e("th", null, "SMA20/50"),
e("th", null, "1D"),
e("th", null, "1 WK"),
e("th", null, "1 MTH"),
e("th", null, "3 MTHS")
)
),
e("tbody", null,
(selected.stocks || new Array()).map(function(st){
var smaLbl = (st.ab20 && st.ab50) ? "20+ & 50+" : (st.ab20 ? "20+" : (st.ab50 ? "50+" : "Below"));
return e("tr", {key: st.ticker},
e("td", null, e("a", {className: "stk-link", href: "https://www.tradingview.com/chart/?symbol=NSE%3A" + encodeURIComponent(st.ticker), target: "_blank", rel: "noopener noreferrer" }, st.ticker)),
e("td", null, Number(st.close || 0).toFixed(2)),
e("td", {style: {fontSize: "11px", color: (st.ab20 && st.ab50) ? "#6ee7b7" : "#94a3b8"}}, smaLbl),
e("td", null, e("span", {className: "pill-ret", style: retStyle(st.r1d)}, fmtPct1(st.r1d))),
e("td", null, e("span", {className: "pill-ret", style: retStyle(st.r1w)}, fmtPct1(st.r1w))),
e("td", null, e("span", {className: "pill-ret", style: retStyle(st.r1m)}, fmtPct1(st.r1m))),
e("td", null, e("span", {className: "pill-ret", style: retStyle(st.r3m)}, fmtPct1(st.r3m)))
);
})
)
)
)
) : null
);
}
var rootEl = document.getElementById("root");
if(ReactDOM.createRoot){
ReactDOM.createRoot(rootEl).render(e(App));
} else {
ReactDOM.render(e(App), rootEl);
}
})();