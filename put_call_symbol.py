import yfinance as yf
import pandas as pd
from datetime import datetime

def get_option_chain_data(symbol, expiration_date=None):
    # Pobieranie danych z Yahoo Finance dla konkretnego symbolu
    ticker = yf.Ticker(symbol)
    if expiration_date is None:
        # Pobierz pierwszą dostępną datę wygaśnięcia
        expiration_dates = ticker.options
        if not expiration_dates:
            print(f"Brak dostępnych dat wygaśnięcia dla {symbol}.")
            return None
        expiration_date = expiration_dates[0]

    # Pobieranie łańcucha opcji
    option_chain = ticker.option_chain(expiration_date)
    puts = option_chain.puts
    calls = option_chain.calls

    # Obliczenie całkowitego wolumenu put i call
    put_volume = puts['volume'].sum()
    call_volume = calls['volume'].sum()

    # Obliczenie Put/Call Ratio
    if call_volume > 0:
        put_call_ratio = put_volume / call_volume
    else:
        put_call_ratio = float('inf')  # Uniknięcie dzielenia przez zero

    # Tworzenie DataFrame z wynikami
    data = {
        'Date': [datetime.now().strftime('%Y-%m-%d')],
        'Symbol': [symbol],
        'Put Volume': [put_volume],
        'Call Volume': [call_volume],
        'Put/Call Ratio': [put_call_ratio]
    }
    df = pd.DataFrame(data)
    return df

def main():
    symbol = "SPX"  # Zmień na żądany symbol, np. AAPL, TSLA, SPY
    df = get_option_chain_data(symbol)
    if df is not None:
        print("\nDane Put/Call Ratio dla", symbol)
        print(df)
        # Zapis do CSV
        df.to_csv(f"{symbol}_put_call_ratio_{datetime.now().strftime('%Y%m%d')}.csv", index=False)
        print(f"Dane zapisane do pliku CSV.")

if __name__ == "__main__":
    main()