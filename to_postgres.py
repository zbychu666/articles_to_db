import sqlite3
import pandas as pd
from sqlalchemy import create_engine

# połączenie do SQLite
conn_sqlite = sqlite3.connect("marketwatch.db")

# wczytanie tabeli z SQLite
df = pd.read_sql_query("SELECT * FROM prices", conn_sqlite)

# połączenie do PostgreSQL
engine = create_engine("postgresql+psycopg2://postgres:password@localhost:5432/marketwatch")

# eksport do PostgreSQL
df.to_sql("prices", engine, if_exists="replace", index=False)
