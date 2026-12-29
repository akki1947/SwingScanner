(function(){
  var oldH=document.getElementById('ssHdr');if(oldH)oldH.remove();
  var oldF=document.getElementById('ssFootRet');if(oldF)oldF.remove();
  var L=String.fromCharCode(60),G=String.fromCharCode(62);
  var p=(location.pathname||'').toLowerCase();
  if(p.length>1&&p.slice(-1)==='/')p=p.slice(0,-1);
  if(p&&p.slice(-5)!=='.html'&&p!=='/')p=p+'.html';
  var groups={
    home:{root:'/home.html',rootLabel:'Home',items:[['Home','/home.html'],['Market Breadth','/market-breadth.html'],['Swing Trade','/screener.html'],['Candle Pattern','/momentum.html'],['Chart Pattern','/chart-patterns.html'],['Strategic Scan','/strategic-scan.html'],['IPO','/ipo.html'],['Disclaimer','/disclaimer.html']]},
    pat:{root:'/chart-patterns.html',rootLabel:'Chart Pattern',items:[['Home','/home.html'],['Chart Pattern','/chart-patterns.html']]},
    swing:{root:'/screener.html',rootLabel:'Swing Trade',items:[['Home','/home.html'],['Swing Trade','/screener.html'],['Pullback(SMA50)','/golden-cross-swing.html'],['Near Golden Cross','/fresh-golden-cross.html'],['Past Results','/tracker.html']]},
    mom:{root:'/momentum.html',rootLabel:'Candle Pattern',items:[['Home','/home.html'],['Market Breadth','/market-breadth.html'],['Swing Trade','/screener.html'],['Candle Pattern','/momentum.html'],['Chart Pattern','/chart-patterns.html'],['Strategic Scan','/strategic-scan.html'],['IPO','/ipo.html'],['Disclaimer','/disclaimer.html']]},
    strat:{root:'/strategic-scan.html',rootLabel:'Strategic Scan',items:[['Home','/home.html'],['Strategic Scan','/strategic-scan.html']]},
    ipo:{root:'/ipo.html',rootLabel:'IPO',items:[['Home','/home.html'],['IPO','/ipo.html']]},
    brd:{root:'/market-breadth.html',rootLabel:'Market Breadth',items:[['Home','/home.html'],['Market Breadth','/market-breadth.html'],['Sector Pulse','/sector-pulse.html'],['Indices Pulse','/indices-pulse.html'],['Industries Pulse','/industry-pulse.html'],['Sector Trajectory','/sector-race.html']]}
  };
  var byPage={'/home.html':'home','/disclaimer.html':'home','/index.html':'home','/welcome.html':'home','/landing.html':'home','/strategic-scan.html':'strat','/ipo.html':'ipo','/ipo-base.html':'ipo','/multi-year-flat-base.html':'strat','/multi-year-asc-base.html':'strat','/decade-cup-handle.html':'strat','/chart-patterns.html':'pat','/darvas-box.html':'pat','/flat-base.html':'pat','/ascending-triangle.html':'pat','/multiple-bottom.html':'pat','/multiple-top.html':'pat','/ascending-channel.html':'pat','/descending-channel.html':'pat','/horizontal-channel.html':'pat','/symmetrical-triangle.html':'pat','/descending-triangle.html':'pat','/pattern-tracker.html':'pat','/swing-watchlist.html':'swing','/momentum.html':'mom','/confluence-screener.html':'mom','/tweezer-bottom.html':'mom','/vcp-screener.html':'mom','/ichimoku-kumo-breakout.html':'mom','/ichimoku-tk-cross.html':'mom','/ichimoku-kijun-bounce.html':'mom','/smc-ema-9-21.html':'mom','/screener.html':'swing','/golden-cross-swing.html':'swing','/fresh-golden-cross.html':'swing','/tracker.html':'swing','/market-breadth.html':'brd','/sector-pulse.html':'brd','/indices-pulse.html':'brd','/industry-pulse.html':'brd','/sector-race.html':'brd','/breadth.html':'brd','/breadth-tracker.html':'brd','/sector-lab.html':'brd'};
  var grp=groups[byPage[p]||'home'];
  var vis=(p==='/market-breadth.html')?[['Home','/home.html'],['Market Breadth','/market-breadth.html']]:(p==='/chart-patterns.html')?[['Home','/home.html'],['Chart Pattern','/chart-patterns.html']]:(p==='/strategic-scan.html')?[['Home','/home.html'],['Strategic Scan','/strategic-scan.html']]:grp.items;
  var links=vis.map(function(it){var cls=p===it[1]?' class="on"':'';return L+'a href="'+it[1]+'"'+cls+G+it[0]+L+'/a'+G;}).join('');
  var hdr=document.createElement('header');hdr.id='ssHdr';
  hdr.innerHTML=L+'div id="ssHdrIn"'+G+L+'a id="ssBrand" href="/index.html"'+G+'Stock Scanner'+L+'/a'+G+L+'div id="ssCats"'+G+links+L+'/div'+G+L+'/div'+G;
  document.body.insertBefore(hdr,document.body.firstChild);
  var foot=document.createElement('div');foot.id='ssFootRet';foot.style.gap='10px';foot.style.flexWrap='wrap';
  var fHtml='';
  if(p!=='/home.html'){
    var isRoot=(p===grp.root);
    var retHref=isRoot?'/home.html':grp.root;
    var retText=isRoot?'Back To Home':'Return to '+grp.rootLabel;
    fHtml+=L+'a href="'+retHref+'"'+G+retText+L+'/a'+G;
  }
  if(p!=='/disclaimer.html'){
    fHtml+=L+'a href="/disclaimer.html"'+G+'Disclaimer'+L+'/a'+G;
  }
  var isScanner=(grp===groups.pat||grp===groups.swing||grp===groups.mom||grp===groups.strat)&&p!=='/chart-patterns.html'&&p!=='/momentum.html'&&p!=='/strategic-scan.html';
  if(isScanner){
    var oldLeg=document.getElementById('ssExitLegend');if(oldLeg)oldLeg.remove();
    var leg=document.createElement('div');leg.id='ssExitLegend';
    leg.style.cssText='max-width:1360px;margin:18px auto 6px;padding:12px 16px;border-radius:10px;border:1px solid rgba(148,163,184,0.22);background:rgba(15,23,42,0.55);color:#cbd5e1;font-size:12px;line-height:1.55;';
    leg.innerHTML=
      L+'div style="font-weight:700;color:#f8fafc;margin-bottom:6px;letter-spacing:0.03em;text-transform:uppercase;font-size:11px;"'+G+'Trade Status &amp; Exit Legend'+L+'/div'+G+
      L+'div style="display:flex;flex-wrap:wrap;gap:10px 18px;"'+G+
      L+'span'+G+L+'strong style="color:#38bdf8;"'+G+'OPEN'+L+'/strong'+G+': Active setup awaiting target, stop, or max hold window.'+L+'/span'+G+
      L+'span'+G+L+'strong style="color:#4ade80;"'+G+'TARGET'+L+'/strong'+G+': Full measured-move profit target reached intraday.'+L+'/span'+G+
      L+'span'+G+L+'strong style="color:#34d399;"'+G+'BE_TRAIL'+L+'/strong'+G+': Partial profit locked at +4.5%/+5.0%, stop trailed to breakeven (+0.6% incl. costs), second half closed at breakeven.'+L+'/span'+G+
      L+'span'+G+L+'strong style="color:#f87171;"'+G+'STOP'+L+'/strong'+G+': Initial structural stop-loss hit before partial lock.'+L+'/span'+G+
      L+'span'+G+L+'strong style="color:#fbbf24;"'+G+'TIME_EXIT'+L+'/strong'+G+': Closed at market close after max swing holding period (22-30 days).'+L+'/span'+G+
      L+'/div'+G;
    document.body.appendChild(leg);
  }
  foot.innerHTML=fHtml;
  document.body.appendChild(foot);
})();