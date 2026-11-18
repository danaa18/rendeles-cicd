import pytest

from app import create_app

ORDER = {
    "customer": "Teszt Elek",
    "address": "1111 Budapest, Fő utca 1.",
    "items": [{"product_id": 2, "quantity": 3}],
}


@pytest.fixture
def client(tmp_path):
    app = create_app({"DB_PATH": str(tmp_path / "test.db"), "APP_VERSION": "test"})
    return app.test_client()


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json() == {"status": "ok", "version": "test"}


def test_fooldal(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "Rendeléskezelő" in res.get_data(as_text=True)


def test_termekek(client):
    products = client.get("/api/products").get_json()
    assert len(products) == 5
    assert {"id", "name", "price"} <= products[0].keys()


def test_rendeles_letrehozas_es_lekerdezes(client):
    res = client.post("/api/orders", json=ORDER)
    assert res.status_code == 201
    order = res.get_json()
    assert order["status"] == "uj"
    assert order["total"] == 10470 - 1047

    assert client.get(f"/api/orders/{order['id']}").get_json()["customer"] == "Teszt Elek"
    assert len(client.get("/api/orders").get_json()) == 1


def test_hibas_rendeles_400(client):
    res = client.post("/api/orders", json={"customer": "A", "items": []})
    assert res.status_code == 400
    assert "error" in res.get_json()


def test_nem_letezo_rendeles_404(client):
    assert client.get("/api/orders/999").status_code == 404


def test_statusz_folyamat(client):
    oid = client.post("/api/orders", json=ORDER).get_json()["id"]
    url = f"/api/orders/{oid}/status"
    assert client.patch(url, json={"status": "kezbesitve"}).status_code == 409
    for status in ["elkeszites", "kiszallitas", "kezbesitve"]:
        res = client.patch(url, json={"status": status})
        assert res.status_code == 200
        assert res.get_json()["status"] == status
