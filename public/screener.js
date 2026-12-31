(function () {
  "use strict";
  var useState = React.useState;
  var useEffect = React.useEffect;
  var useMemo = React.useMemo;
  var h = React.createElement;

  var CSS = [
    ":root { --bg:#060911; --card:#0d1322; --elev:#131c31; --bdr:#1e293b; --txt:#f8fafc; --sub:#94a3b8; --dim:#64748b; --ind:#6366f1; --em:#10b981; --ro:#f43f5e; --am:#fbbf24; --cy:#38bdf8; }",
    "* { box-sizing:border-box; margin:0; padding:0; }",
    "body { background:radial-gradient(circle at 50% -10%,#162246 0%,var(--bg) 58%); color:var(--txt); font-family:-apple-system,BlinkMacSystemFont,Inter,Segoe UI,sans-serif; min-height:100vh; line-height:1.5; }",
    ".sc-shell { max-width:1280px; margin:0 auto; padding:28px 22px 72px; }",
    ".sc-hero { margin:0 0 18px; padding:14px 18px; background:#0a0f1c; border:1px solid var(--bdr); border-radius:12px; display:flex; align-items:center; justify-content:space-between; gap:18px; flex-wrap:wrap; }",
    ".sc-title-row { display:flex; align-items:center; gap:12px; flex-wrap:wrap; }",
    ".sc-h1 { font-size:24px; font-weight:800; letter-spacing:-.02em; color:#f8fafc; }",
    ".sc-meta-tag { font-family:ui-monospace,Consolas,monospace; font-size:11px; font-weight:700; padding:4px 10px; border-radius:999px; background:rgba(16,185,129,.12); color:#6ee7b7; border:1px solid rgba(16,185,129,.35); }",
    ".sc-meta-bear { background:rgba(244,63,94,.14); color:#fda4af; border-color:rgba(244,63,94,.38); }",
    ".sc-sub-meta { font-family:ui-monospace,Consolas,monospace; font-size:11.5px; color:var(--sub); margin-top:4px; }",
    ".sc-svg { flex:0 1 420px; max-width:420px; height:76px; display:block; }",
    ".sc-sec-bar { display:grid; grid-template-columns:repeat(7,minmax(0,1fr)); gap:8px; margin-bottom:18px; }",
    "@media (max-width:960px){ .sc-sec-bar { grid-template-columns:repeat(auto-fill,minmax(135px,1fr)); } }",
    ".sc-sec-tile { border-radius:10px; padding:9px 11px; border:1px solid var(--bdr); background:var(--card); cursor:pointer; transition:transform .12s,border-color .12s; }",
    ".sc-sec-tile:hover { transform:translateY(-2px); border-color:#475569; }",
    ".sc-sec-active { outline:2px solid #818cf8; box-shadow:0 0 16px rgba(99,102,241,.4); }",
    ".sc-sec-lead { background:linear-gradient(180deg,rgba(16,185,129,.15),rgba(13,19,34,.95)); border-color:rgba(16,185,129,.38); }",
    ".sc-sec-imp { background:linear-gradient(180deg,rgba(56,189,248,.13),rgba(13,19,34,.95)); border-color:rgba(56,189,248,.35); }",
    ".sc-sec-weak { background:linear-gradient(180deg,rgba(251,191,36,.10),rgba(13,19,34,.95)); border-color:rgba(251,191,36,.3); }",
    ".sc-sec-lag { background:linear-gradient(180deg,rgba(244,63,94,.11),rgba(13,19,34,.95)); border-color:rgba(244,63,94,.28); }",
    ".sc-grid-3 { display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:14px; margin-bottom:16px; }",
    ".sc-grid-5 { display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:14px; margin-bottom:20px; }",
    ".sc-card { background:var(--card); border:1px solid var(--bdr); border-radius:12px; padding:14px 16px; }",
    ".sc-lbl { display:block; font-size:10.5px; font-weight:700; text-transform:uppercase; letter-spacing:.08em; color:var(--sub); margin-bottom:7px; }",
    ".sc-seg { display:flex; gap:5px; background:#070b15; padding:4px; border-radius:9px; border:1px solid var(--bdr); }",
    ".sc-seg-btn { flex:1; padding:7px 6px; border-radius:6px; border:none; background:transparent; color:var(--sub); font-size:11.5px; font-weight:700; cursor:pointer; white-space:nowrap; }",
    ".sc-seg-btn.active { background:var(--ind); color:#fff; }",
    ".sc-inp { width:100%; background:#070b15; border:1px solid var(--bdr); border-radius:8px; padding:8px 11px; color:#fff; font-family:ui-monospace,Consolas,monospace; font-size:13.5px; outline:none; }",
    ".sc-inp:focus { border-color:var(--ind); }",
    ".sc-kpi { font-size:23px; font-weight:800; font-variant-numeric:tabular-nums; }",
    ".sc-kpi-sub { font-family:ui-monospace,Consolas,monospace; font-size:11px; color:var(--dim); margin-top:2px; }",
    ".sc-bar { display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:10px; padding:12px 16px; background:#070b15; border:1px solid var(--bdr); border-radius:12px; margin-bottom:16px; }",
    ".sc-search { background:var(--card); border:1px solid var(--bdr); border-radius:8px; padding:7px 12px; color:#fff; font-size:12.5px; width:240px; outline:none; }",
    ".sc-cats { display:flex; flex-direction:column; gap:20px; }",
    ".sc-cat { background:var(--card); border:1px solid var(--bdr); border-radius:12px; overflow:hidden; }",
    ".sc-cat-hdr { display:flex; align-items:center; justify-content:space-between; padding:11px 16px; background:#080d1a; border-bottom:1px solid var(--bdr); font-family:ui-monospace,Consolas,monospace; font-size:12px; font-weight:800; letter-spacing:.1em; }",
    ".sc-table { width:100%; border-collapse:collapse; text-align:left; }",
    ".sc-table th { padding:11px 13px; font-size:10.5px; font-weight:700; text-transform:uppercase; letter-spacing:.07em; color:var(--dim); background:#080d1a; border-bottom:1px solid var(--bdr); white-space:nowrap; }",
    ".sc-table td { padding:12px 13px; font-size:13px; border-bottom:1px solid #161e31; font-variant-numeric:tabular-nums; vertical-align:middle; }",
    ".sc-table tbody tr:hover { background:var(--elev); }",
    ".sc-sym { color:#fff; font-weight:800; text-decoration:none; font-size:13.5px; }",
    ".sc-sym:hover { color:#818cf8; }",
    ".sc-badge { display:inline-block; padding:3px 8px; border-radius:6px; font-size:10.5px; font-weight:700; background:rgba(99,102,241,.18); color:#a5b4fc; border:1px solid rgba(99,102,241,.38); white-space:nowrap; }",
    ".sc-reg-lead { background:rgba(16,185,129,.15); color:#6ee7b7; border-color:rgba(16,185,129,.35); }",
    ".sc-reg-imp { background:rgba(56,189,248,.15); color:#7dd3fc; border-color:rgba(56,189,248,.35); }",
    ".sc-mono { font-family:ui-monospace,Consolas,monospace; }",
    ".c-em { color:var(--em); } .c-ro { color:var(--ro); } .c-am { color:var(--am); } .c-in { color:#818cf8; } .c-cy { color:var(--cy); }",
    ".sc-empty { padding:34px 20px; text-align:center; color:var(--sub); font-size:13px; }"
  ].join("\n");

  function fmtInr(n) {
    if (n === null || n === undefined || isNaN(n)) return "-";
    return "Rs " + Number(n).toLocaleString("en-IN", { maximumFractionDigits: 2 });
  }

  function fmtMcap(cr) {
    if (!cr || cr <= 0) return "";
    if (cr >= 100000) return "Rs " + (cr / 100000).toFixed(2) + "L Cr";
    if (cr >= 1000) return "Rs " + (cr / 1000).toFixed(1) + "k Cr";
    return "Rs " + Math.round(cr) + " Cr";
  }

  function ScreenerApp() {
    var stStore = useState(null), store = stStore[0], setStore = stStore[1];
    var stLive = useState({}), liveMap = stLive[0], setLiveMap = stLive[1];
    var stHor = useState("ALL"), horizon = stHor[0], setHorizon = stHor[1];
    var stSec = useState(null), activeSector = stSec[0], setActiveSector = stSec[1];
    var stQ = useState(""), query = stQ[0], setQuery = stQ[1];
    var stLead = useState(false), onlyLeadSec = stLead[0], setOnlyLeadSec = stLead[1];
    var stCap = useState(function () { return localStorage.getItem("swing_user_cap") || "500000"; }), cap = stCap[0], setCap = stCap[1];
    var stRisk = useState(function () { return localStorage.getItem("swing_user_risk") || "1.5"; }), riskPct = stRisk[0], setRiskPct = stRisk[1];
    var stErr = useState(null), err = stErr[0], setErr = stErr[1];

    useEffect(function () {
      var alive = true;
      fetch("/results.json?v=" + Date.now(), { cache: "no-store" })
        .then(function (r) {
          if (!r.ok) throw new Error("HTTP " + r.status);
          return r.json();
        })
        .then(function (data) {
          if (!alive) return;
          setStore(data);
          var syms = {};
          Object.values(data.signals || {}).forEach(function (arr) {
            (arr || new Array()).forEach(function (item) { syms[item.ticker + ".NS"] = 1; });
          });
          var keys = Object.keys(syms);
          if (keys.length > 0) {
            fetch("/api/live-quotes?symbols=" + encodeURIComponent(keys.join(",")))
              .then(function (lr) { return lr.ok ? lr.json() : null; })
              .then(function (lq) { if (alive && lq && lq.quotes) setLiveMap(lq.quotes); })
              .catch(function () {});
          }
        })
        .catch(function (e) { if (alive) setErr(e.message || "Failed to load results.json"); });
      return function () { alive = false; };
    }, new Array());

    function onCapChange(val) {
      setCap(val);
      if (val) localStorage.setItem("swing_user_cap", val);
      else localStorage.removeItem("swing_user_cap");
    }

    function onRiskChange(val) {
      setRiskPct(val);
      if (val) localStorage.setItem("swing_user_risk", val);
      else localStorage.removeItem("swing_user_risk");
    }

    var filteredList = useMemo(function () {
      if (!store || !store.signals) return new Array();
      var raw = new Array();
      if (horizon === "ALL") {
        var seen = {};
        ["SWING", "MONTHLY", "POSITIONAL"].forEach(function (k) {
          (store.signals[k] || new Array()).forEach(function (it) {
            if (!seen[it.ticker] || it.score > seen[it.ticker].score) seen[it.ticker] = it;
          });
        });
        raw = Object.values(seen);
      } else {
        raw = (store.signals[horizon] || new Array()).slice();
      }
      var q = query.trim().toUpperCase();
      if (q) raw = raw.filter(function (x) { return x.ticker.includes(q) || (x.sector || "").toUpperCase().includes(q); });
      if (activeSector) raw = raw.filter(function (x) { return (x.sector || "OTHER") === activeSector; });
      if (onlyLeadSec) raw = raw.filter(function (x) { return x.sector_regime === "LEADING" || x.sector_regime === "IMPROVING"; });
      return raw.sort(function (a, b) { return b.score - a.score; });
    }, [store, horizon, query, activeSector, onlyLeadSec]);

    var btKey = horizon === "ALL" ? "SWING" : horizon;
    var bt = (store && store.backtest && store.backtest[btKey]) || { trades: 0, win_rate: 0, expectancy: 0, profit_factor: 0 };
    var capNum = parseFloat(cap) || 0;
    var riskNum = parseFloat(riskPct) || 0;
    var maxRiskInr = capNum * (riskNum / 100);
    var pulse = (store && store.pulse) || { bullish: true, status: "LOADING", nifty_close: 0 };

    var buckets = [
      { key: "PULLBACK", label: "SWING VALUE SNAPBACK (2-18D | RSI2 <= 10)", color: "#4ade80" },
      { key: "BASE BREAKOUT", label: "1-MONTH SMA50 SUPPORT BOUNCE", color: "#fbbf24" },
      { key: "POSITIONAL", label: "3-MONTH STAGE-2 LEADER PULLBACK", color: "#a78bfa" },
    ];

    function mapSetup(item) {
      var st = String(item.setup || "").toUpperCase().trim();
      if (st === "PULLBACK" || st.includes("VALUE DIP")) return "PULLBACK";
      if (st === "BASE BREAKOUT" || st.includes("SMA50")) return "BASE BREAKOUT";
      return "POSITIONAL";
    }

    var tvBaseUrl = "https://www.tradingview.com/chart/?symbol=NSE%3A";

    return h("div", null,
      h("style", null, CSS),
      h("div", { className: "sc-shell" },
        h("div", { className: "sc-hero" },
          h("div", null,
            h("div", { className: "sc-title-row" },
              h("h1", { className: "sc-h1" }, "Swing Trade"),
              h("span", { className: "sc-meta-tag" + (pulse.bullish ? "" : " sc-meta-bear") },
                pulse.status + (pulse.nifty_close ? " | NIFTY " + pulse.nifty_close.toLocaleString("en-IN") : "")
              )
            ),
            h("div", { className: "sc-sub-meta" },
              store ? ("Updated: " + store.updated_ist + " | " + store.session_mode) : "Syncing market data..."
            )
          ),
          h("svg", { className: "sc-svg", viewBox: "0 0 420 76", xmlns: "http://www.w3.org/2000/svg" },
            h("rect", { x: "258", y: "8", width: "148", height: "26", rx: "4", fill: "rgba(74,222,128,0.12)", stroke: "rgba(74,222,128,0.45)", strokeWidth: "1", strokeDasharray: "3 3" }),
            h("line", { x1: "14", y1: "38", x2: "406", y2: "38", stroke: "#38bdf8", strokeWidth: "1.1", strokeDasharray: "4 3" }),
            h("line", { x1: "14", y1: "58", x2: "258", y2: "58", stroke: "#f87171", strokeWidth: "1", strokeDasharray: "2 3" }),
            h("polyline", { fill: "none", stroke: "#f5f5f5", strokeWidth: "2", points: "16,64 56,56 96,42 136,54 176,40 216,50 256,38" }),
            h("polyline", { fill: "none", stroke: "#4ade80", strokeWidth: "2.4", points: "256,38 298,26 346,19 398,12" }),
            h("circle", { cx: "256", cy: "38", r: "4", fill: "#38bdf8" }),
            h("circle", { cx: "398", cy: "12", r: "4", fill: "#4ade80" }),
            h("text", { x: "18", y: "33", fill: "#38bdf8", fontSize: "8", letterSpacing: "1", fontFamily: "Consolas,monospace" }, "PIVOT"),
            h("text", { x: "18", y: "70", fill: "#f87171", fontSize: "8", letterSpacing: "1", fontFamily: "Consolas,monospace" }, "RISK FLOOR"),
            h("text", { x: "266", y: "21", fill: "#4ade80", fontSize: "8", letterSpacing: "1", fontFamily: "Consolas,monospace" }, "TARGET ZONE")
          )
        ),

        store && store.sectors && store.sectors.length > 0 && h("div", { className: "sc-sec-bar" },
          store.sectors.map(function (sec) {
            var regCls = sec.regime === "LEADING" ? "sc-sec-lead" : (sec.regime === "IMPROVING" ? "sc-sec-imp" : (sec.regime === "WEAKENING" ? "sc-sec-weak" : "sc-sec-lag"));
            var actCls = activeSector === sec.sector ? " sc-sec-active" : "";
            return h("div", {
              key: sec.sector,
              className: "sc-sec-tile " + regCls + actCls,
              onClick: function () { setActiveSector(activeSector === sec.sector ? null : sec.sector); }
            },
              h("div", { style: { fontSize: "10.5px", fontWeight: 800, color: "#f8fafc" } }, sec.sector),
              h("div", { className: "sc-mono " + (sec.ret21 >= 0 ? "c-em" : "c-ro"), style: { fontSize: "13px", fontWeight: 700, marginTop: "2px" } },
                (sec.ret21 >= 0 ? "+" : "") + sec.ret21.toFixed(1) + "%"
              ),
              h("div", { className: "sc-mono", style: { fontSize: "10px", color: "#94a3b8" } },
                sec.regime + " (" + (sec.alpha21 >= 0 ? "+" : "") + sec.alpha21.toFixed(1) + "%)"
              )
            );
          })
        ),

        h("section", { className: "sc-grid-3" },
          h("div", { className: "sc-card" },
            h("span", { className: "sc-lbl" }, "Holding Period"),
            h("div", { className: "sc-seg" },
              [["ALL", "All Setups"], ["SWING", "Swing (2-18D)"], ["MONTHLY", "1 Month"], ["POSITIONAL", "3 Months"]].map(function (pair) {
                return h("button", {
                  key: pair[0],
                  className: "sc-seg-btn" + (horizon === pair[0] ? " active" : ""),
                  onClick: function () { setHorizon(pair[0]); }
                }, pair[1]);
              })
            )
          ),
          h("div", { className: "sc-card" },
            h("label", { className: "sc-lbl", htmlFor: "sc-cap" }, "Trading Capital (Rs INR)"),
            h("input", {
              id: "sc-cap",
              type: "number",
              step: "10000",
              value: cap,
              onChange: function (e) { onCapChange(e.target.value); },
              className: "sc-inp",
              placeholder: "e.g. 500000"
            })
          ),
          h("div", { className: "sc-card" },
            h("label", { className: "sc-lbl", htmlFor: "sc-risk" }, "Risk Per Trade (%)"),
            h("input", {
              id: "sc-risk",
              type: "number",
              step: "0.25",
              value: riskPct,
              onChange: function (e) { onRiskChange(e.target.value); },
              className: "sc-inp",
              placeholder: "e.g. 1.5"
            })
          )
        ),

        h("section", { className: "sc-grid-5" },
          h("div", { className: "sc-card" },
            h("span", { className: "sc-lbl" }, "Qualifying Picks"),
            h("div", { className: "sc-kpi" }, filteredList.length),
            h("div", { className: "sc-kpi-sub" }, "Checked: " + (store ? store.scanned : "-"))
          ),
          h("div", { className: "sc-card" },
            h("span", { className: "sc-lbl" }, "5-Yr Win Rate (" + btKey + ")"),
            h("div", { className: "sc-kpi c-em" }, bt.win_rate + "%"),
            h("div", { className: "sc-kpi-sub" }, bt.trades + " walk-forward trades")
          ),
          h("div", { className: "sc-card" },
            h("span", { className: "sc-lbl" }, "Net Expectancy / Trade"),
            h("div", { className: "sc-kpi " + (bt.expectancy >= 0 ? "c-em" : "c-ro") },
              (bt.expectancy >= 0 ? "+" : "") + bt.expectancy + "%"
            ),
            h("div", { className: "sc-kpi-sub" }, "After 0.45% NSE friction")
          ),
          h("div", { className: "sc-card" },
            h("span", { className: "sc-lbl" }, "Profit Factor"),
            h("div", { className: "sc-kpi c-cy" }, (bt.profit_factor || 0).toFixed(2)),
            h("div", { className: "sc-kpi-sub" }, "Intraday stop execution")
          ),
          h("div", { className: "sc-card" },
            h("span", { className: "sc-lbl" }, "Max Risk Budget / Trade"),
            h("div", { className: "sc-kpi c-am" }, maxRiskInr > 0 ? fmtInr(Math.round(maxRiskInr)) : "-"),
            h("div", { className: "sc-kpi-sub" }, riskNum > 0 ? (riskNum + "% of capital") : "Set capital & risk")
          )
        ),

        h("div", { className: "sc-bar" },
          h("div", { style: { display: "flex", gap: "8px", alignItems: "center", flexWrap: "wrap" } },
            h("button", {
              className: "sc-seg-btn" + (onlyLeadSec ? " active" : ""),
              style: { padding: "6px 12px", border: "1px solid #334155", borderRadius: "8px" },
              onClick: function () { setOnlyLeadSec(!onlyLeadSec); }
            }, onlyLeadSec ? "Leading/Improving Sectors: ON" : "Filter: Leading/Improving Sectors"),
            activeSector && h("button", {
              className: "sc-badge",
              style: { cursor: "pointer" },
              onClick: function () { setActiveSector(null); }
            }, "SECTOR: " + activeSector + " [CLEAR]")
          ),
          h("input", {
            type: "text",
            value: query,
            onChange: function (e) { setQuery(e.target.value); },
            placeholder: "Filter symbol or sector...",
            className: "sc-search"
          })
        ),

        err ? h("div", { className: "sc-card sc-empty c-ro" }, "Error loading data: " + err) :
        !store ? h("div", { className: "sc-card sc-empty" }, "Loading quantitative setups...") :
        h("div", { className: "sc-cats" },
          buckets.map(function (b) {
            var rows = filteredList.filter(function (item) { return mapSetup(item) === b.key; });
            return h("section", { key: b.key, className: "sc-cat" },
              h("div", { className: "sc-cat-hdr" },
                h("span", { style: { color: b.color } }, b.label),
                h("span", { className: "sc-badge" }, rows.length + (rows.length === 1 ? " SETUP" : " SETUPS"))
              ),
              h("div", { style: { overflowX: "auto" } },
                h("table", { className: "sc-table" },
                  h("thead", null,
                    h("tr", null,
                      h("th", null, "Symbol & Sector"),
                      h("th", null, "Score / R:R"),
                      h("th", null, "Pivot / Live"),
                      h("th", { className: "c-ro" }, "Stop Loss"),
                      h("th", { className: "c-em" }, "Target"),
                      h("th", { className: "c-am" }, "Position Size"),
                      h("th", null, "Quality (ROE/ROCE)"),
                      h("th", null, "Momentum")
                    )
                  ),
                  h("tbody", null,
                    rows.length === 0 ?
                    h("tr", null, h("td", { colSpan: 8, className: "sc-empty" }, "No qualifying " + b.key + " setups under current filters.")) :
                    rows.map(function (s) {
                      var qObj = liveMap[s.ticker + ".NS"] || {};
                      var livePx = qObj.price || s.close;
                      var chgPct = ((livePx - s.close) / s.close) * 100;
                      var perShareRisk = Math.max(s.close - s.stop, 0.05);
                      var qty = maxRiskInr > 0 ? Math.floor(maxRiskInr / perShareRisk) : 0;
                      var deployed = qty * livePx;
                      var estGain = qty * (s.target - livePx);
                      var regCls = s.sector_regime === "LEADING" ? " sc-reg-lead" : (s.sector_regime === "IMPROVING" ? " sc-reg-imp" : "");
                      return h("tr", { key: s.ticker + "-" + s.horizon },
                        h("td", null,
                          h("a", {
                            href: tvBaseUrl + encodeURIComponent(String(s.ticker || "").replace(/\.NS$/i, "").trim().toUpperCase()),
                            target: "_blank",
                            rel: "noopener",
                            className: "sc-sym",
                            onClick: function () { navigator.clipboard && navigator.clipboard.writeText(s.ticker); }
                          }, s.ticker + " ->"),
                          h("div", { style: { marginTop: "3px" } },
                            h("span", { className: "sc-badge" + regCls }, s.sector + (s.sector_regime ? " | " + s.sector_regime : ""))
                          )
                        ),
                        h("td", { className: "sc-mono" },
                          h("b", null, s.score),
                          h("div", { style: { fontSize: "11px", color: "#38bdf8" } }, "1 : " + (s.rr_ratio || (s.reward_pct / Math.max(s.risk_pct, 0.1)).toFixed(2)))
                        ),
                        h("td", { className: "sc-mono" },
                          fmtInr(livePx),
                          qObj.price && h("div", { style: { fontSize: "11px", color: chgPct > 2.5 ? "#fbbf24" : (chgPct >= 0 ? "#10b981" : "#f43f5e") } },
                            (chgPct >= 0 ? "+" : "") + chgPct.toFixed(2) + "%" + (chgPct > 2.5 ? " EXTENDED" : "")
                          )
                        ),
                        h("td", { className: "sc-mono c-ro" },
                          fmtInr(s.stop),
                          h("div", { style: { fontSize: "11px" } }, "-" + s.risk_pct + "%")
                        ),
                        h("td", { className: "sc-mono c-em" },
                          fmtInr(s.target),
                          h("div", { style: { fontSize: "11px" } }, "+" + s.reward_pct + "%")
                        ),
                        h("td", { className: "sc-mono c-am" },
                          qty > 0 ? h("div", null,
                            h("b", null, qty + " sh"),
                            h("div", { style: { fontSize: "10.5px", color: "#94a3b8" } }, "Cap: " + fmtInr(Math.round(deployed))),
                            h("div", { style: { fontSize: "10.5px", color: "#10b981" } }, "Gain: +" + fmtInr(Math.round(estGain)))
                          ) : h("span", { style: { fontSize: "11px", color: "#64748b" } }, "Set Cap & Risk")
                        ),
                        h("td", { className: "sc-mono", style: { fontSize: "11.5px", color: "#cbd5e1" } },
                          "ROE " + (s.roe || 0) + "% | ROCE " + (s.roce || 0) + "%",
                          h("div", { style: { fontSize: "10.5px", color: "#64748b" } }, fmtMcap(s.mcap_cr))
                        ),
                        h("td", { className: "sc-mono", style: { fontSize: "11.5px", color: "#94a3b8" } },
                          "RSI " + s.rsi14 + " | ADX " + s.adx,
                          h("div", { style: { fontSize: "10.5px", color: "#38bdf8" } }, "RS " + s.rs_pctl + "p | Vol " + s.vol_x + "x")
                        )
                      );
                    })
                  )
                )
              )
            );
          })
        )
      )
    );
  }

  var rootEl = document.getElementById("root");
  if (rootEl && window.ReactDOM) {
    if (ReactDOM.createRoot) {
      ReactDOM.createRoot(rootEl).render(h(ScreenerApp));
    } else {
      ReactDOM.render(h(ScreenerApp), rootEl);
    }
  }
})();
