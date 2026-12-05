from pydantic import BaseModel, Field
from typing import List

class UserCreate(BaseModel):
    name: str = Field(..., example="Ana Silva")

class ItemCreate(BaseModel):
    title: str = Field(..., example="Inception (2010)")
    genres: str = Field(..., example="Action|Sci-Fi|Thriller")

class PreferenceUpdate(BaseModel):
    item_id: int = Field(..., example=1)
    rating: float = Field(..., ge=0.5, le=5.0, example=4.5)

class RecommendationOut(BaseModel):
    item_id: int
    title: str
    genres: str
    score: float