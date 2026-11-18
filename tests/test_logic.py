import pytest

from app import logic


def test_kis_rendeles_szallitasi_dijjal():
    t = logic.calculate_totals([{"product_id": 5, "quantity": 2}])  # 1980 Ft
    assert t == {"subtotal": 1980, "discount": 0, "delivery_fee": 590, "total": 2570}


def test_ingyenes_kiszallitas_kuszobnel():
    t = logic.calculate_totals([{"product_id": 1, "quantity": 2}])  # 5980 Ft
    assert t["delivery_fee"] == 0
    assert t["total"] == 5980


def test_kedvezmeny_10000_felett():
    t = logic.calculate_totals([{"product_id": 2, "quantity": 3}])  # 10470 Ft
    assert t["discount"] == 1047
    assert t["total"] == 10470 - 1047


def test_validalas_osszevonja_az_azonos_termekeket():
    _, _, items = logic.validate_order({
        "customer": "Teszt Elek", "address": "Budapest",
        "items": [{"product_id": 1, "quantity": 1}, {"product_id": 1, "quantity": 2}],
    })
    assert items == [{"product_id": 1, "quantity": 3}]


@pytest.mark.parametrize("payload", [
    None,
    {"customer": "", "address": "X", "items": [{"product_id": 1, "quantity": 1}]},
    {"customer": "A", "address": "", "items": [{"product_id": 1, "quantity": 1}]},
    {"customer": "A", "address": "X", "items": []},
    {"customer": "A", "address": "X", "items": [{"product_id": 99, "quantity": 1}]},
    {"customer": "A", "address": "X", "items": [{"product_id": 1, "quantity": 0}]},
    {"customer": "A", "address": "X", "items": [{"product_id": 1, "quantity": "2"}]},
    {"customer": "A", "address": "X", "items": [{"product_id": 1, "quantity": 21}]},
])
def test_hibas_rendeles_elutasitva(payload):
    with pytest.raises(logic.ValidationError):
        logic.validate_order(payload)


def test_statuszvaltasok():
    assert logic.can_transition("uj", "elkeszites")
    assert logic.can_transition("uj", "torolve")
    assert logic.can_transition("kiszallitas", "kezbesitve")
    assert not logic.can_transition("uj", "kezbesitve")
    assert not logic.can_transition("kezbesitve", "uj")
    assert not logic.can_transition("elkeszites", "torolve")
