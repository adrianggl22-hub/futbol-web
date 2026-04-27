from flask import Flask, render_template, request, redirect, url_for, flash
from datetime import datetime
import sqlite3
import os

app = Flask(__name__)
app.secret_key = 'tu_clave_secreta_cambiala_12345'

DB_NAME = 'futbol.db'

def init_db():
    """Inicializa la base de datos con todas las tablas necesarias"""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Tabla equipos
    c.execute('''CREATE TABLE IF NOT EXISTS equipos (
        id INTEGER PRIMARY KEY,
        nombre TEXT,
        categoria TEXT,
        temporada TEXT)''')
    
    # Tabla jugadores
    c.execute('''CREATE TABLE IF NOT EXISTS jugadores (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT,
        dorsal INTEGER UNIQUE,
        posicion TEXT,
        edad INTEGER,
        goles INTEGER DEFAULT 0)''')
    
    # Tabla partidos
    c.execute('''CREATE TABLE IF NOT EXISTS partidos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fecha TEXT,
        rival TEXT,
        goles_local INTEGER DEFAULT 0,
        goles_visitante INTEGER DEFAULT 0,
        finalizado INTEGER DEFAULT 0)''')
    
    # Tabla incidencias (goles, tarjetas, etc.)
    c.execute('''CREATE TABLE IF NOT EXISTS incidencias (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        partido_id INTEGER,
        jugador_id INTEGER,
        minuto INTEGER,
        tipo TEXT,
        observacion TEXT,
        FOREIGN KEY (partido_id) REFERENCES partidos(id),
        FOREIGN KEY (jugador_id) REFERENCES jugadores(id))''')
    
    # Tabla estadísticas del partido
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
        lesionados_visitante INTEGER DEFAULT 0,
        FOREIGN KEY (partido_id) REFERENCES partidos(id))''')
    
    # Tabla para análisis de rivales
    c.execute('''CREATE TABLE IF NOT EXISTS analisis_rival (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fecha_analisis TEXT,
        equipo_rival TEXT,
        competicion TEXT,
        fecha_partido TEXT,
        presion TEXT,
        repliegue TEXT,
        distancia_lineas TEXT,
        transicion_ofensiva TEXT,
        transicion_defensiva TEXT,
        ocupacion_campo TEXT,
        tipo_juego TEXT,
        lado_debil TEXT,
        coberturas TEXT,
        juego_aereo_defensa TEXT,
        trabaja_defensa TEXT,
        caracteristicas_mc TEXT,
        coberturas_cen_lat TEXT,
        situacion_ext TEXT,
        juego_aereo_ataque TEXT,
        incorporacion_cen_lat TEXT,
        central_inicia TEXT,
        jugador_debil_con_balon TEXT,
        destinatario_salida TEXT,
        llegada_2da_linea TEXT,
        actuacion_ext TEXT,
        juego_aereo_centro TEXT,
        desmarques TEXT,
        comportamientos_ofensivos TEXT,
        comportamientos_defensivos TEXT,
        observaciones TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    
    # Tabla para jugadores clave del rival
    c.execute('''CREATE TABLE IF NOT EXISTS jugadores_clave_rival (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        analisis_id INTEGER,
        nombre TEXT,
        posicion TEXT,
        dorsal INTEGER,
        fortalezas TEXT,
        debilidades TEXT,
        FOREIGN KEY (analisis_id) REFERENCES analisis_rival(id))''')
    
    # Insertar equipo por defecto
    c.execute("SELECT COUNT(*) FROM equipos")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO equipos (id, nombre, categoria, temporada) VALUES (1, 'Mi Equipo', 'Senior', '2025')")
    
    # Insertar jugadores de ejemplo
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
    """Retorna una conexión a la base de datos"""
    return sqlite3.connect(DB_NAME)

# ========== PÁGINA PRINCIPAL / DASHBOARD ==========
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

# ========== GESTIÓN DE JUGADORES ==========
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

# ========== GESTIÓN DE PARTIDOS ==========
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
    return redirect(url_for('partidos'))

# ========== ESTADÍSTICAS ==========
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

# ========== CONFIGURACIÓN DEL EQUIPO ==========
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
        return redirect(url_for('configuracion'))
    
    c.execute("SELECT nombre, categoria, temporada FROM equipos WHERE id = 1")
    equipo = c.fetchone()
    conn.close()
    return render_template('configuracion.html', equipo=equipo)

# ========== ANÁLISIS DEL RIVAL ==========
@app.route('/analisis_rival')
def analisis_rival():
    """Formulario para nuevo análisis del rival"""
    return render_template('analisis_rival.html')

@app.route('/guardar_analisis_rival', methods=['POST'])
def guardar_analisis_rival():
    """Guarda un nuevo análisis del rival"""
    conn = get_db()
    c = conn.cursor()
    
    c.execute('''INSERT INTO analisis_rival 
        (fecha_analisis, equipo_rival, competicion, fecha_partido,
         presion, repliegue, distancia_lineas,
         transicion_ofensiva, transicion_defensiva, ocupacion_campo, tipo_juego,
         lado_debil, coberturas, juego_aereo_defensa, trabaja_defensa,
         caracteristicas_mc, coberturas_cen_lat, situacion_ext,
         juego_aereo_ataque, incorporacion_cen_lat, central_inicia,
         llegada_2da_linea, actuacion_ext, juego_aereo_centro, desmarques,
         comportamientos_ofensivos, comportamientos_defensivos, observaciones)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        (request.form['fecha_analisis'], request.form['equipo_rival'], request.form['competicion'], request.form.get('fecha_partido', ''),
         request.form.get('presion', ''), request.form.get('repliegue', ''), request.form.get('distancia_lineas', ''),
         request.form.get('transicion_ofensiva', ''), request.form.get('transicion_defensiva', ''), request.form.get('ocupacion_campo', ''), request.form.get('tipo_juego', ''),
         request.form.get('lado_debil', ''), request.form.get('coberturas', ''), request.form.get('juego_aereo_defensa', ''), request.form.get('trabaja_defensa', ''),
         request.form.get('caracteristicas_mc', ''), request.form.get('coberturas_cen_lat', ''), request.form.get('situacion_ext', ''),
         request.form.get('juego_aereo_ataque', ''), request.form.get('incorporacion_cen_lat', ''), request.form.get('central_inicia', ''),
         request.form.get('llegada_2da_linea', ''), request.form.get('actuacion_ext', ''), request.form.get('juego_aereo_centro', ''), request.form.get('desmarques', ''),
         request.form.get('comportamientos_ofensivos', ''), request.form.get('comportamientos_defensivos', ''), request.form.get('observaciones', '')))
    
    analisis_id = c.lastrowid
    
    # Guardar jugadores clave
    nombres = request.form.getlist('jugador_nombre[]')
    posiciones = request.form.getlist('jugador_posicion[]')
    dorsales = request.form.getlist('jugador_dorsal[]')
    fortalezas = request.form.getlist('jugador_fortalezas[]')
    debilidades = request.form.getlist('jugador_debilidades[]')
    
    for i in range(len(nombres)):
        if nombres[i]:
            c.execute('''INSERT INTO jugadores_clave_rival 
                (analisis_id, nombre, posicion, dorsal, fortalezas, debilidades)
                VALUES (?, ?, ?, ?, ?, ?)''',
                (analisis_id, nombres[i], posiciones[i] if i < len(posiciones) else '',
                 dorsales[i] if i < len(dorsales) else '',
                 fortalezas[i] if i < len(fortalezas) else '',
                 debilidades[i] if i < len(debilidades) else ''))
    
    conn.commit()
    conn.close()
    
    flash('✅ Análisis del rival guardado correctamente', 'success')
    return redirect(url_for('listar_analisis_rival'))

@app.route('/listar_analisis')
def listar_analisis_rival():
    """Lista todos los análisis guardados"""
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM analisis_rival ORDER BY fecha_analisis DESC")
    analisis = c.fetchall()
    conn.close()
    return render_template('listar_analisis.html', analisis=analisis)

@app.route('/ver_analisis/<int:id>')
def ver_analisis_rival(id):
    """Ver un análisis específico"""
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM analisis_rival WHERE id = ?", (id,))
    analisis = c.fetchone()
    c.execute("SELECT * FROM jugadores_clave_rival WHERE analisis_id = ?", (id,))
    jugadores = c.fetchall()
    conn.close()
    return render_template('ver_analisis.html', analisis=analisis, jugadores=jugadores)

@app.route('/editar_analisis/<int:id>')
def editar_analisis_rival(id):
    """Editar un análisis existente"""
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM analisis_rival WHERE id = ?", (id,))
    analisis = c.fetchone()
    c.execute("SELECT * FROM jugadores_clave_rival WHERE analisis_id = ?", (id,))
    jugadores = c.fetchall()
    conn.close()
    return render_template('editar_analisis.html', analisis=analisis, jugadores=jugadores)

@app.route('/eliminar_analisis/<int:id>')
def eliminar_analisis_rival(id):
    """Elimina un análisis"""
    conn = get_db()
    c = conn.cursor()
    c.execute("DELETE FROM jugadores_clave_rival WHERE analisis_id = ?", (id,))
    c.execute("DELETE FROM analisis_rival WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    flash('🗑️ Análisis eliminado', 'warning')
    return redirect(url_for('listar_analisis_rival'))

# ========== INICIO DE LA APLICACIÓN ==========
if __name__ == '__main__':
    init_db()
    print('='*60)
    print('⚽ SISTEMA DE GESTIÓN DE FÚTBOL PRO ⚽')
    print('='*60)
    print('🚀 Servidor iniciado en: http://localhost:5000')
    print('📋 Incidencias del Partido: http://localhost:5000/incidencias')
    print('📊 Estadísticas: http://localhost:5000/estadisticas_completas')
    print('🎯 Análisis del Rival: http://localhost:5000/analisis_rival')
    print('📜 Listar Análisis: http://localhost:5000/listar_analisis')
    print('='*60)
    print('⚠️  Presiona CTRL+C para detener el servidor')
    print('='*60)
    app.run(debug=True, host='0.0.0.0', port=5000)