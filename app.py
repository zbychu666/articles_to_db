from flask import Flask, render_template, request, jsonify, redirect, url_for
import os, math
from datetime import datetime
from werkzeug.utils import secure_filename
#import sqlite3
import psycopg2
from psycopg2.extras import RealDictCursor

app = Flask(__name__)
DB_PATH = "marketwatch.db"

app.config['UPLOAD_FOLDER'] = os.path.join('static', 'files')

#def get_connection():
#    return sqlite3.connect(DB_PATH)

def get_connection():
 return psycopg2.connect(
        dbname="marketwatch",
        user="postgres",
        password="password",
        host="localhost",   # lub np. 'db.render.com'
        port=5432           # domyślny port PostgreSQL
    )

def get_available_dates(search_query=None, relevance_filter=None, asset_filter=None):
    conn = get_connection()
    cursor = conn.cursor()

    query = "SELECT DISTINCT DATE(scraped_at) FROM articles WHERE 1=1"
    params = []

    if search_query:
        query += " AND title LIKE %s"
        params.append("%search_query%")

    if relevance_filter in ("0", "1"):
        query += " AND relevance_score = %s"
        params.append(relevance_filter)

    if asset_filter:
        query += " AND asset_id = %s"
        params.append(asset_filter)

    query += " ORDER BY DATE(scraped_at) DESC"
    cursor.execute(query, params)
    dates = [row[0] for row in cursor.fetchall()]
    conn.close()
    return dates

def get_note_by_date(date):
    conn = get_connection()
    c = conn.cursor()
    c.execute('SELECT * FROM notes WHERE date LIKE %s', (date,))
    note = c.fetchone()
    conn.close()
    return note

def get_notes_by_date(date):
    conn = get_connection()
    c = conn.cursor()
    c.execute('SELECT * FROM notes WHERE date = %s ORDER BY date DESC', (date,))
    notes = c.fetchall()
    conn.close()
    return notes
    
def get_articles_by_date(date, search_query=None, relevance_filter=None, asset_filter=None):
    conn = get_connection()
    cursor = conn.cursor()

    query = """
        SELECT id, title, source, scraped_at, relevance_score, asset_id, sentiment, image_path
        FROM articles
        WHERE DATE(scraped_at) = %s
    """
    params = [date]

    if search_query:
        query += " AND title LIKE %s"
        params.append(f"%{search_query}%")

    if relevance_filter in ("0", "1"):
        query += " AND relevance_score = %s"
        params.append(relevance_filter)
    else:
        query += " AND (relevance_score = 1 OR relevance_score IS NULL)"
        
    
        
    if asset_filter:
        query += " AND asset_id = %s"
        params.append(asset_filter)

    query += " ORDER BY scraped_at DESC"

    print(query)

    cursor.execute(query, params)
    articles = cursor.fetchall()
    conn.close()
    return articles

def get_all_assets():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name FROM assets ORDER BY name")
    assets = cursor.fetchall()
    conn.close()
    return assets


@app.route('/get_all_assets')
def get_all_assets_route():
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    cursor.execute("SELECT id, name FROM assets ORDER BY name")
    assets = cursor.fetchall()
    conn.close()
    return jsonify(assets)


#@app.route('/get_all_assets')
#def get_all_assets_route():
#    conn = get_connection()
#    cursor = conn.cursor(cursor_factory=RealDictCursor)  # ważne!
#    cursor.execute("SELECT id, name FROM assets ORDER BY name")
#    assets = cursor.fetchall()
#    conn.close()
    
#    return jsonify(assets)


@app.route("/", methods=["GET"])
def index():
    search_query = request.args.get("q", "").strip()
    page = int(request.args.get("page", 1))
    relevance_filter = request.args.get("relevance")
    asset_filter = request.args.get("asset_id")

    available_dates = get_available_dates(search_query, relevance_filter, asset_filter)
    if page < 1 or page > len(available_dates):
        return "Brak danych", 404

    selected_date = available_dates[page - 1]
    articles = get_articles_by_date(selected_date, search_query, relevance_filter, asset_filter)

    assets = get_all_assets()

    notes = get_notes_by_date(selected_date)

    return render_template("index.html",
                           articles=articles,
                           date=selected_date,
                           search_query=search_query,
                           page=page,
                           total_pages=len(available_dates),
                           relevance_filter=relevance_filter,
                           asset_filter=asset_filter,
                           assets=assets,
                           notes=notes)

@app.route("/set_relevance", methods=["POST"])
def set_relevance():
    if request.is_json:
        data = request.get_json()
        article_id = data.get("article_id")
        new_score = data.get("relevance_score")

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE articles SET relevance_score = %s WHERE id = %s", (new_score, article_id))
        conn.commit()
        conn.close()

        return jsonify(success=True)

    return jsonify(success=False), 400


@app.route("/assets", methods=["GET", "POST"])
def manage_assets():
    conn = get_connection()
    cursor = conn.cursor()

    if request.method == "POST":
        action = request.form.get("action")
        asset_id = request.form.get("asset_id")
        name = request.form.get("name")
        symbol = request.form.get("symbol")

        if action == "add" and name:
            cursor.execute("INSERT INTO assets (name, symbol) VALUES (%s, %s)", (name, symbol))
        elif action == "update" and name and symbol and asset_id:
            cursor.execute("UPDATE assets SET name = %s, symbol = %s WHERE id = %s", (name, symbol, asset_id))
        elif action == "delete" and asset_id:
            cursor.execute("DELETE FROM assets WHERE id = %s", (asset_id,))

        conn.commit()

    cursor.execute("SELECT id, name, symbol FROM assets ORDER BY name")
    assets = cursor.fetchall()
    conn.close()
    return render_template("assets.html", assets=assets)


@app.route("/set_asset", methods=["POST"])
def set_asset():
    if request.is_json:
        data = request.get_json()
        article_id = data.get("article_id")
        asset_id = data.get("asset_id")

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE articles SET asset_id = ? WHERE id = %s", (asset_id, article_id))
        conn.commit()
        conn.close()

        return jsonify(success=True)

    return jsonify(success=False), 400

@app.route("/add_article", methods=["GET", "POST"])
def add_article():
    conn = get_connection()
    cursor = conn.cursor()

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        source = request.form.get("source", "").strip()
        relevance = 1 if request.form.get("relevance") == "1" else 0
        asset_id = request.form.get("asset_id") or None
        scraped_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        sentiment = request.form.get("sentiment")
        if sentiment == "":
            sentiment = None
        else:
            sentiment = int(sentiment)

        image = request.files['image']
        image_path = None
        app.config['UPLOAD_FOLDER'] = os.path.join('static', 'files')

        if image and image.filename != '':
            filename = secure_filename(image.filename)

            # zapis fizyczny
            upload_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            image.save(upload_path)

            # zapis logiczny (do bazy)
            image_path = os.path.join('files', filename).replace('\\', '/')
            
            
        cursor.execute("""
            INSERT INTO articles (title, source, relevance_score, asset_id, scraped_at, sentiment, image_path)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (title, source, relevance, asset_id, scraped_at, sentiment, image_path))
        conn.commit()
        conn.close()
        return redirect(url_for("index"))

    cursor.execute("SELECT id, name FROM assets ORDER BY name")
    assets = cursor.fetchall()
    conn.close()
    return render_template("add_article.html", assets=assets)

@app.route("/set_sentiment", methods=["POST"])
def set_sentiment():
    if request.is_json:
        data = request.get_json()
        article_id = data.get("article_id")
        sentiment = data.get("sentiment")

        conn = get_connection()
        cursor = conn.cursor()

        if sentiment == "" or sentiment is None:
            cursor.execute("UPDATE articles SET sentiment = NULL WHERE id = %s", (article_id,))
        else:
            cursor.execute("UPDATE articles SET sentiment = %s WHERE id = %s", (sentiment, article_id))

        conn.commit()
        conn.close()
        return jsonify(success=True)

    return jsonify(success=False), 400


# Lista notatek
#@app.route('/notes')
#def notes():
#    conn = get_connection()
#    c = conn.cursor()
#    c.execute('SELECT * FROM notes ORDER BY date DESC')
#    notes = c.fetchall()
#    conn.close()
#    return render_template('index.html', notes=notes)

NOTES_PER_PAGE = 5

@app.route('/notes')
def notes():
    page = int(request.args.get('page', 1))
    offset = (page - 1) * NOTES_PER_PAGE

    conn = get_connection()
    c = conn.cursor()

    c.execute("SELECT COUNT(*) FROM notes")
    total_notes = c.fetchone()[0]
    total_pages = math.ceil(total_notes / NOTES_PER_PAGE)

    c.execute("SELECT id, text, date FROM notes ORDER BY date DESC LIMIT %s OFFSET %s", (NOTES_PER_PAGE, offset))
    notes = c.fetchall()
    c.close()

    return render_template('notes.html', notes=notes, page=page, total_pages=total_pages)

@app.route('/delete/<int:id>', methods=['POST'])
def delete_note(id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("DELETE FROM notes WHERE id = %s", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('notes'))


# Formularz i zapis nowej notatki
@app.route('/note/add', methods=['POST', 'GET'])
def add_note():
    if request.method == "POST":
        text = request.form['text']
        date = request.form['date'] # datetime.now().strftime('%Y-%m-%d')
        conn = get_connection()
        c = conn.cursor()
        c.execute('INSERT INTO notes (date, text) VALUES (%s, %s)', (date, text))
        conn.commit()
        conn.close()
        return redirect(url_for('index'))
    
    return render_template("add_note.html", date=request.args.get('date'))

# Widok pojedynczej notatki
@app.route('/note/<int:note_id>')
def view_note(note_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute('SELECT * FROM notes WHERE id = %s', (note_id,))
    note = c.fetchone()
    conn.close()
    return render_template('note.html', note=note)

# Formularz edycji notatki
@app.route('/note/edit/<int:id>')
def edit_note(id):
    conn = get_connection()
    c = conn.cursor()
    c.execute('SELECT * FROM notes WHERE id = %s', (id,))
    note = c.fetchone()
    conn.close()
    return render_template('edit_note.html', note=note)

# Aktualizacja notatki
@app.route('/note/update', methods=['POST'])
def update_note():
    note_id = request.form['id']
    text = request.form['text']
    conn = get_connection()
    c = conn.cursor()
    c.execute('UPDATE notes SET text = %s WHERE id = %s', (text, note_id))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

from collections import defaultdict
from flask import jsonify

@app.route('/asset_data/<int:asset_id>', methods=['GET'])
def get_asset_data(asset_id):
    conn = get_connection()
    cursor = conn.cursor()

    query = """
    SELECT 
        TO_CHAR(p.date, 'DD-MM-YYYY') AS price_date,
        p.close AS price_close,
        a.title AS article_title,
        a.source AS article_source,
        a.sentiment AS article_sentiment,
        (c.comm_long - c.comm_short) AS commercials,
        (c.noncomm_long - c.noncomm_short) AS noncommercials,
        o.call_put,
        o.expiration,
        o.strike_price,
        o.volume,
        o.last_price
    FROM prices p
    LEFT JOIN articles a ON p.asset_id = a.asset_id AND DATE(a.scraped_at) = DATE(p.date)
    LEFT JOIN cot_reports c ON p.asset_id = c.asset_id AND DATE(c.report_date) = DATE(p.date)
    INNER JOIN assets s ON p.asset_id = s.id
    LEFT JOIN cboe_options_data o ON s.name = o.symbol AND DATE(o.date) = DATE(p.date)
    WHERE p.asset_id = %s
    ORDER BY p.date ASC
    """
#  strftime('%d-%m-%Y', a.scraped_at)
    cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cursor.execute(query, (asset_id,))
    rows = cursor.fetchall()
    conn.close()

    grouped = {}
    article_title = ''

    for row in rows:
        date = row['price_date']
        

        if date not in grouped:
            grouped[date] = {
                'price_date': date,
                'price_close': row['price_close'],
                'commercials': row['commercials'],
                'noncommercials': row['noncommercials'],
                'articles': [],
                'options': []
            }

        if row['article_title'] and row['article_title'] != article_title:
            grouped[date]['articles'].append({
                'title': row['article_title'],
                'source': row['article_source'],
                'sentiment': row['article_sentiment']
            })

        article_title = row['article_title']

        if row['call_put'] and row['volume'] > 1000:
            grouped[date]['options'].append({
                'call_put': row['call_put'],
                'expiration': row['expiration'],
                'strike_price': row['strike_price'],
                'volume': row['volume'],
                'last_price': row['last_price']
            })

    result = list(grouped.values())
    return jsonify(result)

    
@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')


if __name__ == "__main__":
    app.run(debug=True)
