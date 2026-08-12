#!/usr/bin/env python3
"""
Daily Range Tracker
Clean redesign – sidebar menu + 3-instrument snapshot + table with yellow range bars
"""

import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings("ignore")

st.set_page_config(
    page_title="Daily Range Tracker",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

INSTRUMENTS = {
    "Gold (GC=F)":       "GC=F",
    "Silver (SI=F)":     "SI=F",
    "S&P 500 (^GSPC)":   "^GSPC",
    "Bitcoin (BTC-USD)": "BTC-USD",
    "GBP/USD":           "GBPUSD=X",
    "USD/JPY":           "USDJPY=X",
}

DEFAULT_THREE = ["Gold (GC=F)", "Bitcoin (BTC-USD)", "S&P 500 (^GSPC)"]

# ── CSS ──
st.markdown("""
<style>
    .block-container { padding-top: 1.1rem; padding-bottom: 1.5rem; max-width: 1300px; }
    h1 { font-size: 1.65rem !important; margin-bottom: 0.1rem !important; }
    .subtitle { color: #999; font-size: 0.88rem; margin-bottom: 1.1rem; }
    [data-testid="stMetricValue"] { font-size: 1.25rem !important; }
    [data-testid="stMetricLabel"] { font-size: 0.78rem !important; }
    
    /* Table range bar */
    .range-cell { display: flex; flex-direction: column; gap: 4px; }
    .range-val { font-weight: 600; color: #D4AF37; }
    .bar-bg {
        background: #2a2a35;
        border-radius: 4px;
        height: 7px;
        width: 100%;
        max-width: 140px;
        overflow: hidden;
    }
    .bar-fill {
        height: 100%;
        background: linear-gradient(90deg, #b8962e, #D4AF37);
        border-radius: 4px;
    }
    table.range-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.9rem;
    }
    table.range-table th {
        text-align: left;
        color: #999;
        font-weight: 500;
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        padding: 8px 10px;
        border-bottom: 1px solid #2a2a35;
    }
    table.range-table td {
        padding: 10px;
        border-bottom: 1px solid #1e1e28;
        vertical-align: middle;
    }
    table.range-table tr:last-child td { border-bottom: none; }
</style>
""", unsafe_allow_html=True)

# ── Helpers ──
@st.cache_data(ttl=300)
def fetch_data(ticker: str, days: int) -> pd.DataFrame:
    end = datetime.now()
    start = end - timedelta(days=days + 15)
    df = yf.download(ticker, start=start.strftime("%Y-%m-%d"),
                     end=end.strftime("%Y-%m-%d"), progress=False, auto_adjust=True)
    if df.empty:
        return pd.DataFrame()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.dropna(subset=["High", "Low"])
    df["Range"] = df["High"] - df["Low"]
    df = df.tail(days).copy().reset_index()
    df["Date"] = pd.to_datetime(df["Date"]).dt.strftime("%Y-%m-%d")
    return df

def fmt_price(value: float, ticker: str) -> str:
    """Gold/Silver without decimals, BTC whole, forex more precision."""
    if ticker in ("GC=F", "SI=F"):
        return f"${value:,.0f}"
    if ticker == "BTC-USD":
        return f"${value:,.0f}"
    if ticker == "^GSPC":
        return f"{value:,.1f}"
    if ticker == "GBPUSD=X":
        return f"{value:.5f}"
    if ticker == "USDJPY=X":
        return f"{value:.3f}"
    return f"${value:,.2f}"

def fmt_range(value: float, ticker: str) -> str:
    if ticker in ("GC=F", "SI=F", "BTC-USD"):
        return f"${value:,.0f}"
    if ticker == "^GSPC":
        return f"{value:,.1f}"
    if ticker == "GBPUSD=X":
        return f"{value:.5f}"
    if ticker == "USDJPY=X":
        return f"{value:.3f}"
    return f"${value:,.2f}"

# ── Sidebar ──
with st.sidebar:
    st.header("Settings")
    selected = st.multiselect(
        "Instruments (max 3)",
        options=list(INSTRUMENTS.keys()),
        default=DEFAULT_THREE,
        max_selections=3
    )
    days = st.slider("Lookback days", 15, 60, 25)
    st.markdown("---")
    detail_options = selected if selected else list(INSTRUMENTS.keys())
    detail_name = st.selectbox("Detailed view", options=detail_options, index=0)
    st.markdown("---")
    st.caption("Yahoo Finance · 5 min cache")
    if st.button("Refresh data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# ── Header ──
st.title("📊 Daily Range Tracker")
st.markdown('<p class="subtitle">Multi-instrument · yellow range bars in table</p>', unsafe_allow_html=True)

if not selected:
    st.warning("Select at least one instrument in the sidebar.")
    st.stop()

# ── Fetch ──
data_map = {}
with st.spinner("Loading..."):
    for name in selected:
        t = INSTRUMENTS[name]
        df = fetch_data(t, days)
        if not df.empty:
            data_map[name] = df

if not data_map:
    st.error("No data loaded. Try Refresh.")
    st.stop()

# ── Snapshot cards (native Streamlit – reliable) ──
st.subheader("Today's snapshot")
cols = st.columns(len(data_map))

for col, (name, df) in zip(cols, data_map.items()):
    latest = df.iloc[-1]
    prev_close = float(df.iloc[-2]["Close"]) if len(df) > 1 else float(latest["Close"])
    ticker = INSTRUMENTS[name]
    close = float(latest["Close"])
    high = float(latest["High"])
    low = float(latest["Low"])
    rng = float(latest["Range"])
    change = close - prev_close
    change_pct = (change / prev_close * 100) if prev_close else 0

    with col:
        st.markdown(f"**{name.split(' (')[0]}**")
        st.caption(ticker)
        st.metric(
            "Close",
            fmt_price(close, ticker),
            f"{change:+.0f} ({change_pct:+.2f}%)" if ticker in ("GC=F", "SI=F", "BTC-USD")
            else f"{change:+.4f} ({change_pct:+.2f}%)"
        )
        c1, c2 = st.columns(2)
        c1.metric("High", fmt_price(high, ticker))
        c2.metric("Low", fmt_price(low, ticker))
        st.metric("Range", fmt_range(rng, ticker))
        # yellow bar relative to this instrument's own max
        max_r = float(df["Range"].max()) or 1
        st.progress(min(1.0, rng / max_r), text="")

st.divider()

# ── Detailed view ──
if detail_name not in data_map:
    detail_name = list(data_map.keys())[0]

df = data_map[detail_name]
ticker = INSTRUMENTS[detail_name]
latest = df.iloc[-1]
prev = df.iloc[-2] if len(df) > 1 else latest
ranges = df["Range"].values.astype(float)
max_range = float(ranges.max()) or 1.0

st.subheader(f"Detailed · {detail_name}")

# Percentiles
st.markdown("##### Range percentiles")
percentiles = list(range(10, 100, 10))
perc_values = {p: float(np.percentile(ranges, p)) for p in percentiles}

pcols = st.columns(5)
for i, p in enumerate(percentiles):
    with pcols[i % 5]:
        label = f"P{p}" + (" med" if p == 50 else "")
        st.metric(label, fmt_range(perc_values[p], ticker))

st.caption(f"Median **{fmt_range(perc_values[50], ticker)}**  ·  90th **{fmt_range(perc_values[90], ticker)}** → stronger days above this")

# ── Table with yellow bars (HTML) ──
st.markdown("##### Last days (High / Low / Range)")

# Build HTML table
rows_html = ""
df_sorted = df.sort_values("Date", ascending=False)
for _, row in df_sorted.iterrows():
    high = float(row["High"])
    low = float(row["Low"])
    rng = float(row["Range"])
    pct = min(100.0, (rng / max_range) * 100)
    rows_html += f"""
    <tr>
        <td>{row['Date']}</td>
        <td>{fmt_price(high, ticker)}</td>
        <td>{fmt_price(low, ticker)}</td>
        <td>
            <div class="range-cell">
                <span class="range-val">{fmt_range(rng, ticker)}</span>
                <div class="bar-bg"><div class="bar-fill" style="width:{pct:.1f}%;"></div></div>
            </div>
        </td>
    </tr>
    """

table_html = f"""
<table class="range-table">
    <thead>
        <tr>
            <th>Date</th>
            <th>High</th>
            <th>Low</th>
            <th>Range</th>
        </tr>
    </thead>
    <tbody>
        {rows_html}
    </tbody>
</table>
"""
st.markdown(table_html, unsafe_allow_html=True)

# Stats
st.markdown("##### Range stats")
s1, s2, s3, s4 = st.columns(4)
s1.metric("Min", fmt_range(float(ranges.min()), ticker))
s2.metric("Max", fmt_range(float(ranges.max()), ticker))
s3.metric("Mean", fmt_range(float(ranges.mean()), ticker))
s4.metric("Std Dev", fmt_range(float(ranges.std()), ticker))

st.caption(f"{ticker} · Yahoo Finance · {datetime.now().strftime('%Y-%m-%d %H:%M')} · cache 5 min")
