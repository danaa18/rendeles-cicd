"""Rendeléskezelő mini alkalmazás (Flask)."""
import json
import os

from flask import Flask, jsonify, render_template, request

from . import db, logic


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(
        DB_PATH=os.environ.get("DB_PATH", "/data/orders.db"),
        APP_VERSION=os.environ.get("APP_VERSION", "dev"),
    )
    if config:
        app.config.update(config)

    db_dir = os.path.dirname(app.config["DB_PATH"])
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    db.init_db(app.config["DB_PATH"])
    app.teardown_appcontext(db.close_db)

    @app.errorhandler(logic.ValidationError)
    def handle_validation(err):
        return jsonify(error=str(err)), 400

    @app.get("/")
    def index():
        return render_template("index.html", version=app.config["APP_VERSION"])

    @app.get("/health")
    def health():
        # Az adatbázis elérhetőségét is ellenőrizzük, nem csak a processzt.
        db.get_db().execute("SELECT 1").fetchone()
        return jsonify(status="ok", version=app.config["APP_VERSION"])

    @app.get("/api/products")
    def list_products():
        return jsonify(list(logic.PRODUCTS.values()))

    @app.post("/api/orders")
    def create_order():
        customer, address, items = logic.validate_order(request.get_json(silent=True))
        totals = logic.calculate_totals(items)
        conn = db.get_db()
        cur = conn.execute(
            "INSERT INTO orders (customer, address, items, subtotal, discount,"
            " delivery_fee, total) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (customer, address, json.dumps(items), totals["subtotal"],
             totals["discount"], totals["delivery_fee"], totals["total"]),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM orders WHERE id = ?", (cur.lastrowid,)).fetchone()
        return jsonify(db.row_to_order(row)), 201

    @app.get("/api/orders")
    def list_orders():
        rows = db.get_db().execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
        return jsonify([db.row_to_order(r) for r in rows])

    @app.get("/api/orders/<int:order_id>")
    def get_order(order_id):
        row = db.get_db().execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        if row is None:
            return jsonify(error="A rendelés nem található."), 404
        return jsonify(db.row_to_order(row))

    @app.patch("/api/orders/<int:order_id>/status")
    def update_status(order_id):
        payload = request.get_json(silent=True) or {}
        new_status = payload.get("status")
        conn = db.get_db()
        row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        if row is None:
            return jsonify(error="A rendelés nem található."), 404
        if not logic.can_transition(row["status"], new_status):
            return jsonify(
                error=f"Nem megengedett státuszváltás: {row['status']} -> {new_status}"
            ), 409
        conn.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order_id))
        conn.commit()
        row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        return jsonify(db.row_to_order(row))

    return app
