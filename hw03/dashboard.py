import sqlite3

import altair as alt
import pandas as pd
import streamlit as st
from dotenv import dotenv_values

st.set_page_config(page_title="Землетрясения", layout="wide")

periods = {"Весь месяц": (1, 31), "1-15 января": (1, 15), "16-31 января": (16, 31)}
title, filters = st.columns([3, 2], vertical_alignment="center")
title.title("Землетрясения в мире")
title.caption("USGS | Январь 2024 | Время по UTC | Магнитуда от 5")
period = filters.radio("Период", list(periods), horizontal=True)
start, end = periods[period]

db = sqlite3.connect(dotenv_values(".env")["DB_PATH"])
data = pd.read_sql(
    "SELECT * FROM daily_quakes WHERE day BETWEEN ? AND ? ORDER BY day, mag_group",
    db, params=(f"2024-01-{start:02}", f"2024-01-{end:02}")
)
db.close()

if data.empty:
    st.info("За этот период нет событий")
    st.stop()

count, peak, depth = st.columns(3)
count.metric("Всего событий", data.events.sum(), border=True)
peak.metric("Максимальная магнитуда", data.max_mag.max(), border=True)
avg_depth = data.depth_sum.sum() / data.events.sum()
depth.metric("Средняя глубина, км", f"{avg_depth:.1f}", border=True)

st.subheader("События по дням")
data["День"] = pd.to_datetime(data.day).dt.day
data["Магнитуда"] = data.mag_group.map(lambda m: f"{m} ≤ M < {m + 1}")
days = list(range(start, end + 1))
chart = alt.Chart(data).encode(
    x=alt.X("День:O", title="День января", scale=alt.Scale(domain=days), axis=alt.Axis(labelAngle=0))
)
bars = chart.mark_bar().encode(
    y=alt.Y("events:Q", title="Событий, шт.", axis=alt.Axis(tickMinStep=1)),
    color=alt.Color("Магнитуда:N", legend=alt.Legend(orient="top"),
                    scale=alt.Scale(range=["#12887C", "#344C87", "#EF9445"])),
    order="mag_group:Q",
    tooltip=["День", "Магнитуда", alt.Tooltip("events", title="Событий")]
)
totals = data.groupby("День").events.sum().reindex(days, fill_value=0).reset_index()
labels = alt.Chart(totals).mark_text(dy=-10, fontSize=13).encode(
    x="День:O", y="events:Q", text="events:Q"
)
st.altair_chart((bars + labels).properties(height=300), width="stretch")

st.subheader("Сравнение по магнитуде")
groups = data.groupby("Магнитуда")
table = pd.DataFrame()
table["Событий, шт."] = groups.events.sum()
table["Максимум M"] = groups.max_mag.max()
table["Средняя глубина, км"] = (groups.depth_sum.sum() / groups.events.sum()).round(1)
st.dataframe(table.reset_index(), hide_index=True)
