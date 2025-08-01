import sqlite3
import yfinance as yf
from datetime import date
from datetime import datetime


START_DATE = "2025-01-01"
END_DATE = date.today().isoformat()

# Połącz z bazą danych
conn = sqlite3.connect("marketwatch.db")
c = conn.cursor()

# Zapytanie do tabeli assets
c.execute("SELECT id, name, symbol FROM assets")

# Pobranie wyników
assets = c.fetchall()


# Usuń istniejące tabele (opcjonalnie)
c.execute("DROP TABLE IF EXISTS prices")
#c.execute("DROP TABLE IF EXISTS assets")

# Utwórz tabele

#c.execute("""
#    CREATE TABLE assets (
#        id INTEGER PRIMARY KEY AUTOINCREMENT,
#        name TEXT NOT NULL,
#        symbol TEXT,
#         UNIQUE(name)
#    )
#""")
#
c.execute("""
    CREATE TABLE prices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        asset_id INTEGER NOT NULL,
        date TEXT,
        open REAL,
        high REAL,
        low REAL,
        close REAL,
        volume INTEGER,
        beta REAL,
        earningsDate TEXT,
        marketCap REAL,
        FOREIGN KEY(asset_id) REFERENCES assets(id),
        UNIQUE(asset_id, date)
    )
""")

# Pobierz dane z Yahoo Finance
for id, name, symbol in assets:

    asset_id = id    
    print(f"Pobieram dane dla {name} ({symbol})...")
    try:
        ticker = yf.Ticker(symbol)
        hist = ticker.history(start=START_DATE, end=END_DATE)
        info = ticker.info

        beta = info.get("beta")
        earnings_date = info.get("earningsDate")
        if isinstance(earnings_date, list):  # Czasem jest lista
            earnings_date = earnings_date[0].isoformat() if earnings_date else None
        elif earnings_date:
            earnings_date = earnings_date.isoformat()
        market_cap = info.get("marketCap")

        for index, row in hist.iterrows():
            dt = index.date().isoformat()
            open_price = row.get("Open")
            high = row.get("High")
            low = row.get("Low")
            close = row.get("Close")
            volume = row.get("Volume")

            if open_price is not None and close is not None:
                c.execute("""
                    INSERT OR IGNORE INTO prices (
                        asset_id, date, open, high, low, close, volume, beta, earningsDate, marketCap
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    asset_id, dt, float(open_price), float(high), float(low),
                    float(close), int(volume) if volume else None,
                    float(beta) if beta else None,
                    earnings_date,
                    float(market_cap) if market_cap else None
                ))

    except Exception as e:
        print(f"❌ Błąd przy pobieraniu danych dla {symbol}: {e}")

# Zatwierdzenie i zamknięcie
conn.commit()
conn.close()

print("✔️ Baza danych została zaktualizowana danymi z Yahoo Finance.")
