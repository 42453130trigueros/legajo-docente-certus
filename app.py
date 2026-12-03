# Legajo Docente CERTUS - Semana 5 (pasos 4 al 7) + Paso 7B: roles.
from flask import Flask, render_template, request, redirect, session

import unicodedata
from decimal import Decimal, ROUND_HALF_UP

import almacen

app = Flask(__name__)
# Clave para que Flask pueda "firmar" la memoria (session) de cada persona.
app.secret_key = "legajo-certus-grupo5"

# Los tres roles del sistema y el administrador con el que empieza todo.
ROLES = ["administrador", "gestor", "docente"]
# Las carreras del sistema (el filtro del reporte las usa).
CARRERAS = ["Administración", "Contabilidad", "Sistemas"]
ADMIN_INICIAL = "admin@certus.edu.pe"


def correo_valido(correo):
    # Un correo de CERTUS tiene algo ANTES de "@certus.edu.pe", sin otra "@" ni espacios.
    if not correo.endswith("@certus.edu.pe"):
        return False
    usuario = correo[:-len("@certus.edu.pe")]
    return usuario != "" and "@" not in usuario and " " not in usuario


def limpiar(texto):
    # Pasa a minúsculas y quita las tildes: "María" -> "maria".
    separado = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in separado if not unicodedata.combining(c))


def coincide(buscado, valor):
    # True si lo buscado es el inicio del texto o el inicio de alguna de sus palabras.
    # Ej.: "medina" coincide con "Rosa Medina"; "maria" coincide con "María Torres".
    buscado = limpiar(buscado)
    valor = limpiar(valor)
    if valor.startswith(buscado):
        return True
    for palabra in valor.split():
        if palabra.startswith(buscado):
            return True
    return False


def leer_usuarios():
    # Trae todos los usuarios. Si todavía no hay ninguno, crea al administrador inicial.
    usuarios = almacen.leer("usuarios")
    if not usuarios:
        almacen.agregar("usuarios", {"nombre": "Administrador", "correo": ADMIN_INICIAL, "rol": "administrador"})
        usuarios = almacen.leer("usuarios")
    return usuarios


def buscar_usuario(correo):
    # Devuelve el usuario con ese correo, o None si no está registrado.
    for u in leer_usuarios():
        if u["correo"] == correo:
            return u
    return None


def ficha_propia(correo):
    # La ficha de un docente se enlaza con su usuario por el correo.
    for d in almacen.leer("docentes"):
        if d["correo"] == correo:
            return d
    return None


def pantalla_de_inicio():
    # A dónde va cada persona al entrar (y cuando intenta abrir una pantalla que no le toca).
    rol = session.get("rol")
    if rol == "docente":
        ficha = ficha_propia(session.get("correo"))
        if ficha:
            return "/docentes/" + str(ficha["id"]) + "/ficha"
        return "/login"
    if rol:
        return "/docentes"
    return "/login"


def sin_permiso(*roles):
    # Si el rol de la persona NO está entre los permitidos, devuelve el redirect que la saca de ahí.
    # Si está permitido, devuelve None y la pantalla sigue con normalidad.
    if session.get("rol") not in roles:
        return redirect(pantalla_de_inicio())
    return None


def leer_formulario_usuario():
    return {
        "nombre": request.form["nombre"].strip(),
        "correo": request.form["correo"].strip().lower(),
        "rol": request.form["rol"],
    }


def validar_usuario(datos):
    # Devuelve un TEXTO con el problema, o None si todo está bien.
    if not datos["nombre"] or not datos["correo"] or not datos["rol"]:
        return "Nombre, correo y rol son obligatorios."
    if datos["rol"] not in ROLES:
        return "El rol debe ser administrador, gestor o docente."
    if not correo_valido(datos["correo"]):
        return "El correo debe terminar en @certus.edu.pe."
    if buscar_usuario(datos["correo"]) is not None:
        return "Ese correo ya está registrado como usuario."
    return None


def leer_formulario():
    # Toma lo que la persona escribió en el formulario.
    return {
        "nombre": request.form["nombre"].strip(),
        "correo": request.form["correo"].strip().lower(),
        "carrera": request.form["carrera"],
        "telefono": request.form["telefono"].strip(),
        "ingreso": request.form["ingreso"],
    }


def validar(datos, id_actual=None):
    # Devuelve un TEXTO con el problema, o None si todo está bien.
    if not datos["nombre"] or not datos["correo"] or not datos["carrera"]:
        return "Nombre, correo y carrera son obligatorios."
    if not datos["telefono"] or not datos["ingreso"]:
        return "El teléfono y la fecha de ingreso son obligatorios."
    if not correo_valido(datos["correo"]):
        return "El correo debe terminar en @certus.edu.pe."
    for otro in almacen.leer("docentes"):
        if otro["correo"] == datos["correo"] and otro["id"] != id_actual:
            return "Ese correo ya está registrado."
    return None


def buscar_docente(id):
    # Devuelve el docente con ese número, o None si no existe.
    for x in almacen.leer("docentes"):
        if x["id"] == id:
            return x
    return None

def registros_de(nombre, docente_id):
    # Los registros de ESE docente dentro del archivo "nombre" (evaluaciones, supervisiones o encuestas).
    encontrados = []
    for r in almacen.leer(nombre):
        if r["docente_id"] == docente_id:
            encontrados.append(r)
    return encontrados
 
 
def evaluaciones_de(docente_id):
    # Solo las notas de ESE docente (cada nota guarda el número de su docente).
    return registros_de("evaluaciones", docente_id)


def calcular_promedio(registros, campo="nota"):
    # Promedio con 1 decimal del campo indicado ("nota" o "puntaje"). Sin registros devuelve None (la pantalla muestra «—»).
    if not registros:
        return None
    suma = 0
    for r in registros:
        suma += r[campo]
    promedio = Decimal(str(suma / len(registros)))
    return float(promedio.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))   # 17.75 -> 17.8


def periodo_valido(periodo):
    # True si el periodo es AAAA-I o AAAA-II. Ej.: "2025-I" sí; "HOLA" y "2025-III" no.
    partes = periodo.split("-")                 # "2025-I" -> ["2025", "I"]
    if len(partes) != 2:
        return False
    anio, semestre = partes
    if len(anio) != 4:
        return False
    for letra in anio:
        if letra not in "0123456789":
            return False
    return semestre == "I" or semestre == "II"



def leer_formulario_evaluacion(docente_id):
    return {
        "docente_id": docente_id,
        "periodo": request.form["periodo"].strip().upper(),   # "2025-i" se guarda como "2025-I"
        "nota": request.form["nota"].strip(),
    }

def validar_evaluacion(datos):
    # Devuelve un TEXTO con el problema, o None si todo está bien.
    if not datos["periodo"] or not datos["nota"]:
        return "El periodo y la nota son obligatorios."
    if not periodo_valido(datos["periodo"]):
        return "El periodo debe ser AAAA-I o AAAA-II (por ejemplo, 2025-I)."
    try:
        nota = float(datos["nota"])
    except ValueError:
        return "La nota debe ser un número."
    if not (0 <= nota <= 20):
        return "La nota debe ser de 0 a 20."
    for e in evaluaciones_de(datos["docente_id"]):
        if e["periodo"] == datos["periodo"]:
            return "Ese periodo ya tiene una nota para este docente."
    return None



def leer_formulario_supervision(docente_id):
    return {
        "docente_id": docente_id,
        "fecha": request.form["fecha"].strip(),
        "supervisor": request.form["supervisor"].strip(),
        "comentario": request.form["comentario"].strip(),
    }

def validar_supervision(datos):
    # Devuelve un TEXTO con el problema, o None si todo está bien.
    if not datos["fecha"] or not datos["supervisor"] or not datos["comentario"]:
        return "La fecha, el supervisor y el comentario son obligatorios."
    return None

def leer_formulario_encuesta(docente_id):
    return {
        "docente_id": docente_id,
        "periodo": request.form["periodo"].strip().upper(),   # "2025-ii" se guarda como "2025-II"
        "puntaje": request.form["puntaje"].strip(),
    }


def validar_encuesta(datos):
    # Devuelve un TEXTO con el problema, o None si todo está bien.
    if not datos["periodo"] or not datos["puntaje"]:
        return "El periodo y el puntaje son obligatorios."
    if not periodo_valido(datos["periodo"]):
        return "El periodo debe ser AAAA-I o AAAA-II (por ejemplo, 2025-I)."
    try:
        puntaje = float(datos["puntaje"])
    except ValueError:
        return "El puntaje debe ser un número."
    if not (0 <= puntaje <= 5):
        return "El puntaje debe ser de 0 a 5."
    for e in registros_de("encuestas", datos["docente_id"]):
        if e["periodo"] == datos["periodo"]:
            return "Ese periodo ya tiene una encuesta para este docente."
    return None




def mostrar_ficha(docente, error=None, error_supervision=None, error_encuesta=None):
    # Arma la ficha con TODO lo del docente: notas, supervisiones y encuestas (y los avisos de error).
    notas = evaluaciones_de(docente["id"])
    encuestas = registros_de("encuestas", docente["id"])
    return render_template("ficha.html", docente=docente,
                           evaluaciones=notas, promedio=calcular_promedio(notas),
                           supervisiones=registros_de("supervisiones", docente["id"]),
                           encuestas=encuestas, promedio_encuesta=calcular_promedio(encuestas, "puntaje"),
                           error=error, error_supervision=error_supervision, error_encuesta=error_encuesta)



def lista_de_periodos():
    # Los periodos que existen en las notas y en las encuestas, sin repetir y en orden.
    periodos = []
    for r in almacen.leer("evaluaciones") + almacen.leer("encuestas"):
        if r["periodo"] not in periodos:
            periodos.append(r["periodo"])
    return sorted(periodos)


def armar_reporte(carrera, periodo):
    # Devuelve (filas, indicadores): una fila por docente y los 4 números de arriba.
    filas = []
    for d in almacen.leer("docentes"):
        if carrera != "Todas" and d["carrera"] != carrera:
            continue                                   # no es de esa carrera: se salta
        notas = evaluaciones_de(d["id"])
        encuestas = registros_de("encuestas", d["id"])
        if periodo != "Todos":                         # con periodo: solo notas y encuestas de ese periodo
            notas = [n for n in notas if n["periodo"] == periodo]
            encuestas = [e for e in encuestas if e["periodo"] == periodo]
            if not notas and not encuestas:
                continue                               # sin nada en ese periodo: no sale
        filas.append({
            "nombre": d["nombre"],
            "carrera": d["carrera"],
            "promedio": calcular_promedio(notas),
            "encuesta": calcular_promedio(encuestas, "puntaje"),
            "supervisiones": len(registros_de("supervisiones", d["id"])),   # siempre todas
        })

    # Promedio de los promedios: solo cuentan las filas que tienen dato.
    promedios = [{"nota": f["promedio"]} for f in filas if f["promedio"] is not None]
    puntajes = [{"puntaje": f["encuesta"]} for f in filas if f["encuesta"] is not None]
    indicadores = {
        "docentes": len(filas),
        "nota": calcular_promedio(promedios),
        "encuesta": calcular_promedio(puntajes, "puntaje"),
        "supervisiones": sum(f["supervisiones"] for f in filas),
    }
    return filas, indicadores


# Cuando el navegador pide "/" o "/login", mostramos la pantalla de ingreso.
@app.route("/")
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        correo = request.form["correo"].strip().lower()
        if not correo_valido(correo):
            return render_template("login.html", error="Usa tu correo institucional (@certus.edu.pe).")
        usuario = buscar_usuario(correo)
        if usuario is None:
            return render_template("login.html", error="Tu correo no está registrado. Pide al administrador que te registre.")
        session["correo"] = correo
        session["rol"] = usuario["rol"]
        destino = pantalla_de_inicio()
        if destino == "/login":          # es docente, pero todavía no tiene ficha
            session.clear()
            return render_template("login.html", error="Todavía no tienes una ficha registrada. Consulta a Gestión Docente.")
        return redirect(destino)
    session.clear()  # al entrar o pulsar "Salir", se olvida el correo y el rol
    return render_template("login.html", error=None)


@app.route("/docentes")
def docentes():
    bloqueo = sin_permiso("administrador", "gestor")
    if bloqueo:
        return bloqueo

    lista = almacen.leer("docentes")
    escrito = request.args.get("buscar", "").strip()   # lo que se escribió en la barra
    if escrito:                                        # solo filtramos si escribió algo
        encontrados = []
        for d in lista:
            if coincide(escrito, d["nombre"]) or coincide(escrito, d["carrera"]):
                encontrados.append(d)
        lista = encontrados
    for d in lista:                                    # cada tarjeta muestra su promedio
        d["promedio"] = calcular_promedio(evaluaciones_de(d["id"]))
    return render_template("docentes.html", docentes=lista, buscar=escrito)


@app.route("/docentes/nuevo", methods=["GET", "POST"])
def registrar_docente():
    bloqueo = sin_permiso("administrador", "gestor")
    if bloqueo:
        return bloqueo

    error = None       # empezamos sin error...
    mostrar = {}       # formulario vacío

    if request.method == "POST":          # la persona pulsó Guardar
        datos = leer_formulario()         # aquí nace "datos": lo que escribió
        error = validar(datos)            # aquí se llena "error": un texto o None
        if not error:                     # sin error: guardamos y volvemos a la lista
            almacen.agregar("docentes", datos)
            return redirect("/docentes")
        mostrar = datos                   # con error: mostramos lo que escribió

    return render_template("registrar_docente.html", error=error, docente=mostrar)


@app.route("/docentes/<int:id>/editar", methods=["GET", "POST"])
def editar_docente(id):                   # "id" es el número que viene en la dirección
    bloqueo = sin_permiso("administrador", "gestor")
    if bloqueo:
        return bloqueo

    lista = almacen.leer("docentes")      

    docente = None
    for x in lista:                       # buscamos el que tenga ese id
        if x["id"] == id:
            docente = x
    if docente is None:                   # ese id no existe: volvemos a la lista
        return redirect("/docentes")

    error = None
    mostrar = docente                     # por defecto, mostramos los datos guardados

    if request.method == "POST":          # la persona pulsó Guardar
        datos = leer_formulario()
        error = validar(datos, id)        # le pasamos el id para que no se compare consigo mismo
        if not error:
            docente.update(datos)         # cambia los datos de este docente y mantiene su id
            almacen.guardar_todo("docentes", lista)
            return redirect("/docentes")
        mostrar = datos                   # con error: mostramos lo que escribió

    return render_template("editar_docente.html", error=error, docente=mostrar)


@app.route("/docentes/<int:id>/ficha")
def ficha(id):
    bloqueo = sin_permiso("administrador", "gestor", "docente")
    if bloqueo:
        return bloqueo
    docente = buscar_docente(id)
    if docente is None:                   # ese número no existe
        return redirect(pantalla_de_inicio())
    if session["rol"] == "docente" and docente["correo"] != session["correo"]:
        return redirect(pantalla_de_inicio())   # un docente solo ve SU ficha
    return mostrar_ficha(docente)



@app.route("/docentes/<int:id>/eliminar", methods=["POST"])
def eliminar_docente(id):
    bloqueo = sin_permiso("administrador", "gestor")   # el docente no puede eliminar
    if bloqueo:
        return bloqueo
    if buscar_docente(id) is None:        # ese número no existe: volvemos a la lista
        return redirect("/docentes")

    for nombre in ["evaluaciones", "supervisiones", "encuestas"]:   # su legajo
        quedan = [r for r in almacen.leer(nombre) if r["docente_id"] != id]
        almacen.guardar_todo(nombre, quedan)
    quedan = [d for d in almacen.leer("docentes") if d["id"] != id]
    almacen.guardar_todo("docentes", quedan)
    return redirect("/docentes")


@app.route("/docentes/<int:id>/evaluaciones", methods=["POST"])
def agregar_evaluacion(id):
    bloqueo = sin_permiso("administrador", "gestor")   # el docente solo mira, no pone notas
    if bloqueo:
        return bloqueo
    docente = buscar_docente(id)
    if docente is None:                   # ese número no existe: volvemos a la lista
        return redirect("/docentes")
 
    datos = leer_formulario_evaluacion(id)
    error = validar_evaluacion(datos)
    if not error:                         # sin error: guardamos y volvemos a la ficha
        datos["nota"] = float(datos["nota"])
        almacen.agregar("evaluaciones", datos)
        return redirect("/docentes/" + str(id) + "/ficha")
 
    return mostrar_ficha(docente, error=error)   # con error: mostramos la ficha con el aviso

@app.route("/docentes/<int:id>/supervisiones", methods=["POST"])
def agregar_supervision(id):
    bloqueo = sin_permiso("administrador", "gestor")   # el docente solo mira
    if bloqueo:
        return bloqueo
    docente = buscar_docente(id)
    if docente is None:                   # ese número no existe: volvemos a la lista
        return redirect("/docentes")
 
    datos = leer_formulario_supervision(id)
    error = validar_supervision(datos)
    if not error:                         # sin error: guardamos y volvemos a la ficha
        almacen.agregar("supervisiones", datos)
        return redirect("/docentes/" + str(id) + "/ficha")
    return mostrar_ficha(docente, error_supervision=error)

@app.route("/docentes/<int:id>/encuestas", methods=["POST"])
def agregar_encuesta(id):
    bloqueo = sin_permiso("administrador", "gestor")   # el docente solo mira
    if bloqueo:
        return bloqueo
    docente = buscar_docente(id)
    if docente is None:                   # ese número no existe: volvemos a la lista
        return redirect("/docentes")
 
    datos = leer_formulario_encuesta(id)
    error = validar_encuesta(datos)
    if not error:                         # sin error: guardamos y volvemos a la ficha
        datos["puntaje"] = float(datos["puntaje"])
        almacen.agregar("encuestas", datos)
        return redirect("/docentes/" + str(id) + "/ficha")
    return mostrar_ficha(docente, error_encuesta=error)



@app.route("/usuarios")
def usuarios():
    bloqueo = sin_permiso("administrador")
    if bloqueo:
        return bloqueo
    return render_template("usuarios.html", usuarios=leer_usuarios())


@app.route("/usuarios/nuevo", methods=["GET", "POST"])
def registrar_usuario():
    bloqueo = sin_permiso("administrador")
    if bloqueo:
        return bloqueo
    error = None
    mostrar = {}

    if request.method == "POST":
        datos = leer_formulario_usuario()
        error = validar_usuario(datos)
        if not error:
            almacen.agregar("usuarios", datos)
            return redirect("/usuarios")
        mostrar = datos

    return render_template("usuarios_nuevo.html", error=error, usuario=mostrar, roles=ROLES)


@app.route("/reportes")
def reportes():
    bloqueo = sin_permiso("administrador", "gestor")
    if bloqueo:
        return bloqueo

    carrera = request.args.get("carrera", "Todas")     # lo que se eligió en los filtros
    periodo = request.args.get("periodo", "Todos")
    filas, indicadores = armar_reporte(carrera, periodo)
    return render_template("reportes.html", filas=filas, indicadores=indicadores,
                           carrera=carrera, periodo=periodo,
                           carreras=CARRERAS, periodos=lista_de_periodos())


# Esto enciende el sistema cuando escribimos: python app.py
if __name__ == "__main__":
    app.run(debug=True)
