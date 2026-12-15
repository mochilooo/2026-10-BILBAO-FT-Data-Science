"""
TALLER FLASK - versión práctica en un único archivo
===================================================

Qué incluye:
1. Una ruta principal que devuelve HTML.
2. Una API que devuelve todos los libros en JSON.
3. Búsqueda por ID (parámetro de URL).
4. Búsqueda por título (variable en la URL).
5. Añadir libros mediante POST.
6. Consultas a una base de datos SQLite.

INSTALACIÓN
-----------
En el terminal:

    python -m pip install flask

EJECUCIÓN
---------
Guarda este archivo como taller_flask.py y ejecuta:

    python taller_flask.py

Después abre en el navegador:

    http://127.0.0.1:5000/

IMPORTANTE
----------
Es un ejemplo didáctico. La lista "books" vive en memoria: los libros
añadidos mediante POST se pierden al detener el programa.
La parte SQLite sí guarda sus datos en el archivo books.db.
"""

from pathlib import Path
import sqlite3

from flask import Flask, jsonify, request


# ------------------------------------------------------------
# 1. CREAR LA APLICACIÓN FLASK
# ------------------------------------------------------------

app = Flask(__name__)

# No activar DEBUG en un servidor público.
app.config["DEBUG"] = True


@app.route("/", methods=["GET"])
def home():
    """Página principal: responde con HTML."""
    return """
    <h1>Taller Flask</h1>
    <p>¡Mi primera API funciona!</p>
    <ul>
        <li><a href="/api/v1/resources/books/all">Ver todos los libros (JSON)</a></li>
        <li><a href="/api/v1/resources/book?id=0">Buscar el libro con ID 0</a></li>
        <li><a href="/api/v1/sql/books/all">Ver libros de SQLite (JSON)</a></li>
    </ul>
    """


# ------------------------------------------------------------
# 2. API CON DATOS EN MEMORIA
# ------------------------------------------------------------

# Lista de diccionarios: cada diccionario representa un libro.
books = [
    {
        "id": 0,
        "title": "A Fire Upon the Deep",
        "author": "Vernor Vinge",
        "first_sentence": "The coldsleep itself was dreamless.",
        "published": 1992,
    },
    {
        "id": 1,
        "title": "The Ones Who Walk Away From Omelas",
        "author": "Ursula K. Le Guin",
        "first_sentence": "With a clamor of bells...",
        "published": 1973,
    },
    {
        "id": 2,
        "title": "Dhalgren",
        "author": "Samuel R. Delany",
        "first_sentence": "to wound the autumnal city.",
        "published": 1975,
    },
    {
        "id": 3,
        "title": "The Chain",
        "author": "Jaime G. Páramo",
        "first_sentence": "There were tears on her eyes...",
        "published": 2025,
    },
]


@app.route("/api/v1/resources/books/all", methods=["GET"])
def api_all():
    """Devuelve todos los libros de la lista en formato JSON."""
    return jsonify(books)


# ------------------------------------------------------------
# 3. BÚSQUEDA DE DATOS
# ------------------------------------------------------------

@app.route("/api/v1/resources/book", methods=["GET"])
def api_id():
    """
    Busca por ID usando un parámetro de URL.

    Ejemplo:
    http://127.0.0.1:5000/api/v1/resources/book?id=1
    """
    book_id = request.args.get("id", type=int)

    if book_id is None:
        return jsonify({
            "error": "Falta el parámetro id o no es un número entero."
        }), 400

    for book in books:
        if book["id"] == book_id:
            return jsonify(book)

    return jsonify({"message": "Book not found"}), 404


@app.route("/api/v1/resources/book/title/<string:title>", methods=["GET"])
def get_by_title(title):
    """
    Busca por título usando una variable dentro de la URL.

    Ejemplo:
    /api/v1/resources/book/title/Dhalgren
    """
    for book in books:
        if book["title"].casefold() == title.casefold():
            return jsonify(book)

    return jsonify({"message": "Book not found"}), 404


@app.route("/api/v2/resources/book", methods=["POST"])
def get_by_id_from_json():
    """
    Ejemplo didáctico de lectura de un ID enviado en el cuerpo JSON.

    Se usa POST porque los clientes y herramientas suelen enviar el
    JSON en el cuerpo de una petición POST. En una API real, para leer
    recursos normalmente se preferiría GET con query parameters.
    """
    data = request.get_json(silent=True) or {}
    book_id = data.get("id")

    if book_id is None:
        return jsonify({"error": "El JSON debe incluir el campo id."}), 400

    try:
        book_id = int(book_id)
    except (TypeError, ValueError):
        return jsonify({"error": "El campo id debe ser un número entero."}), 400

    for book in books:
        if book["id"] == book_id:
            return jsonify(book)

    return jsonify({"message": "Book not found"}), 404


@app.route("/api/v1/resources/book", methods=["POST"])
def post_book():
    """
    Añade un libro a la lista en memoria.

    Para probarlo, envía un POST con este JSON:
    {
        "id": 4,
        "title": "Nuevo libro",
        "author": "Yeray",
        "published": 2026
    }
    """
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Envía un objeto JSON en el cuerpo."}), 400

    required_fields = {"id", "title", "author"}
    missing_fields = required_fields - data.keys()

    if missing_fields:
        return jsonify({
            "error": "Faltan campos obligatorios.",
            "missing_fields": sorted(missing_fields),
        }), 400

    try:
        new_id = int(data["id"])
    except (TypeError, ValueError):
        return jsonify({"error": "id debe ser un número entero."}), 400

    if any(book["id"] == new_id for book in books):
        return jsonify({"error": "Ya existe un libro con ese id."}), 409

    new_book = dict(data)
    new_book["id"] = new_id
    books.append(new_book)

    return jsonify(new_book), 201


# ------------------------------------------------------------
# 4. API CON BASE DE DATOS SQL (SQLite)
# ------------------------------------------------------------

DB_PATH = Path(__file__).with_name("books.db")


def init_database():
    """
    Crea la tabla si no existe e introduce unos datos de ejemplo
    únicamente cuando la tabla está vacía.
    """
    with sqlite3.connect(DB_PATH) as connection:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                published INTEGER,
                first_sentence TEXT
            )
        """)

        cursor.execute("SELECT COUNT(*) FROM books")
        number_of_books = cursor.fetchone()[0]

        if number_of_books == 0:
            sample_books = [
                (0, "A Fire Upon the Deep", "Vernor Vinge", 1992,
                 "The coldsleep itself was dreamless."),
                (1, "The Ones Who Walk Away From Omelas", "Ursula K. Le Guin",
                 1973, "With a clamor of bells..."),
                (2, "Dhalgren", "Samuel R. Delany", 1975,
                 "to wound the autumnal city."),
                (3, "The Chain", "Jaime G. Páramo", 2025,
                 "There were tears on her eyes..."),
            ]

            cursor.executemany("""
                INSERT INTO books (id, title, author, published, first_sentence)
                VALUES (?, ?, ?, ?, ?)
            """, sample_books)


@app.route("/api/v1/sql/books/all", methods=["GET"])
def sql_get_all():
    """Devuelve todos los libros guardados en SQLite."""
    with sqlite3.connect(DB_PATH) as connection:
        connection.row_factory = sqlite3.Row
        cursor = connection.cursor()
        cursor.execute("SELECT * FROM books")
        result = [dict(row) for row in cursor.fetchall()]

    return jsonify({"books": result})


@app.route("/api/v1/sql/book/author/<string:author>", methods=["GET"])
def sql_get_by_author(author):
    """Busca libros por autor. El ? evita construir SQL con texto del usuario."""
    with sqlite3.connect(DB_PATH) as connection:
        connection.row_factory = sqlite3.Row
        cursor = connection.cursor()
        cursor.execute(
            "SELECT * FROM books WHERE author = ?",
            (author,),
        )
        result = [dict(row) for row in cursor.fetchall()]

    return jsonify({"books": result})


@app.route("/api/v1/sql/books/filter", methods=["GET"])
def sql_filter_books():
    """
    Filtra por los parámetros opcionales id, published y author.

    Ejemplos:
    /api/v1/sql/books/filter?published=1975
    /api/v1/sql/books/filter?author=Samuel%20R.%20Delany
    /api/v1/sql/books/filter?id=2&published=1975
    """
    book_id = request.args.get("id", type=int)
    published = request.args.get("published", type=int)
    author = request.args.get("author")

    filters = []
    values = []

    if book_id is not None:
        filters.append("id = ?")
        values.append(book_id)

    if published is not None:
        filters.append("published = ?")
        values.append(published)

    if author:
        filters.append("author = ?")
        values.append(author)

    if not filters:
        return jsonify({
            "error": "Indica al menos un filtro: id, published o author."
        }), 400

    query = "SELECT * FROM books WHERE " + " AND ".join(filters)

    with sqlite3.connect(DB_PATH) as connection:
        connection.row_factory = sqlite3.Row
        cursor = connection.cursor()
        cursor.execute(query, values)
        result = [dict(row) for row in cursor.fetchall()]

    return jsonify({"books": result})


# ------------------------------------------------------------
# 5. ARRANCAR EL SERVIDOR
# ------------------------------------------------------------

if __name__ == "__main__":
    init_database()
    print(f"Base de datos SQLite: {DB_PATH}")
    print("Servidor disponible en http://127.0.0.1:5000/")
    app.run()
