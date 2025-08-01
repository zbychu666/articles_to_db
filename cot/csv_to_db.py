import pandas as pd
import sqlite3
from datetime import datetime

# Wczytaj CSV
file_path = 'cot.csv'
df = pd.read_csv(file_path, encoding='utf-8')

# Wybrane kolumny
columns = [
    'Market_and_Exchange_Names',
    'Report_Date_as_YYYY_MM_DD',
    'NonComm_Positions_Long_All',
    'NonComm_Positions_Short_All',
    'Comm_Positions_Long_All',
    'Comm_Positions_Short_All',
    'Tot_Rept_Positions_Long_All',
    'Tot_Rept_Positions_Short_All',
    'NonRept_Positions_Long_All',
    'NonRept_Positions_Short_All'
]

# Przefiltruj i zmień nazwy
df_filtered = df[columns].copy()
df_filtered.columns = [
    'instrument',
    'report_date',
    'noncomm_long',
    'noncomm_short',
    'comm_long',
    'comm_short',
    'total_rep_long',
    'total_rep_short',
    'nonrep_long',
    'nonrep_short'
]

# Przekształć datę
df_filtered['report_date'] = pd.to_datetime(df_filtered['report_date']).dt.date

# Połączenie z SQLite
conn = sqlite3.connect('../marketwatch.db')
cursor = conn.cursor()

# 🔄 Wczytaj słownik z tabeli assets: {cot_symbol: id}
cursor.execute("SELECT cot_symbol, id FROM assets WHERE cot_symbol IS NOT NULL")
asset_rows = cursor.fetchall()
keywords_to_asset_id = {row[0].lower(): row[1] for row in asset_rows}

# 🧠 Funkcja przypisująca asset_id na podstawie pola instrument
def map_asset_id(instrument):
    instrument_lower = str(instrument).lower()
    for keyword, asset_id in keywords_to_asset_id.items():
        if instrument_lower.startswith(keyword):
            return asset_id
    return None

# Przypisz asset_id
df_filtered['asset_id'] = df_filtered['instrument'].apply(map_asset_id)

# Stwórz tabelę jeśli nie istnieje
cursor.execute('''
CREATE TABLE IF NOT EXISTS cot_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    instrument TEXT,
    report_date DATE,
    noncomm_long INTEGER,
    noncomm_short INTEGER,
    comm_long INTEGER,
    comm_short INTEGER,
    total_rep_long INTEGER,
    total_rep_short INTEGER,
    nonrep_long INTEGER,
    nonrep_short INTEGER,
    asset_id INTEGER,
    FOREIGN KEY (asset_id) REFERENCES assets(id) ON DELETE SET NULL
)
''')

# Zapisz dane do tabeli
df_filtered.to_sql('cot_reports', conn, if_exists='append', index=False)

conn.commit()
conn.close()

print("Dane zostały zapisane do bazy z dynamicznym przypisaniem asset_id z tabeli assets.")