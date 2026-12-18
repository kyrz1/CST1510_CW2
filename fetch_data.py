"""Fetch recent USGS earthquake data and save it as DATA/raw.csv."""

from pathlib import Path
from typing import Any

import pandas as pd
import requests

URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"
PARAMS = {
    "format": "geojson",
    "minmagnitude": 2.5,
    "limit": 500,
    "orderby": "time",
}
RECORDS_KEY = "features"
RENAME = {
    "properties_mag": "mag",
    "properties_place": "place",
    "properties_time": "time",
    "properties_magType": "mag_type",
    "properties_sig": "significance",
    "properties_tsunami": "tsunami",
}
KEEP = ["time", "place", "mag", "mag_type", "depth_km", "significance", "tsunami"]
MUST_HAVE = ["mag"]
RAW_FILE = Path(__file__).parent / "DATA" / "raw.csv"


def get_data(url: str, params: dict[str, Any]) -> Any | None:
    """Request JSON data; return None and report request/response failures."""
    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError) as error:
        print("Could not get the data:", error)
        return None


def make_table(data: Any, records_key: str | None) -> pd.DataFrame:
    """Normalize a list of API records, optionally found under a response key."""
    if records_key is not None:
        if not isinstance(data, dict) or records_key not in data:
            raise ValueError(f"API response does not contain records key {records_key!r}.")
        records = data[records_key]
    else:
        records = data
    if not isinstance(records, list):
        raise ValueError("API records must be a list.")
    return pd.json_normalize(records, sep="_")


def tidy_data(df: pd.DataFrame) -> pd.DataFrame:
    """Select and clean the configured earthquake fields."""
    df = df.rename(columns=RENAME).copy()
    required_source = {"geometry_coordinates", *KEEP} - {"depth_km"}
    missing = required_source.difference(df.columns)
    if missing:
        raise ValueError(f"API records are missing required columns: {', '.join(sorted(missing))}")

    df["depth_km"] = df["geometry_coordinates"].map(
        lambda coords: coords[2] if isinstance(coords, (list, tuple)) and len(coords) > 2 else None
    )
    df["time"] = pd.to_datetime(df["time"], unit="ms", errors="coerce", utc=True).dt.strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    return df.loc[:, KEEP].dropna(subset=MUST_HAVE).reset_index(drop=True)


def save_data(df: pd.DataFrame, path: Path) -> None:
    """Write a table to CSV, creating its parent directory when needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    print(f"Saved {len(df)} rows to {path}")


def main() -> None:
    """Fetch, tidy, display, and save the configured dataset."""
    data = get_data(URL, PARAMS)
    if data is None:
        raise RuntimeError("The earthquake data request failed; no CSV was written.")
    table = tidy_data(make_table(data, RECORDS_KEY))
    if table.empty:
        raise RuntimeError("The earthquake API returned no usable records; no CSV was written.")
    print(table.head())
    save_data(table, RAW_FILE)


if __name__ == "__main__":
    main()
