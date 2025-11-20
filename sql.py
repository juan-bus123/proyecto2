# init_db.py
import sqlite3

conn = sqlite3.connect("canciones.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS canciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo TEXT NOT NULL,
    artista TEXT NOT NULL,
    imagen_url TEXT
)
""")

canciones = [
    ("Shape of You", "Ed Sheeran", "https://i.scdn.co/image/ab67616d0000b273e2e41c5aa9f37f1e9b59a01f"),
    ("Blinding Lights", "The Weeknd", "https://i.scdn.co/image/ab67616d0000b273d9e2d2e41c5aa9f37f1e123"),
    ("Someone Like You", "Adele", "https://i.scdn.co/image/ab67616d0000b273cf12345aa9f37f1e9b59a02b")
]

cursor.executemany("INSERT INTO canciones (titulo, artista, imagen_url) VALUES (?, ?, ?)", canciones)
conn.commit()
conn.close()

print("Base de datos creada con canciones de ejemplo 🎵")
