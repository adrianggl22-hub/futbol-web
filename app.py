from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3

app = Flask(__name__)
app.secret_key = 'mi_secreto_12345'

DB_NAME = 'futbol.db'

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS equipos (
        id INTEGER PRIMARY KEY,
        nombre TEXT,
        categoria TEXT,
        temporada TEXT)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS jugadores (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT,
        dorsal INTEGER UNIQUE,
        posicion TEXT,
        edad INTEGER,
        goles INTEGER DEFAULT 0)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS partidos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fecha TEXT,
        rival TEXT,
        goles_local INTEGER DEFAULT 0,
        goles_visitante INTEGER DEFAULT 0,
        finalizado INTEGER DEFAULT 0)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS incidencias (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        partido_id INTEGER,
        jugador_id INTEGER,
        minuto INTEGER,
        tipo TEXT,
        observacion TEXT)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS estadisticas_partido (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        partido_id INTEGER UNIQUE,
        remates_local INTEGER DEFAULT 0,
        remates_visitante INTEGER DEFAULT 0,
        tiros_libres_local INTEGER DEFAULT 0,
        tiros_libres_visitante INTEGER DEFAULT 0,
        tiros_esquina_local INTEGER DEFAULT 0,
        tiros_esquina_visitante INTEGER DEFAULT 0,
        tarjetas_rojas_local INTEGER DEFAULT 0,
        tarjetas_rojas_visitante INTEGER DEFAULT 0,
        tarjetas_amarillas_local INTEGER DEFAULT 0,
        tarjetas_amarillas_visitante INTEGER DEFAULT 0,
        posesion_balon_local INTEGER DEFAULT 0,
        posesion_balon_visitante INTEGER DEFAULT 0,
        faltas_local INTEGER DEFAULT 0,
        faltas_visitante INTEGER DEFAULT 0,
        fueras_fuego_local INTEGER DEFAULT 0,
        fueras_fuego_visitante INTEGER DEFAULT 0,
        penales_local INTEGER DEFAULT 0,
        penales_visitante INTEGER DEFAULT 0,
        expulsados_local INTEGER DEFAULT 0,
        expulsados_visitante INTEGER DEFAULT 0,
        lesionados_local INTEGER DEFAULT 0,
        lesionados_visitante INTEGER DEFAULT 0)''')
    
    c.execute("SELECT COUNT(*) FROM equipos")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO equipos (id, nombre, categoria, temporada) VALUES (1, 'Mi Equipo', 'Senior', '2025')")
    
    c.execute("SELECT COUNT(*) FROM jugadores")
    if c.fetchone()[0] == 0:
        jugadores_ejemplo = [
            ("Lionel Messi", 10, "Delantero", 36),
            ("Cristiano Ronaldo", 7, "Delantero", 39),
            ("Luka Modric", 8, "Mediocampista", 38),
            ("Sergio Ramos", 4, "Defensa", 37),
            ("Thibaut Courtois", 1, "Portero", 31)
        ]
        c.executemany("INSERT INTO jugadores (nombre, dorsal, posicion, edad) VALUES (?,?,?,?)", jugadores_ejemplo)
    
    conn.commit()
    conn.close()

def get_db():
    return sqlite3.connect(DB_NAME)

@app.route('/')
def index():
    conn = get_db()
    c = conn.cursor()
    
    c.execute("SELECT COUNT(*) FROM jugadores")
    total_jugadores = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM partidos")
    total_partidos = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM partidos WHERE finalizado = 1")
    jugados = c.fetchone()[0]
    
    c.execute("SELECT SUM(goles_local + goles_visitante) FROM partidos WHERE finalizado = 1")
    total_goles = c.fetchone()[0] or 0
    
    c.execute("SELECT nombre, categoria, temporada FROM equipos WHERE id = 1")
    equipo = c.fetchone()
    
    c.execute("SELECT nombre, goles FROM jugadores ORDER BY goles DESC LIMIT 5")
    goleadores = c.fetchall()
    
    conn.close()
    
    return render_template('index.html', 
                         equipo=equipo,
                         total_jugadores=total_jugadores,
                         total_partidos=total_partidos,
                         partidos_jugados=jugados,
                         total_goles=total_goles,
                         goleadores=goleadores)

@app.route('/jugadores')
def jugadores():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM jugadores ORDER BY dorsal")
    jugadores = c.fetchall()
    conn.close()
    return render_template('jugadores.html', jugadores=jugadores)

@app.route('/jugador/agregar', methods=['POST'])
def agregar_jugador():
    nombre = request.form['nombre']
    dorsal = request.form['dorsal']
    posicion = request.form['posicion']
    edad = request.form['edad']
    
    conn = get_db()
    c = conn.cursor()
    try:
        c.execute("INSERT INTO jugadores (nombre, dorsal, posicion, edad) VALUES (?,?,?,?)",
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
    c = conn.cursor()
    c.execute("DELETE FROM jugadores WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    flash('🗑️ Jugador eliminado', 'warning')
    return redirect(url_for('jugadores'))

@app.route('/partidos')
def partidos():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM partidos ORDER BY fecha DESC")
    partidos = c.fetchall()
    conn.close()
    return render_template('partidos.html', partidos=partidos)

@app.route('/partido/agregar', methods=['POST'])
def agregar_partido():
    fecha = request.form['fecha']
    rival = request.form['rival']
    
    conn = get_db()
    c = conn.cursor()
    c.execute("INSERT INTO partidos (fecha, rival) VALUES (?,?)", (fecha, rival))
    conn.commit()
    conn.close()
    flash('✅ Partido programado correctamente', 'success')
    return redirect(url_for('partidos'))

@app.route('/partido/eliminar/<int:id>')
def eliminar_partido(id):
    conn = get_db()
    c = conn.cursor()
    c.execute("DELETE FROM partidos WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    flash('🗑️ Partido eliminado', 'warning')
    return redirect(url_for('partidos'))

# ========== INCIDENCIAS DEL PARTIDO ==========
@app.route('/incidencias')
def incidencias():
    conn = get_db()
    c = conn.cursor()
    
    c.execute("SELECT nombre FROM equipos WHERE id = 1")
    equipo = c.fetchone()
    equipo_nombre = equipo[0] if equipo else "Mi Equipo"
    
    c.execute("SELECT id, fecha, rival FROM partidos WHERE finalizado = 0 ORDER BY fecha")
    partidos = c.fetchall()
    
    c.execute("SELECT id, nombre, dorsal FROM jugadores ORDER BY dorsal")
    jugadores = c.fetchall()
    
    conn.close()
    
    return render_template('incidencias.html', 
                         partidos=partidos, 
                         jugadores=jugadores,
                         equipo_nombre=equipo_nombre)

@app.route('/guardar_incidencias', methods=['POST'])
def guardar_incidencias():
    partido_id = request.form['partido_id']
    
    conn = get_db()
    c = conn.cursor()
    
    goles_local = int(request.form.get('goles_local', 0))
    goles_visitante = int(request.form.get('goles_visitante', 0))
    
    c.execute("UPDATE partidos SET goles_local=?, goles_visitante=?, finalizado=1 WHERE id=?", 
              (goles_local, goles_visitante, partido_id))
    
    c.execute('''INSERT OR REPLACE INTO estadisticas_partido 
        (partido_id, remates_local, remates_visitante, tiros_libres_local, tiros_libres_visitante,
         tiros_esquina_local, tiros_esquina_visitante, tarjetas_rojas_local, tarjetas_rojas_visitante,
         tarjetas_amarillas_local, tarjetas_amarillas_visitante, posesion_balon_local, posesion_balon_visitante,
         faltas_local, faltas_visitante, fueras_fuego_local, fueras_fuego_visitante,
         penales_local, penales_visitante, expulsados_local, expulsados_visitante,
         lesionados_local, lesionados_visitante)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        (partido_id, 
         int(request.form.get('remates_local', 0)), int(request.form.get('remates_visitante', 0)),
         int(request.form.get('tiros_libres_local', 0)), int(request.form.get('tiros_libres_visitante', 0)),
         int(request.form.get('tiros_esquina_local', 0)), int(request.form.get('tiros_esquina_visitante', 0)),
         int(request.form.get('tarjetas_rojas_local', 0)), int(request.form.get('tarjetas_rojas_visitante', 0)),
         int(request.form.get('tarjetas_amarillas_local', 0)), int(request.form.get('tarjetas_amarillas_visitante', 0)),
         int(request.form.get('posesion_local', 50)), int(request.form.get('posesion_visitante', 50)),
         int(request.form.get('faltas_local', 0)), int(request.form.get('faltas_visitante', 0)),
         int(request.form.get('fueras_fuego_local', 0)), int(request.form.get('fueras_fuego_visitante', 0)),
         int(request.form.get('penales_local', 0)), int(request.form.get('penales_visitante', 0)),
         int(request.form.get('expulsados_local', 0)), int(request.form.get('expulsados_visitante', 0)),
         int(request.form.get('lesionados_local', 0)), int(request.form.get('lesionados_visitante', 0))))
    
    jugadores_gol = request.form.getlist('jugador_gol[]')
    minutos_gol = request.form.getlist('minuto_gol[]')
    
    for i in range(len(jugadores_gol)):
        if jugadores_gol[i] and minutos_gol[i]:
            c.execute("INSERT INTO incidencias (partido_id, jugador_id, minuto, tipo) VALUES (?, ?, ?, 'gol')",
                     (partido_id, jugadores_gol[i], minutos_gol[i]))
            c.execute("UPDATE jugadores SET goles = goles + 1 WHERE id = ?", (jugadores_gol[i],))
    
    conn.commit()
    conn.close()
    
    flash('✅ Incidencias guardadas correctamente', 'success')
    return redirect(url_for('estadisticas_completas'))

@app.route('/estadisticas_completas')
def estadisticas_completas():
    conn = get_db()
    c = conn.cursor()
    
    c.execute('''
        SELECT p.fecha, p.rival, p.goles_local, p.goles_visitante,
               e.remates_local, e.remates_visitante,
               e.tiros_libres_local, e.tiros_libres_visitante,
               e.tiros_esquina_local, e.tiros_esquina_visitante,
               e.tarjetas_rojas_local, e.tarjetas_rojas_visitante,
               e.tarjetas_amarillas_local, e.tarjetas_amarillas_visitante,
               e.posesion_balon_local, e.posesion_balon_visitante,
               e.faltas_local, e.faltas_visitante,
               e.fueras_fuego_local, e.fueras_fuego_visitante,
               e.penales_local, e.penales_visitante,
               e.expulsados_local, e.expulsados_visitante,
               e.lesionados_local, e.lesionados_visitante
        FROM partidos p
        LEFT JOIN estadisticas_partido e ON p.id = e.partido_id
        WHERE p.finalizado = 1
        ORDER BY p.fecha DESC
    ''')
    estadisticas = c.fetchall()
    
    c.execute("SELECT nombre, goles, dorsal FROM jugadores ORDER BY goles DESC LIMIT 10")
    goleadores = c.fetchall()
    
    c.execute("SELECT COUNT(*) FROM partidos WHERE finalizado = 1")
    total_partidos = c.fetchone()[0]
    
    c.execute("SELECT SUM(goles_local) FROM partidos WHERE finalizado = 1")
    goles_favor = c.fetchone()[0] or 0
    
    c.execute("SELECT SUM(goles_visitante) FROM partidos WHERE finalizado = 1")
    goles_contra = c.fetchone()[0] or 0
    
    conn.close()
    
    return render_template('estadisticas_completas.html',
                         estadisticas=estadisticas,
                         goleadores=goleadores,
                         total_partidos=total_partidos,
                         goles_favor=goles_favor,
                         goles_contra=goles_contra)

@app.route('/configuracion', methods=['GET', 'POST'])
def configuracion():
    conn = get_db()
    c = conn.cursor()
    
    if request.method == 'POST':
        nombre = request.form['nombre']
        categoria = request.form['categoria']
        temporada = request.form['temporada']
        c.execute("UPDATE equipos SET nombre=?, categoria=?, temporada=? WHERE id=1", (nombre, categoria, temporada))
        conn.commit()
        conn.close()
        flash('✅ Equipo actualizado correctamente!', 'success')
        return redirect(url_for('index'))
    
    c.execute("SELECT nombre, categoria, temporada FROM equipos WHERE id = 1")
    equipo = c.fetchone()
    conn.close()
    return render_template('configuracion.html', equipo=equipo)

if __name__ == '__main__':
    init_db()
    print('='*60)
    print('⚽ SISTEMA DE GESTIÓN DE FÚTBOL PRO ⚽')
    print('='*60)
    print('🚀 Servidor iniciado en: http://localhost:5000')
    print('📋 Incidencias del Partido: http://localhost:5000/incidencias')
    print('📊 Estadísticas: http://localhost:5000/estadisticas_completas')
    print('='*60)
    app.run(debug=True, port=5000)