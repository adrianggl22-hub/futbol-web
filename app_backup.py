from flask import Flask, render_template, request, redirect, url_for, flash
from datetime import datetime
import sqlite3
import os

app = Flask(__name__)
app.secret_key = 'tu_clave_secreta_aqui_12345'

DB_NAME = 'futbol.db'

# ========== FUNCIONES DE BASE DE DATOS ==========
def init_db():
    """Inicializa la base de datos con tablas"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Tabla equipos
    cursor.execute('''CREATE TABLE IF NOT EXISTS equipos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        categoria TEXT,
        temporada TEXT
    )''')
    
    # Tabla jugadores
    cursor.execute('''CREATE TABLE IF NOT EXISTS jugadores (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        dorsal INTEGER UNIQUE,
        posicion TEXT,
        edad INTEGER,
        goles INTEGER DEFAULT 0,
        asistencias INTEGER DEFAULT 0
    )''')
    
    # Tabla partidos
    cursor.execute('''CREATE TABLE IF NOT EXISTS partidos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fecha TEXT NOT NULL,
        rival TEXT NOT NULL,
        local INTEGER DEFAULT 1,
        goles_local INTEGER DEFAULT 0,
        goles_visitante INTEGER DEFAULT 0,
        competicion TEXT,
        finalizado INTEGER DEFAULT 0
    )''')
    
    # Tabla eventos (goles)
    cursor.execute('''CREATE TABLE IF NOT EXISTS eventos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        partido_id INTEGER,
        jugador_id INTEGER,
        minuto INTEGER,
        FOREIGN KEY (partido_id) REFERENCES partidos(id),
        FOREIGN KEY (jugador_id) REFERENCES jugadores(id)
    )''')
    
    # Verificar si hay equipo registrado
    cursor.execute("SELECT COUNT(*) FROM equipos")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO equipos (nombre, categoria, temporada) VALUES (?, ?, ?)",
                      ("Los Halcones FC", "Senior", "2025"))
    
    # Verificar si hay jugadores de ejemplo
    cursor.execute("SELECT COUNT(*) FROM jugadores")
    if cursor.fetchone()[0] == 0:
        jugadores_ejemplo = [
            ("Lionel Messi", 10, "Delantero", 36),
            ("Cristiano Ronaldo", 7, "Delantero", 39),
            ("Luka Modric", 8, "Mediocampista", 38),
            ("Sergio Ramos", 4, "Defensa", 37),
            ("Thibaut Courtois", 1, "Portero", 31)
        ]
        cursor.executemany("INSERT INTO jugadores (nombre, dorsal, posicion, edad) VALUES (?,?,?,?)", jugadores_ejemplo)
    
    conn.commit()
    conn.close()

def get_db():
    return sqlite3.connect(DB_NAME)

# ========== RUTAS PRINCIPALES ==========
@app.route('/')
def index():
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM jugadores")
    total_jugadores = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM partidos")
    total_partidos = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM partidos WHERE finalizado = 1")
    partidos_jugados = cursor.fetchone()[0]
    
    cursor.execute("SELECT SUM(goles_local + goles_visitante) FROM partidos WHERE finalizado = 1")
    total_goles = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT nombre, goles FROM jugadores ORDER BY goles DESC LIMIT 5")
    goleadores = cursor.fetchall()
    
    cursor.execute("SELECT nombre, categoria, temporada FROM equipos LIMIT 1")
    equipo = cursor.fetchone()
    
    conn.close()
    
    return render_template('index.html', 
                         equipo=equipo,
                         total_jugadores=total_jugadores,
                         total_partidos=total_partidos,
                         partidos_jugados=partidos_jugados,
                         total_goles=total_goles,
                         goleadores=goleadores)

@app.route('/jugadores')
def jugadores():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM jugadores ORDER BY dorsal")
    jugadores = cursor.fetchall()
    conn.close()
    return render_template('jugadores.html', jugadores=jugadores)

@app.route('/jugador/agregar', methods=['POST'])
def agregar_jugador():
    nombre = request.form['nombre']
    dorsal = request.form['dorsal']
    posicion = request.form['posicion']
    edad = request.form['edad']
    
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO jugadores (nombre, dorsal, posicion, edad) VALUES (?, ?, ?, ?)",
                      (nombre, dorsal, posicion, edad))
        conn.commit()
        flash('✅ Jugador agregado correctamente', 'success')
    except:
        flash('❌ Error: El dorsal ya existe', 'danger')
    conn.close()
    return redirect(url_for('jugadores'))

@app.route('/jugador/eliminar/<int:id>')
def eliminar_jugador(id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM jugadores WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    flash('🗑️ Jugador eliminado', 'warning')
    return redirect(url_for('jugadores'))

@app.route('/partidos')
def partidos():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM partidos ORDER BY fecha DESC")
    partidos = cursor.fetchall()
    conn.close()
    return render_template('partidos.html', partidos=partidos)

@app.route('/partido/agregar', methods=['POST'])
def agregar_partido():
    fecha = request.form['fecha']
    rival = request.form['rival']
    local = 1 if request.form.get('local') == 'on' else 0
    competicion = request.form['competicion']
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO partidos (fecha, rival, local, competicion) VALUES (?, ?, ?, ?)",
                  (fecha, rival, local, competicion))
    conn.commit()
    conn.close()
    flash('✅ Partido programado', 'success')
    return redirect(url_for('partidos'))

@app.route('/partido/finalizar/<int:id>', methods=['POST'])
def finalizar_partido(id):
    goles_local = request.form['goles_local']
    goles_visitante = request.form['goles_visitante']
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE partidos SET goles_local = ?, goles_visitante = ?, finalizado = 1 WHERE id = ?",
                  (goles_local, goles_visitante, id))
    conn.commit()
    conn.close()
    flash('🏆 Partido finalizado', 'success')
    return redirect(url_for('partidos'))

@app.route('/partido/eliminar/<int:id>')
def eliminar_partido(id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM partidos WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    flash('🗑️ Partido eliminado', 'warning')
    return redirect(url_for('partidos'))

@app.route('/registrar_gol', methods=['GET', 'POST'])
def registrar_gol():
    if request.method == 'POST':
        partido_id = request.form['partido_id']
        jugador_id = request.form['jugador_id']
        minuto = request.form['minuto']
        
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO eventos (partido_id, jugador_id, minuto) VALUES (?, ?, ?)",
                      (partido_id, jugador_id, minuto))
        cursor.execute("UPDATE jugadores SET goles = goles + 1 WHERE id = ?", (jugador_id,))
        conn.commit()
        conn.close()
        flash('⚽ ¡Gol registrado!', 'success')
        return redirect(url_for('registrar_gol'))
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, fecha, rival FROM partidos WHERE finalizado = 0 ORDER BY fecha")
    partidos = cursor.fetchall()
    cursor.execute("SELECT id, nombre, dorsal FROM jugadores ORDER BY dorsal")
    jugadores = cursor.fetchall()
    conn.close()
    return render_template('registrar_gol.html', partidos=partidos, jugadores=jugadores)

@app.route('/estadisticas')
def estadisticas():
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT nombre, goles, dorsal FROM jugadores ORDER BY goles DESC LIMIT 10")
    goleadores = cursor.fetchall()
    
    cursor.execute("SELECT COUNT(*) FROM partidos WHERE finalizado = 1")
    jugados = cursor.fetchone()[0]
    
    cursor.execute("SELECT SUM(goles_local) FROM partidos WHERE finalizado = 1")
    goles_favor = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT SUM(goles_visitante) FROM partidos WHERE finalizado = 1")
    goles_contra = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT fecha, rival, goles_local, goles_visitante FROM partidos WHERE finalizado = 1 ORDER BY fecha DESC LIMIT 5")
    ultimos = cursor.fetchall()
    
    conn.close()
    
    return render_template('estadisticas.html', 
                         goleadores=goleadores,
                         jugados=jugados,
                         goles_favor=goles_favor,
                         goles_contra=goles_contra,
                         ultimos=ultimos)

if __name__ == '__main__':
    init_db()
    print("="*50)
    print("⚽ SISTEMA DE GESTIÓN DE FÚTBOL ⚽")
    print("🚀 Servidor iniciado en: http://localhost:5000")
    print("📱 Abre tu navegador y empieza a gestionar")
    print("⚠️  Presiona CTRL+C para detener")
    print("="*50)
    app.run(debug=True, host='0.0.0.0', port=5000)