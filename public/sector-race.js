(function () {
  "use strict";
  var e = React.createElement;
  var useState = React.useState;
  var useEffect = React.useEffect;
  var useMemo = React.useMemo;

  var SL = String.fromCharCode(47);
  var SVG_NS = "http:" + SL + SL + "www.w3.org" + SL + "2000" + SL + "svg";

  var CSS = [
    ".sr-shell{max-width:1240px;margin:0 auto;padding:24px 20px 56px}",
    ".sr-bar{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px;margin-bottom:16px}",
    ".sr-pills{display:inline-flex;gap:5px;background:#0d1322;border:1px solid #1e293b;border-radius:10px;padding:4px}",
    ".sr-btn{border:none;background:transparent;color:#94a3b8;font-size:12px;font-weight:700;padding:6px 13px;border-radius:7px;cursor:pointer;transition:all .15s}",
    ".sr-btn:hover{color:#ffffff}",
    ".sr-btn.on{background:#1d4ed8;color:#ffffff}",
    ".sr-paper{background:#ffffff;color:#0f172a;border-radius:16px;padding:28px 30px 24px;box-shadow:0 20px 50px rgba(0,0,0,.55);border:1px solid #e2e8f0;position:relative}",
    ".sr-paper.dark{background:#0b1120;color:#f8fafc;border-color:#1e293b}",
    ".sr-accent{width:46px;height:4px;background:#2563eb;border-radius:2px;margin-bottom:14px}",
    ".sr-head-row{display:flex;align-items:flex-start;justify-content:space-between;gap:16px}",
    ".sr-h1{margin:0;font-size:28px;font-weight:800;letter-spacing:-.025em;line-height:1.18;color:#0f172a}",
    ".sr-paper.dark .sr-h1{color:#f8fafc}",
    ".sr-sub{margin:8px 0 18px;font-size:14.5px;color:#475569;line-height:1.5}",
    ".sr-paper.dark .sr-sub{color:#94a3b8}",
    ".sr-sub b{color:#0f172a;font-weight:700}",
    ".sr-paper.dark .sr-sub b{color:#f8fafc}",
    ".sr-chart-wrap{position:relative;width:100%}",
    ".sr-svg{width:100%;height:auto;display:block;overflow:hidden}",
    ".sr-tip{position:absolute;pointer-events:none;background:rgba(15,23,42,.95);color:#f8fafc;border:1px solid #334155;border-radius:10px;padding:10px 13px;font-size:12px;box-shadow:0 10px 28px rgba(0,0,0,.35);z-index:20;min-width:170px}",
    ".sr-foot{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-top:14px;padding-top:12px;border-top:1px solid #e2e8f0;font-size:11.5px;color:#64748b;font-family:ui-monospace,Consolas,monospace}",
    ".sr-paper.dark .sr-foot{border-color:#1e293b;color:#94a3b8}",
    ".sr-rank-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:8px;margin-top:16px}",
    ".sr-chip{display:flex;align-items:center;justify-content:space-between;padding:7px 11px;border-radius:8px;border:1px solid #e2e8f0;background:#f8fafc;font-size:12px;font-weight:700;cursor:pointer;transition:all .14s}",
    ".sr-paper.dark .sr-chip{border-color:#1e293b;background:#0f172a;color:#e2e8f0}",
    ".sr-chip:hover,.sr-chip.active{border-color:#2563eb;transform:translateY(-1px)}",
".sr-inf-wrap{margin-top:26px}",
    ".sr-inf-hdr{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px;margin-bottom:14px}",
    ".sr-inf-h2{margin:0;font-size:21px;font-weight:800;letter-spacing:-.015em;color:#ffffff}",
    ".sr-flags{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin-bottom:16px}",
    "@media(max-width:860px){.sr-flags{grid-template-columns:1fr}}",
    ".sr-flag-card{background:#0b1120;border:1px solid #1e293b;border-radius:14px;padding:16px 18px}",
    ".sr-flag-card.up{border-color:rgba(16,185,129,.45);background:linear-gradient(145deg,#091c18 0%,#0b1120 100%)}",
    ".sr-flag-card.dn{border-color:rgba(244,63,94,.45);background:linear-gradient(145deg,#1f0d14 0%,#0b1120 100%)}",
    ".sr-flag-title{font-size:11.5px;font-weight:800;letter-spacing:.1em;text-transform:uppercase;margin-bottom:8px}",
    ".sr-flag-card.up .sr-flag-title{color:#34d399}",
    ".sr-flag-card.dn .sr-flag-title{color:#fb7185}",
    ".sr-flag-pills{display:flex;flex-wrap:wrap;gap:7px;margin-bottom:8px}",
    ".sr-fpill{padding:4px 10px;border-radius:999px;font-size:12px;font-weight:800;cursor:pointer}",
    ".sr-fpill.up{background:rgba(16,185,129,.16);border:1px solid rgba(52,211,153,.5);color:#6ee7b7}",
    ".sr-fpill.dn{background:rgba(244,63,94,.16);border:1px solid rgba(251,113,133,.5);color:#fda4af}",
    ".sr-flag-desc{font-size:12.5px;color:#cbd5e1;line-height:1.45}",
    ".sr-tabs{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:12px}",
    ".sr-tab{border:1px solid #1e293b;background:#0b1120;color:#94a3b8;font-size:12px;font-weight:700;padding:6px 12px;border-radius:999px;cursor:pointer;white-space:nowrap}",
    ".sr-tab:hover,.sr-tab.on{background:#f8fafc;color:#050811;border-color:#f8fafc}",
    ".sr-ibox{background:#0b1120;border:1px solid #1e293b;border-radius:14px;overflow:hidden}",
    ".sr-itbl{width:100%;border-collapse:collapse;font-size:13px;background-color:#0b1120!important}",
    ".sr-itbl th{background-color:#111827!important;color:#94a3b8!important;font-size:11px;font-weight:800;letter-spacing:.05em;text-transform:uppercase;padding:12px 10px;text-align:left;border-bottom:1px solid #1e293b!important;white-space:nowrap}",
    ".sr-itbl th.num,.sr-itbl td.num{text-align:right;white-space:nowrap}",
    ".sr-itbl td{background-color:#0b1120!important;padding:11px 10px;border-bottom:1px solid #162033!important;vertical-align:middle;color:#f8fafc}",
    ".sr-irow{cursor:pointer}",
    ".sr-irow:hover td{background-color:#111a2e!important}",
    ".sig-b{display:inline-flex;align-items:center;justify-content:center;width:136px;height:25px;padding:0 10px;border-radius:999px;font-size:11px;font-weight:800;letter-spacing:.03em;white-space:nowrap}",
    ".sig-STAGE2_BO{background-color:rgba(16,185,129,.20)!important;color:#34d399!important;border:1px solid rgba(52,211,153,.55)!important}",
    ".sig-STAGE1_REV{background-color:rgba(20,184,166,.20)!important;color:#2dd4bf!important;border:1px solid rgba(45,212,191,.55)!important}",
    ".sig-STAGE2_UP{background-color:rgba(56,189,248,.18)!important;color:#38bdf8!important;border:1px solid rgba(56,189,248,.50)!important}",
    ".sig-STAGE3_FADE{background-color:rgba(245,158,11,.20)!important;color:#fbbf24!important;border:1px solid rgba(251,191,36,.55)!important}",
    ".sig-STAGE3_BD{background-color:rgba(244,63,94,.20)!important;color:#fb7185!important;border:1px solid rgba(251,113,133,.55)!important}",
    ".sig-STAGE4_DN{background-color:rgba(239,68,68,.16)!important;color:#f87171!important;border:1px solid rgba(248,113,113,.45)!important}",
    ".sig-STAGE1_BASE{background-color:rgba(148,163,184,.16)!important;color:#cbd5e1!important;border:1px solid rgba(148,163,184,.40)!important}",
    ".vol-FIRM{color:#34d399!important;font-weight:800}",
    ".vol-MODERATE{color:#38bdf8!important;font-weight:700}",
    ".vol-THIN{color:#94a3b8!important;font-weight:600}",
    ".sr-imsg{font-size:12px;color:#94a3b8;margin-top:3px;line-height:1.4}",
    ".sr-modal-bg{position:fixed;inset:0;background:rgba(0,0,0,.78);display:flex;align-items:center;justify-content:center;padding:18px;z-index:200}",
    ".sr-modal{max-width:780px;width:100%;max-height:84vh;overflow:auto;background:#0b1120;border:1px solid #334155;border-radius:14px;padding:20px}"
  ].join("\n");

  var TOP_COLORS = ["#65a30d", "#84cc16", "#0d9488", "#2563eb"];
  var BOT_COLORS = ["#dc2626", "#f43f5e", "#f59e0b"];

  function fmtSigned(v) {
    var n = Number(v || 0);
    return (n >= 0 ? "+" : "") + n.toFixed(1) + "%";
  }

  function buildHeadline(hData, hKey) {
    if (!hData || !hData.series || hData.series.length < 2) {
      return { title: "Sector Growth Trajectory (Rs 100 Normalized)", subParts: [] };
    }
    var secs = hData.series.filter(function (s) { return !s.is_benchmark; });
    var top1 = secs[0];
    var top2 = secs[1];
    var top3 = secs[2];
    var bot1 = secs[secs.length - 1];
    var periodName = hKey === "YTD" ? "in a Split Year" : ("Over " + hKey);
    var verb1 = top1.ret_pct >= 0 ? "Jumped " : "Slipped ";
    var verb2 = bot1.ret_pct < 0 ? "Fell " : "Gained ";
    var title = top1.name + " " + verb1 + fmtSigned(top1.ret_pct) + " While " + bot1.name + " " + verb2 + fmtSigned(bot1.ret_pct) + " " + periodName;

    var parts = [
      e("b", { key: "g" }, hData.gainers + " of " + hData.total_sectors + " Nifty sectors gained"),
      " (" + hData.start_label + " to " + hData.end_label + ") | ",
      top2 ? e("b", { key: "t2" }, top2.name + " (" + fmtSigned(top2.ret_pct) + ")") : null,
      top3 ? " and " : null,
      top3 ? e("b", { key: "t3" }, top3.name + " (" + fmtSigned(top3.ret_pct) + ")") : null,
      " led momentum, while ",
      e("b", { key: "b1" }, bot1.name + " (" + fmtSigned(bot1.ret_pct) + ")"),
      bot1.min_ret < bot1.ret_pct - 2 ? (" dipped as low as " + fmtSigned(bot1.min_ret) + " in " + bot1.min_month + " before recovering.") : " lagged the broader market."
    ];
    return { title: title, subParts: parts };
  }


  function pctCol(v) {
    var n = Number(v || 0);
    if (n > 0.05) return "#34d399";
    if (n < -0.05) return "#fb7185";
    return "#94a3b8";
  }

  function stageBadgeStyle(sig) {
    var base = {
      display: "inline-flex",
      alignItems: "center",
      justifyContent: "center",
      width: "134px",
      height: "25px",
      borderRadius: "999px",
      fontSize: "11px",
      fontWeight: 800,
      letterSpacing: "0.03em",
      whiteSpace: "nowrap"
    };
    if (sig === "STAGE2_UP") {
      base.background = "rgba(16,185,129,0.20)";
      base.color = "#34d399";
      base.border = "1px solid rgba(52,211,153,0.55)";
    } else if (sig === "EARLY_REV") {
      base.background = "rgba(56,189,248,0.20)";
      base.color = "#38bdf8";
      base.border = "1px solid rgba(56,189,248,0.55)";
    } else if (sig === "TOP_FADE") {
      base.background = "rgba(245,158,11,0.20)";
      base.color = "#fbbf24";
      base.border = "1px solid rgba(251,191,36,0.55)";
    } else if (sig === "CONSOL") {
      base.background = "rgba(148,163,184,0.18)";
      base.color = "#cbd5e1";
      base.border = "1px solid rgba(148,163,184,0.45)";
    } else if (sig === "CONSOL") {
      base.background = "rgba(148,163,184,0.18)";
      base.color = "#cbd5e1";
      base.border = "1px solid rgba(148,163,184,0.45)";
    } else {
      base.background = "rgba(244,63,94,0.20)";
      base.color = "#fb7185";
      base.border = "1px solid rgba(251,113,133,0.55)";
    }
    return base;
  }

  function InflectionSection() {
    var stInf = useState(null), infData = stInf[0], setInfData = stInf[1];
    var stFilt = useState("ALL"), filt = stFilt[0], setFilt = stFilt[1];
    var stSel = useState(null), selected = stSel[0], setSelected = stSel[1];

    useEffect(function () {
      fetch("/sector_inflection.json?v=" + Date.now(), { cache: "no-store" })
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (d) { if (d) setInfData(d); })
        .catch(function () {});
    }, new Array());

    var allRows = (infData && Array.isArray(infData.sectors)) ? infData.sectors : new Array();
    var filtered = useMemo(function () {
      if (filt === "ALL") return allRows;
      return allRows.filter(function (r) { return r.signal === filt; });
    }, [allRows, filt]);

    var upRows = allRows.filter(function (r) { return r.signal === "STAGE2_UP" || r.signal === "EARLY_REV"; });
    var dnRows = allRows.filter(function (r) { return r.signal === "TOP_FADE" || r.signal === "STAGE4_DN"; });

    if (!infData) return null;

    return e("div", { className: "sr-inf-wrap" },
      e("div", { className: "sr-inf-hdr" },
        e("h2", { className: "sr-inf-h2" }, "Sector Inflection & Volume Conviction (EMA 9 / 20 / 50 / 200 + RS)")
      ),
      e("div", { className: "sr-flags" },
        e("div", { className: "sr-flag-card up" },
          e("div", { className: "sr-flag-title" }, "Stage-2 Uptrend & Early Reversal (" + upRows.length + ")"),
          e("div", { className: "sr-flag-pills" },
            upRows.length === 0
              ? e("span", { style: { fontSize: "12px", color: "#94a3b8" } }, "No sectors in Stage-2 Uptrend or Early Reversal today.")
              : upRows.map(function (r) {
                  return e("span", {
                    key: "up-" + r.sector,
                    className: "sr-fpill", style: Object.assign({}, stageBadgeStyle(r.signal), { width: "auto", padding: "0 11px" }),
                    onClick: function () { setSelected(r); }
                  }, r.sector + " (" + r.label + " | " + r.vol_ratio.toFixed(2) + "x)");
                })
          ),
          e("div", { className: "sr-flag-desc" },
            upRows.length > 0 ? (upRows[0].sector + ": " + upRows[0].message) : "Awaiting EMA-9/20 reclaim with positive RS slope."
          )
        ),
        e("div", { className: "sr-flag-card dn" },
          e("div", { className: "sr-flag-title" }, "Pullback & Stage-4 Downtrend (" + dnRows.length + ")"),
          e("div", { className: "sr-flag-pills" },
            dnRows.map(function (r) {
              return e("span", {
                key: "dn-" + r.sector,
                className: "sr-fpill", style: Object.assign({}, stageBadgeStyle(r.signal), { width: "auto", padding: "0 11px" }),
                onClick: function () { setSelected(r); }
              }, r.sector + " (" + r.label + " | " + fmtSigned(r.rs10) + " RS)");
            })
          ),
          e("div", { className: "sr-flag-desc" },
            dnRows.length > 0 ? (dnRows[0].sector + ": " + dnRows[0].message) : "All sectors holding above key EMAs."
          )
        )
      ),
      e("div", { className: "sr-tabs" },
        [
["ALL", "All Sectors (" + allRows.length + ")"],
["STAGE2_UP", "Stage-2 Uptrend"],
["EARLY_REV", "Early Reversal"],
["TOP_FADE", "Pullback"], ["CONSOL", "Consolidating"],
["STAGE4_DN", "Stage-4 Downtrend"]
].map(function (t) {
return e("button", {
key: t[0],
type: "button",
className: "sr-tab" + (filt === t[0] ? " on" : ""),
onClick: function () { setFilt(t[0]); }
}, t[1]);
})
),
e("div", { id: "srInfBox", className: "sr-ibox" },
e("div", { style: { overflowX: "auto" } },
e("table", { className: "sr-itbl", style: { tableLayout: "fixed", minWidth: "980px" } },
e("colgroup", null,
e("col", { style: { width: "33%" } }),
e("col", { style: { width: "152px" } }),
e("col", { style: { width: "74px" } }),
e("col", { style: { width: "74px" } }),
e("col", { style: { width: "74px" } }),
e("col", { style: { width: "78px" } }),
e("col", { style: { width: "74px" } }),
e("col", { style: { width: "74px" } }),
e("col", { style: { width: "138px" } })
),
e("thead", null,
e("tr", null,
e("th", null, "Sector & Key Signal"),
e("th", { style: { textAlign: "center" } }, "Stage"),
e("th", { className: "num" }, "EMA 9"),
e("th", { className: "num" }, "EMA 20"),
e("th", { className: "num" }, "EMA 50"),
e("th", { className: "num" }, "EMA 200"),
e("th", { className: "num" }, "10D RS"),
e("th", { className: "num" }, "21D RS"),
e("th", { className: "num" }, "Vol Conviction")
)
),
e("tbody", null,
filtered.map(function (r) {
return e("tr", { key: r.sector, className: "sr-irow", onClick: function () { setSelected(r); } },
e("td", null,
e("div", { style: { fontWeight: 800, color: "#ffffff", fontSize: "14px" } }, r.full_name + "  (" + r.pct_sma20.toFixed(0) + "% > SMA20)"),
e("div", { className: "sr-imsg" }, r.message)
),
e("td", { style: { textAlign: "center", whiteSpace: "nowrap" } }, e("span", { style: stageBadgeStyle(r.signal) }, r.label)),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", fontWeight: 700, color: pctCol(r.d_ema9) } }, fmtSigned(r.d_ema9)),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", fontWeight: 700, color: pctCol(r.d_ema20) } }, fmtSigned(r.d_ema20)),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", fontWeight: 700, color: pctCol(r.d_ema50) } }, fmtSigned(r.d_ema50)),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", fontWeight: 700, color: pctCol(r.d_ema200) } }, fmtSigned(r.d_ema200)),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", fontWeight: 800, color: pctCol(r.rs10) } }, fmtSigned(r.rs10)),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", fontWeight: 700, color: pctCol(r.rs21) } }, fmtSigned(r.rs21)),
e("td", { className: "num" },
e("div", { className: "vol-" + r.vol_tier, style: { fontFamily: "Consolas,monospace" } }, r.vol_ratio.toFixed(2) + "x (" + r.vol_tier + ")"),
e("div", { style: { fontSize: "11px", color: "#94a3b8" } }, r.vol_breadth.toFixed(0) + "% >1.15x")
)
);
})
)
)
)
),
selected && e("div", { className: "sr-modal-bg", onClick: function () { setSelected(null); } },
e("div", { className: "sr-modal", onClick: function (ev) { ev.stopPropagation(); } },
e("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "12px" } },
e("div", null,
e("div", { style: { fontSize: "11px", fontWeight: 800, color: "#38bdf8", textTransform: "uppercase" } }, selected.label + " | " + selected.vol_ratio.toFixed(2) + "x " + selected.vol_tier + " Volume"),
e("h3", { style: { margin: "4px 0 0", fontSize: "18px", color: "#ffffff" } }, selected.full_name + " Constituent Stocks")
),
e("button", {
type: "button",
onClick: function () { setSelected(null); },
style: { background: "#1e293b", border: "1px solid #334155", color: "#ffffff", borderRadius: "8px", padding: "6px 12px", cursor: "pointer", fontWeight: 700 }
}, "Close")
),
e("p", { style: { fontSize: "13px", color: "#cbd5e1", margin: "0 0 14px" } }, selected.message),
e("table", { className: "sr-itbl" },
e("thead", null,
e("tr", null,
e("th", null, "Ticker"),
e("th", { className: "num" }, "Close"),
e("th", { className: "num" }, "1D %"),
e("th", { className: "num" }, "1W %"),
e("th", { className: "num" }, "1M %"),
e("th", { className: "num" }, ">SMA20"),
e("th", { className: "num" }, ">SMA50")
)
),
e("tbody", null,
(selected.stocks || new Array()).map(function (st) {
return e("tr", { key: st.ticker },
e("td", { style: { fontWeight: 800, color: "#38bdf8" } }, st.ticker),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace" } }, "Rs " + Number(st.close).toLocaleString("en-IN")),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", color: pctCol(st.r1d) } }, fmtSigned(st.r1d)),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", color: pctCol(st.r1w) } }, fmtSigned(st.r1w)),
e("td", { className: "num", style: { fontFamily: "Consolas,monospace", color: pctCol(st.r1m) } }, fmtSigned(st.r1m)),
e("td", { className: "num", style: { color: st.ab20 ? "#34d399" : "#fb7185", fontWeight: 700 } }, st.ab20 ? "YES" : "NO"),
e("td", { className: "num", style: { color: st.ab50 ? "#34d399" : "#fb7185", fontWeight: 700 } }, st.ab50 ? "YES" : "NO")
);
})
)
)
)
)
);
}
  function SectorRaceApp() {
    var stData = useState(null), store = stData[0], setStore = stData[1];
    var stHor = useState("YTD"), horizon = stHor[0], setHorizon = stHor[1];
    var stHover = useState(null), hoverName = stHover[0], setHoverName = stHover[1];
    var stPin = useState(null), pinnedName = stPin[0], setPinnedName = stPin[1];
    var stDark = useState(false), darkTheme = stDark[0], setDarkTheme = stDark[1];
    var stTip = useState(null), tip = stTip[0], setTip = stTip[1];

    useEffect(function () {
      fetch("/sector_race.json?v=" + Date.now(), { cache: "no-store" })
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (d) { if (d) setStore(d); })
        .catch(function () {});
    }, new Array());

    var hData = (store && store.horizons && store.horizons[horizon]) || null;
    var activeFocus = pinnedName || hoverName;

    var layout = useMemo(function () {
      if (!hData || !hData.series || !hData.series.length) return null;
      var W = 1080;
      var H = 560;
      var padL = 84;
      var padR = 178;
      var padT = 34;
      var padB = 46;
      var plotW = W - padL - padR;
      var plotH = H - padT - padB;

      var allVals = new Array();
      hData.series.forEach(function (s) {
        (s.values || new Array()).forEach(function (v) { allVals.push(v); });
      });
      var rawMin = Math.min.apply(null, allVals);
      var rawMax = Math.max.apply(null, allVals);
      var yMin = Math.floor((rawMin - 3) / 5) * 5;
      var yMax = Math.ceil((rawMax + 3) / 5) * 5;
      if (yMax - yMin < 20) { yMin -= 5; yMax += 5; }

      var nPts = hData.dates.length;
      function xOf(i) {
        if (nPts <= 1) return padL;
        return padL + (i / (nPts - 1)) * plotW;
      }
      function yOf(v) {
        return padT + ((yMax - v) / (yMax - yMin)) * plotH;
      }

      var secsOnly = hData.series.filter(function (s) { return !s.is_benchmark; });
      var totalSecs = secsOnly.length;

      var styledSeries = hData.series.map(function (s) {
        var tier = "MID";
        var color = darkTheme ? "rgba(148,163,184,0.22)" : "rgba(148,163,184,0.34)";
        var width = 1.25;
        var showLabel = true;
        if (s.is_benchmark) {
          tier = "BENCH";
          color = "#2563eb";
          width = 2.3;
          showLabel = true;
        } else if (s.rank <= 4) {
          tier = "TOP";
          color = TOP_COLORS[(s.rank - 1) % TOP_COLORS.length];
          width = 2.4;
          showLabel = true;
        } else if (s.rank > totalSecs - 3) {
          tier = "BOT";
          color = BOT_COLORS[(totalSecs - s.rank) % BOT_COLORS.length];
          width = 2.2;
          showLabel = true;
        } else if (s.name === "Bank" || s.name === "Metal" || s.name === "Auto") {
          showLabel = true;
        }

        var pts = s.values.map(function (v, idx) {
          return xOf(idx).toFixed(1) + "," + yOf(v).toFixed(1);
        }).join(" ");

        return {
          name: s.name,
          is_benchmark: s.is_benchmark,
          rank: s.rank,
          ret_pct: s.ret_pct,
          end_val: s.end_val,
          values: s.values,
          tier: tier,
          color: color,
          width: width,
          showLabel: showLabel,
          points: pts,
          endX: xOf(nPts - 1),
          endY: yOf(s.end_val),
          labelY: yOf(s.end_val)
        };
      });

      // De-collide right-margin labels vertically
      var labeled = styledSeries.filter(function (x) { return x.showLabel || x.name === activeFocus; });
      labeled.sort(function (a, b) { return a.endY - b.endY; });
var minGap = 19;
if (labeled.length > 0) {
  if (labeled[0].labelY < padT + 6) labeled[0].labelY = padT + 6;
  for (var i = 1; i < labeled.length; i++) {
    if (labeled[i].labelY < labeled[i - 1].labelY + minGap) {
      labeled[i].labelY = labeled[i - 1].labelY + minGap;
    }
  }
  var maxY = padT + plotH + 8;
  var lastIdx = labeled.length - 1;
  if (labeled[lastIdx].labelY > maxY) {
    labeled[lastIdx].labelY = maxY;
    for (var j = lastIdx - 1; j >= 0; j--) {
      if (labeled[j].labelY > labeled[j + 1].labelY - minGap) {
        labeled[j].labelY = labeled[j + 1].labelY - minGap;
      }
    }
  }
}
// Y-axis ticks (step 10 or 5)
var step = (yMax - yMin) > 45 ? 10 : 5;
var yTicks = [];
for (var yv = Math.ceil(yMin / step) * step; yv <= yMax; yv += step) {
yTicks.push({ val: yv, y: yOf(yv) });
}
// X-axis month ticks
var xTicks = [];
var seenMonth = {};
var monthNames = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
hData.dates.forEach(function (ds, idx) {
var ym = ds.slice(0, 7);
if (!seenMonth[ym] && idx < nPts - 4) {
seenMonth[ym] = true;
var mIdx = parseInt(ds.slice(5, 7), 10) - 1;
xTicks.push({ label: monthNames[mIdx] || ds.slice(5, 7), x: xOf(idx) });
}
});
var midGreyCount = styledSeries.filter(function (x) { return x.tier === "MID"; }).length;
return {
W: W, H: H, padL: padL, padR: padR, padT: padT, padB: padB, plotW: plotW, plotH: plotH,
yMin: yMin, yMax: yMax, y100: yOf(100), yTicks: yTicks, xTicks: xTicks,
series: styledSeries, midGreyCount: midGreyCount
};
}, [hData, darkTheme, activeFocus]);
var headInfo = buildHeadline(hData, horizon);
function handleMouseMove(ev) {
if (!layout || !hData) return;
var rect = ev.currentTarget.getBoundingClientRect();
var scaleX = layout.W / rect.width;
var mx = (ev.clientX - rect.left) * scaleX;
var relX = Math.max(0, Math.min(layout.plotW, mx - layout.padL));
var nPts = hData.dates.length;
var idx = Math.round((relX / Math.max(layout.plotW, 1)) * (nPts - 1));
idx = Math.max(0, Math.min(nPts - 1, idx));
var focusObj = null;
if (activeFocus) {
focusObj = layout.series.filter(function (s) { return s.name === activeFocus; })[0];
}
if (!focusObj) {
var scaleY = layout.H / rect.height;
var my = (ev.clientY - rect.top) * scaleY;
var bestDist = 9999;
layout.series.forEach(function (s) {
var val = s.values[idx];
var sy = layout.padT + ((layout.yMax - val) / (layout.yMax - layout.yMin)) * layout.plotH;
var d = Math.abs(sy - my);
if (d < bestDist) {
bestDist = d;
focusObj = s;
}
});
}
if (focusObj) {
var vNow = focusObj.values[idx];
setTip({
xPct: Math.min(82, Math.max(6, ((ev.clientX - rect.left) / rect.width) * 100)), flipLeft: ((ev.clientX - rect.left) / rect.width) > 0.52,
yPct: Math.min(72, Math.max(8, ((ev.clientY - rect.top) / rect.height) * 100)),
name: focusObj.name,
date: hData.date_labels[idx],
val: vNow.toFixed(2),
ret: fmtSigned(vNow - 100),
color: focusObj.color
});
}
}
return e("div", { className: "sr-shell" },
e("style", null, CSS),
e("div", { className: "sr-bar" },
e("div", { className: "sr-pills" },
["YTD", "1Y", "6M", "3M"].map(function (hk) {
return e("button", {
key: hk,
type: "button",
className: "sr-btn" + (horizon === hk ? " on" : ""),
onClick: function () { setHorizon(hk); setTip(null); }
}, hk === "YTD" ? "YTD (2026)" : hk);
})
),
e("div", { style: { display: "flex", alignItems: "center", gap: "8px" } },
pinnedName && e("button", {
type: "button",
className: "sr-btn on",
onClick: function () { setPinnedName(null); }
}, "Pinned: " + pinnedName + " [Clear]"),
e("button", {
type: "button",
className: "sr-btn",
style: { border: "1px solid #334155", background: "#0d1322" },
onClick: function () { setDarkTheme(!darkTheme); }
}, darkTheme ? "Light Paper Canvas" : "Dark Terminal Canvas")
)
),
e("div", { id: "srPaperCard", className: "sr-paper" + (darkTheme ? " dark" : "") },
e("div", { className: "sr-head-row" },
e("div", null,
e("div", { className: "sr-accent" }),
e("h1", { className: "sr-h1" }, headInfo.title),
e("p", { className: "sr-sub" }, headInfo.subParts)
)
),
!layout ? e("div", { style: { padding: "60px 20px", textAlign: "center", color: "#64748b" } }, "Loading normalized sector growth trajectories...") :
e("div", { className: "sr-chart-wrap" },
tip && e("div", { className: "sr-tip", style: { left: tip.xPct + "%", top: tip.yPct + "%", transform: tip.flipLeft ? "translate(-106%, -15%)" : "translate(14px, -15%)" } },
e("div", { style: { fontWeight: 800, fontSize: "13px", color: "#ffffff" } }, tip.name),
e("div", { style: { color: "#94a3b8", fontSize: "11px", marginTop: "2px" } }, tip.date),
e("div", { style: { marginTop: "5px", fontFamily: "Consolas,monospace", fontWeight: 700 } },
"Value: Rs " + tip.val + " (" + tip.ret + ")"
)
),
e("svg", {
className: "sr-svg",
viewBox: "0 0 " + layout.W + " " + layout.H,
xmlns: SVG_NS,
onMouseMove: handleMouseMove,
onMouseLeave: function () { setTip(null); }
},
// Horizontal gridlines & Y-axis labels
layout.yTicks.map(function (tk) {
var isBase = tk.val === 100;
return e("g", { key: "y-" + tk.val },
e("line", {
x1: layout.padL,
y1: tk.y,
x2: layout.W - layout.padR,
y2: tk.y,
stroke: isBase ? (darkTheme ? "#64748b" : "#94a3b8") : (darkTheme ? "#1e293b" : "#f1f5f9"),
strokeWidth: isBase ? "1.3" : "1",
strokeDasharray: isBase ? "4 4" : "none"
}),
e("text", {
x: layout.padL - 16,
y: tk.y + 4,
textAnchor: "end",
fill: darkTheme ? "#94a3b8" : "#64748b",
fontSize: "11",
fontFamily: "Inter,Segoe UI,sans-serif",
fontWeight: isBase ? "700" : "500"
}, String(tk.val))
);
}),
// Vertical month gridlines & X-axis labels
layout.xTicks.map(function (xt, idx) {
return e("g", { key: "x-" + idx },
e("line", {
x1: xt.x,
y1: layout.padT,
x2: xt.x,
y2: layout.padT + layout.plotH,
stroke: darkTheme ? "#162033" : "#f8fafc",
strokeWidth: "1"
}),
e("text", {
x: xt.x,
y: layout.padT + layout.plotH + 24,
textAnchor: "middle",
fill: darkTheme ? "#94a3b8" : "#64748b",
fontSize: "11",
fontFamily: "Inter,Segoe UI,sans-serif"
}, xt.label)
);
}),
// Rotated Y-axis title
e("text", {
x: 18,
y: layout.padT + layout.plotH * 0.56,
textAnchor: "middle",
transform: "rotate(-90, 18, " + (layout.padT + layout.plotH * 0.56) + ")",
fill: darkTheme ? "#94a3b8" : "#64748b",
fontSize: "11",
fontWeight: "600",
fontFamily: "Inter,Segoe UI,sans-serif"
}, "Value of Rs 100 (" + hData.start_label + " = 100)"),
// Top-left Grey lines legend box (matching reference screenshot)
e("g", { transform: "translate(" + (layout.padL + 14) + "," + (layout.padT + 8) + ")" },
e("rect", {
x: 0, y: 0, width: 228, height: 28, rx: 6,
fill: darkTheme ? "#0f172a" : "#f8fafc",
stroke: darkTheme ? "#1e293b" : "#e2e8f0",
strokeWidth: "1"
}),
e("line", { x1: 12, y1: 14, x2: 28, y2: 14, stroke: "#94a3b8", strokeWidth: "1.6" }),
e("text", {
x: 36, y: 18,
fill: darkTheme ? "#cbd5e1" : "#475569",
fontSize: "11.5",
fontWeight: "600",
fontFamily: "Inter,Segoe UI,sans-serif"
}, "Grey lines: middle Nifty sectors")
),
// Render muted MID lines first, then highlighted TOP / BOT / BENCH / FOCUSED lines on top
layout.series
.slice()
.sort(function (a, b) {
var scoreA = (a.name === activeFocus ? 10 : (a.tier === "MID" ? 1 : 5));
var scoreB = (b.name === activeFocus ? 10 : (b.tier === "MID" ? 1 : 5));
return scoreA - scoreB;
})
.map(function (s) {
var isFocus = activeFocus === s.name;
var dimmed = activeFocus && !isFocus && !s.is_benchmark;
var strokeCol = isFocus ? "#2563eb" : s.color;
var strokeW = isFocus ? 3.2 : s.width;
var op = dimmed ? 0.16 : 1;
var showLbl = s.showLabel || isFocus;
return e("g", {
key: s.name,
style: { cursor: "pointer", opacity: op, transition: "opacity .15s" },
onMouseEnter: function () { setHoverName(s.name); },
onMouseLeave: function () { setHoverName(null); },
onClick: function () { setPinnedName(pinnedName === s.name ? null : s.name); }
},
e("polyline", {
fill: "none",
stroke: strokeCol,
strokeWidth: strokeW,
strokeLinejoin: "round",
strokeLinecap: "round",
strokeDasharray: s.is_benchmark ? "4 3" : "none",
points: s.points
}),
(showLbl || isFocus) && e("circle", {
cx: s.endX,
cy: s.endY,
r: isFocus ? 4.5 : 3.4,
fill: strokeCol
}),
showLbl && e("g", null,
e("circle", {
cx: s.endX + 14,
cy: s.labelY - 4,
r: 3.5,
fill: strokeCol
}),
e("text", {
x: s.endX + 24,
y: s.labelY,
fill: (s.tier === "MID" && !isFocus) ? (darkTheme ? "#94a3b8" : "#64748b") : (darkTheme ? "#f8fafc" : "#0f172a"),
fontSize: "11.5",
fontWeight: (s.tier === "MID" && !isFocus) ? "600" : "800",
fontFamily: "Inter,Segoe UI,sans-serif"
}, s.name + " (" + fmtSigned(s.ret_pct) + ")")
)
);
})
)
),
// Interactive Sector Rank Strip below chart
hData && hData.series && e("div", { className: "sr-rank-grid" },
hData.series.filter(function (s) { return !s.is_benchmark; }).map(function (s) {
var isAct = activeFocus === s.name;
var pos = s.ret_pct >= 0;
return e("div", {
key: "chip-" + s.name,
className: "sr-chip" + (isAct ? " active" : ""),
onMouseEnter: function () { setHoverName(s.name); },
onMouseLeave: function () { setHoverName(null); },
onClick: function () { setPinnedName(pinnedName === s.name ? null : s.name); }
},
e("span", null, "#" + s.rank + " " + s.name),
e("span", { style: { color: pos ? "#16a34a" : "#dc2626", fontFamily: "Consolas,monospace" } }, fmtSigned(s.ret_pct))
);
})
),
e("div", { className: "sr-foot" },
e("span", null, "Source: NSE Sectoral Indices | Base Rs 100 = " + (hData ? hData.start_label : "-")),
e("span", null, store ? ("Updated: " + store.updated_ist + " | swingscanner.vercel.app") : "Syncing...")
)
)
, e(InflectionSection));
  }

  var rootEl = document.getElementById("root");
if (rootEl && window.ReactDOM) {
if (ReactDOM.createRoot) {
ReactDOM.createRoot(rootEl).render(e(SectorRaceApp));
} else {
ReactDOM.render(e(SectorRaceApp), rootEl);
}
}
})();
