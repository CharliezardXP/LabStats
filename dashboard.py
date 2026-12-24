"""The dashboard. Run with: streamlit run dashboard.py"""
from datetime import datetime, timedelta, timezone

import pandas as pd
import streamlit as st

import db

TZ = "Europe/Amsterdam"

PINK = "#f472b6"
LILAC = "#c084fc"
PEACH = "#fda4af"

st.set_page_config(page_title="Vexa's Lab stats", page_icon="🎀", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Quicksand:wght@500;700&family=Pacifico&display=swap');

html, body, [class*="st-"], p, div, span, label {
    font-family: 'Quicksand', sans-serif;
}
.stApp {
    background: linear-gradient(180deg, #fff0f7 0%, #fdf4ff 50%, #fff5f9 100%);
}
h1 {
    font-family: 'Pacifico', cursive !important;
    color: #ec4899 !important;
    text-align: center;
    font-weight: 400 !important;
}
.subtitle {
    text-align: center;
    color: #b06a92;
    margin-top: -0.8rem;
    margin-bottom: 1.5rem;
}
h3 {
    color: #db2777 !important;
    font-weight: 700 !important;
}
/* the number cards */
[data-testid="stMetric"] {
    background: white;
    border: 2px solid #fbcfe8;
    border-radius: 24px;
    padding: 1rem 1.2rem;
    box-shadow: 0 6px 18px rgba(236, 72, 153, 0.12);
    text-align: center;
}
[data-testid="stMetricLabel"] > div {
    justify-content: center;
}
[data-testid="stMetricValue"] {
    color: #ec4899;
    font-weight: 700;
}
/* the white cards around charts */
[class*="st-key-card"] {
    background: white;
    border: 2px solid #fbcfe8 !important;
    border-radius: 24px !important;
    box-shadow: 0 6px 18px rgba(236, 72, 153, 0.10);
}
.footer {
    text-align: center;
    color: #d48bb3;
    margin-top: 2rem;
}
</style>
""", unsafe_allow_html=True)

st.title("Vexa's Lab")
st.markdown('<p class="subtitle">✨ server stats, but make it cute ✨</p>', unsafe_allow_html=True)

conn = db.connect()


def load(table):
    df = pd.read_sql(f"SELECT * FROM {table}", conn)
    if not df.empty:
        df["ts"] = pd.to_datetime(df["ts"], utc=True, format="ISO8601").dt.tz_convert(TZ)
    return df


events = load("member_events")
counts = load("member_counts")
messages = load("messages")

# --- Is the bot online? ------------------------------------------------------
# This part checks again every 15 seconds by itself, no page refresh needed.
@st.fragment(run_every=15)
def bot_status():
    status_conn = db.connect()
    last_seen = db.get_state(status_conn, "last_seen")
    status = db.get_state(status_conn, "status")
    status_conn.close()
    if not last_seen:
        return
    seen = pd.Timestamp(last_seen).tz_convert(TZ)
    seconds_ago = (pd.Timestamp.now(tz=TZ) - seen).total_seconds()
    # Online only if the bot says so AND checked in recently.
    # (If the window was closed hard, the bot can't say goodbye, so the time check catches that.)
    if status == "online" and seconds_ago < 90:
        st.markdown('<p class="subtitle">🟢 Lab Stats is online</p>', unsafe_allow_html=True)
    else:
        st.markdown(
            f'<p class="subtitle">😴 Lab Stats is offline since {seen:%d %b %H:%M}. '
            "It will catch up on missed messages when you start it again.</p>",
            unsafe_allow_html=True,
        )


bot_status()

if events.empty and counts.empty and messages.empty:
    st.info("🌸 No data yet. Start the bot, or run `python fake_data.py` to test the dashboard.")
    st.stop()

# --- Top numbers -----------------------------------------------------------
week_ago = pd.Timestamp(datetime.now(timezone.utc) - timedelta(days=7)).tz_convert(TZ)
recent = events[events["ts"] >= week_ago] if not events.empty else events

col1, col2, col3, col4 = st.columns(4)
col1.metric("💖 Members", int(counts.iloc[-1]["count"]) if not counts.empty else "?")
col2.metric("🌷 Joined (7 days)", int((recent["event"] == "join").sum()) if not recent.empty else 0)
col3.metric("🥀 Left (7 days)", int((recent["event"] == "leave").sum()) if not recent.empty else 0)
col4.metric(
    "💌 Messages (7 days)",
    int((messages["ts"] >= week_ago).sum()) if not messages.empty else 0,
)

# --- Members over time -----------------------------------------------------
st.subheader("🎀 Members over time")
if counts.empty:
    st.caption("The bot saves the member count every hour. Check back later.")
else:
    with st.container(border=True, key="card_members"):
        st.area_chart(counts.set_index("ts")["count"], color=PINK)

# --- Joins vs leaves per day -----------------------------------------------
st.subheader("🌷 Joins vs. leaves per day")
if events.empty:
    st.caption("Nobody has joined or left yet.")
else:
    per_day = (
        events.assign(day=events["ts"].dt.date)
        .pivot_table(index="day", columns="event", values="id", aggfunc="count", fill_value=0)
        .reindex(columns=["join", "leave"], fill_value=0)
    )
    with st.container(border=True, key="card_joins"):
        st.bar_chart(per_day, color=[PINK, LILAC], stack=False)

# --- Messages ----------------------------------------------------------------
left, right = st.columns(2)

with left:
    st.subheader("💬 Messages per channel")
    if messages.empty:
        st.caption("No messages yet.")
    else:
        with st.container(border=True, key="card_channels"):
            st.bar_chart(messages["channel"].value_counts(), horizontal=True, color=LILAC)

with right:
    st.subheader("🌙 Busiest hour of the day")
    if messages.empty:
        st.caption("No messages yet.")
    else:
        hours = messages["ts"].dt.hour.value_counts().reindex(range(24), fill_value=0)
        hours.index = [f"{h:02d}:00" for h in hours.index]
        with st.container(border=True, key="card_hours"):
            st.bar_chart(hours, color=PEACH)

# --- Latest joins and leaves -------------------------------------------------
st.subheader("🐱 Latest joins and leaves")
if not events.empty:
    latest = events.sort_values("ts", ascending=False).head(10).copy()
    latest["when"] = latest["ts"].dt.strftime("%d %b %H:%M")
    latest["event"] = latest["event"].map({"join": "🌷 joined", "leave": "🥀 left"})
    with st.container(border=True, key="card_latest"):
        st.dataframe(latest[["when", "username", "event"]], hide_index=True, width="stretch")

st.markdown('<p class="footer">made with 💕 by Vexa</p>', unsafe_allow_html=True)
