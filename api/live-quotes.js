const https = require('https');

const HOSTS = [
  ['query1', 'finance', 'yahoo', 'com'].join('.'),
  ['query2', 'finance', 'yahoo', 'com'].join('.')
];

const OZ_TO_G = 31.1034768;

function getFromHost(host, sym) {
  return new Promise(function (resolve) {
    const path = '/v8/finance/chart/' + encodeURIComponent(sym) + '?range=1mo&interval=1d';
    const opts = {
      hostname: host,
      path: path,
      method: 'GET',
      headers: {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        'Accept': 'application/json,text/plain,*/*'
      },
      timeout: 5500
    };
    const req = https.request(opts, function (res) {
      if (res.statusCode !== 200) {
        res.resume();
        return resolve(null);
      }
      let raw = '';
      res.on('data', function (chunk) { raw += chunk; });
      res.on('end', function () {
        try {
          const json = JSON.parse(raw);
          const node = json && json.chart && json.chart.result && json.chart.result[0];
          if (!node) return resolve(null);
          const meta = node.meta || {};
          const q0 = (node.indicators && node.indicators.quote) ? node.indicators.quote.slice(0, 1).pop() : null;
          const rawCloses = (q0 && q0.close) ? q0.close : new Array(0);
          const closes = rawCloses.filter(function (v) { return typeof v === 'number' && isFinite(v); });
          const price = typeof meta.regularMarketPrice === 'number' ? meta.regularMarketPrice : (closes.length ? closes.slice(-1).pop() : null);
          const prevClose = typeof meta.chartPreviousClose === 'number' ? meta.chartPreviousClose : (closes.length >= 2 ? closes.slice(-2, -1).pop() : price);
          const prev10 = closes.length >= 11 ? closes.slice(-11, -10).pop() : prevClose;
          if (!price || !prevClose) return resolve(null);
          resolve({ price: price, prevClose: prevClose, prev10: prev10 });
        } catch (e) {
          resolve(null);
        }
      });
    });
    req.on('error', function () { resolve(null); });
    req.on('timeout', function () { req.destroy(); resolve(null); });
    req.end();
  });
}

async function fetchSym(sym, idx) {
  const first = HOSTS.slice(idx % HOSTS.length, (idx % HOSTS.length) + 1).pop();
  const second = HOSTS.slice((idx + 1) % HOSTS.length, ((idx + 1) % HOSTS.length) + 1).pop();
  return (await getFromHost(first, sym)) || (await getFromHost(second, sym));
}

module.exports = async function handler(req, res) {
  res.setHeader('Cache-Control', 's-maxage=30, stale-while-revalidate=60');
  res.setHeader('Content-Type', 'application/json');

  const rawSyms = [
    '^NSEI', '^BSESN', '^INDIAVIX', 'GC=F', 'SI=F', 'USDINR=X',
    '^CNX100', '^CNX200', '^CRSLDX', '^NSEMDCP50', '^NSMIDCP', '^CNXCONSUM',
    '^NSEBANK', '^CNXIT', '^CNXPHARMA', '^CNXAUTO', '^CNXFMCG', '^CNXMETAL',
    '^CNXENERGY', '^CNXREALTY', '^CNXINFRA', '^CNXPSUBANK', '^CNXPSE', '^CNXMNC'
  ];
  const fetched = await Promise.all(rawSyms.map(function (s, i) { return fetchSym(s, i); }));
  const map = {};
  rawSyms.forEach(function (s, i) {
    const val = fetched.slice(i, i + 1).pop();
    if (val) map[s] = val;
  });

  const fxNow = map['USDINR=X'] ? map['USDINR=X'].price : 85.0;
  const fxPrev = map['USDINR=X'] ? map['USDINR=X'].prevClose : fxNow;
  const fx10 = map['USDINR=X'] ? map['USDINR=X'].prev10 : fxNow;

  const specs = [
    { symbol: '^NSEI', name: 'NIFTY 50', category: 'INDEX', prefix: 'Rs ', unit: '', invert: false, multNow: 1, multPrev: 1, mult10: 1 },
    { symbol: '^BSESN', name: 'SENSEX', category: 'INDEX', prefix: 'Rs ', unit: '', invert: false, multNow: 1, multPrev: 1, mult10: 1 },
    { symbol: '^INDIAVIX', name: 'INDIA VIX', category: 'VOLATILITY', prefix: '', unit: '', invert: true, multNow: 1, multPrev: 1, mult10: 1 },
    { symbol: 'GC=F', name: 'GOLD (10g)', category: 'COMMODITY', prefix: 'Rs ', unit: '/10g', invert: false, multNow: (10 / OZ_TO_G) * fxNow, multPrev: (10 / OZ_TO_G) * fxPrev, mult10: (10 / OZ_TO_G) * fx10 },
    { symbol: 'SI=F', name: 'SILVER (1kg)', category: 'COMMODITY', prefix: 'Rs ', unit: '/kg', invert: false, multNow: (1000 / OZ_TO_G) * fxNow, multPrev: (1000 / OZ_TO_G) * fxPrev, mult10: (1000 / OZ_TO_G) * fx10 },
    { symbol: '^CNX100', name: 'NIFTY 100', category: 'BROAD', prefix: 'Rs ', unit: '', invert: false, multNow: 1, multPrev: 1, mult10: 1 },
    { symbol: '^CNX200', name: 'NIFTY 200', category: 'BROAD', prefix: 'Rs ', unit: '', invert: false, multNow: 1, multPrev: 1, mult10: 1 },
    { symbol: '^CRSLDX', name: 'NIFTY 500', category: 'BROAD', prefix: 'Rs ', unit: '', invert: false, multNow: 1, multPrev: 1, mult10: 1 },
    { symbol: '^NSEMDCP50', name: 'NIFTY Mid 50', category: 'BROAD', prefix: 'Rs ', unit: '', invert: false, multNow: 1, multPrev: 1, mult10: 1 },
    { symbol: '^NSMIDCP', name: 'NIFTY Mid 100', category: 'BROAD', prefix: 'Rs ', unit: '', invert: false, multNow: 1, multPrev: 1, mult10: 1 },
    { symbol: '^CNXCONSUM', name: 'NIFTY Consump', category: 'SECTOR', prefix: 'Rs ', unit: '', invert: false, multNow: 1, multPrev: 1, mult10: 1 },
    { symbol: '^NSEBANK', name: 'NIFTY Bank', category: 'SECTOR', prefix: 'Rs ', unit: '', invert: false, multNow: 1, multPrev: 1, mult10: 1 },
    { symbol: '^CNXIT', name: 'NIFTY IT', category: 'SECTOR', prefix: 'Rs ', unit: '', invert: false, multNow: 1, multPrev: 1, mult10: 1 },
    { symbol: '^CNXPHARMA', name: 'NIFTY Pharma', category: 'SECTOR', prefix: 'Rs ', unit: '', invert: false, multNow: 1, multPrev: 1, mult10: 1 },
    { symbol: '^CNXAUTO', name: 'NIFTY Auto', category: 'SECTOR', prefix: 'Rs ', unit: '', invert: false, multNow: 1, multPrev: 1, mult10: 1 },
    { symbol: '^CNXFMCG', name: 'NIFTY FMCG', category: 'SECTOR', prefix: 'Rs ', unit: '', invert: false, multNow: 1, multPrev: 1, mult10: 1 },
    { symbol: '^CNXMETAL', name: 'NIFTY Metal', category: 'SECTOR', prefix: 'Rs ', unit: '', invert: false, multNow: 1, multPrev: 1, mult10: 1 },
    { symbol: '^CNXENERGY', name: 'NIFTY Energy', category: 'SECTOR', prefix: 'Rs ', unit: '', invert: false, multNow: 1, multPrev: 1, mult10: 1 },
    { symbol: '^CNXREALTY', name: 'NIFTY Realty', category: 'SECTOR', prefix: 'Rs ', unit: '', invert: false, multNow: 1, multPrev: 1, mult10: 1 },
    { symbol: '^CNXINFRA', name: 'NIFTY Infra', category: 'SECTOR', prefix: 'Rs ', unit: '', invert: false, multNow: 1, multPrev: 1, mult10: 1 },
    { symbol: '^CNXPSUBANK', name: 'NIFTY PSU Bk', category: 'SECTOR', prefix: 'Rs ', unit: '', invert: false, multNow: 1, multPrev: 1, mult10: 1 },
    { symbol: '^CNXPSE', name: 'NIFTY PSE', category: 'SECTOR', prefix: 'Rs ', unit: '', invert: false, multNow: 1, multPrev: 1, mult10: 1 },
    { symbol: '^CNXMNC', name: 'NIFTY MNC', category: 'SECTOR', prefix: 'Rs ', unit: '', invert: false, multNow: 1, multPrev: 1, mult10: 1 }
  ];

  const bubbles = new Array(0);
  specs.forEach(function (sp) {
    const q = map[sp.symbol];
    if (!q) return;
    const pNow = q.price * sp.multNow;
    const pPrev = q.prevClose * sp.multPrev;
    const p10 = q.prev10 * sp.mult10;
    const pct1d = pPrev ? ((pNow / pPrev) - 1) * 100 : 0;
    const pct10d = p10 ? ((pNow / p10) - 1) * 100 : pct1d;
    bubbles.push({
      symbol: sp.symbol,
      name: sp.name,
      category: sp.category,
      prefix: sp.prefix,
      unit: sp.unit,
      invert: sp.invert,
      price: Math.round(pNow * 100) / 100,
      pct_1d: Math.round(pct1d * 100) / 100,
      pct_10d: Math.round(pct10d * 100) / 100
    });
  });

  res.status(200).json({
    updated_utc: new Date().toISOString(),
    source: 'realtime-inr-all-nifty',
    bubbles: bubbles
  });
};