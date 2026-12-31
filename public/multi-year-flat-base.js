(function(){
  var rows = new Array();
  var L = String.fromCharCode(60), G = String.fromCharCode(62);
  function td(c, v){ return L + "td" + (c ? " class=" + c : "") + G + v + L + "/td" + G; }
  function fmt(v){ return (v === null || v === undefined || isNaN(v)) ? "-" : Number(v).toFixed(2); }
  function tipMsg(m){
    var t = document.getElementById("toast");
    t.textContent = m;
    t.style.display = "block";
    clearTimeout(window._tm);
    window._tm = setTimeout(function(){ t.style.display = "none"; }, 1800);
  }
  function draw(){
    var fs = document.getElementById("fStage").value;
    var srt = document.getElementById("fSort").value;
    var xs = rows.filter(function(r){ return fs === "ALL" || r.stage === fs; });
    xs.sort(function(a, b){
      if(srt === "years") return Number(b.base_weeks) - Number(a.base_weeks);
      if(srt === "roce") return Number(b.roce) - Number(a.roce);
      if(srt === "rr") return Number(b.rr_ratio) - Number(a.rr_ratio);
      return Number(b.signal_score) - Number(a.signal_score);
    });
    var tb = document.getElementById("tb");
    if(!xs.length){
      tb.innerHTML = L + "tr" + G + L + "td colspan=14" + G + "No multi-year flat bases match current filter." + L + "/td" + G + L + "/tr" + G;
      return;
    }
    tb.innerHTML = xs.map(function(r){
      var scCls = Number(r.signal_score) >= 80 ? "sc-hi" : "sc-md";
      var symA = L + "a class=sym href='https://www.tradingview.com/chart/?symbol=NSE%3A" + encodeURIComponent(String(r.ticker || '').replace(/\.NS$/i, '').trim().toUpperCase()) + "' target='_blank' rel='noopener noreferrer' data-sym=" + r.ticker + G + r.ticker + L + "/a" + G;
      var scSp = L + "span class=" + scCls + G + r.signal_score + L + "/span" + G;
      var stSp = L + "span class=st-" + r.stage + G + r.stage + L + "/span" + G;
      var roeTxt = Number(r.roe || 0) > 0 ? (Number(r.roe).toFixed(1) + "%") : "PASS";
      var roceTxt = Number(r.roce || 0) > 0 ? (Number(r.roce).toFixed(1) + "%") : "PASS";
      return L + "tr" + G +
        td("", symA) +
        td("", r.sector || "OTHER") +
        td("num", scSp) +
        td("num pos", Number(r.base_years || 0).toFixed(1) + "y (" + r.base_weeks + "w)") +
        td("num", Number(r.base_depth_pct || 0).toFixed(1) + "%") +
        td("num pos", roeTxt) +
        td("num pos", roceTxt) +
        td("num", fmt(r.box_top)) +
        td("num", fmt(r.entry)) +
        td("num neg", fmt(r.mid_stop)) +
        td("num pos", fmt(r.tp1)) +
        td("num pos", fmt(r.tp2)) +
        td("num", fmt(r.rr_ratio)) +
        td("", stSp) +
      L + "/tr" + G;
    }).join("");
    Array.prototype.forEach.call(tb.querySelectorAll("a.sym"), function(a){
      a.addEventListener("click", function(e){
        e.stopPropagation();
        var s = a.getAttribute("data-sym");
        if(navigator.clipboard) navigator.clipboard.writeText(s).catch(function(){});
        tipMsg("Copied " + s + " - opening NSE Chart");
      });
    });
  }
  document.getElementById("fStage").addEventListener("change", draw);
  document.getElementById("fSort").addEventListener("change", draw);
  var tipEl = document.getElementById("hdrTip");
  Array.prototype.forEach.call(document.querySelectorAll("th[data-tip]"), function(th){
    th.addEventListener("mouseenter", function(e){
      tipEl.textContent = th.getAttribute("data-tip");
      tipEl.style.display = "block";
      tipEl.style.left = (e.clientX + 12) + "px";
      tipEl.style.top = (e.clientY + 12) + "px";
    });
    th.addEventListener("mousemove", function(e){
      tipEl.style.left = (e.clientX + 12) + "px";
      tipEl.style.top = (e.clientY + 12) + "px";
    });
    th.addEventListener("mouseleave", function(){ tipEl.style.display = "none"; });
  });
  fetch("/multi_year_flat_base.json?v=" + Date.now(), {cache: "no-store"}).then(function(r){ return r.json(); }).then(function(d){
    rows = Array.isArray(d.setups) ? d.setups : new Array();
    document.getElementById("metaBadge").textContent = (d.updated_ist || "-") + " | " + (d.session_mode || "EOD");
    var s = d.summary || {};
    document.getElementById("kTotal").textContent = s.total || 0;
    document.getElementById("kConf").textContent = s.confirmed || 0;
    document.getElementById("kDev").textContent = s.developing || 0;
    var st = d.study || {};
    document.getElementById("kWin").textContent = st.trades > 0 ? (Number(st.win_rate).toFixed(1) + "%") : "-";
    draw();
  }).catch(function(){
    document.getElementById("tb").innerHTML = L + "tr" + G + L + "td colspan=14" + G + "Unable to load /multi_year_flat_base.json" + L + "/td" + G + L + "/tr" + G;
  });
})();