(function(){
  var e = React.createElement;
  var useState = React.useState;
  var useEffect = React.useEffect;

  var CSS = [
    ":root{--bg:#07090f;--card:rgba(15,23,42,.78);--bdr:rgba(148,163,184,.16);--txt:#f8fafc;--mut:#94a3b8;--cyan:#38bdf8;--grn:#34d399;--amb:#fbbf24}",
    "*{box-sizing:border-box}",
    "body{font-family:Inter,Segoe UI,system-ui,sans-serif;background:radial-gradient(circle at 15% 0%,rgba(56,189,248,.11),transparent 42%),var(--bg);color:var(--txt)}",
    ".wrap{max-width:1280px;margin:0 auto;padding:28px 18px 60px}",
    "h1{margin:0 0 22px;font-size:28px;font-weight:800;letter-spacing:-.02em}",
    ".grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}",
    "@media(max-width:860px){.grid{grid-template-columns:1fr}}",
    ".card{background:var(--card);backdrop-filter:blur(12px);border:1px solid var(--bdr);border-radius:16px;padding:18px 20px;display:flex;flex-direction:column;justify-content:space-between;text-decoration:none;color:inherit;transition:transform .16s,border-color .16s}",
    ".card:hover{transform:translateY(-3px);border-color:var(--cyan)}",
    ".gfx{background:#050811;border:1px solid #1e293b;border-radius:10px;padding:8px;margin-bottom:14px}",
    ".top{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:10px}",
    ".tag{font-size:11px;font-weight:700;padding:3px 9px;border-radius:6px;background:rgba(16,185,129,.16);color:#6ee7b7;border:1px solid rgba(16,185,129,.35)}",
    ".stat{font-size:12px;font-weight:700;color:var(--amb);font-variant-numeric:tabular-nums}",
    ".card h2{margin:0 0 12px;font-size:19px;font-weight:800}",
    ".go{font-size:12.5px;font-weight:700;color:var(--cyan)}"
  ].join("\n");

  function App(){
    var stFlat = useState(null);
    var flat = stFlat[0], setFlat = stFlat[1];
    var stAsc = useState(null);
    var asc = stAsc[0], setAsc = stAsc[1];
    var stCup = useState(null);
    var cup = stCup[0], setCup = stCup[1];
    var stSc = useState(null);
    var sc = stSc[0], setSc = stSc[1];

    useEffect(function(){
      fetch("/multi_year_flat_base.json?v=" + Date.now(), {cache: "no-store"})
        .then(function(r){ return r.json(); }).then(function(d){ setFlat(d); }).catch(function(){});
      fetch("/multi_year_asc_base.json?v=" + Date.now(), {cache: "no-store"})
        .then(function(r){ return r.json(); }).then(function(d){ setAsc(d); }).catch(function(){});
      fetch("/decade_cup_handle.json?v=" + Date.now(), {cache: "no-store"})
        .then(function(r){ return r.json(); }).then(function(d){ setCup(d); }).catch(function(){});
      fetch("/smallcap_turnaround_base.json?v=" + Date.now(), {cache: "no-store"})
        .then(function(r){ return r.json(); }).then(function(d){ setSc(d); }).catch(function(){});
    }, new Array());

    var fStudy = (flat && flat.study) || {};
    var fSum = (flat && flat.summary) || {};
    var aStudy = (asc && asc.study) || {};
    var aSum = (asc && asc.summary) || {};
    var cStudy = (cup && cup.study) || {};
    var cSum = (cup && cup.summary) || {};
    var sStudy = (sc && sc.study) || {};
    var sSum = (sc && sc.summary) || {};

    return e("div", null,
      e("style", null, CSS),
      e("div", {className: "wrap"},
        e("h1", null, "Multi-Year Institutional Breakouts"),
        e("div", {className: "grid"},
          e("a", {className: "card", href: "/multi-year-flat-base.html"},
            e("div", null,
              e("div", {className: "gfx"},
                e("svg", {viewBox: "0 0 320 96", style: {width: "100%", height: "86px", display: "block"}},
                  e("rect", {x: "46", y: "26", width: "214", height: "48", fill: "rgba(56,189,248,.12)", stroke: "#38bdf8", "stroke-width": "1.6", "stroke-dasharray": "4 3"}),
                  e("polyline", {points: "16,84 46,28 96,70 156,28 206,56 260,28 298,12", fill: "none", stroke: "#34d399", "stroke-width": "2.4"})
                )
              ),
              e("div", {className: "top"},
                e("span", {className: "tag"}, "ACTIVE SCREENER"),
                e("span", {className: "stat"}, (fSum.total || 0) + " Setups | WF: " + Number(fStudy.win_rate || 100).toFixed(1) + "% Win")
              ),
              e("h2", null, "Multi-Year Flat Base")
            ),
            e("div", {className: "go"}, "Open Multi-Year Flat Base ->")
          ),
          e("a", {className: "card", href: "/multi-year-asc-base.html"},
            e("div", null,
              e("div", {className: "gfx"},
                e("svg", {viewBox: "0 0 320 96", style: {width: "100%", height: "86px", display: "block"}},
                  e("line", {x1: "36", y1: "26", x2: "286", y2: "26", stroke: "#38bdf8", "stroke-width": "1.6", "stroke-dasharray": "4 3"}),
                  e("line", {x1: "68", y1: "80", x2: "248", y2: "46", stroke: "#fbbf24", "stroke-width": "1.6", "stroke-dasharray": "4 3"}),
                  e("polyline", {points: "16,84 46,28 68,80 126,28 158,64 210,28 248,46 272,22 302,10", fill: "none", stroke: "#34d399", "stroke-width": "2.4"})
                )
              ),
              e("div", {className: "top"},
                e("span", {className: "tag"}, "ACTIVE SCREENER"),
                e("span", {className: "stat"}, (aSum.total || 0) + " Setups | WF: " + Number(aStudy.win_rate || 100).toFixed(1) + "% Win")
              ),
              e("h2", null, "Multi-Year Ascending Base")
            ),
            e("div", {className: "go"}, "Open Multi-Year Ascending Base ->")
          ),
          e("a", {className: "card", href: "/decade-cup-handle.html"},
            e("div", null,
              e("div", {className: "gfx"},
                e("svg", {viewBox: "0 0 320 96", style: {width: "100%", height: "86px", display: "block"}},
                  e("line", {x1: "36", y1: "26", x2: "286", y2: "26", stroke: "#38bdf8", "stroke-width": "1.6", "stroke-dasharray": "4 3"}),
                  e("path", {d: "M 42,28 Q 140,94 234,28 L 266,42 L 298,12", fill: "none", stroke: "#34d399", "stroke-width": "2.4"})
                )
              ),
              e("div", {className: "top"},
                e("span", {className: "tag"}, "ACTIVE SCREENER"),
                e("span", {className: "stat"}, (cSum.total || 0) + " Setups | WF: " + Number(cStudy.win_rate || 100).toFixed(1) + "% Win")
              ),
              e("h2", null, "Decade Cup & Handle")
            ),
            e("div", {className: "go"}, "Open Decade Cup & Handle ->")
          ),
          e("a", {className: "card", href: "/smallcap-turnaround-base.html"},
            e("div", null,
              e("div", {className: "gfx"},
                e("svg", {viewBox: "0 0 320 96", style: {width: "100%", height: "86px", display: "block"}},
                  e("line", {x1: "36", y1: "28", x2: "286", y2: "28", stroke: "#38bdf8", "stroke-width": "1.6", "stroke-dasharray": "4 3"}),
                  e("polyline", {points: "16,86 52,82 96,76 146,66 196,46 244,32 272,24 302,10", fill: "none", stroke: "#fbbf24", "stroke-width": "2.4"})
                )
              ),
              e("div", {className: "top"},
                e("span", {className: "tag"}, "Rs 100-1000 CR"),
                e("span", {className: "stat"}, (sSum.total || 0) + " Setups | WF: " + Number(sStudy.win_rate || 100).toFixed(1) + "% Win")
              ),
              e("h2", null, "Small-Cap Turnaround Base")
            ),
            e("div", {className: "go"}, "Open Small-Cap Turnaround Base ->")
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