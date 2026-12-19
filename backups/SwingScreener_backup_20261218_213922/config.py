MIN_CONVICTION_SCORE = 62
MIN_PRICE_INR = 100.0
MIN_TURNOVER_INR = 10e7  # Ã¢â€šÂ¹10 Crore minimum 20d avg daily turnover

# Fundamental Institutional Quality Floors
MIN_MCAP_CR = 3000.0     # Ã¢â€šÂ¹3,000 Cr minimum market cap
MIN_ROE_PCT = 10.0       # Minimum 10% Return on Equity
MAX_DEBT_EQUITY = 150.0  # Max 1.5x Debt-to-Equity (Yahoo reports in %)

# Multi-Horizon Strategy Matrix (Target >= 10% gain)
HORIZONS = {
    "SWING":      {"label": "2Ã¢â‚¬â€œ10 Days", "stop_atr": 1.5, "target_atr": 3.5, "max_hold": 10, "min_rs": 75, "min_target_pct": 10.0},
    "MONTHLY":    {"label": "1 Month",   "stop_atr": 2.0, "target_atr": 4.5, "max_hold": 21, "min_rs": 80, "min_target_pct": 12.0},
    "POSITIONAL": {"label": "3 Months",  "stop_atr": 3.0, "target_atr": 6.5, "max_hold": 63, "min_rs": 85, "min_target_pct": 18.0},
}

# Anti-IP-Block Rate Limiting (Rule 7)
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
