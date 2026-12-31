(function(){
  var e = React.createElement;
  var useState = React.useState;
  var useMemo = React.useMemo;
  var useEffect = React.useEffect;

  var CSS = [
    "*{box-sizing:border-box}",
    "body{margin:0;font-family:Inter,Segoe UI,Arial,sans-serif;background:#000000;color:#f5f5f5;line-height:1.45}",
    ".sp-wrap{max-width:1240px;margin:0 auto;padding:24px 18px 56px}",
    ".mtx-head{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-start;gap:14px;margin-bottom:20px}",
    ".mtx-head h1{margin:0 0 4px;font-size:24px;font-weight:800;letter-spacing:-.02em;color:#ffffff}",
    ".mtx-sub{margin:0;color:#a3a3a3;font-size:13px}",
    ".pills{display:flex;flex-wrap:wrap;gap:8px;align-items:center}",
    ".qpill{cursor:pointer;border:1px solid #262626;background:#0a0a0a;color:#e5e5e5;border-radius:999px;padding:6px 14px;font-size:12.5px;font-weight:700;transition:all .15s}",
    ".qpill:hover,.qpill.active{border-color:#f5f5f5;background:#171717;color:#ffffff}",
    ".qpill.p-lead.active{border-color:rgba(16,185,129,.75);color:#34d399}",
    ".qpill.p-imp.active{border-color:rgba(56,189,248,.75);color:#38bdf8}",
    ".qpill.p-weak.active{border-color:rgba(129,140,248,.75);color:#a5b4fc}",
    ".qpill.p-lag.active{border-color:rgba(244,63,94,.75);color:#fb7185}",
    ".sp-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}",
    "@media(max-width:1024px){.sp-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}",
    "@media(max-width:580px){.sp-grid{grid-template-columns:1fr}}",
    ".scard{cursor:pointer;background:#0a0a0a;border:1px solid #262626;border-radius:12px;padding:15px 16px;display:flex;flex-direction:column;justify-content:space-between;min-height:148px;transition:border-color .15s,transform .15s}",
    ".scard:hover{border-color:#38bdf8;transform:translateY(-2px);background:#0f172a}",
    ".scard.c-LEADING{border-top:2px solid rgba(16,185,129,.75)}",
    ".scard.c-IMPROVING{border-top:2px solid rgba(56,189,248,.75)}",
    ".scard.c-WEAKENING{border-top:2px solid rgba(129,140,248,.75)}",
    ".scard.c-LAGGING{border-top:2px solid rgba(244,63,94,.65)}",
    ".sc-top{display:flex;justify-content:space-between;align-items:center;gap:8px}",
    ".sc-title{font-size:15.5px;font-weight:800;color:#ffffff;letter-spacing:-.01em}",
    ".badge{font-size:10px;font-weight:800;letter-spacing:.05em;padding:3px 8px;border-radius:6px;text-transform:uppercase;white-space:nowrap}",
    ".b-LEADING{background:rgba(16,185,129,.16);color:#34d399;border:1px solid rgba(16,185,129,.45)}",
    ".b-IMPROVING{background:rgba(56,189,248,.16);color:#38bdf8;border:1px solid rgba(56,189,248,.45)}",
    ".b-WEAKENING{background:rgba(129,140,248,.16);color:#a5b4fc;border:1px solid rgba(129,140,248,.45)}",
    ".b-LAGGING{background:rgba(244,63,94,.16);color:#fb7185;border:1px solid rgba(244,63,94,.45)}",
    ".sc-sub{font-size:12px;color:#a3a3a3;margin:5px 0 8px}",
    ".sc-meta{display:flex;justify-content:space-between;align-items:center;font-size:11px;font-family:ui-monospace,Consolas,monospace;color:#94a3b8;margin-bottom:10px}",
    ".sc-foot{display:flex;justify-content:space-between;align-items:center;gap:8px;padding-top:10px;border-top:1px solid #1f1f1f;font-family:ui-monospace,Consolas,monospace;font-size:12.5px}",
    ".kv{color:#a3a3a3}",
    ".pos{color:#34d399;font-weight:700}",
    ".neg{color:#fb7185;font-weight:700}",
    ".rrg-box{margin-top:22px;background:#0a0a0a;border:1px solid #262626;border-radius:12px;padding:18px}",
    ".rrg-head{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px}",
    ".rrg-title{font-size:13px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:#e5e5e5}",
    ".rrg-note{font-size:12px;color:#a3a3a3}",
    ".modal-bg{position:fixed;inset:0;background:rgba(2,6,23,.82);backdrop-filter:blur(6px);z-index:9999;display:flex;align-items:center;justify-content:center;padding:18px}",
    ".modal-card{background:#0f172a;border:1px solid rgba(56,189,248,.45);border-radius:14px;max-width:740px;width:100%;max-height:84vh;overflow:auto;padding:18px 20px}",
    ".modal-hd{display:flex;justify-content:space-between;align-items:center;gap:12px;padding-bottom:12px;border-bottom:1px solid rgba(148,163,184,.18);margin-bottom:12px}",
    ".close-btn{background:#1e293b;border:1px solid rgba(148,163,184,.25);color:#f8fafc;border-radius:8px;padding:5px 11px;font-weight:700;cursor:pointer}",
    "table.sp-tbl{width:100%;border-collapse:collapse;font-size:12.5px}",
    "table.sp-tbl th{color:#94a3b8;font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;padding:8px 6px;border-bottom:1px solid rgba(148,163,184,.18);text-align:right}",
    "table.sp-tbl th:first-child{text-align:left}",
    "table.sp-tbl td{padding:8px 6px;border-bottom:1px solid rgba(148,163,184,.08);text-align:right;font-variant-numeric:tabular-nums}",
    "table.sp-tbl td:first-child{text-align:left}",
    ".pill-ret{display:inline-block;min-width:54px;text-align:right;padding:3px 7px;border-radius:6px;font-weight:700;font-size:12px}",
    ".stk-link{color:#38bdf8;font-weight:700;text-decoration:none}"
  ].join("\n");

  var REG_COLORS = {
    LEADING: "#34d399",
    IMPROVING: "#38bdf8",
    WEAKENING: "#a5b4fc",
    LAGGING: "#fb7185"
  };

  function fmtSigned(v){
    var n = Number(v || 0);
    return (n > 0 ? "+" : "") + n.toFixed(2) + "%";
  }

  function fmtPct1(v){
    var n = Number(v || 0);
    return (n > 0 ? "+" : "") + n.toFixed(1) + "%";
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

  function RrgChart(props){
    var sectors = props.sectors;
    var onSelect = props.onSelect;
    var W = 960, H = 470, PAD_X = 64, PAD_Y = 56;
    var maxX = 5.0, maxY = 5.0;
    sectors.forEach(function(s){
      maxX = Math.max(maxX, Math.abs(Number(s.rs30 || 0)) + 1.2, Math.abs(Number(s.rs30_t5 || 0)) + 1.2);
      maxY = Math.max(maxY, Math.abs(Number(s.rs10 || 0)) + 1.2, Math.abs(Number(s.rs10_t5 || 0)) + 1.2);
    });
    maxX = Math.ceil(maxX);
    maxY = Math.ceil(maxY);
    var cx = W / 2, cy = H / 2;
    var usableW = (W / 2) - PAD_X;
    var usableH = (H / 2) - PAD_Y;
    function toX(v){ return cx + (Number(v || 0) / maxX) * usableW; }
    function toY(v){ return cy - (Number(v || 0) / maxY) * usableH; }

    var sortedPts = sectors.slice().sort(function(a, b){ return toY(a.rs10) - toY(b.rs10); });
    var placed = new Array();
    var nodes = sortedPts.map(function(s){
      var x1 = toX(s.rs30_t5), y1 = toY(s.rs10_t5);
      var x2 = toX(s.rs30), y2 = toY(s.rs10);
      var lbl = s.sector.replace("NIFTY ", "");
      var lx = x2 + 10, ly = y2 + 4, anchor = "start";
      if(x2 > W - 135){ lx = x2 - 10; anchor = "end"; }
      for(var tries = 0; tries < 8; tries++){
        var clash = false;
        for(var k = 0; k < placed.length; k++){
          if(Math.abs(placed[k].x - lx) < 68 && Math.abs(placed[k].y - ly) < 16){ clash = true; break; }
        }
        if(!clash) break;
        ly += (tries % 2 === 0 ? -15 : 15) * (Math.floor(tries / 2) + 1);
      }
      ly = Math.max(46, Math.min(H - 36, ly));
      placed.push({x: lx, y: ly});
      return {s: s, lbl: lbl, x1: x1, y1: y1, x2: x2, y2: y2, lx: lx, ly: ly, anchor: anchor};
    });

    var ticks = [-0.5, 0.5];
    return e("div", null,
      e("svg", {viewBox: "0 0 " + W + " " + H, style: {width: "100%", height: "auto", display: "block", background: "#05070c", borderRadius: "10px", border: "1px solid #262626"}},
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
        e("text", {x: 18, y: 36, fill: "#7dd3fc", "font-size": "10", "text-anchor": "start", opacity: "0.8"}, "Early Turnaround vs Nifty"),
        e("text", {x: W - 18, y: H - 22, fill: "#a5b4fc", "font-size": "11.5", "font-weight": "800", "text-anchor": "end"}, "WEAKENING (30D+ / 10D-)"),
        e("text", {x: W - 18, y: H - 9, fill: "#c7d2fe", "font-size": "10", "text-anchor": "end", opacity: "0.8"}, "30D Winner Cooling Off"),
        e("text", {x: 18, y: H - 22, fill: "#fb7185", "font-size": "11.5", "font-weight": "800", "text-anchor": "start"}, "LAGGING (30D- / 10D-)"),
        e("text", {x: 18, y: H - 9, fill: "#fda4af", "font-size": "10", "text-anchor": "start", opacity: "0.8"}, "Weak Trend & Momentum"),
        e("text", {x: cx, y: 16, fill: "#94a3b8", "font-size": "10", "font-weight": "700", "text-anchor": "middle"}, "10D RS MOMENTUM (VS NIFTY 50)"),
        e("text", {x: W - 26, y: cy - 6, fill: "#94a3b8", "font-size": "10", "font-weight": "700", "text-anchor": "end"}, "30D RS TREND ->"),
        nodes.map(function(n){
          var col = REG_COLORS[n.s.regime] || "#e5e5e5";
          var moved = Math.hypot(n.lx - n.x2, n.ly - n.y2) > 16;
          return e("g", {key: n.s.sector, style: {cursor: "pointer"}, onClick: function(){ onSelect(n.s); }},
            e("line", {x1: n.x1, y1: n.y1, x2: n.x2, y2: n.y2, stroke: col, "stroke-width": "1.8", "stroke-opacity": "0.65"}),
            e("circle", {cx: n.x1, cy: n.y1, r: "3.2", fill: col, "fill-opacity": "0.5"}),
            moved ? e("line", {x1: n.x2, y1: n.y2, x2: n.lx + (n.anchor === "end" ? 3 : -3), y2: n.ly - 3, stroke: "#64748b", "stroke-width": "0.9", "stroke-dasharray": "2 2"}) : null,
            e("circle", {cx: n.x2, cy: n.y2, r: "6.5", fill: col, stroke: "#05070c", "stroke-width": "1.5"}),
            e("text", {x: n.lx, y: n.ly, fill: "#f8fafc", "font-size": "11.5", "font-weight": "700", "text-anchor": n.anchor}, n.lbl)
          );
        })
      ),
      e("div", {style: {display: "flex", flexWrap: "wrap", justifyContent: "space-between", gap: "10px", marginTop: "10px", fontSize: "11.5px", color: "#94a3b8"}},
        e("span", null, "How to read: Sectors rotate clockwise from LAGGING -> IMPROVING -> LEADING -> WEAKENING."),
        e("span", null, "Small dot = 5 trading days ago | Line = 5D rotation trail | Large dot = Today (click for stocks)")
      )
    );
  }
  function App(){
    var stStore = useState(null);
    var store = stStore[0], setStore = stStore[1];
    var stQuad = useState("ALL");
    var quad = stQuad[0], setQuad = stQuad[1];
    var stSel = useState(null);
    var selected = stSel[0], setSelected = stSel[1];

    useEffect(function(){
      fetch("/results.json?v=" + Date.now(), {cache: "no-store"})
        .then(function(r){ return r.json(); })
        .then(function(d){ setStore(d); })
        .catch(function(){ setStore({sectors: new Array()}); });
    }, new Array());

var sectors = (store && Array.isArray(store.sectors)) ? store.sectors : new Array();
var counts = useMemo(function(){
var c = {ALL: sectors.length, LEADING: 0, IMPROVING: 0, WEAKENING: 0, LAGGING: 0};
sectors.forEach(function(s){ if(c[s.regime] !== undefined) c[s.regime]++; });
return c;
}, [sectors]);
var filtered = useMemo(function(){
return sectors.filter(function(s){ return quad === "ALL" || s.regime === quad; });
}, [sectors, quad]);
return e("div", null,
e("style", null, CSS),
e("div", {className: "sp-wrap"},
e("div", {className: "mtx-head"},
e("div", null,
e("h1", null, "NSE Sector Rotation Matrix (10D vs 30D RS vs NIFTY 50)"),
e("p", {className: "mtx-sub"}, "Click any sector card or quadrant dot to inspect constituent tickers, SMA20/50 breadth, and multi-horizon returns.")
),
e("div", {style: {marginLeft: "auto", display: "flex", flexDirection: "column", alignItems: "flex-end", gap: "8px"}},
e("div", {style: {fontSize: "12px", fontFamily: "ui-monospace,Consolas,monospace", color: "#a3a3a3"}}, store ? ((store.updated_ist || "-") + " | " + (store.session_mode || "EOD")) : "Syncing..."),
e("div", {className: "pills"},
e("button", {type: "button", className: "qpill" + (quad === "ALL" ? " active" : ""), onClick: function(){ setQuad("ALL"); }}, "All: " + counts.ALL),
e("button", {type: "button", className: "qpill p-lead" + (quad === "LEADING" ? " active" : ""), onClick: function(){ setQuad("LEADING"); }}, "Leading: " + counts.LEADING),
e("button", {type: "button", className: "qpill p-imp" + (quad === "IMPROVING" ? " active" : ""), onClick: function(){ setQuad("IMPROVING"); }}, "Improving: " + counts.IMPROVING),
e("button", {type: "button", className: "qpill p-weak" + (quad === "WEAKENING" ? " active" : ""), onClick: function(){ setQuad("WEAKENING"); }}, "Weakening: " + counts.WEAKENING),
e("button", {type: "button", className: "qpill p-lag" + (quad === "LAGGING" ? " active" : ""), onClick: function(){ setQuad("LAGGING"); }}, "Lagging: " + counts.LAGGING)
)
)
),
!store
? e("div", {style: {color: "#a3a3a3"}}, "Loading 14 NSE sectoral indices...")
: e("div", {className: "sp-grid"},
filtered.map(function(s){
var stks = Array.isArray(s.stocks) ? s.stocks : new Array();
return e("div", {
key: s.sector,
className: "scard c-" + s.regime,
onClick: function(){ setSelected(s); }
},
e("div", null,
e("div", {className: "sc-top"},
e("span", {className: "sc-title"}, s.sector),
e("span", {className: "badge b-" + s.regime}, s.regime)
),
e("div", {className: "sc-sub"}, s.sublabel),
e("div", {className: "sc-meta"},
e("span", null, (s.up_label || (stks.length + " stocks")) + " up"),
e("span", {style: {color: "#38bdf8", fontWeight: 700}}, "View " + stks.length + " tickers ->")
)
),
e("div", {className: "sc-foot"},
e("span", {className: "kv"}, "10D: ", e("span", {className: Number(s.rs10) >= 0 ? "pos" : "neg"}, fmtSigned(s.rs10))),
e("span", {className: "kv"}, "30D: ", e("span", {className: Number(s.rs30) >= 0 ? "pos" : "neg"}, fmtSigned(s.rs30)))
)
);
})
),
store && sectors.length > 0
? e("section", {className: "rrg-box"},
e("div", {className: "rrg-head"},
e("span", {className: "rrg-title"}, "Relative Rotation Quadrant Map (30D RS vs 10D RS + 5-Day Trail)"),
e("span", {className: "rrg-note"}, "Small dot = 5 days ago | Large dot = Today | Click any dot for tickers")
),
e(RrgChart, {sectors: sectors, onSelect: setSelected})
)
: null
),
selected ? e("div", {className: "modal-bg", onClick: function(){ setSelected(null); }},
e("div", {className: "modal-card", onClick: function(ev){ ev.stopPropagation(); }},
e("div", {className: "modal-hd"},
e("div", null,
e("div", {style: {fontSize: "11px", color: "#38bdf8", fontWeight: 700, textTransform: "uppercase"}}, selected.regime + " | " + (selected.up_label || "-") + " Up | >SMA20: " + (selected.pct_sma20 || 0) + "% | >SMA50: " + (selected.pct_sma50 || 0) + "%"),
e("h3", {style: {margin: "4px 0 0", fontSize: "19px", color: "#ffffff"}}, selected.sector + " Constituent Tickers")
),
e("button", {type: "button", className: "close-btn", onClick: function(){ setSelected(null); }}, "Close")
),
e("table", {className: "sp-tbl"},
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