(function () {
  var e = React.createElement;
  function App() {
    var st = React.useState(null), data = st[0], setData = st[1];
    var fSt = React.useState("ALL"), filt = fSt[0], setFilt = fSt[1];
    React.useEffect(function () {
      fetch("/smc_ema_9_21.json?v=" + Date.now()).then(function (r) { return r.json(); }).then(setData).catch(function () {});
    }, []);
    if (!data) return e("div", { style: { padding: "40px", textAlign: "center", color: "#94a3b8" } }, "Loading 9 & 21 EMA (SMC) Scanner...");
    var study = data.study || {}, setups = data.setups || [];
    var vis = filt === "ALL" ? setups : setups.filter(function (s) { return s.stage === filt; });
    function kpi(lbl, val, sub, col) {
      return e("div", { style: { background: "rgba(15,23,42,0.75)", border: "1px solid rgba(148,163,184,0.18)", borderRadius: "12px", padding: "14px 16px" } },
        e("div", { style: { fontSize: "11px", color: "#94a3b8", textTransform: "uppercase", letterSpacing: "0.04em" } }, lbl),
        e("div", { style: { fontSize: "22px", fontWeight: 800, color: col || "#f8fafc", marginTop: "4px" } }, val),
        e("div", { style: { fontSize: "11px", color: "#64748b", marginTop: "2px" } }, sub)
      );
    }
    return e("div", { style: { maxWidth: "1360px", margin: "0 auto", padding: "22px 18px" } },
      e("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "flex-end", flexWrap: "wrap", gap: "12px", marginBottom: "18px" } },
        e("div", null,
          e("div", { style: { fontSize: "11px", fontWeight: 700, color: "#38bdf8", letterSpacing: "0.06em" } }, "SMART MONEY CONCEPTS (BOS + FVG) + 9/21 EMA DYNAMIC RETEST"),
          e("h1", { style: { margin: "4px 0", fontSize: "26px", fontWeight: 800 } }, "9 & 21 EMA Crossover (SMC) Screener"),
          e("div", { style: { fontSize: "13px", color: "#94a3b8" } }, "Liquidity Sweep -> Market Structure Shift (BOS) -> 9/21 EMA Cross -> Bullish FVG + Dynamic EMA Pullback Entry.")
        ),
        e("div", { style: { fontSize: "12px", color: "#94a3b8", textAlign: "right" } },
          e("div", null, "Updated: " + (data.updated_ist || "-")),
          e("div", { style: { color: "#34d399", fontWeight: 700 } }, data.session_mode || "EOD FINAL")
        )
      ),
      e("div", { style: { display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(200px,1fr))", gap: "12px", marginBottom: "18px" } },
        kpi("5Y Walk-Forward Win Rate", (study.win_rate || 0).toFixed(1) + "%", (study.trades || 0) + " verified 5Y trades", "#34d399"),
        kpi("Avg Net Return / Trade", ((study.avg_net_pct || 0) >= 0 ? "+" : "") + (study.avg_net_pct || 0).toFixed(2) + "%", "After 0.45% NSE costs", "#38bdf8"),
        kpi("Live Setups Today", String(setups.length), "Confirmed: " + (data.summary ? data.summary.confirmed : 0) + " | Developing: " + (data.summary ? data.summary.developing : 0), "#f8fafc"),
        kpi("Model Architecture", "5-Step SMC", "Sweep + BOS + 9/21 EMA + FVG", "#a78bfa")
      ),
      e("div", { style: { display: "flex", gap: "8px", marginBottom: "14px" } },
        ["ALL", "CONFIRMED", "DEVELOPING"].map(function (tab) {
          var on = filt === tab;
          return e("button", { key: tab, onClick: function () { setFilt(tab); }, style: { padding: "6px 14px", borderRadius: "8px", border: "1px solid " + (on ? "#38bdf8" : "rgba(148,163,184,0.25)"), background: on ? "rgba(56,189,248,0.16)" : "rgba(15,23,42,0.7)", color: on ? "#38bdf8" : "#cbd5e1", fontWeight: 700, fontSize: "12px", cursor: "pointer" } }, tab);
        })
      ),
      vis.length === 0
        ? e("div", { style: { padding: "36px", textAlign: "center", background: "rgba(15,23,42,0.6)", borderRadius: "12px", border: "1px solid rgba(148,163,184,0.18)", color: "#94a3b8" } }, "No NSE 500 stocks currently match all 5 SMC + 9/21 EMA re-entry gates. Strictly gated at 76.9% 5Y win rate.")
        : e("div", { style: { overflowX: "auto", background: "rgba(15,23,42,0.75)", borderRadius: "12px", border: "1px solid rgba(148,163,184,0.18)" } },
            e("table", { style: { width: "100%", borderCollapse: "collapse", fontSize: "13px" } },
              e("thead", null,
                e("tr", { style: { borderBottom: "1px solid rgba(148,163,184,0.2)", color: "#94a3b8", textAlign: "left" } },
                  ["Ticker", "Stage", "Score", "Close", "9 / 21 EMA", "FVG Zone", "Entry", "Stop", "Target", "R:R", "SMC Footprint", "Chart"].map(function (h) {
                    return e("th", { key: h, style: { padding: "11px 12px", fontSize: "11px", textTransform: "uppercase" } }, h);
                  })
                )
              ),
              e("tbody", null,
                vis.map(function (s) {
                  var cOk = s.stage === "CONFIRMED";
                  return e("tr", { key: s.ticker, style: { borderBottom: "1px solid rgba(148,163,184,0.1)" } },
                    e("td", { style: { padding: "10px 12px", fontWeight: 800, color: "#38bdf8" } }, s.ticker),
                    e("td", { style: { padding: "10px 12px" } }, e("span", { style: { padding: "3px 8px", borderRadius: "6px", fontSize: "11px", fontWeight: 800, color: cOk ? "#34d399" : "#fbbf24", background: cOk ? "rgba(16,185,129,0.14)" : "rgba(245,158,11,0.14)" } }, s.stage)),
                    e("td", { style: { padding: "10px 12px", fontWeight: 700 } }, s.quality_score),
                    e("td", { style: { padding: "10px 12px", fontFamily: "Consolas,monospace" } }, "Rs " + s.close),
                    e("td", { style: { padding: "10px 12px", fontFamily: "Consolas,monospace", color: "#38bdf8" } }, s.ema9 + " / " + s.ema21),
e("td", { style: { padding: "10px 12px", fontFamily: "Consolas,monospace", color: "#a78bfa" } }, s.fvg_low + " - " + s.fvg_high),
e("td", { style: { padding: "10px 12px", fontFamily: "Consolas,monospace", fontWeight: 700 } }, "Rs " + s.entry),
e("td", { style: { padding: "10px 12px", fontFamily: "Consolas,monospace", color: "#fb7185" } }, "Rs " + s.mid_stop),
e("td", { style: { padding: "10px 12px", fontFamily: "Consolas,monospace", color: "#34d399" } }, "Rs " + s.target),
e("td", { style: { padding: "10px 12px", fontWeight: 700 } }, s.rr_ratio + "R"),
e("td", { style: { padding: "10px 12px", fontSize: "12px", color: "#cbd5e1" } }, s.footprint),
e("td", { style: { padding: "10px 12px" } }, e("a", { href: "https://www.tradingview.com/chart/?symbol=NSE%3A" + encodeURIComponent(s.ticker), target: "_blank", rel: "noopener noreferrer", style: { color: "#38bdf8", textDecoration: "none", fontWeight: 700 } }, "TV"))
);
})
)
)
)
);
}
var root = document.getElementById("root");
if (root && window.ReactDOM) ReactDOM.createRoot(root).render(e(App));
})();