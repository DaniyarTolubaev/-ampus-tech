# Campus Tech

Campus Tech is an online catalog for technology and accessories. It provides a web interface to create, read, update, and delete locally owned products. Product data is stored in this application's SQLite database and exposed as JSON through a REST API. When configured, the site also requests the partner's catalog from the partner REST API on the backend.

## Run locally

Requires Python 3. No third-party packages are needed.

```bash
python3 app.py
```

Open http://localhost:8000. Products are saved in `campus_tech.sqlite3` next to the application. Optional environment settings:

```bash
PORT=8000
CAMPUS_DB=/path/to/campus_tech.sqlite3
PARTNER_API_URL=https://partner.example.com
```

The partner address is not needed to run local catalog features. If the partner service is unavailable, the local catalog remains usable and the page shows a status message.

## REST API

| Method | Path | Result |
| --- | --- | --- |
| `GET` | `/api/products` | All locally owned products |
| `GET` | `/api/products/{id}` | One product, or `404` |
| `GET` | `/health` | Service health status |

Example `GET /api/products` response:

```json
[
  {
    "id": 1,
    "name": "USB-C Hub",
    "description": "Seven-port adapter",
    "price": 39.99,
    "category": "Accessories"
  }
]
```

The partner integration expects `GET {PARTNER_API_URL}/api/products` to return either a JSON array or an object with a `products` array. Each product should contain `name`, `description`, `price`, and `category`; an `id` is recommended.

## Project structure

```text
app.py                 HTTP routes, HTML rendering, and partner API client
campus_store.py        SQLite database operations
templates/             Web page templates
static/style.css       Page styles
screenshots/           Screenshots of the REST API and integrated catalog
campus_tech.sqlite3    Created automatically when the app starts
```

## Architecture

```text
Browser ── HTTP ──> Campus Tech (this app) ──> Campus Tech SQLite database
                            │
                            └── backend GET /api/products ──> Campus Essentials API ──> partner database

Campus Essentials also calls Campus Tech GET /api/products.
```

## Assignment details

- Student ID: 73588
- Partner student ID: 73495
- Partner GitHub repository: https://github.com/vistula-team-project-73495/campus-essentials
- Campus Tech deployed URL: https://campus-tech-daniyar.onrender.com
- Campus Tech REST API URL: https://campus-tech-daniyar.onrender.com/api/products
- Partner deployed application URL: https://campus-essentials-frontend.onrender.com/
- Partner REST API URL: https://campus-essentials-1.onrender.com/api/products

## Screenshots

The first image shows the Campus Tech REST API returning local products. The second shows the Campus Tech web interface with local and partner products displayed in separate sections.

![Campus Tech REST API response](screenshots/campus-tech-api.png)

![Campus Tech with local and partner product catalogs](screenshots/campus-tech-with-partner.png)
