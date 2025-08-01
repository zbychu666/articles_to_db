import requests
import pandas as pd
import sqlite3
from io import StringIO
from datetime import date

# 1. Pobierz dane z CBOE
url = "https://www.cboe.com/us/options/market_statistics/symbol_data/csv/?mkt=cone"
response = requests.get(url)
if response.status_code != 200:
    raise Exception(f"Nie udało się pobrać danych. Kod HTTP: {response.status_code}")

# 2. Wczytaj dane do DataFrame
csv_data = StringIO(response.text)
df = pd.read_csv(csv_data)

# 3. Normalizacja kolumn
def normalize_column(col):
    col = col.strip().lower().replace(" ", "_")
    if col in ["call/put", "call_put"]:
        return "call_put"
    return col

df.columns = [normalize_column(c) for c in df.columns]
df["date"] = date.today().isoformat()

# 4. Połączenie z bazą danych
conn = sqlite3.connect("marketwatch.db")
cursor = conn.cursor()
table_name = "cboe_options_data"

# 5. Dodaj dane
df.to_sql(table_name, conn, if_exists="append", index=False)

# 6. Usuń duplikaty na podstawie (symbol, expiration, call_put, date)
cursor.execute(f"""
    DELETE FROM {table_name}
    WHERE rowid NOT IN (
        SELECT MIN(rowid) FROM {table_name}
        GROUP BY symbol, expiration, call_put, date
    )
""")

# 7. Stwórz indeksy (jeśli nie istnieją)
cursor.execute(f"CREATE INDEX IF NOT EXISTS idx_symbol ON {table_name} (symbol);")
cursor.execute(f"CREATE INDEX IF NOT EXISTS idx_date ON {table_name} (date);")
cursor.execute(f"CREATE INDEX IF NOT EXISTS idx_symbol_date ON {table_name} (symbol, date);")

# 8. Zakończ
conn.commit()
conn.close()

print(f"Dane z {date.today().isoformat()} zapisane i zindeksowane w '{table_name}'. Duplikaty usunięte.")
