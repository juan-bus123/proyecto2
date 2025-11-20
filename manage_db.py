import sqlite3

DB_NAME = "canciones.db"

def connect():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Crea la tabla si no existe"""
    conn = connect()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS canciones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            descripcion TEXT,
            imagen TEXT,
            video TEXT
        )
    """)
    conn.commit()
    conn.close()
    print("✅ Base de datos inicializada.")

def list_songs():
    """Lista todas las canciones en la base de datos"""
    conn = connect()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM canciones")
    canciones = cursor.fetchall()
    conn.close()
    if not canciones:
        print("⚠️ No hay canciones en el catálogo todavía.")
    for c in canciones:
        print(f"{c['id']} - {c['nombre']} -> {c['descripcion']} ({c['imagen']}) [🎥 {c['video']}]")

def add_song(nombre, descripcion, imagen, video):
    """
    Agrega una canción al catálogo.
    """
    conn = connect()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO canciones (nombre, descripcion, imagen, video) VALUES (?, ?, ?, ?)",
        (nombre, descripcion, imagen, video)
    )
    conn.commit()
    conn.close()
    print(f"✅ Canción '{nombre}' agregada.")

def delete_song(song_id):
    """Elimina una canción por su ID"""
    conn = connect()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM canciones WHERE id=?", (song_id,))
    conn.commit()
    conn.close()
    print(f"🗑️ Canción con ID {song_id} eliminada.")

if __name__ == "__main__":
    print("🎵 Administrador de catálogo de canciones 🎵")
    print("1. Inicializar base de datos")
    print("2. Listar canciones")
    print("3. Agregar canción")
    print("4. Eliminar canción")
    opcion = input("Selecciona una opción (1-4): ")

    if opcion == "1":
        init_db()
    elif opcion == "2":
        list_songs()
    elif opcion == "3":
        nombre = input("Nombre: ")
        descripcion = input("Descripción: ")
        imagen = input("Ruta de imagen (ej. /static/song1.jpg): ")
        video = input("URL de video (formato embed): ")
        add_song(nombre, descripcion, imagen, video)
    elif opcion == "4":
        song_id = int(input("ID de la canción a eliminar: "))
        delete_song(song_id)
    else:
        print("❌ Opción inválida")