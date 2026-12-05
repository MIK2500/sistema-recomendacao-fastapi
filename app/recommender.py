import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from app.database import get_connection

class RecommenderEngine:
    def __init__(self):
        self.vectorizer = TfidfVectorizer(token_pattern=r"[^|]+")
        self.items_df = pd.DataFrame()
        self.tfidf_matrix = None

    def fit(self):
        conn = get_connection()
        self.items_df = pd.read_sql_query("SELECT * FROM items", conn)
        conn.close()
        
        if not self.items_df.empty:
            corpus = (
                self.items_df["title"].fillna("") + " " + 
                self.items_df["genres"].str.replace("|", " ", regex=False).fillna("")
            )
            self.vectorizer = TfidfVectorizer(stop_words="english")
            self.tfidf_matrix = self.vectorizer.fit_transform(corpus)
    def recommend_for_user(self, user_id: int, top_n: int = 5):
        if self.items_df.empty:
            return []

        conn = get_connection()
        prefs = pd.read_sql_query(
            "SELECT item_id, rating FROM preferences WHERE user_id = ?",
            conn,
            params=(user_id,)
        )
        conn.close()

        # Caso Cold Start (usuário sem avaliações): retorna os primeiros/populares
        if prefs.empty:
            sample = self.items_df.head(top_n)
            return [
                {"item_id": int(r.item_id), "title": r.title, "genres": r.genres, "score": 0.0}
                for _, r in sample.iterrows()
            ]

        # Mapeia índices dos itens avaliados pelo usuário
        rated_indices = self.items_df[self.items_df["item_id"].isin(prefs["item_id"])].index.tolist()
        if not rated_indices:
            return []

        # Cria o vetor de perfil do usuário ponderado pelas notas
        ratings_map = dict(zip(prefs["item_id"], prefs["rating"]))
        weights = np.array([ratings_map[self.items_df.loc[idx, "item_id"]] for idx in rated_indices])
        
        user_profile = np.asarray(self.tfidf_matrix[rated_indices].multiply(weights[:, None]).mean(axis=0))
        similarities = cosine_similarity(user_profile, self.tfidf_matrix).flatten()

        # Exclui itens já avaliados pelo usuário
        self.items_df["score"] = similarities
        candidates = self.items_df[~self.items_df["item_id"].isin(prefs["item_id"])]
        top_items = candidates.sort_values(by="score", ascending=False).head(top_n)

        return [
            {
                "item_id": int(r.item_id),
                "title": r.title,
                "genres": r.genres,
                "score": round(float(r.score), 4)
            }
            for _, r in top_items.iterrows()
        ]