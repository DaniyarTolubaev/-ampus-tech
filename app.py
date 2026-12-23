"""Campus Tech web application and read-only product REST API."""

import json
import os
import urllib.error
import urllib.request
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

import campus_store


ROOT = Path(__file__).resolve().parent
PORT = int(os.environ.get("PORT", "8000"))
PARTNER_API_URL = os.environ.get("PARTNER_API_URL", "").rstrip("/")


def read_template(name):
    return (ROOT / "templates" / name).read_text(encoding="utf-8")


def product_cards(products, editable=False):
    if not products:
        return '<p class="empty">No products yet. Add your first product above.</p>' if editable else '<p class="empty">No partner products are available.</p>'
    cards = []
    for product in products:
        name = escape(str(product.get("name", "")))
        category = escape(str(product.get("category", "")))
        description = escape(str(product.get("description", "")))
        try:
            price = float(product.get("price", 0))
        except (ValueError, TypeError):
            price = 0
        actions = ""
        if editable:
            product_id = int(product["id"])
            actions = '<div class="actions"><a href="/products/%d/edit">Edit</a><form method="post" action="/products/%d/delete" onsubmit="return confirm(\'Delete this product?\')"><button class="button delete">Delete</button></form></div>' % (product_id, product_id)
        cards.append('<article class="card"><h3>%s</h3><div class="muted">%s</div><p class="description">%s</p><div class="price">$%.2f</div>%s</article>' % (name, category, description, price, actions))
    return "".join(cards)


def fetch_partner_products():
    if not PARTNER_API_URL:
        return [], "Partner API address is not configured yet."
    try:
        request = urllib.request.Request(PARTNER_API_URL + "/api/products", headers={"Accept": "application/json"})
        with urllib.request.urlopen(request, timeout=3) as response:
            data = json.loads(response.read().decode("utf-8"))
        if isinstance(data, dict):
            data = data.get("products", [])
        if not isinstance(data, list):
            raise ValueError("Unexpected partner API format")
        return data, None
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return [], "Partner catalog is temporarily unavailable; your catalog still works."


def form_data(handler):
    length = int(handler.headers.get("Content-Length", "0"))
    values = parse_qs(handler.rfile.read(length).decode("utf-8"), keep_blank_values=True)
    data = {field: values.get(field, [""])[0].strip() for field in ("name", "description", "price", "category")}
    try:
        price = float(data["price"])
        if not data["name"] or len(data["name"]) > 120 or len(data["description"]) > 1000 or len(data["category"]) > 80 or price < 0:
            raise ValueError()
    except (ValueError, TypeError):
        return None
    data["price"] = round(price, 2)
    data["category"] = data["category"] or "Accessories"
    return data


class Handler(BaseHTTPRequestHandler):
    def send_body(self, status, body, content_type="text/html; charset=utf-8"):
        raw = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(raw)

    def redirect_home(self):
        self.send_response(303)
        self.send_header("Location", "/")
        self.end_headers()

    def do_GET(self):
        path = unquote(urlparse(self.path).path).rstrip("/") or "/"
        if path == "/health":
            return self.send_body(200, json.dumps({"status": "ok"}), "application/json; charset=utf-8")
        if path == "/api/products":
            return self.send_body(200, json.dumps(campus_store.all_products()), "application/json; charset=utf-8")
        if path.startswith("/api/products/"):
            try:
                product_id = int(path.rsplit("/", 1)[1])
            except ValueError:
                return self.send_body(400, json.dumps({"error": "Invalid product id"}), "application/json; charset=utf-8")
            product = campus_store.get_product(product_id)
            if not product:
                return self.send_body(404, json.dumps({"error": "Product not found"}), "application/json; charset=utf-8")
            return self.send_body(200, json.dumps(product), "application/json; charset=utf-8")
        if path.startswith("/static/"):
            asset = (ROOT / path.lstrip("/")).resolve()
            try:
                asset.relative_to(ROOT / "static")
                body = asset.read_bytes()
            except (ValueError, OSError):
                return self.send_body(404, "Not found")
            return self.send_body(200, body, "text/css; charset=utf-8")
        if path.startswith("/products/") and path.endswith("/edit"):
            try:
                product_id = int(path.split("/")[2])
            except ValueError:
                return self.send_body(400, "Invalid product id")
            product = campus_store.get_product(product_id)
            if not product:
                return self.send_body(404, "Product not found")
            template = read_template("edit.html")
            replacements = {"{{ID}}": str(product_id), "{{NAME}}": escape(product["name"], quote=True),
                            "{{DESCRIPTION}}": escape(product["description"]), "{{PRICE}}": "%.2f" % product["price"],
                            "{{CATEGORY}}": escape(product["category"], quote=True)}
            for key, value in replacements.items():
                template = template.replace(key, value)
            return self.send_body(200, template)
        if path == "/":
            partner, error = fetch_partner_products()
            template = read_template("index.html")
            template = template.replace("{{OUR_PRODUCTS}}", product_cards(campus_store.all_products(), True))
            notice = '<p class="notice">%s</p>' % escape(error) if error else ""
            template = template.replace("{{PARTNER_NOTICE}}", notice)
            template = template.replace("{{PARTNER_PRODUCTS}}", product_cards(partner))
            return self.send_body(200, template)
        return self.send_body(404, "Not found")

    def do_POST(self):
        path = unquote(urlparse(self.path).path).rstrip("/")
        if path == "/products" or (path.startswith("/products/") and path.endswith("/edit")):
            data = form_data(self)
            if data is None:
                return self.send_body(400, "Check the product name, price, category, and description.")
            if path == "/products":
                campus_store.create_product(data)
            else:
                try:
                    product_id = int(path.split("/")[2])
                except ValueError:
                    return self.send_body(400, "Invalid product id")
                if not campus_store.update_product(product_id, data):
                    return self.send_body(404, "Product not found")
            return self.redirect_home()
        if path.startswith("/products/") and path.endswith("/delete"):
            try:
                product_id = int(path.split("/")[2])
            except ValueError:
                return self.send_body(400, "Invalid product id")
            if not campus_store.delete_product(product_id):
                return self.send_body(404, "Product not found")
            return self.redirect_home()
        return self.send_body(404, "Not found")


if __name__ == "__main__":
    campus_store.initialize()
    print("Campus Tech running on http://localhost:%s" % PORT)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
