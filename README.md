# CST1510 Coursework 2

This project grows across Weeks 8–10. The course lab notebooks stay in the course
folder; only application files belong here.

## Setup

From this folder, create and activate the virtual environment, then install the
project dependencies:

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

## Week 8: fetch data

`fetch_data.py` gets recent earthquakes from the public USGS API, tidies the
response into a table, and saves it to `DATA/raw.csv`:

```powershell
python fetch_data.py
```

The fetch step needs an internet connection. `DATA/raw.csv` is included as the
project's data input; replace it by running the fetch script again whenever you
want a fresh sample.

## Week 9–10: users and SQLite

Week 10 replaces the Week 9 text-file authentication with bcrypt-protected
accounts stored in SQLite. Create the database and import the CSV (and any
Week 9 `DATA/users.txt` file) with:

```powershell
python load_data.py
```

The database is private at `DATA/app.db`. The loader also imports the earlier
root-level `USERS_FILE` format, if present, without deleting or changing it.
User registration and login are available as
`app_model.users.register_user(conn, username, password)` and
`app_model.users.login_user(conn, username, password)`. Both return a
`(success, message)` tuple. `app_model.records` provides functions to load,
search, add, update, delete, and count records.

The `.gitignore` intentionally allows only project files and `DATA/raw.csv`.
User data, the SQLite database, environments, notebooks, and other local files
are excluded.

## Checks

Run the unit tests without making API calls or changing the real database:

```powershell
python -m unittest discover -s tests -v
```
