"""Telepítés utáni füstteszt (Definition of Done ellenőrzése).

Használat: python3 smoke_test.py <base_url> <elvart_verzio>

Igazolja, hogy a célkörnyezetben elindult artifact
  1) válaszol és egészséges,
  2) pontosan az a build, amit a pipeline most készített (verzió egyezik),
  3) elérhetővé teszi az üzleti funkcióit (termékek, rendelés felvétele, lekérdezése).
"""
import json
import sys
import time
import urllib.error
import urllib.request


def request(method, url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=5) as res:
        raw = res.read().decode()
        ctype = res.headers.get("Content-Type", "")
        return res.status, (json.loads(raw) if "json" in ctype else raw)


def wait_for_health(base, timeout=60):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            status, body = request("GET", f"{base}/health")
            if status == 200 and body.get("status") == "ok":
                return body
        except (urllib.error.URLError, ConnectionError, OSError):
            pass
        time.sleep(2)
    raise SystemExit(f"HIBA: az alkalmazás {timeout} mp alatt sem lett egészséges")


def check(cond, msg):
    if not cond:
        raise SystemExit(f"HIBA: {msg}")
    print(f"  OK  {msg}")


def main():
    base, expected_version = sys.argv[1].rstrip("/"), sys.argv[2]
    print(f"Füstteszt: {base} (elvárt verzió: {expected_version})")

    health = wait_for_health(base)
    check(health.get("version") == expected_version,
          f"a futó verzió az új build ({health.get('version')})")

    status, page = request("GET", f"{base}/")
    check(status == 200 and "Rendeléskezelő" in page, "a webes felület elérhető")

    status, products = request("GET", f"{base}/api/products")
    check(status == 200 and len(products) > 0, "a termékkatalógus elérhető")

    order = {"customer": "Smoke Test", "address": "Pipeline utca 1.",
             "items": [{"product_id": products[0]["id"], "quantity": 1}]}
    status, created = request("POST", f"{base}/api/orders", order)
    check(status == 201 and created["total"] > 0, f"rendelés felvehető (#{created.get('id')})")

    status, fetched = request("GET", f"{base}/api/orders/{created['id']}")
    check(status == 200 and fetched["customer"] == "Smoke Test", "a rendelés visszaolvasható")

    print("Füstteszt sikeres: az artifact fut és elérhetők az üzleti funkciók.")


if __name__ == "__main__":
    main()
