import sqlite3
from datetime import date, timedelta
import random

# Połączenie z bazą
conn = sqlite3.connect('marketwatch.db')
c = conn.cursor()

# Usunięcie istniejących tabel
c.execute("DROP TABLE IF EXISTS prices")
c.execute("DROP TABLE IF EXISTS assets")

# Tworzenie tabel
c.execute("""
    CREATE TABLE assets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL
    )
""")

c.execute("""
    CREATE TABLE prices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        asset_id INTEGER,
        high REAL,
        low REAL,
        date TEXT,
        FOREIGN KEY(asset_id) REFERENCES assets(id)
    )
""")

# Lista aktywów
assets = ['Gold', 'Silver', 'NASDAQ', 'S&P 500', 'Apple']
today = date.today()
start_date = date(2025, 1, 1)
days = (today - start_date).days + 1

# Dodanie aktywów
for name in assets:
    c.execute("INSERT INTO assets (name) VALUES (?)", (name,))
    asset_id = c.lastrowid
    base_value = 100 + assets.index(name) * 50

    for i in range(days):
        current_date = start_date + timedelta(days=i)
        change = random.uniform(-5, 5)
        high = base_value + change + random.uniform(0, 5)
        low = base_value + change - random.uniform(0, 5)
        c.execute("""
            INSERT INTO prices (asset_id, high, low, date)
            VALUES (?, ?, ?, ?)
        """, (asset_id, round(high, 2), round(low, 2), current_date.isoformat()))

conn.commit()
conn.close()

print("Database seeded successfully.")
