# CST1510 Coursework 2: Earthquake Data App

A Streamlit web app that pulls recent earthquake data from the public USGS API, stores it in a SQLite database, and lets logged-in users explore, chart and edit it. Accounts are protected with bcrypt password hashing.

## Features

- **Data in:** `fetch_data.py` requests earthquakes (magnitude 2.5+, latest 500) from the USGS API, tidies the fields and saves `DATA/raw.csv`. Request failures and badly formatted responses are reported instead of crashing.
- **Register and login:** passwords are hashed and salted with bcrypt. Only the hash is stored. Usernames are unique and case-insensitive.
- **Protected pages:** Data, Dashboard and Manage only open for a logged-in user. Login state is kept in `st.session_state`, and there is a Log out button.
- **Data page:** search any column, filter by a number column, sort in either direction.
- **Dashboard:** metrics, a highest-average-by-category message and charts, with sidebar filters.
- **Manage page:** add, edit and delete records.
- **Database safety:** every query uses `?` placeholders, and column names are checked against the table before use.

## Tech stack

Python 3, Streamlit, pandas, requests, bcrypt, SQLite (`sqlite3`), `unittest`.

## Project structure

```
main.py              Home page: register, login, logout
fetch_data.py        Fetch and clean USGS data, save DATA/raw.csv
load_data.py         Load the CSV into SQLite and create the users table
app_model/
    db.py            Connect to the SQLite database
    schema.py        Create the users table
    users.py         Hashing, register, login, user CRUD
    session.py       Login state and the page-protection check
    records.py       Record functions and the RecordStore class
pages/
    1_Data.py        Search, filter and sort
    2_Dashboard.py   Metrics and charts
    3_Manage.py      Add, edit, delete
tests/
    test_project.py  16 unit tests
DATA/
    raw.csv          Saved API data
```

## Installation

1. Clone the repository and open the folder.
2. Create and activate a virtual environment (Windows PowerShell):

   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   ```

3. Install the dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

## Running the app

1. (Optional) Fetch fresh data. This needs an internet connection. `DATA/raw.csv` is already included.

   ```powershell
   python fetch_data.py
   ```

2. Create the database and load the data:

   ```powershell
   python load_data.py
   ```

3. Start the app:

   ```powershell
   python -m streamlit run main.py
   ```

4. Open `http://localhost:8501`, register an account (password of at least 8 characters), then log in.

## Running the tests

```powershell
python -m unittest discover -s tests -v
```

The tests use temporary files and an in-memory database, and mock the API request, so they make no network calls and do not change the real database.

## Data source

[USGS Earthquake Catalog API](https://earthquake.usgs.gov/fdsnws/event/1/query), GeoJSON format. No API key is needed.

## Security notes

- Passwords are never stored. Only the bcrypt hash (which includes its salt) is saved.
- The database (`DATA/app.db`) and any user files are excluded by `.gitignore`.
- No API keys or secrets are used in this project.
