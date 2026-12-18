"""
pages/1_Data.py - Look at, filter, search and sort the records.
"""

import streamlit as st

from app_model.db import connect_database
from app_model.records import RecordStore
from app_model.session import require_login


st.set_page_config(page_title="Data", layout="wide")
require_login()

st.title("Data")
store = RecordStore(connect_database())

try:
    df = store.all()
except Exception:
    st.info("The database has no data yet. Run `python load_data.py` in the terminal first.")
    st.stop()

if df.empty:
    st.info("The database is empty. Run `python load_data.py` in the terminal first.")
    st.stop()

left, right = st.columns([1, 2])
search_column = left.selectbox("Search in column", store.columns())
search_text = right.text_input("Contains")
if search_text:
    df = store.search(search_column, search_text)

number_columns = [
    column
    for column in df.select_dtypes("number").columns
    if column != "row_id"
]
if number_columns:
    filter_column = st.selectbox("Filter by number column", number_columns)
    minimum = float(df[filter_column].min())
    maximum = float(df[filter_column].max())
    if minimum == maximum:
        st.caption(f"{filter_column}: only value is {minimum}")
    else:
        chosen = st.slider(
            f"{filter_column} range",
            minimum,
            maximum,
            (minimum, maximum),
        )
        df = df[df[filter_column].between(*chosen)]

sort_column = st.selectbox("Sort by", df.columns)
largest_first = st.checkbox("Largest first", value=True)
df = df.sort_values(sort_column, ascending=not largest_first)

st.caption(f"Showing {len(df)} of {store.count()} rows")
st.dataframe(df, hide_index=True)
store.close()
