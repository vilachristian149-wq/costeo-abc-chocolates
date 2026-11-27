"""Capa SQL: carga los CSV en SQLite y ejecuta las consultas de la carpeta sql/."""
import sqlite3

import pandas as pd

from config import DB_PATH, ROOT

SQL_DIR = ROOT / "sql"


def connect() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH)


def load_table(df: pd.DataFrame, name: str) -> None:
    with connect() as con:
        data = df.copy()
        for col in data.select_dtypes(include="datetime").columns:
            data[col] = data[col].dt.strftime("%Y-%m-%d")
        data.to_sql(name, con, if_exists="replace", index=False)


def run_query(filename: str) -> pd.DataFrame:
    query = (SQL_DIR / filename).read_text(encoding="utf-8")
    with connect() as con:
        return pd.read_sql_query(query, con)
