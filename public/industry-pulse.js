(function(){
  var e = React.createElement;
  var useState = React.useState;
  var useMemo = React.useMemo;
  var useEffect = React.useEffect;

  var CSS = [
    ":root{--bg:#06080f;--card:rgba(15,23,42,.78);--card2:rgba(30,41,59,.85);--bdr:rgba(148,163,184,.16);--txt:#f8fafc;--mut:#94a3b8;--cyan:#38bdf8;--grn:#34d399;--red:#f87171}",
    "*{box-sizing:border-box}",
    "body{font-family:Inter,Segoe UI,system-ui,sans-serif;background:radial-gradient(circle at 15% 0%,rgba(56,189,248,.09),transparent 42%),var(--bg);color:var(--txt)}",
    ".ip-wrap{max-width:1380px;margin:0 auto;padding:20px 18px 52px}",
    ".ip-head{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:14px;padding-bottom:16px;border-bottom:1px solid var(--bdr);margin-bottom:18px}",
    ".ip-title{display:flex;flex-wrap:wrap;align-items:baseline;gap:10px}",
    ".ip-title h1{margin:0;font-size:23px;font-weight:800;letter-spacing:-.02em}",
    ".ip-sub{font-size:13px;color:var(--mut)}",
    ".ip-meta{font-size:11.5px;color:#cbd5e1;background:var(--card);border:1px solid var(--bdr);padding:5px 10px;border-radius:8px;font-weight:600}",
    ".ip-ctrls{display:flex;flex-wrap:wrap;align-items:center;gap:8px}",
    ".seg{display:inline-flex;flex-wrap:wrap;background:var(--card);border:1px solid var(--bdr);border-radius:10px;padding:3px;gap:2px}",
    ".seg button{border:0;background:transparent;color:var(--mut);font-size:11.5px;font-weight:700;padding:6px 10px;border-radius:7px;cursor:pointer;transition:all .15s}",
    ".seg button.on{background:#1e293b;color:#ffffff;box-shadow:0 1px 4px rgba(0,0,0,.4)}",
    ".seg button.on-grn{background:rgba(16,185,129,.22);color:#6ee7b7}",
    ".seg button.on-cyan{background:rgba(56,189,248,.22);color:#7dd3fc}",
    ".seg button.on-amb{background:rgba(245,158,11,.22);color:#fcd34d}",
    ".seg button.on-red{background:rgba(239,68,68,.22);color:#fca5a5}",
    ".ip-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}",
    "@media(max-width:1060px){.ip-grid{grid-template-columns:1fr}}",
    ".pane{background:var(--card);backdrop-filter:blur(12px);border:1px solid var(--bdr);border-radius:14px;padding:16px}",
    ".pane-hd{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin-bottom:12px}",
    ".pane-hd h2{margin:0;font-size:17px;font-weight:800}",
    ".cnt-pill{background:rgba(148,163,184,.14);color:#e2e8f0;font-size:12px;font-weight:700;padding:2px 8px;border-radius:6px;font-variant-numeric:tabular-nums}",
    ".up-txt{font-size:12.5px;font-weight:700;color:var(--grn)}",
    ".tbl-box{overflow-x:auto}",
    "table.ip-tbl{width:100%;border-collapse:collapse;font-size:12.5px}",
    "table.ip-tbl th{color:var(--mut);font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;padding:8px 6px;border-bottom:1px solid var(--bdr);cursor:pointer;user-select:none;white-space:nowrap}",
    "table.ip-tbl th:hover{color:#ffffff}",
    "table.ip-tbl td{padding:9px 6px;border-bottom:1px solid rgba(148,163,184,.08);vertical-align:middle}",
    "table.ip-tbl tr.row-click{cursor:pointer;transition:background .12s}",
    "table.ip-tbl tr.row-click:hover td{background:rgba(56,189,248,.07)}",
    ".num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}",
    ".nm-cell{display:flex;flex-wrap:wrap;align-items:center;gap:6px;max-width:255px;white-space:normal;line-height:1.3}",
    ".nm-txt{font-weight:600;color:#f1f5f9}",
    ".reg-badge{font-size:9.5px;font-weight:800;letter-spacing:.05em;padding:2px 6px;border-radius:5px;text-transform:uppercase;white-space:nowrap}",
    ".reg-LEADING{background:rgba(16,185,129,.2);color:#6ee7b7;border:1px solid rgba(16,185,129,.35)}",
    ".reg-EMERGING{background:rgba(56,189,248,.2);color:#7dd3fc;border:1px solid rgba(56,189,248,.35)}",
    ".reg-WEAKENING{background:rgba(245,158,11,.2);color:#fcd34d;border:1px solid rgba(245,158,11,.35)}",
    ".reg-LAGGING{background:rgba(239,68,68,.2);color:#fca5a5;border:1px solid rgba(239,68,68,.35)}",
    ".rs-b{font-weight:800;color:#e2e8f0}",
    ".up-b{color:#cbd5e1;font-size:12px}",
    ".pill-ret{display:inline-block;min-width:54px;text-align:right;padding:3px 7px;border-radius:6px;font-weight:700;font-size:12px;font-variant-numeric:tabular-nums}",
    ".more-btn{margin-top:12px;background:transparent;border:1px solid var(--bdr);color:#cbd5e1;font-size:12px;font-weight:700;padding:6px 12px;border-radius:8px;cursor:pointer}",
    ".more-btn:hover{border-color:var(--cyan);color:#ffffff}",
    ".map-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(162px,1fr));gap:8px}",
    ".map-tile{border-radius:10px;padding:10px 11px;border:1px solid rgba(255,255,255,.08);cursor:pointer;transition:transform .14s}",
    ".map-tile:hover{transform:translateY(-2px);border-color:#ffffff}",
    ".map-nm{font-size:12px;font-weight:700;color:#ffffff;line-height:1.25;margin:5px 0 6px}",
    ".map-meta{display:flex;justify-content:space-between;font-size:11px;font-weight:700;opacity:.92;font-variant-numeric:tabular-nums}",
    ".modal-bg{position:fixed;inset:0;background:rgba(2,6,23,.78);backdrop-filter:blur(6px);z-index:9999;display:flex;align-items:center;justify-content:center;padding:18px}",
    ".modal-card{background:#0f172a;border:1px solid rgba(56,189,248,.4);border-radius:14px;max-width:720px;width:100%;max-height:82vh;overflow:auto;padding:18px 20px}",
    ".modal-hd{display:flex;justify-content:space-between;align-items:center;gap:12px;padding-bottom:12px;border-bottom:1px solid var(--bdr);margin-bottom:12px}",
    ".close-btn{background:#1e293b;border:1px solid var(--bdr);color:#f8fafc;border-radius:8px;padding:5px 11px;font-weight:700;cursor:pointer}",
    ".stk-link{color:var(--cyan);font-weight:700;text-decoration:none}"
  ].join("\n");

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

  function tileBg(val){
    var v = Number(val || 0);
    if(v >= 2.0) return "rgba(6,95,70,.85)";
    if(v > 0) return "rgba(6,78,59,.62)";
if(v <= -2.0) return "rgba(153,27,27,.85)";
if(v < 0) return "rgba(127,29,29,.62)";
return "rgba(30,41,59,.75)";
}
function fmtPct(v){
var n = Number(v || 0);
return (n > 0 ? "+" : "") + n.toFixed(1) + "%";
}
function CohortPane(props){
var title = props.title;
var items = props.items;
var upGroups = props.upGroups;
var view = props.view;
var mode = props.mode;
var colorFilter = props.colorFilter;
var regimeFilter = props.regimeFilter;
var onSelectGroup = props.onSelectGroup;
var stSort = useState("ret_1d");
var sortKey = stSort[0], setSortKey = stSort[1];
var stDir = useState(mode === "LAGGING" ? "asc" : "desc");
var sortDir = stDir[0], setSortDir = stDir[1];
var stExp = useState(false);
var expanded = stExp[0], setExpanded = stExp[1];
useEffect(function(){
setSortDir(mode === "LAGGING" ? "asc" : "desc");
}, [mode]);
function handleSort(k){
if(sortKey === k){
setSortDir(sortDir === "desc" ? "asc" : "desc");
} else {
setSortKey(k);
setSortDir(mode === "LAGGING" ? "asc" : "desc");
}
}
var filtered = useMemo(function(){
var xs = items.filter(function(r){
if(colorFilter === "GREEN4" && !r.green_all_4) return false;
if(colorFilter === "RED4" && !r.red_all_4) return false;
if(regimeFilter !== "ALL" && r.regime !== regimeFilter) return false;
return true;
});
xs.sort(function(a, b){
var va = sortKey === "up" ? Number(a.up_pct || 0) : Number(a[sortKey] || 0);
var vb = sortKey === "up" ? Number(b.up_pct || 0) : Number(b[sortKey] || 0);
return sortDir === "desc" ? (vb - va) : (va - vb);
});
return xs;
}, [items, colorFilter, regimeFilter, sortKey, sortDir]);
var visible = expanded ? filtered : filtered.slice(0, 10);
var cols = [
{k: "rs", lbl: "RS"},
{k: "up", lbl: "UP"},
{k: "ret_1d", lbl: "1D"},
{k: "ret_1w", lbl: "1 WK"},
{k: "ret_1m", lbl: "1 MTH"},
{k: "ret_3m", lbl: "3 MTHS"}
];
return e("div", {className: "pane"},
e("div", {className: "pane-hd"},
e("h2", null, title),
e("span", {className: "cnt-pill"}, String(filtered.length)),
e("span", {className: "up-txt"}, upGroups + " up on the day")
),
view === "MAP"
? e("div", {className: "map-grid"},
visible.map(function(r){
var activeVal = sortKey === "up" ? r.ret_1d : (sortKey === "rs" ? r.ret_3m : r[sortKey]);
var reg = r.regime || "LAGGING";
return e("div", {
key: r.name,
className: "map-tile",
style: {background: tileBg(activeVal)},
onClick: function(){ onSelectGroup(r); }
},
e("span", {className: "reg-badge reg-" + reg}, reg),
e("div", {className: "map-nm"}, r.name),
e("div", {className: "map-meta"},
e("span", null, "RS " + r.rs + " | " + r.up_label),
e("span", null, fmtPct(activeVal))
)
);
})
)
: e("div", {className: "tbl-box"},
e("table", {className: "ip-tbl"},
e("thead", null,
e("tr", null,
e("th", {style: {cursor: "default"}}, "Category / Pulse"),
cols.map(function(c){
var arrow = sortKey === c.k ? (sortDir === "desc" ? " v" : " ^") : "";
return e("th", {
key: c.k,
className: "num",
onClick: function(){ handleSort(c.k); }
}, c.lbl + arrow);
})
)
),
e("tbody", null,
visible.length === 0
? e("tr", null, e("td", {colSpan: 7, style: {color: "#94a3b8", padding: "14px 6px"}}, "No groups match active filter."))
: visible.map(function(r){
var reg = r.regime || "LAGGING";
return e("tr", {
key: r.name,
className: "row-click",
onClick: function(){ onSelectGroup(r); }
},
e("td", null,
e("div", {className: "nm-cell"},
e("span", {className: "nm-txt"}, r.name),
e("span", {className: "reg-badge reg-" + reg}, reg)
)
),
e("td", {className: "num rs-b"}, String(r.rs)),
e("td", {className: "num up-b"}, r.up_label),
e("td", {className: "num"}, e("span", {className: "pill-ret", style: retStyle(r.ret_1d)}, fmtPct(r.ret_1d))),
e("td", {className: "num"}, e("span", {className: "pill-ret", style: retStyle(r.ret_1w)}, fmtPct(r.ret_1w))),
e("td", {className: "num"}, e("span", {className: "pill-ret", style: retStyle(r.ret_1m)}, fmtPct(r.ret_1m))),
e("td", {className: "num"}, e("span", {className: "pill-ret", style: retStyle(r.ret_3m)}, fmtPct(r.ret_3m)))
);
})
)
)
),
filtered.length > 10
? e("button", {
className: "more-btn",
type: "button",
onClick: function(){ setExpanded(!expanded); }
}, expanded ? "Show top 10" : ("Show all " + filtered.length))
: null
);
}
function App(){
var stData = useState(null);
var data = stData[0], setData = stData[1];
var stErr = useState("");
var err = stErr[0], setErr = stErr[1];
var stView = useState("TABLE");
var view = stView[0], setView = stView[1];
var stMode = useState("LEADING");
var mode = stMode[0], setMode = stMode[1];
var stFilter = useState("ALL");
var colorFilter = stFilter[0], setColorFilter = stFilter[1];
var stRegime = useState("ALL");
var regimeFilter = stRegime[0], setRegimeFilter = stRegime[1];
var stModal = useState(null);
var selected = stModal[0], setSelected = stModal[1];
useEffect(function(){
fetch("/industry_pulse.json?v=" + Date.now(), {cache: "no-store"})
.then(function(r){ return r.json(); })
.then(function(d){ setData(d); })
.catch(function(){ setErr("Unable to load /industry_pulse.json"); });
}, new Array());
var sum = (data && data.summary) || {};
var inds = (data && Array.isArray(data.industries)) ? data.industries : new Array();
var subs = (data && Array.isArray(data.subgroups)) ? data.subgroups : new Array();
return e("div", null,
e("style", null, CSS),
e("div", {className: "ip-wrap"},
e("div", {className: "ip-head"},
e("div", null,
e("div", {className: "ip-title"},
e("h1", null, "Leaders and laggards"),
e("span", {className: "ip-sub"}, (mode === "LEADING" ? "leading on the day" : "lagging on the day") + " - SMA20/50 & multi-horizon pulse")
),
data ? e("div", {style: {marginTop: "6px"}}, e("span", {className: "ip-meta"}, (data.updated_ist || "-") + " | " + (data.session_mode || "EOD") + " | " + (data.evaluated_stocks || 0) + " stocks")) : null
),
e("div", {className: "ip-ctrls"},
e("div", {className: "seg"},
e("button", {type: "button", className: view === "TABLE" ? "on" : "", onClick: function(){ setView("TABLE"); }}, "Table"),
e("button", {type: "button", className: view === "MAP" ? "on" : "", onClick: function(){ setView("MAP"); }}, "Map")
),
e("div", {className: "seg"},
e("button", {type: "button", className: mode === "LEADING" ? "on" : "", onClick: function(){ setMode("LEADING"); }}, "Leading"),
e("button", {type: "button", className: mode === "LAGGING" ? "on" : "", onClick: function(){ setMode("LAGGING"); }}, "Lagging")
),
e("div", {className: "seg"},
e("button", {type: "button", className: regimeFilter === "ALL" ? "on" : "", onClick: function(){ setRegimeFilter("ALL"); }}, "All Regimes"),
e("button", {type: "button", className: regimeFilter === "LEADING" ? "on-grn" : "", onClick: function(){ setRegimeFilter("LEADING"); }}, "Leading"),
e("button", {type: "button", className: regimeFilter === "EMERGING" ? "on-cyan" : "", onClick: function(){ setRegimeFilter("EMERGING"); }}, "Emerging"),
e("button", {type: "button", className: regimeFilter === "WEAKENING" ? "on-amb" : "", onClick: function(){ setRegimeFilter("WEAKENING"); }}, "Weakening"),
e("button", {type: "button", className: regimeFilter === "LAGGING" ? "on-red" : "", onClick: function(){ setRegimeFilter("LAGGING"); }}, "Lagging")
),
e("div", {className: "seg"},
e("button", {type: "button", className: colorFilter === "ALL" ? "on" : "", onClick: function(){ setColorFilter("ALL"); }}, "All"),
e("button", {type: "button", className: colorFilter === "GREEN4" ? "on-grn" : "", onClick: function(){ setColorFilter("GREEN4"); }}, "Green in all four"),
e("button", {type: "button", className: colorFilter === "RED4" ? "on-red" : "", onClick: function(){ setColorFilter("RED4"); }}, "Red in all four")
)
)
),
err ? e("div", {style: {color: "#f87171", padding: "16px"}}, err) : null,
!data && !err ? e("div", {style: {color: "#94a3b8", padding: "20px"}}, "Loading Industries & Subgroups Pulse...") : null,
data ? e("div", {className: "ip-grid"},
e(CohortPane, {
title: "Industries",
items: inds,
upGroups: sum.industries_up || 0,
view: view,
mode: mode,
colorFilter: colorFilter,
regimeFilter: regimeFilter,
onSelectGroup: setSelected
}),
e(CohortPane, {
title: "Subgroups",
items: subs,
upGroups: sum.subgroups_up || 0,
view: view,
mode: mode,
colorFilter: colorFilter,
regimeFilter: regimeFilter,
onSelectGroup: setSelected
})
) : null
),
selected ? e("div", {
className: "modal-bg",
onClick: function(){ setSelected(null); }
},
e("div", {
className: "modal-card",
onClick: function(ev){ ev.stopPropagation(); }
},
e("div", {className: "modal-hd"},
e("div", null,
e("div", {style: {fontSize: "11px", color: "#38bdf8", fontWeight: 700, textTransform: "uppercase"}}, (selected.regime || "-") + " | RS " + selected.rs + " | >SMA20: " + (selected.pct_sma20 || 0) + "% | >SMA50: " + (selected.pct_sma50 || 0) + "%"),
e("h3", {style: {margin: "4px 0 0", fontSize: "19px"}}, selected.name)
),
e("button", {type: "button", className: "close-btn", onClick: function(){ setSelected(null); }}, "Close")
),
e("table", {className: "ip-tbl"},
e("thead", null,
e("tr", null,
e("th", null, "Ticker"),
e("th", {className: "num"}, "Close"),
e("th", {className: "num"}, "SMA20/50"),
e("th", {className: "num"}, "1D"),
e("th", {className: "num"}, "1 WK"),
e("th", {className: "num"}, "1 MTH"),
e("th", {className: "num"}, "3 MTHS")
)
),
e("tbody", null,
(selected.stocks || new Array()).map(function(s){
var smaLbl = (s.ab20 && s.ab50) ? "20+ & 50+" : (s.ab20 ? "20+" : (s.ab50 ? "50+" : "Below"));
return e("tr", {key: s.ticker},
e("td", null, e("a", {className: "stk-link", href: "https://www.tradingview.com/chart/?symbol=NSE%3A" + encodeURIComponent(s.ticker), target: "_blank", rel: "noopener noreferrer" }, s.ticker)),
e("td", {className: "num"}, Number(s.close || 0).toFixed(2)),
e("td", {className: "num", style: {fontSize: "11px", color: (s.ab20 && s.ab50) ? "#6ee7b7" : "#94a3b8"}}, smaLbl),
e("td", {className: "num"}, e("span", {className: "pill-ret", style: retStyle(s.r1d)}, fmtPct(s.r1d))),
e("td", {className: "num"}, e("span", {className: "pill-ret", style: retStyle(s.r1w)}, fmtPct(s.r1w))),
e("td", {className: "num"}, e("span", {className: "pill-ret", style: retStyle(s.r1m)}, fmtPct(s.r1m))),
e("td", {className: "num"}, e("span", {className: "pill-ret", style: retStyle(s.r3m)}, fmtPct(s.r3m)))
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