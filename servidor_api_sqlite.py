import sqlite3
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, unquote

DB_NAME = "cinema.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS films (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            director TEXT,
            release_year INTEGER,
            genre TEXT,
            duration_minutes INTEGER,
            rating REAL CHECK(rating >= 0 AND rating <= 10)
        )
    """)
    conn.commit()
    conn.close()

# Crear tabla al arrancar
init_db()

class MyHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/list":
            conn = sqlite3.connect(DB_NAME)
            rows = conn.execute("SELECT title, release_year FROM films ORDER BY release_year").fetchall()
            peliculas = [{"title": r[0], "release_year": r[1]} for r in rows]
            conn.close()
            self._send_json(peliculas)

        elif path.startswith("/api/top/"):
            try:
                n = int(path.split("/")[-1])
            except:
                n = 5
            conn = sqlite3.connect(DB_NAME)
            rows = conn.execute(
                "SELECT title, release_year, rating FROM films ORDER BY rating DESC LIMIT ?",
                (n,)
            ).fetchall()
            peliculas = [{"title": r[0], "release_year": r[1], "rating": r[2]} for r in rows]
            conn.close()
            self._send_json(peliculas)

        elif path == "/":
            html = """
            <!DOCTYPE html>
            <html>
            <head><title>Insertar Película</title></head>
            <body>
                <h1>Formulario de Películas</h1>
                <form action="/api/post" method="post">
                    Título: <input type="text" name="title" required><br>
                    Director: <input type="text" name="director"><br>
                    Año: <input type="number" name="release_year" required><br>
                    Género: <input type="text" name="genre"><br>
                    Duración (minutos): <input type="number" name="duration_minutes"><br>
                    Puntuación (0-10): <input type="number" step="0.1" name="rating" required><br>
                    <input type="submit" value="Insertar">
                </form>
            </body>
            </html>
            """
            self._send_html(html)

        else:
            self.send_error(404, "Ruta no encontrada")

    def do_POST(self):
        if self.path == "/api/post":
            length = int(self.headers.get('Content-Length'))
            body = self.rfile.read(length).decode("utf-8")

            body = unquote(body).replace("+", " ")
            data = {}
            for pair in body.split("&"):
                if "=" in pair:
                    k, v = pair.split("=", 1)
                    data[k] = v

            title = data.get("title", "")
            director = data.get("director", "")
            release_year = data.get("release_year", "")
            genre = data.get("genre", "")
            duration_minutes = data.get("duration_minutes", "")
            rating = data.get("rating", "")

            if not title or not release_year or not rating:
                self._send_json({"error": "Faltan campos obligatorios"}, status=400)
                return

            try:
                conn = sqlite3.connect(DB_NAME)
                conn.execute(
                    "INSERT INTO films (title, director, release_year, genre, duration_minutes, rating) VALUES (?, ?, ?, ?, ?, ?)",
                    (title, director, int(release_year), genre, int(duration_minutes) if duration_minutes else None, float(rating))
                )
                conn.commit()
                conn.close()
                self._send_json({"mensaje": "Película insertada correctamente"}, status=201)
            except Exception as e:
                self._send_json({"error": str(e)}, status=400)
        else:
            self.send_error(404, "Ruta no encontrada")

    def _send_json(self, data, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode("utf-8"))

    def _send_html(self, html, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

if __name__ == "__main__":
    server = HTTPServer(("localhost", 8080), MyHandler)
    print("Servidor corriendo en http://localhost:8080")
    server.serve_forever()
