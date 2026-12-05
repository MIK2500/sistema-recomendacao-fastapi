from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_full_recommendation_flow():
    # 1. Criar usuário
    res_user = client.post("/users", json={"name": "Carlos"})
    assert res_user.status_code == 201
    user_id = res_user.json()["user_id"]

    # 2. Criar itens
    i1 = client.post("/items", json={"title": "Matrix", "genres": "Action|Sci-Fi"}).json()["item_id"]
    i2 = client.post("/items", json={"title": "Blade Runner", "genres": "Sci-Fi|Thriller"}).json()["item_id"]
    i3 = client.post("/items", json={"title": "Toy Story", "genres": "Animation|Comedy"}).json()["item_id"]

    # 3. Atualizar preferência (Carlos gosta de Sci-Fi)
    res_pref = client.put(f"/users/{user_id}/preferences", json={"item_id": i1, "rating": 5.0})
    assert res_pref.status_code == 200

    # 4. Obter recomendações (Blade Runner deve vir antes de Toy Story)
    res_rec = client.get(f"/users/{user_id}/recommendations?top_n=2")
    assert res_rec.status_code == 200
    recs = res_rec.json()
    assert recs[0]["title"] == "Blade Runner"