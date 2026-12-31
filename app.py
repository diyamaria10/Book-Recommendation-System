import random
import sqlite3
from pathlib import Path

from flask import Flask, flash, g, redirect, render_template, request,session, url_for
from book_info import BOOK_INFO
from overviews import OVERVIEWS

app = Flask(__name__)
app.jinja_env.globals["book_info"] = BOOK_INFO
app.jinja_env.globals["overviews"] = OVERVIEWS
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
         ("The Alchemist", "Paulo Coelho", "Fiction", 1988, 4.3,
     "A shepherd follows a dream across the desert."),
    ("The Hound of the Baskervilles", "Arthur Conan Doyle", "Mystery", 1902, 4.6,
     "Sherlock Holmes faces a legendary hound on the moor."),
    ("Jane Eyre", "Charlotte Brontë", "Romance", 1847, 4.6,
     "A governess seeks love without giving up her self-respect."),
    ("Harry Potter and the Philosopher's Stone", "J.K. Rowling", "Fantasy", 1997, 4.8,
     "A boy discovers he is a wizard."),
    ("The Martian", "Andy Weir", "Science Fiction", 2011, 4.7,
     "A stranded astronaut fights to survive on Mars."),
    ("The Da Vinci Code", "Dan Brown", "Thriller", 2003, 4.1,
     "A museum murder leads to a trail of hidden clues."),
    ("The 7 Habits of Highly Effective People", "Stephen R. Covey", "Self-Help", 1989, 4.4,
     "Principles for personal and working life."),
    ("Long Walk to Freedom", "Nelson Mandela", "Biography", 1994, 4.7,
     "Mandela tells the story of his life and struggle."),
    ("The Silk Roads", "Peter Frankopan", "History", 2015, 4.4,
     "World history seen through the routes linking East and West."),
    ("Frankenstein", "Mary Shelley", "Horror", 1818, 4.3,
     "A scientist creates life and abandons it."),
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


def sort_books(books):
    """Sort the books using the ?sort= value in the address."""
    sort = request.args.get("sort", "")
    if sort == "rating":
        return sorted(books, key=lambda b: b["rating"], reverse=True)
    if sort == "newest":
        return sorted(books, key=lambda b: b["year"], reverse=True)
    if sort == "title":
        return sorted(books, key=lambda b: b["title"])
    return books  # no choice made, keep the usual order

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
        books=sort_books(books),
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
        books=sort_books(filtered_books),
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
        books=sort_books(matching_books),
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
        flash("No books are available yet.", "error")
        return redirect(url_for("home"))

    book = random.choice(books)
    return render_template(
        "book_details.html",
        site_name=SITE_NAME,
        book=book,
        is_surprise=True,
        recommendations=get_recommendations(db, book),
    )

@app.route("/saved")
def saved_books():
    db = get_db()
    books = []
    for book_id in session.get("saved", []):
        book = db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        if book is not None:
            books.append(book)
    return render_template("saved.html", site_name=SITE_NAME, books=books)


@app.route("/save/<int:book_id>", methods=["POST"])
def toggle_saved(book_id):
    db = get_db()
    book = db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    if book is None:
        return "<h1>Book not found</h1>", 404

    saved = session.get("saved", [])
    if book_id in saved:
        saved.remove(book_id)
        flash(f"Removed {book['title']} from your saved books.", "success")
    else:
        saved.append(book_id)
        flash(f"Saved {book['title']} for later.", "success")
    session["saved"] = saved
    session.permanent = True

    if request.form.get("next") == "saved":
        return redirect(url_for("saved_books"))
    return redirect(url_for("book_details", book_id=book_id))

@app.route("/about")
def about():
    return "BookHaven helps you discover your next favourite read."


# Create books.db and seed starter books on startup
init_db()

if __name__ == "__main__":
    app.run(debug=True, port=5023)
