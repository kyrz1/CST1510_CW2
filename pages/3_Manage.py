"""
pages/3_Manage.py - Add, edit and delete records.
"""

import pandas as pd
import streamlit as st

from app_model.db import connect_database
from app_model.records import RecordStore
from app_model.session import require_login


st.set_page_config(page_title="Manage", layout="wide")
require_login()

st.title("Manage the data")
store = RecordStore(connect_database())

try:
    df = store.all()
except Exception:
    st.info("The database has no data yet. Run `python load_data.py` in the terminal first.")
    st.stop()

if df.empty:
    st.info("The database is empty. Run `python load_data.py` in the terminal first.")
    st.stop()

columns = store.columns()
is_number = {column: pd.api.types.is_numeric_dtype(df[column]) for column in columns}

add_tab, edit_tab, delete_tab = st.tabs(["Add a row", "Edit a value", "Delete a row"])

with add_tab:
    with st.form("add_form"):
        values = {}
        for column in columns:
            if is_number[column]:
                values[column] = st.number_input(column, value=0.0)
            else:
                values[column] = st.text_input(column)
        if st.form_submit_button("Add row"):
            try:
                store.add(values)
                st.success("Row added.")
                st.rerun()
            except Exception as error:
                st.error(f"Could not add row: {error}")

with edit_tab:
    row_id = st.number_input(
        "row_id (shown on the Data page)",
        min_value=1,
        step=1,
        key="edit_id",
    )
    column = st.selectbox("Column to change", columns, key="edit_col")
    if is_number[column]:
        new_value = st.number_input("New value", value=0.0, key="edit_number")
    else:
        new_value = st.text_input("New value", key="edit_text")
    if st.button("Save change"):
        try:
            changed = store.update(int(row_id), column, new_value)
            if changed:
                st.success("Updated.")
                st.rerun()
            else:
                st.error("No row has that id.")
        except Exception as error:
            st.error(f"Could not update row: {error}")

with delete_tab:
    delete_id = st.number_input(
        "row_id of the row to delete",
        min_value=1,
        step=1,
        key="delete_id",
    )
    sure = st.checkbox("Yes, delete it for good")
    if st.button("Delete row", disabled=not sure):
        deleted = store.delete(int(delete_id))
        if deleted:
            st.success("Deleted.")
            st.rerun()
        else:
            st.error("No row has that id.")

store.close()
