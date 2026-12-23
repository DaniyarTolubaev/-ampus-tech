"""SQLite storage for Campus Tech's locally owned products."""

import os
import sqlite3
from pathlib import Path


DEFAULT_DB = Path(__file__).resolve().with_name("campus_tech.sqlite3")
DB_PATH = os.environ.get("CAMPUS_DB", str(DEFAULT_DB))


def connect():
    db = sqlite3.connect(DB_PATH, timeout=10)
    db.row_factory = sqlite3.Row
    return db


def initialize():
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            price REAL NOT NULL CHECK(price >= 0),
            category TEXT NOT NULL DEFAULT 'Accessories'
        )""")


def all_products():
    with connect() as db:
        return [dict(row) for row in db.execute("SELECT * FROM products ORDER BY id DESC")]


def get_product(product_id):
    with connect() as db:
        row = db.execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()
        return dict(row) if row else None


def create_product(data):
    with connect() as db:
        cursor = db.execute("INSERT INTO products(name,description,price,category) VALUES(?,?,?,?)",
                            (data["name"], data["description"], data["price"], data["category"]))
        return get_product(cursor.lastrowid)


def update_product(product_id, data):
    with connect() as db:
        cursor = db.execute("UPDATE products SET name=?,description=?,price=?,category=? WHERE id=?",
                            (data["name"], data["description"], data["price"], data["category"], product_id))
        return cursor.rowcount > 0


def delete_product(product_id):
    with connect() as db:
        cursor = db.execute("DELETE FROM products WHERE id=?", (product_id,))
        return cursor.rowcount > 0
