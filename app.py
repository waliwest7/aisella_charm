import os
import sqlite3
import json
from flask import Flask, request, jsonify, g
from flask_cors import CORS

# ---------------------------------------------------------------------------
# Aisella Charm — product catalog API
#
# One small Flask app + one SQLite file = one shared database that both
# admin.html and the storefront read from, so an edit made in the admin
# panel shows up for every visitor immediately, on every device.
#
# Costs nothing to run: SQLite is just a file (no paid database service),
# and the whole app fits comfortably on any free-tier host (Render,
# PythonAnywhere, Fly.io, etc. — see DEPLOY.md).
# ---------------------------------------------------------------------------

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "catalog.db")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "changeme")

app = Flask(__name__)
CORS(app)  # allows admin.html / index.html to call this API from any origin

DEFAULT_PRODUCTS = [
    {"id": "n1", "category": "necklace", "tag": "Necklace", "name": "Customized Necklace 1.0", "desc": "High quality steel, engraved with your name, sold per piece.", "price": 12500, "unit": "per piece", "image": ""},
    {"id": "n2", "category": "necklace", "tag": "Necklace", "name": "Customized Necklace 2.0", "desc": "Gift-boxed steel nameplate, ribbon-tied and ready to give.", "price": 12500, "unit": "per piece", "image": ""},
    {"id": "n3", "category": "necklace", "tag": "Necklace", "name": "Customized Necklace 3.0", "desc": "Circular pendant style, high quality steel, name engraved.", "price": 12500, "unit": "per piece", "image": ""},
    {"id": "n4", "category": "necklace", "tag": "Necklace", "name": "Customized Necklace 4.0", "desc": "Vertical bar nameplate on fine steel chain.", "price": 12500, "unit": "per piece", "image": ""},
    {"id": "n5", "category": "necklace", "tag": "Bracelet", "name": "Mini Customized Bracelets", "desc": "Quality steel bracelets, engraved to match your necklace.", "price": 12500, "unit": "per piece", "image": ""},
    {"id": "n6", "category": "necklace", "tag": "Chain", "name": "Jean Chain", "desc": "Layered stainless steel chain, everyday wear.", "price": 5800, "unit": "per piece", "image": ""},
    {"id": "w1", "category": "watch", "tag": "Watch", "name": "Casio Watch", "desc": "Simple and classy, built for everyday use.", "price": 13000, "unit": "each", "image": ""},
    {"id": "w2", "category": "watch", "tag": "Watch", "name": "Casio G-Shock GA-V01", "desc": "Alien eyes G-Shock, the upgrade pick.", "price": 35000, "unit": "each", "image": ""},
    {"id": "w3", "category": "watch", "tag": "Watch", "name": "Poedagar Watch", "desc": "Leather or metal strap available on request.", "price": 26000, "unit": "each", "image": ""},
    {"id": "w4", "category": "watch", "tag": "Watch", "name": "Valenzo Watch", "desc": "Budget-friendly and reliable, a solid daily watch.", "price": 14000, "unit": "each", "image": ""},
    {"id": "w5", "category": "watch", "tag": "Watch", "name": "Gogory Chain & Leather Watch", "desc": "Minimalist dial on a genuine leather strap.", "price": 11500, "unit": "each", "image": ""},
    {"id": "w6", "category": "watch", "tag": "Watch", "name": "Simple Female Watch", "desc": "Slim gold-tone case, everyday elegance.", "price": 7500, "unit": "each", "image": ""},
]


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DB_PATH)
    db.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id TEXT PRIMARY KEY,
            category TEXT NOT NULL,
            tag TEXT NOT NULL,
            name TEXT NOT NULL,
            desc TEXT NOT NULL,
            price REAL NOT NULL,
            unit TEXT NOT NULL,
            image TEXT NOT NULL DEFAULT ''
        )
    """)
    count = db.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if count == 0:
        db.executemany(
            "INSERT INTO products (id, category, tag, name, desc, price, unit, image) "
            "VALUES (:id, :category, :tag, :name, :desc, :price, :unit, :image)",
            DEFAULT_PRODUCTS,
        )
    db.commit()
    db.close()


def row_to_product(row):
    return {
        "id": row["id"],
        "category": row["category"],
        "tag": row["tag"],
        "name": row["name"],
        "desc": row["desc"],
        "price": row["price"],
        "unit": row["unit"],
        "image": row["image"],
    }


def require_admin():
    """Checks the X-Admin-Password header on any request that changes data."""
    supplied = request.headers.get("X-Admin-Password", "")
    return supplied == ADMIN_PASSWORD


# ---------------------------------------------------------------------------
# Public routes — anyone visiting the storefront can read the catalog
# ---------------------------------------------------------------------------

@app.route("/api/products", methods=["GET"])
def list_products():
    db = get_db()
    rows = db.execute("SELECT * FROM products").fetchall()
    return jsonify([row_to_product(r) for r in rows])


# ---------------------------------------------------------------------------
# Admin routes — require the admin password on every write
# ---------------------------------------------------------------------------

@app.route("/api/admin/login", methods=["POST"])
def admin_login():
    data = request.get_json(silent=True) or {}
    if data.get("password") == ADMIN_PASSWORD:
        return jsonify({"ok": True})
    return jsonify({"ok": False, "error": "Incorrect password"}), 401


@app.route("/api/products", methods=["POST"])
def upsert_product():
    if not require_admin():
        return jsonify({"error": "Unauthorized"}), 401
    p = request.get_json(silent=True) or {}
    required = ["id", "category", "tag", "name", "desc", "price", "unit"]
    if not all(k in p for k in required):
        return jsonify({"error": "Missing fields"}), 400
    p.setdefault("image", "")
    db = get_db()
    db.execute(
        """INSERT INTO products (id, category, tag, name, desc, price, unit, image)
           VALUES (:id, :category, :tag, :name, :desc, :price, :unit, :image)
           ON CONFLICT(id) DO UPDATE SET
             category=excluded.category, tag=excluded.tag, name=excluded.name,
             desc=excluded.desc, price=excluded.price, unit=excluded.unit,
             image=excluded.image""",
        p,
    )
    db.commit()
    return jsonify({"ok": True})


@app.route("/api/products/<product_id>", methods=["DELETE"])
def delete_product(product_id):
    if not require_admin():
        return jsonify({"error": "Unauthorized"}), 401
    db = get_db()
    db.execute("DELETE FROM products WHERE id = ?", (product_id,))
    db.commit()
    return jsonify({"ok": True})


@app.route("/api/admin/reset", methods=["POST"])
def reset_products():
    if not require_admin():
        return jsonify({"error": "Unauthorized"}), 401
    db = get_db()
    db.execute("DELETE FROM products")
    db.executemany(
        "INSERT INTO products (id, category, tag, name, desc, price, unit, image) "
        "VALUES (:id, :category, :tag, :name, :desc, :price, :unit, :image)",
        DEFAULT_PRODUCTS,
    )
    db.commit()
    return jsonify({"ok": True})


@app.route("/api/admin/import", methods=["POST"])
def import_products():
    if not require_admin():
        return jsonify({"error": "Unauthorized"}), 401
    data = request.get_json(silent=True)
    if not isinstance(data, list):
        return jsonify({"error": "Expected a JSON array of products"}), 400
    db = get_db()
    db.execute("DELETE FROM products")
    for p in data:
        p.setdefault("image", "")
        db.execute(
            "INSERT INTO products (id, category, tag, name, desc, price, unit, image) "
            "VALUES (:id, :category, :tag, :name, :desc, :price, :unit, :image)",
            p,
        )
    db.commit()
    return jsonify({"ok": True})


@app.route("/api/admin/change-password", methods=["POST"])
def change_password():
    # Kept simple on purpose: with a free, file-based setup there's no user
    # table to update, so the password lives in an environment variable.
    # Changing it means updating ADMIN_PASSWORD on the host and redeploying.
    return jsonify({
        "error": "Password is set via the ADMIN_PASSWORD environment variable "
                 "on the host. Update it there and restart the app."
    }), 400


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


init_db()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
