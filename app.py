"""Zippto Night Owl — Streamlit dashboard (M5).
Data: data/cleaned_orders_since_launch.csv — cleaned delivered orders
since launch (28 Sep 2026), produced by the pipeline in analysis.py /
findings definitions: night 00:00-04:00 IST, duplicates/test removed,
city spellings fixed, legacy_pos UTC converted to IST, refund margin
adjustment (0.22 x refund GMV) attributed to the original order.
Margin/order here = contribution before night store cost, except the
headline night figure which also allocates the fixed night store cost
(Rs2,300 x 16 stores x 56 nights = Rs20,60,800 over 29,343 night orders
= Rs70.23/order) when the slice is night-only. The toggle makes this explicit.
"""
from pathlib import Path
import pandas as pd
import streamlit as st

BASE = Path(__file__).resolve().parent
STORE_COST_TOTAL = 2_060_800      # Rs2,300 x 16 night stores x 56 nights
NIGHT_ORDERS_TOTAL = 29_343
STORE_COST_PER_NIGHT_ORDER = STORE_COST_TOTAL / NIGHT_ORDERS_TOTAL  # 70.23

st.set_page_config(page_title="Zippto Night Owl", layout="wide")


@st.cache_data
def load() -> pd.DataFrame:
    parts = [pd.read_csv(BASE / "data" / f"cleaned_part{i}.csv") for i in range(1, 5)]
    return pd.concat(parts, ignore_index=True)


df = load()

st.title("Zippto Night Owl — are late-night orders making or losing money?")
st.caption("Cleaned delivered orders since launch (28 Sep 2026, 8 weeks). "
           "Night = 00:00–04:00 IST. Headline: night margin −₹24.36/order after "
           "night store cost vs day +₹94.88/order.")

# ---------------- filters ----------------
with st.sidebar:
    st.header("Filters")
    cities = st.multiselect("City", sorted(df.city.unique()),
                            default=sorted(df.city.unique()))
    bands = st.multiselect("Hour band (IST)",
                           ["00-04 night", "04-08", "08-12", "12-16", "16-20", "20-24"],
                           default=["00-04 night", "04-08", "08-12", "12-16", "16-20", "20-24"])
    weeks = st.slider("Week since launch", 1, 8, (1, 8))
    groups = st.multiselect("Experiment group",
                            ["free_delivery", "control"],
                            default=["free_delivery", "control"],
                            help="Night orders only were experiment-assigned; "
                                 "day orders belong to the same assigned users.")
    allocate_store = st.toggle("Allocate night store cost (₹70.23/night order)",
                               value=True)

f = df[df.city.isin(cities) & df.hour_band.isin(bands)
       & df.week.between(weeks[0], weeks[1])
       & df.experiment_group.isin(groups)].copy()
if f.empty:
    st.warning("No orders match these filters.")
    st.stop()

# margin per order, optionally allocating fixed night store cost to night orders
f["margin"] = f["contribution"]
if allocate_store:
    f.loc[f.night, "margin"] -= STORE_COST_PER_NIGHT_ORDER

# ---------------- KPIs ----------------
orders = len(f)
gmv = f.gmv.sum()
aov = f.gmv.mean()
margin_order = f.margin.mean()
cust = f.groupby("customer_id").size()
repeat_rate = 100 * (cust >= 2).mean()
on_time = 100 * f.on_time.mean()

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Orders", f"{orders:,}")
c2.metric("GMV", f"₹{gmv:,.0f}")
c3.metric("AOV", f"₹{aov:,.2f}")
c4.metric("Margin / order", f"₹{margin_order:,.2f}")
c5.metric("Repeat rate", f"{repeat_rate:.2f}%")
c6.metric("On-time %", f"{on_time:.2f}%")
st.caption("Repeat rate = share of customers in the filtered slice with ≥2 orders "
           "in that slice. Margin includes refund adjustment"
           + (" and night store-cost allocation." if allocate_store
              else ", before night store cost."))

# ---------------- drill-downs ----------------
def agg(frame, by):
    g = frame.groupby(by).agg(orders=("order_id", "count"), gmv=("gmv", "sum"),
                              aov=("gmv", "mean"), margin_per_order=("margin", "mean"),
                              on_time_pct=("on_time", lambda s: 100 * s.mean()))
    return g.reset_index()


left, right = st.columns(2)
with left:
    st.subheader("Margin / order by hour band")
    hb = agg(f, "hour_band").set_index("hour_band").reindex(
        ["00-04 night", "04-08", "08-12", "12-16", "16-20", "20-24"]).dropna(how="all")
    st.bar_chart(hb["margin_per_order"])
    st.subheader("Orders by week")
    st.line_chart(agg(f, "week").set_index("week")["orders"])
with right:
    st.subheader("Margin / order by city × night/day")
    f["period"] = f.night.map({True: "night", False: "day"})
    cp = f.groupby(["city", "period"])["margin"].mean().unstack()
    st.bar_chart(cp)
    st.subheader("Experiment: night orders by week and group")
    nf = f[f.night]
    if not nf.empty:
        ew = nf.groupby(["week", "experiment_group"]).size().unstack(fill_value=0)
        st.line_chart(ew)
        st.caption("Free-delivery lift decays from +36.6% (week 1) to −0.03% (week 8) "
                   "— novelty effect. See report M4.")

st.subheader("Drill-down table")
dim = st.selectbox("Break down by", ["city", "hour_band", "week", "experiment_group", "hour"])
table = agg(f, dim)
st.dataframe(table.style.format({"gmv": "₹{:,.0f}", "aov": "₹{:,.2f}",
                                 "margin_per_order": "₹{:,.2f}",
                                 "on_time_pct": "{:.2f}%"}),
             use_container_width=True)

st.subheader("Key findings")
st.markdown(
    "- Night orders are **+₹45.87/order before** fixed night store cost and "
    "**−₹24.36/order after** it (₹70.23/order at 524 orders/night; break-even "
    "≈803/night).\n"
    "- Bengaluru night is near break-even (−₹4.69); Hyderabad (−₹54.67) and "
    "Gurugram (−₹53.49) carry the same 4 night stores on half the volume.\n"
    "- Free delivery: +14.85% night orders/user overall but no conversion or "
    "AOV effect, −₹12.73 margin/assigned user, and the lift decays to ~0 by week 8.\n"
    "- Night repeat rate 85.72%, on-time 80.31% at night vs 66.58% by day.")
