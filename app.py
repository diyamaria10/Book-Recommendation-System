import random
import sqlite3
from pathlib import Path

from flask import Flask, flash, g, redirect, render_template, request, url_for

app = Flask(__name__)
# Needed by Flask to show temporary flash messages (e.g., "Book added!")
app.config["SECRET_KEY"] = "bookhaven-dev-secret-key"

# Always store books.db right next to app.py
BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "books.db"

SITE_NAME = "BookHaven"
TAGLINE = "Explore stories, discover new authors, and find books that match your mood."

# All 10 genres for BookHaven
GENRES = [
    "Fiction",
    "Mystery",
    "Romance",
    "Fantasy",
    "Science Fiction",
    "Thriller",
    "Self-Help",
    "Biography",
    "History",
    "Horror",
]

# Starter books inserted into books.db only when the table is empty
SEED_BOOKS = [
    ("To Kill a Mockingbird", "Harper Lee", "Fiction", 1960, 4.8,
     "A moving classic about justice, empathy, and growing up in the American South."),
    ("The Kite Runner", "Khaled Hosseini", "Fiction", 2003, 4.6,
     "A powerful story of friendship, betrayal, and redemption set in Afghanistan."),
    ("And Then There Were None", "Agatha Christie", "Mystery", 1939, 4.7,
     "Ten strangers are invited to a remote island where secrets turn deadly."),
    ("The Thursday Murder Club", "Richard Osman", "Mystery", 2020, 4.3,
     "Four witty friends in a retirement village investigate unsolved crimes."),
    ("Pride and Prejudice", "Jane Austen", "Romance", 1813, 4.7,
     "Sharp wit, family drama, and a timeless slow-burn romance."),
    ("The Notebook", "Nicholas Sparks", "Romance", 1996, 4.2,
     "A heartfelt love story remembered through the pages of an old journal."),
    ("The Hobbit", "J.R.R. Tolkien", "Fantasy", 1937, 4.8,
     "A reluctant homebody joins a grand quest for treasure and courage."),
    ("The House in the Cerulean Sea", "TJ Klune", "Fantasy", 2020, 4.6,
     "A cozy, hopeful fantasy about found family and kindness."),
    ("Dune", "Frank Herbert", "Science Fiction", 1965, 4.7,
     "An epic tale of desert survival, politics, and destiny on Arrakis."),
    ("Project Hail Mary", "Andy Weir", "Science Fiction", 2021, 4.9,
     "A lone astronaut wakes up with amnesia and a mission to save Earth."),
    ("The Silent Patient", "Alex Michaelides", "Thriller", 2019, 4.4,
     "A psychological thriller about a famous painter who stops speaking."),
    ("Gone Girl", "Gillian Flynn", "Thriller", 2012, 4.3,
     "A twist-filled mystery following a sudden disappearance on an anniversary."),
    ("Atomic Habits", "James Clear", "Self-Help", 2018, 4.7,
     "A practical guide to building good habits through tiny daily changes."),
    ("Deep Work", "Cal Newport", "Self-Help", 2016, 4.4,
     "Strategies for staying focused and doing meaningful work in a distracted world."),
    ("Becoming", "Michelle Obama", "Biography", 2018, 4.6,
     "An inspiring memoir tracing a journey from Chicago to the White House."),
    ("Steve Jobs", "Walter Isaacson", "Biography", 2011, 4.5,
     "An in-depth portrait of the creative, demanding co-founder of Apple."),
    ("Sapiens", "Yuval Noah Harari", "History", 2011, 4.5,
     "A big-picture look at how humans shaped cultures, cities, and ideas."),
    ("The Diary of a Young Girl", "Anne Frank", "History", 1947, 4.7,
     "An unforgettable firsthand account written during World War II."),
    ("Dracula", "Bram Stoker", "Horror", 1897, 4.4,
     "The gothic tale of letters, shadows, and a centuries-old vampire."),
    ("The Shining", "Stephen King", "Horror", 1977, 4.6,
     "A chilling winter stay at an isolated mountain hotel."),
]


# ---------- Database Helpers ----------
def get_db():
    """Open one SQLite connection per request and reuse it."""
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        # Lets us access columns by name (book["title"] / book.title)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception):
    """Automatically close the database connection after each request."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create the books table and add starter books if it is empty."""
    conn = sqlite3.connect(DATABASE)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            genre TEXT NOT NULL,
            year INTEGER NOT NULL,
            rating REAL NOT NULL,
            description TEXT DEFAULT ''
        )
        """
    )
    count = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    if count == 0:
        conn.executemany(
            """
            INSERT INTO books (title, author, genre, year, rating, description)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            SEED_BOOKS,
        )
    conn.commit()
    conn.close()


def get_total_books(db):
    return db.execute("SELECT COUNT(*) FROM books").fetchone()[0]


def validate_book_form(form):
    """Check form inputs and return (cleaned_data, errors)."""
    title = form.get("title", "").strip()
    author = form.get("author", "").strip()
    genre = form.get("genre", "").strip()
    year_raw = form.get("year", "").strip()
    rating_raw = form.get("rating", "").strip()
    description = form.get("description", "").strip()

    errors = []
    if not title:
        errors.append("Title is required.")
    if not author:
        errors.append("Author is required.")
    if genre not in GENRES:
        errors.append("Please choose a valid genre.")

    year = None
    try:
        year = int(year_raw)
        if not (1000 <= year <= 2100):
            errors.append("Year must be between 1000 and 2100.")
    except ValueError:
        errors.append("Year must be a valid whole number.")

    rating = None
    try:
        rating = float(rating_raw)
        if not (1.0 <= rating <= 5.0):
            errors.append("Rating must be between 1.0 and 5.0.")
    except ValueError:
        errors.append("Rating must be a number between 1.0 and 5.0.")

    data = {
        "title": title,
        "author": author,
        "genre": genre,
        "year": year_raw if year is None else year,
        "rating": rating_raw if rating is None else round(rating, 1),
        "description": description,
    }
    return data, errors


# ---------- READ: Homepage ----------
@app.route("/")
def home():
    db = get_db()
    books = db.execute("SELECT * FROM books ORDER BY id ASC").fetchall()
    return render_template(
        "index.html",
        site_name=SITE_NAME,
        tagline=TAGLINE,
        genres=GENRES,
        books=books,
        total_books=len(books),
        search_query="",
        selected_genre=None,
    )


# ---------- READ: Filter by Genre ----------
@app.route("/genre/<genre>")
def filter_by_genre(genre):
    db = get_db()
    filtered_books = db.execute(
        "SELECT * FROM books WHERE LOWER(genre) = LOWER(?) ORDER BY rating DESC, title ASC",
        (genre,),
    ).fetchall()
    return render_template(
        "index.html",
        site_name=SITE_NAME,
        tagline=TAGLINE,
        genres=GENRES,
        books=filtered_books,
        total_books=get_total_books(db),
        search_query="",
        selected_genre=genre,
    )


# ---------- READ: Search ----------
@app.route("/search")
def search_books():
    db = get_db()
    raw_query = request.args.get("q", "").strip()

    if not raw_query:
        matching_books = db.execute("SELECT * FROM books ORDER BY id ASC").fetchall()
    else:
        like_query = f"%{raw_query.lower()}%"
        matching_books = db.execute(
            """
            SELECT * FROM books
            WHERE LOWER(title) LIKE ?
               OR LOWER(author) LIKE ?
               OR LOWER(genre) LIKE ?
               OR LOWER(description) LIKE ?
            ORDER BY rating DESC, title ASC
            """,
            (like_query, like_query, like_query, like_query),
        ).fetchall()

    return render_template(
        "index.html",
        site_name=SITE_NAME,
        tagline=TAGLINE,
        genres=GENRES,
        books=matching_books,
        total_books=get_total_books(db),
        selected_genre=None,
        search_query=raw_query,
    )

def get_recommendations(db, book):
    """Return 3 similar books: same author scores 2, same genre scores 1."""
    return db.execute(
        """
        SELECT * FROM books
        WHERE id != ?
        ORDER BY (author = ?) * 2 + (genre = ?) DESC, rating DESC
        LIMIT 3
        """,
        (book["id"], book["author"], book["genre"]),
    ).fetchall()




# ---------- READ: Single Book Details ----------
@app.route("/book/<int:book_id>")
def book_details(book_id):
    db = get_db()
    book = db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    if book is None:
        return "<h1>Book not found</h1><p><a href='/'>Back to BookHaven</a></p>", 404

    return render_template(
        "book_details.html",
        site_name=SITE_NAME,
        book=book,
        is_surprise=False,
        recommendations=get_recommendations(db, book),
    )


# ---------- READ: Random Book Recommendation ----------
@app.route("/surprise")
def surprise_book():
    db = get_db()
    books = db.execute("SELECT * FROM books").fetchall()
    if not books:
        flash("Add a book first to get a surprise recommendation.", "error")
        return redirect(url_for("add_book"))

    book = random.choice(books)
    return render_template(
        "book_details.html",
        site_name=SITE_NAME,
        book=book,
        is_surprise=True,
        recommendations=get_recommendations(db, book),
    )


# ---------- CREATE: Add a New Book ----------
@app.route("/add", methods=["GET", "POST"])
def add_book():
    if request.method == "POST":
        data, errors = validate_book_form(request.form)
        if errors:
            for error in errors:
                flash(error, "error")
            return render_template(
                "book_form.html",
                site_name=SITE_NAME,
                genres=GENRES,
                mode="add",
                book=data,
            ), 400

        db = get_db()
        db.execute(
            """
            INSERT INTO books (title, author, genre, year, rating, description)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                data["title"],
                data["author"],
                data["genre"],
                data["year"],
                data["rating"],
                data["description"],
            ),
        )
        db.commit()
        flash(f'Added "{data["title"]}" to BookHaven.', "success")
        return redirect(url_for("home") + "#explore")

    return render_template(
        "book_form.html",
        site_name=SITE_NAME,
        genres=GENRES,
        mode="add",
        book={},
    )


# ---------- UPDATE: Edit an Existing Book ----------
@app.route("/book/<int:book_id>/edit", methods=["GET", "POST"])
def edit_book(book_id):
    db = get_db()
    existing = db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    if existing is None:
        return "<h1>Book not found</h1><p><a href='/'>Back to BookHaven</a></p>", 404

    if request.method == "POST":
        data, errors = validate_book_form(request.form)
        if errors:
            for error in errors:
                flash(error, "error")
            data["id"] = book_id
            return render_template(
                "book_form.html",
                site_name=SITE_NAME,
                genres=GENRES,
                mode="edit",
                book=data,
            ), 400

        db.execute(
            """
            UPDATE books
            SET title = ?, author = ?, genre = ?, year = ?, rating = ?, description = ?
            WHERE id = ?
            """,
            (
                data["title"],
                data["author"],
                data["genre"],
                data["year"],
                data["rating"],
                data["description"],
                book_id,
            ),
        )
        db.commit()
        flash(f'Updated "{data["title"]}".', "success")
        return redirect(url_for("book_details", book_id=book_id))

    return render_template(
        "book_form.html",
        site_name=SITE_NAME,
        genres=GENRES,
        mode="edit",
        book=existing,
    )


# ---------- DELETE: Remove a Book ----------
@app.route("/book/<int:book_id>/delete", methods=["POST"])
def delete_book(book_id):
    db = get_db()
    existing = db.execute("SELECT title FROM books WHERE id = ?", (book_id,)).fetchone()
    if existing is None:
        flash("Book not found.", "error")
    else:
        db.execute("DELETE FROM books WHERE id = ?", (book_id,))
        db.commit()
        flash(f'Removed "{existing["title"]}" from BookHaven.', "success")
    return redirect(url_for("home") + "#explore")


@app.route("/about")
def about():
    return "BookHaven helps you discover your next favourite read."

# ---------- READ: Find a book using filters ----------
@app.route("/find")
def find_book():
    genre = request.args.get("genre", "")
    rating = request.args.get("rating", "0")
    era = request.args.get("era", "")
    book = None
    exact = True

    if request.args:  # the form was submitted
        books = get_db().execute("SELECT * FROM books").fetchall()

        def score(b):
            """One point for each filter the book matches."""
            points = 0
            points += not genre or b["genre"] == genre
            points += b["rating"] >= request.args.get("rating", 0, type=float)
            points += (not era or (era == "classic" and b["year"] < 2000)
                       or (era == "recent" and b["year"] >= 2000))
            return points

        if books:
            best = max(score(b) for b in books)
            matches = [b for b in books if score(b) == best]
            last = request.args.get("last", type=int)
            book = random.choice([b for b in matches if b["id"] != last] or matches)
            exact = best == 3

    return render_template(
        "finder.html", site_name=SITE_NAME, genres=GENRES, book=book,
        exact=exact, genre=genre, rating=rating, era=era,
    )


# Create books.db and seed starter books on startup
init_db()

if __name__ == "__main__":
    app.run(debug=True, port=5023)
