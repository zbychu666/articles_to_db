import sqlite3
import matplotlib.pyplot as plt

# Połącz z bazą danych
conn = sqlite3.connect("marketwatch.db")
c = conn.cursor()

# Zapytanie: najnowsze kapitalizacje rynkowe dla aktywów, które mają marketCap
query = """
SELECT a.name, p.marketCap
FROM prices p
JOIN assets a ON a.id = p.asset_id
WHERE p.marketCap IS NOT NULL
AND p.date = (SELECT MAX(date) FROM prices WHERE asset_id = p.asset_id)
"""

c.execute(query)
results = c.fetchall()
conn.close()

# Oddziel dane na etykiety i wartości
labels = []
sizes = []

for name, market_cap in results:
    if market_cap and market_cap > 0:
        labels.append(name)
        sizes.append(market_cap)

# Wykres kołowy
plt.figure(figsize=(8, 8))
plt.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=140)
plt.title("Kapitalizacja rynkowa aktywów (Market Cap)")
plt.axis('equal')  # Równe proporcje koła
plt.tight_layout()
plt.show()
