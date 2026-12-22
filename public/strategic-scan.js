(function(){
  fetch("/multi_year_flat_base.json?v=" + Date.now(), {cache: "no-store"}).then(function(r){ return r.json(); }).then(function(d){
    var n = Array.isArray(d.setups) ? d.setups.length : 0;
    document.getElementById("cntMyFb").textContent = "Open Screener (" + n + " active setups)";
    var st = d.study || {};
    if(st.trades > 0){
      document.getElementById("wfMyFb").textContent = "WF: " + Number(st.win_rate).toFixed(1) + "% Win | +" + Number(st.avg_return_pct).toFixed(2) + "% | PF " + Number(st.profit_factor).toFixed(2);
    }
  }).catch(function(){});
})();