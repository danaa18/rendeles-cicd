"""Üzleti logika: termékkatalógus, rendelés validálás, árszámítás, státuszváltás.

Szándékosan független a Flasktól és az adatbázistól, így unit tesztekkel
közvetlenül ellenőrizhető.
"""

PRODUCTS = {
    1: {"id": 1, "name": "Margherita pizza", "price": 2990},
    2: {"id": 2, "name": "Sonkás pizza", "price": 3490},
    3: {"id": 3, "name": "Gyros tál", "price": 3290},
    4: {"id": 4, "name": "Cézár saláta", "price": 2590},
    5: {"id": 5, "name": "Limonádé", "price": 990},
}

# Kedvezmény: ha a részösszeg eléri a határt, 10% kedvezmény jár.
DISCOUNT_THRESHOLD = 10000
DISCOUNT_RATE = 0.20
# Kiszállítási díj: a küszöb alatt fizetendő.
DELIVERY_FEE = 590
FREE_DELIVERY_THRESHOLD = 5000

MAX_QUANTITY = 20

STATUSES = ["uj", "elkeszites", "kiszallitas", "kezbesitve"]
ALLOWED_TRANSITIONS = {
    "uj": {"elkeszites", "torolve"},
    "elkeszites": {"kiszallitas"},
    "kiszallitas": {"kezbesitve"},
    "kezbesitve": set(),
    "torolve": set(),
}


class ValidationError(ValueError):
    """Hibás bemenet (400-as válasz lesz belőle)."""


def validate_order(payload):
    """Ellenőrzi a beérkező rendelést, és normalizált tételeket ad vissza."""
    if not isinstance(payload, dict):
        raise ValidationError("A kérés törzse JSON objektum legyen.")

    customer = str(payload.get("customer", "")).strip()
    address = str(payload.get("address", "")).strip()
    items = payload.get("items")

    if not customer:
        raise ValidationError("A vevő neve kötelező.")
    if not address:
        raise ValidationError("A szállítási cím kötelező.")
    if not isinstance(items, list) or not items:
        raise ValidationError("Legalább egy tétel szükséges.")

    merged = {}
    for item in items:
        if not isinstance(item, dict):
            raise ValidationError("Hibás tétel formátum.")
        pid = item.get("product_id")
        qty = item.get("quantity")
        if pid not in PRODUCTS:
            raise ValidationError(f"Ismeretlen termék: {pid}")
        if not isinstance(qty, int) or isinstance(qty, bool) or qty < 1:
            raise ValidationError("A mennyiség pozitív egész szám legyen.")
        merged[pid] = merged.get(pid, 0) + qty
        if merged[pid] > MAX_QUANTITY:
            raise ValidationError(
                f"Egy termékből legfeljebb {MAX_QUANTITY} db rendelhető."
            )

    normalized = [
        {"product_id": pid, "quantity": qty} for pid, qty in merged.items()
    ]
    return customer, address, normalized


def calculate_totals(items):
    """Részösszeg, kedvezmény, szállítási díj és végösszeg (egész Ft)."""
    subtotal = sum(PRODUCTS[i["product_id"]]["price"] * i["quantity"] for i in items)
    discount = round(subtotal * DISCOUNT_RATE) if subtotal >= DISCOUNT_THRESHOLD else 0
    delivery = 0 if subtotal >= FREE_DELIVERY_THRESHOLD else DELIVERY_FEE
    return {
        "subtotal": subtotal,
        "discount": discount,
        "delivery_fee": delivery,
        "total": subtotal - discount + delivery,
    }


def can_transition(current, new):
    """Igaz, ha a státuszváltás megengedett."""
    return new in ALLOWED_TRANSITIONS.get(current, set())
