"""
pages/2_Dashboard.py - Dashboard.

Question answered: which category has the highest average measured value?
"""

import streamlit as st

from app_model.db import connect_database
from app_model.records import RecordStore
from app_model.session import require_login


st.set_page_config(page_title="Dashboard", layout="wide")
require_login()

st.title("Dashboard")
store = RecordStore(connect_database())
df = store.all()
store.close()

if df.empty:
    st.info("The database is empty. Run `python load_data.py` in the terminal first.")
    st.stop()

text_columns = list(df.select_dtypes(exclude="number").columns)
number_columns = [
    column
    for column in df.select_dtypes("number").columns
    if column != "row_id"
]

if not text_columns or not number_columns:
    st.warning("The dashboard needs at least one text column and one number column.")
    st.stop()

category = st.sidebar.selectbox("Group by (text column)", text_columns)
value = st.sidebar.selectbox("Measure (number column)", number_columns)

choices = sorted(str(choice) for choice in df[category].dropna().unique())
chosen = st.sidebar.multiselect(
    f"Show these {category} values",
    choices,
    default=choices,
)
df = df[df[category].astype(str).isin(chosen)].dropna(subset=[value])

if df.empty:
    st.warning("No rows match these filters.")
    st.stop()

c1, c2, c3 = st.columns(3)
c1.metric("Rows", len(df))
c2.metric(f"Average {value}", round(float(df[value].mean()), 2))
c3.metric(f"Highest {value}", df[value].max())

averages = df.groupby(category)[value].mean().sort_values(ascending=False)
highest_category = averages.index[0]
st.info(
    f"Highest average {value}: **{highest_category}** "
    f"({round(float(averages.iloc[0]), 2)})."
)

left, right = st.columns(2)
left.subheader(f"Rows per {category}")
left.bar_chart(df[category].value_counts())
right.subheader(f"Average {value} per {category}")
right.bar_chart(averages)

st.subheader(f"Every row: {value}")
st.line_chart(df[value].reset_index(drop=True))
