from fastapi import FastAPI, HTTPException
from typing import List
from app.database import init_db, get_connection
from app.schemas import UserCreate, ItemCreate, PreferenceUpdate, RecommendationOut
from app.recommender import RecommenderEngine

app = FastAPI(
    title="API de Sistema de Recomendação",
    description="API containerizada com FastAPI e Docker para recomendação de itens.",
    version="1.0.0"
)

engine = RecommenderEngine()

from app.database import init_db, get_connection, seed_from_csv

@app.on_event("startup")
def startup_event():
    init_db()
    seed_from_csv(limit=2000)
    engine.fit()

@app.post("/users", status_code=201, tags=["Usuários"])
def create_user(user: UserCreate):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO users (name) VALUES (?)", (user.name,))
    conn.commit()
    user_id = cursor.lastrowid
    conn.close()
    return {"user_id": user_id, "name": user.name}

@app.post("/items", status_code=201, tags=["Itens"])
def create_item(item: ItemCreate):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO items (title, genres) VALUES (?, ?)", (item.title, item.genres))
    conn.commit()
    item_id = cursor.lastrowid
    conn.close()
    engine.fit()  # Atualiza matriz TF-IDF com o novo item
    return {"item_id": item_id, "title": item.title, "genres": item.genres}

@app.put("/users/{user_id}/preferences", tags=["Preferências"])
def update_preferences(user_id: int, pref: PreferenceUpdate):
    conn = get_connection()
    cursor = conn.cursor()
    
    user = cursor.execute("SELECT 1 FROM users WHERE user_id = ?", (user_id,)).fetchone()
    item = cursor.execute("SELECT 1 FROM items WHERE item_id = ?", (pref.item_id,)).fetchone()
    if not user or not item:
        conn.close()
        raise HTTPException(status_code=404, detail="Usuário ou Item não encontrado.")

    cursor.execute("""
        INSERT INTO preferences (user_id, item_id, rating)
        VALUES (?, ?, ?)
        ON CONFLICT(user_id, item_id) DO UPDATE SET rating = excluded.rating
    """, (user_id, pref.item_id, pref.rating))
    conn.commit()
    conn.close()
    return {"message": "Preferência atualizada com sucesso."}

@app.get("/users/{user_id}/recommendations", response_model=List[RecommendationOut], tags=["Recomendações"])
def get_recommendations(user_id: int, top_n: int = 5):
    conn = get_connection()
    user = conn.execute("SELECT 1 FROM users WHERE user_id = ?", (user_id,)).fetchone()
    conn.close()
    if not user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
        
    return engine.recommend_for_user(user_id=user_id, top_n=top_n)