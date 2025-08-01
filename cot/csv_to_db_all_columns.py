import pandas as pd
import sqlite3

# Ścieżka do pliku CSV
csv_file = 'cot.csv'

# Wczytaj wszystkie dane z pliku CSV
df = pd.read_csv(csv_file)

# Połączenie z bazą danych SQLite
db_file = 'cot_data.db'
conn = sqlite3.connect(db_file)

# Zapisz cały DataFrame do nowej tabeli w bazie
table_name = 'cot_reports_full'
df.to_sql(table_name, conn, if_exists='replace', index=False)

# Zamknij połączenie
conn.close()

print(f"Dane zostały zapisane do tabeli '{table_name}' w bazie '{db_file}'.")
