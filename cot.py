import pandas as pd
import sqlite3
from datetime import datetime

# 1. Ścieżka do pliku CSV na dysku
file_path = "lfo.csv"  # Zmień na rzeczywistą ścieżkę do pliku

# 2. Wczytanie danych CSV do DataFrame
try:
    df = pd.read_csv(file_path)
except FileNotFoundError:
    print(f"Plik {file_path} nie został znaleziony. Sprawdź ścieżkę do pliku.")
    exit()
except Exception as e:
    print(f"Błąd podczas wczytywania pliku CSV: {e}")
    exit()

# 3. Filtrowanie danych dla złota (kod kontraktu: 088691)
gold_df = df[df['CFTC_Contract_Market_Code'] == '088691']

# 4. Wybór kluczowych kolumn (dostosuj według potrzeb)
columns_to_keep = [
    'Report_Date_as_YYYY-MM-DD',  # Data raportu
    'CFTC_Contract_Market_Code',   # Kod kontraktu (dla złota: 088691)
    'Market_and_Exchange_Names',   # Nazwa rynku (np. GOLD - COMMODITY EXCHANGE INC.)
    'Noncommercial_Long',         # Pozycje długie niekomercyjne
    'Noncommercial_Short',        # Pozycje krótkie niekomercyjne
    'Commercial_Long',            # Pozycje długie komercyjne
    'Commercial_Short',           # Pozycje krótkie komercyjne
    'Nonreportable_Positions_Long',  # Pozycje długie nieraportujące
    'Nonreportable_Positions_Short', # Pozycje krótkie nieraportujące
    'Open_Interest'               # Otwarte pozycje
]

# Filtruj kolumny (sprawdzamy, czy istnieją w pliku)
available_columns = [col for col in columns_to_keep if col in df.columns]
if len(available_columns) < len(columns_to_keep):
    print("Niektóre kolumny nie zostały znalezione w pliku CSV. Dostępne kolumny:", available_columns)
gold_df = gold_df[available_columns]

# 5. Czyszczenie danych
gold_df = gold_df.dropna()  # Usuwanie wierszy z brakującymi wartościami
try:
    gold_df['Report_Date_as_YYYY-MM-DD'] = pd.to_datetime(gold_df['Report_Date_as_YYYY-MM-DD'])  # Konwersja daty
except KeyError:
    print("Kolumna 'Report_Date_as_YYYY-MM-DD' nie istnieje. Sprawdź nazwy kolumn w pliku CSV.")
    exit()

# 6. Połączenie z bazą danych SQLite
db_name = 'cot_gold_data.db'
conn = sqlite3.connect(db_name)
cursor = conn.cursor()

# 7. Tworzenie tabeli w bazie danych
cursor.execute('''
    CREATE TABLE IF NOT EXISTS cot_gold (
        report_date DATE,
        contract_market_code TEXT,
        market_name TEXT,
        noncommercial_long INTEGER,
        noncommercial_short INTEGER,
        commercial_long INTEGER,
        commercial_short INTEGER,
        nonreportable_long INTEGER,
        nonreportable_short INTEGER,
        open_interest INTEGER
    )
''')

# 8. Wstawianie danych do bazy
try:
    gold_df.to_sql('cot_gold', conn, if_exists='append', index=False)
    print("Dane dla złota zostały zapisane do bazy danych:", db_name)
except Exception as e:
    print(f"Błąd podczas zapisywania do bazy danych: {e}")
    conn.close()
    exit()

# 9. Zatwierdzenie zmian i zamknięcie połączenia
conn.commit()

# 10. Weryfikacja danych w bazie
df_from_db = pd.read_sql_query("SELECT * FROM cot_gold", conn)
print("\nPrzykładowe dane z bazy danych:")
print(df_from_db.head())

# 11. Zamknięcie połączenia
conn.close()