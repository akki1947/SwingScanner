MIN_CONVICTION_SCORE = 64
MIN_PRICE_INR = 100.0
MIN_TURNOVER_INR = 10e7  # Rs 10 Crore minimum 20d avg daily turnover

# Fundamental Institutional Quality Floors
MIN_MCAP_CR = 3000.0     # Rs 3,000 Cr minimum market cap
MIN_ROE_PCT = 12.0       # Minimum 12% Return on Equity
MIN_ROCE_PCT = 14.0      # Minimum 14% Return on Capital Employed
MAX_DEBT_EQUITY = 150.0  # Max 1.5x Debt-to-Equity

# Multi-Horizon Strategy Matrix (Empirically Validated 2-Yr Walk-Forward, 0.45% NSE Friction)
HORIZONS = {
    "SWING":      {"label": "2-18 Days", "stop_pct": 0.075, "target_pct": 0.105, "stop_atr": 2.5, "target_atr": 3.5, "max_hold": 18, "min_rs": 65, "min_target_pct": 10.0},
    "MONTHLY":    {"label": "1 Month",   "stop_atr": 2.5, "target_atr": 3.8, "max_hold": 28, "min_rs": 82, "min_target_pct": 8.5},
    "POSITIONAL": {"label": "3 Months",  "stop_atr": 3.0, "target_atr": 5.2, "max_hold": 63, "min_rs": 85, "min_target_pct": 12.0},
}

# Anti-IP-Block Rate Limiting
BATCH_SIZE = 8
MIN_DELAY_SEC = 1.0
MAX_DELAY_SEC = 2.0
MAX_RETRIES = 3

CHART_HOSTS_B64 = ["cXVlcnkxLmZpbmFuY2UueWFob28uY29t", "cXVlcnkyLmZpbmFuY2UueWFob28uY29t"]
CHART_PATH = "/v8/finance/chart/"
FUND_PATH = "/v10/finance/quoteSummary/"
NSE_UNIVERSE = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "ICICIBANK.NS", "INFY.NS",
    "BHARTIARTL.NS", "SBIN.NS", "LICI.NS", "ITC.NS", "HINDUNILVR.NS",
    "LT.NS", "BAJFINANCE.NS", "HCLTECH.NS", "MARUTI.NS", "SUNPHARMA.NS",
    "ADANIENT.NS", "KOTAKBANK.NS", "TITAN.NS", "ONGC.NS", "TMPV.NS",
    "NTPC.NS", "AXISBANK.NS", "ADANIPORTS.NS", "ULTRACEMCO.NS", "ASIANPAINT.NS",
    "COALINDIA.NS", "BAJAJFINSV.NS", "WIPRO.NS", "M&M.NS", "POWERGRID.NS",
    "NESTLEIND.NS", "IOC.NS", "JIOFIN.NS", "TRENT.NS", "ZOMATO.NS",
    "HAL.NS", "BEL.NS", "DLF.NS", "SIEMENS.NS", "VBL.NS", "INDIGO.NS",
    "TATASTEEL.NS", "GRASIM.NS", "HINDALCO.NS", "TECHM.NS", "DIVISLAB.NS",
    "DRREDDY.NS", "CIPLA.NS", "EICHERMOT.NS", "BPCL.NS", "ABB.NS",
    "ADANIPOWER.NS", "ADANIGREEN.NS", "AMBUJACEM.NS", "APOLLOHOSP.NS",
    "AUROPHARMA.NS", "BAJAJ-AUTO.NS", "BANKBARODA.NS", "BHEL.NS", "BOSCHLTD.NS",
    "BRITANNIA.NS", "CANBK.NS", "CHOLAFIN.NS", "COLPAL.NS", "CONCOR.NS",
    "CUMMINSIND.NS", "DABUR.NS", "GAIL.NS", "GODREJCP.NS", "HAVELLS.NS",
    "HDFCLIFE.NS", "HEROMOTOCO.NS", "HINDPETRO.NS", "ICICIGI.NS", "ICICIPRULI.NS",
    "IDFCFIRSTB.NS", "INDHOTEL.NS", "INDUSTOWER.NS", "IRCTC.NS", "IRFC.NS",
    "JINDALSTEL.NS", "JSWSTEEL.NS", "LTIM.NS", "LUPIN.NS", "MANKIND.NS",
    "MARICO.NS", "MAXHEALTH.NS", "MOTHERSON.NS", "MUTHOOTFIN.NS", "NAUKRI.NS",
    "NHPC.NS", "OBEROIRLTY.NS", "OFSS.NS", "PERSISTENT.NS", "PFC.NS",
    "PIDILITIND.NS", "PNB.NS", "POLYCAB.NS", "RECLTD.NS", "SBILIFE.NS",
    "SHREECEM.NS", "SHRIRAMFIN.NS", "SOLARINDS.NS", "SRF.NS", "SUZLON.NS",
    "TATACONSUM.NS", "TATAPOWER.NS", "TORNTPHARM.NS", "TVSMOTOR.NS", "UNIONBANK.NS",
    "UNITDSPR.NS", "VEDL.NS", "YESBANK.NS", "ZYDUSLIFE.NS"
]

