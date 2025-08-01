import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
import xgboost as xgb_lib
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score

from sentence_transformers import SentenceTransformer
import matplotlib.pyplot as plt
import seaborn as sns

# === 1. ŁĄCZENIE DANYCH Z BAZY ===
conn = sqlite3.connect("marketwatch.db")

articles_query = """
SELECT asset_id, title, sentiment, scraped_at, relevance_score
FROM articles
WHERE relevance_score = 1 AND title IS NOT NULL
"""
prices_query = """
SELECT asset_id, date, high
FROM prices
"""

df_articles = pd.read_sql_query(articles_query, conn)
df_prices = pd.read_sql_query(prices_query, conn)
conn.close()

# === 2. PRZETWARZANIE DAT ===
df_articles['scraped_at'] = pd.to_datetime(df_articles['scraped_at'], errors='coerce')
df_prices['date'] = pd.to_datetime(df_prices['date'], errors='coerce')

#df_articles['scraped_at'] = pd.to_datetime(df_articles['scraped_at']).dt.date
#df_prices['date'] = pd.to_datetime(df_prices['date']).dt.date

# === 3. AGREGACJA ARTYKUŁÓW ===
df_articles['sentiment'] = df_articles['sentiment'].fillna(5)
grouped_articles = df_articles.groupby(['asset_id', 'scraped_at']).agg({
    'title': lambda x: ' '.join(x),
    'sentiment': 'mean',
    'title': 'count'
}).rename(columns={'title': 'article_count', 'sentiment': 'avg_sentiment'}).reset_index()

# === 4. ŁĄCZENIE Z CENAMI ===
agg = pd.merge(
    grouped_articles,
    df_prices,
    how='inner',
    left_on=['asset_id', 'scraped_at'],
    right_on=['asset_id', 'date'],
    how='inner'
)

agg = agg.dropna()

# === 5. BERT — ENKODOWANIE TYTUŁÓW ===
model_nlp = SentenceTransformer("all-MiniLM-L6-v2")
agg['article_text'] = df_articles.groupby(['asset_id', 'scraped_at'])['title'].agg(lambda x: ' '.join(x)).values
title_vectors = model_nlp.encode(agg['article_text'].tolist(), show_progress_bar=True)

# === 6. DANE DO MODELI ===
X_basic = agg[['avg_sentiment', 'article_count']].to_numpy()
X = np.hstack((X_basic, title_vectors))
y = agg['high']

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# === 7. TRENING MODELI ===
rf = RandomForestRegressor(n_estimators=100, random_state=42)
rf.fit(X_train, y_train)

xgb = xgb_lib.XGBRegressor(n_estimators=100, random_state=42)
xgb.fit(X_train, y_train)

ridge = Ridge(alpha=1.0)
ridge.fit(X_train, y_train)

# === 8. PREDYKCJA PRZYSZŁA ===
DAYS_BACK = 2
today = datetime.now().date()
date_from = today - timedelta(days=DAYS_BACK)

conn = sqlite3.connect("marketwatch.db")
new_articles_query = f"""
SELECT asset_id, title, sentiment, scraped_at
FROM articles
WHERE relevance_score = 1 AND DATE(scraped_at) BETWEEN DATE('{date_from}') AND DATE('{today}')
"""
df_new = pd.read_sql_query(new_articles_query, conn)
conn.close()

df_new['scraped_at'] = pd.to_datetime(df_new['scraped_at']).dt.date
df_new = df_new[df_new['title'].notnull()]
grouped = df_new.groupby('asset_id').agg({
    'title': lambda x: ' '.join(x),
    'sentiment': 'mean',
    'scraped_at': 'max'
}).reset_index()
grouped['article_count'] = df_new.groupby('asset_id')['title'].count().values
grouped['avg_sentiment'] = grouped['sentiment'].fillna(5)

# === ENKODOWANIE NOWYCH TYTUŁÓW ===
titles = grouped['title'].tolist()
title_vectors_future = model_nlp.encode(titles, show_progress_bar=True)

X_basic_future = grouped[['avg_sentiment', 'article_count']].to_numpy()
X_future = np.hstack((X_basic_future, title_vectors_future))

# === PREDYKCJE MODELI ===
pred_rf_fut = rf.predict(X_future)
pred_xgb_fut = xgb.predict(X_future)
pred_ridge_fut = ridge.predict(X_future)
pred_final = (pred_rf_fut + pred_xgb_fut + pred_ridge_fut) / 3

grouped['predicted_price'] = pred_final

# === 9. WYKRES ===
sns.set(style="whitegrid")
plt.figure(figsize=(10, 6))
grouped_sorted = grouped.sort_values(by='predicted_price', ascending=False)
ax = sns.barplot(
    x='predicted_price',
    y='asset_id',
    data=grouped_sorted,
    palette='viridis'
)

for i, row in grouped_sorted.iterrows():
    ax.text(
        row['predicted_price'] + 1,
        i,
        f"{row['predicted_price']:.2f} ({int(row['article_count'])}📰)",
        va='center',
        fontsize=9
    )

plt.title("🔮 Przewidywana cena na podstawie najnowszych artykułów")
plt.xlabel("Przewidywana cena")
plt.ylabel("Asset ID")
plt.tight_layout()
plt.show()
