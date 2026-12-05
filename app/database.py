import sqlite3
import pandas as pd
from pathlib import Path

DB_PATH = Path("data/recommender.db")
CSV_PATH = Path("data/books.csv")

def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS items (
            item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            genres TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS preferences (
            user_id INTEGER,
            item_id INTEGER,
            rating REAL NOT NULL,
            PRIMARY KEY (user_id, item_id),
            FOREIGN KEY (user_id) REFERENCES users(user_id),
            FOREIGN KEY (item_id) REFERENCES items(item_id)
        );
    """)
    conn.commit()
    conn.close()

def seed_from_csv(limit: int = 2000):
    """Popula a tabela items com livros do Goodreads caso o banco esteja vazio."""
    conn = get_connection()
    count = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
    
    if count == 0 and CSV_PATH.exists():
        df = pd.read_csv(CSV_PATH)
        
        # Adapta colunas dependendo do CSV do Goodreads escolhido
        records = []
        for _, row in df.head(limit).iterrows():
            title = str(row.get("title", "")).strip()
            
            # Se o CSV tiver 'genres', usa; caso contrário (goodbooks-10k), usa 'authors'
            if "genres" in df.columns and pd.notna(row["genres"]):
                metadata = str(row["genres"]).replace(",", "|")
            elif "authors" in df.columns and pd.notna(row["authors"]):
                metadata = str(row["authors"]).replace(",", "|")
            else:
                metadata = "General"
                
            if title:
                records.append((title, metadata))

        conn.executemany(
            "INSERT INTO items (title, genres) VALUES (?, ?)",
            records
        )
        conn.commit()
    conn.close()