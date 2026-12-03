# Pruebas unitarias de las reglas del negocio - Legajo Docente CERTUS (Grupo 5)
# Cada prueba tiene 3 pasos: Preparar, Ejecutar, Verificar.
import re
import tempfile
import almacen
import app as legajo


# ======================= funciones =======================
def datos_nuevos():
    """Cada prueba empieza con una carpeta de datos vacía y temporal (no toca los datos reales)."""
    almacen.CARPETA = tempfile.mkdtemp()


def usuario_registrado(correo, rol="gestor"):
    """Deja a una persona ya registrada con un rol (sin pasar por la pantalla de usuarios)."""
    almacen.agregar("usuarios", {"nombre": "Persona de prueba", "correo": correo, "rol": rol})


def cliente_con_rol(rol, correo="persona@certus.edu.pe"):
    """Un navegador que YA ingresó con ese rol. Sirve para probar a qué pantallas puede entrar."""
    cliente = legajo.app.test_client()
    with cliente.session_transaction() as sesion:
        sesion["correo"] = correo
        sesion["rol"] = rol
    return cliente


def puede_abrir(cliente, direccion):
    """True si la pantalla se abre; False si el sistema lo manda a otro lado.
    Si la pantalla ni siquiera existe, la prueba falla (así no sale verde por error)."""
    respuesta = cliente.get(direccion)
    assert respuesta.status_code != 404, "la pantalla " + direccion + " no existe"
    return respuesta.status_code == 200


def ingresar(correo):
    """Escribe el correo en el login. Devuelve True si el sistema deja entrar."""
    respuesta = legajo.app.test_client().post("/login", data={"correo": correo})
    return respuesta.status_code == 302


def intentar_ingresar(correo, rol="gestor"):
    """Igual que ingresar, pero la persona ya está registrada con un rol.
    Así las Reglas 01 solo prueban cómo está escrito el correo."""
    datos_nuevos()
    usuario_registrado(correo.strip().lower(), rol)
    return ingresar(correo)


def registrar_docente(nombre="Ana Ruiz", correo="ana@certus.edu.pe", carrera="Sistemas", telefono="987 654 321", ingreso="2019-03-01"):
    """Llena el formulario 'Registrar docente' (como gestor). Devuelve True si el docente se guardó."""
    datos = {"nombre": nombre, "correo": correo, "carrera": carrera, "telefono": telefono, "ingreso": ingreso}
    respuesta = cliente_con_rol("gestor").post("/docentes/nuevo", data=datos)
    return respuesta.status_code == 302


def corregir_docente(id, nombre="Ana Ruiz", correo="ana@certus.edu.pe", carrera="Sistemas"):
    """Llena el formulario 'Editar docente' (como gestor). Devuelve True si los cambios se guardaron."""
    datos = {"nombre": nombre, "correo": correo, "carrera": carrera, "telefono": "987 654 321", "ingreso": "2019-03-01"}
    respuesta = cliente_con_rol("gestor").post(f"/docentes/{id}/editar", data=datos)
    return respuesta.status_code == 302


def registrar_usuario(nombre="Ana Ruiz", correo="ana@certus.edu.pe", rol="gestor", quien="administrador"):
    """Llena el formulario 'Registrar usuario'. Devuelve True si el usuario se guardó."""
    datos = {"nombre": nombre, "correo": correo, "rol": rol}
    respuesta = cliente_con_rol(quien).post("/usuarios/nuevo", data=datos)
    assert respuesta.status_code != 404, "la pantalla /usuarios/nuevo no existe"
    return respuesta.status_code == 302 and respuesta.headers["Location"].endswith("/usuarios")


def ids_guardados():
    return [d["id"] for d in almacen.leer("docentes")]


def buscar(texto):
    """Escribe en el buscador y devuelve lo que aparece en pantalla."""
    return cliente_con_rol("gestor").get("/docentes?buscar=" + texto).get_data(as_text=True)

def agregar_supervision(docente_id, fecha="2025-05-12", supervisor="Dir. Académica", comentario="Buen manejo del aula; reforzar uso de casos."):
    """Llena el formulario 'Agregar supervisión' de la ficha (como gestor). Devuelve True si la supervisión se guardó."""
    datos = {"fecha": fecha, "supervisor": supervisor, "comentario": comentario}
    respuesta = cliente_con_rol("gestor").post(f"/docentes/{docente_id}/supervisiones", data=datos)
    assert respuesta.status_code != 404, "la pantalla de supervisiones no existe"
    return respuesta.status_code == 302
 
 
def agregar_encuesta(docente_id, periodo="2025-II", puntaje="4.6"):
    """Llena el formulario 'Agregar encuesta' de la ficha (como gestor). Devuelve True si la encuesta se guardó."""
    datos = {"periodo": periodo, "puntaje": str(puntaje)}
    respuesta = cliente_con_rol("gestor").post(f"/docentes/{docente_id}/encuestas", data=datos)
    assert respuesta.status_code != 404, "la pantalla de encuestas no existe"
    return respuesta.status_code == 302



def agregar_nota(docente_id, periodo="2025-I", nota="17.5"):
    """Llena el formulario 'Agregar evaluación' de la ficha (como gestor). Devuelve True si la nota se guardó."""
    datos = {"periodo": periodo, "nota": str(nota)}
    respuesta = cliente_con_rol("gestor").post(f"/docentes/{docente_id}/evaluaciones", data=datos)
    assert respuesta.status_code != 404, "la pantalla de evaluaciones no existe"
    return respuesta.status_code == 302


def notas_guardadas(docente_id):
    return [e["nota"] for e in almacen.leer("evaluaciones") if e["docente_id"] == docente_id]


def ficha_en_pantalla(docente_id, rol="gestor", correo="persona@certus.edu.pe"):
    """Abre la ficha (por defecto como gestor) y devuelve lo que aparece en pantalla."""
    return cliente_con_rol(rol, correo).get(f"/docentes/{docente_id}/ficha").get_data(as_text=True)
 
 
def llenar_legajo(docente_id):
    """Le pone al docente una nota, una supervisión y una encuesta."""
    agregar_nota(docente_id, "2025-I", 17.5)
    agregar_supervision(docente_id)
    agregar_encuesta(docente_id, "2025-II", 4.6)
 
 
def aparece_todo(pantalla, textos):
    """True si TODOS los textos aparecen en la pantalla."""
    for texto in textos:
        if texto not in pantalla:
            return False
    return True



def preparar_reporte():
    """Deja 3 docentes de ejemplo con notas, encuestas y supervisiones para probar el reporte."""
    datos_nuevos()
    registrar_docente("Ana Ruiz", "ana@certus.edu.pe", "Sistemas")
    registrar_docente("Beto Paz", "beto@certus.edu.pe", "Sistemas")
    registrar_docente("Carla Soto", "carla@certus.edu.pe", "Contabilidad")
    agregar_nota(1, "2025-I", 16.0)
    agregar_nota(1, "2025-II", 18.0)
    agregar_nota(2, "2025-II", 14.0)
    agregar_nota(3, "2025-I", 15.0)
    agregar_encuesta(1, "2025-II", 4.5)
    agregar_encuesta(2, "2025-II", 3.5)
    agregar_supervision(1, "2025-05-12")
    agregar_supervision(1, "2026-03-10")
    agregar_supervision(2, "2025-11-03")


def reporte_en_pantalla(carrera="Todas", periodo="Todos"):
    """Abre el reporte (como gestor) con esos filtros y devuelve lo que aparece en pantalla."""
    filtros = {"carrera": carrera, "periodo": periodo}
    return cliente_con_rol("gestor").get("/reportes", query_string=filtros).get_data(as_text=True)


def indicadores(pantalla):
    """Los 4 números de arriba, en orden: docentes, nota promedio, encuesta, supervisiones."""
    return re.findall(r'text-primary mb-0">(.*?)</p>', pantalla)


def filas_de_la_tabla(pantalla):
    """Cada fila de la tabla como una lista de textos (la fila de títulos no cuenta)."""
    filas = []
    for fila in re.findall(r"<tr>(.*?)</tr>", pantalla, re.S):
        celdas = [c.strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", fila, re.S)]
        if celdas:
            filas.append(celdas)
    return filas


def nombres_en_tabla(pantalla):
    return [fila[0] for fila in filas_de_la_tabla(pantalla)]


def fila_de(pantalla, nombre):
    """La fila de ese docente (lista de textos), o None si no sale en la tabla."""
    for fila in filas_de_la_tabla(pantalla):
        if fila[0] == nombre:
            return fila
    return None


# ===================== REGLA 01: solo entra correo @certus.edu.pe =====================
def test_regla01_entra_con_correo_de_certus():
    correo = "ana@certus.edu.pe"                  # Preparar
    entra = intentar_ingresar(correo)             # Ejecutar
    assert entra == True                          # Verificar

def test_regla01_no_entra_con_gmail():
    correo = "ana@gmail.com"
    entra = intentar_ingresar(correo)
    assert entra == False

def test_regla01_no_entra_solo_con_el_dominio():
    correo = "@certus.edu.pe"
    entra = intentar_ingresar(correo)
    assert entra == False

def test_regla01_entra_con_mayusculas_y_espacios():
    correo = "  ANA@CERTUS.EDU.PE "
    entra = intentar_ingresar(correo)
    assert entra == True

def test_regla01_no_entra_con_gmail_pegado_a_certus():
    correo = "ana@gmail.com@certus.edu.pe"
    entra = intentar_ingresar(correo)
    assert entra == False

def test_regla01_no_entra_con_dos_arrobas_seguidas():
    correo = "@@certus.edu.pe"
    entra = intentar_ingresar(correo)
    assert entra == False


# ============ REGLA 02: no se registra un docente incompleto ============
def test_regla02_registra_un_docente_completo():
    datos_nuevos()
    guardado = registrar_docente(nombre="Ana Ruiz", correo="ana@certus.edu.pe", carrera="Sistemas")
    assert guardado == True

def test_regla02_no_registra_sin_nombre():
    datos_nuevos()
    guardado = registrar_docente(nombre="")
    assert guardado == False

def test_regla02_no_registra_sin_carrera():
    datos_nuevos()
    guardado = registrar_docente(carrera="")
    assert guardado == False

def test_regla02_telefono_y_fecha_ya_no_son_opcionales():
    datos_nuevos()
    guardado = registrar_docente(telefono="", ingreso="")
    assert guardado == False


# ============ REGLA 03: no hay dos docentes con el mismo correo ============
def test_regla03_no_registra_un_correo_repetido():
    datos_nuevos()
    registrar_docente(correo="ana@certus.edu.pe")
    guardado = registrar_docente(nombre="Otra Persona", correo="ana@certus.edu.pe")
    assert guardado == False

def test_regla03_no_registra_el_mismo_correo_en_mayusculas():
    datos_nuevos()
    registrar_docente(correo="ana@certus.edu.pe")
    guardado = registrar_docente(nombre="Otra Persona", correo="ANA@CERTUS.EDU.PE")
    assert guardado == False

def test_regla03_al_corregir_no_se_puede_usar_el_correo_de_otro():
    datos_nuevos()
    registrar_docente(nombre="Ana", correo="ana@certus.edu.pe")
    registrar_docente(nombre="Beto", correo="beto@certus.edu.pe")
    id_de_beto = ids_guardados()[1]
    guardado = corregir_docente(id_de_beto, nombre="Beto", correo="ana@certus.edu.pe")
    assert guardado == False

def test_regla03_al_corregir_si_se_puede_dejar_su_propio_correo():
    datos_nuevos()
    registrar_docente(nombre="Ana", correo="ana@certus.edu.pe")
    id_de_ana = ids_guardados()[0]
    guardado = corregir_docente(id_de_ana, nombre="Ana María", correo="ana@certus.edu.pe")
    assert guardado == True


# ============ REGLA 04: cada docente tiene su propio número único ============
def test_regla04_el_primer_docente_recibe_el_numero_1():
    datos_nuevos()
    registrar_docente(correo="a@certus.edu.pe")
    assert ids_guardados() == [1]

def test_regla04_el_segundo_docente_recibe_el_numero_2():
    datos_nuevos()
    registrar_docente(correo="a@certus.edu.pe")
    registrar_docente(correo="b@certus.edu.pe")
    assert ids_guardados() == [1, 2]

def test_regla04_un_numero_borrado_no_se_vuelve_a_usar():
    datos_nuevos()
    for letra in "abc":
        registrar_docente(correo=letra + "@certus.edu.pe")     # números 1, 2 y 3
    almacen.guardar_todo("docentes", almacen.leer("docentes")[:2])   # se borra el docente 3
    registrar_docente(correo="d@certus.edu.pe")                 # docente nuevo
    assert ids_guardados()[-1] != 3


# ============ REGLA 05: lo guardado se conserva igual (tildes y ñ) ============
def test_regla05_se_conservan_las_tildes_y_la_enie():
    datos_nuevos()
    registrar_docente(nombre="María Peña Núñez")
    assert almacen.leer("docentes")[0]["nombre"] == "María Peña Núñez"

def test_regla05_el_archivo_se_lee_con_letras_normales():
    datos_nuevos()
    registrar_docente(nombre="María Peña")
    texto = open(almacen.ruta("docentes"), encoding="utf-8").read()
    assert "María Peña" in texto

def test_regla05_varios_docentes_se_conservan_en_orden():
    datos_nuevos()
    for nombre, letra in [("Ana", "a"), ("Beto", "b"), ("Carla", "c")]:
        registrar_docente(nombre=nombre, correo=letra + "@certus.edu.pe")
    nombres = [d["nombre"] for d in almacen.leer("docentes")]
    assert nombres == ["Ana", "Beto", "Carla"]

def test_regla05_un_dato_vacio_se_conserva_vacio():
    datos_nuevos()
    almacen.agregar("docentes", {"nombre": "Ana Ruiz", "correo": "ana@certus.edu.pe", "carrera": "Sistemas", "telefono": "", "ingreso": ""})
    assert almacen.leer("docentes")[0]["telefono"] == ""


# ============ REGLA 06: el buscador encuentra por nombre o carrera ============
def preparar_buscador():
    datos_nuevos()
    registrar_docente(nombre="Rosa Medina", correo="r@certus.edu.pe", carrera="Contabilidad")
    registrar_docente(nombre="María Torres", correo="m@certus.edu.pe", carrera="Administración")

def test_regla06_encuentra_por_nombre():
    preparar_buscador()
    pantalla = buscar("Rosa")
    assert "Rosa Medina" in pantalla

def test_regla06_encuentra_por_carrera():
    preparar_buscador()
    pantalla = buscar("Cont")
    assert "Rosa Medina" in pantalla

def test_regla06_no_importan_las_mayusculas():
    preparar_buscador()
    pantalla = buscar("ROSA")
    assert "Rosa Medina" in pantalla

def test_regla06_no_importan_las_tildes():
    preparar_buscador()
    pantalla = buscar("maria")
    assert "María Torres" in pantalla

def test_regla06_encuentra_por_apellido():
    preparar_buscador()
    pantalla = buscar("Medina")
    assert "Rosa Medina" in pantalla


# ============ REGLA 07: corregir un docente que no existe vuelve a la lista ============
def test_regla07_abrir_un_docente_que_no_existe_vuelve_a_la_lista():
    datos_nuevos()
    respuesta = cliente_con_rol("gestor").get("/docentes/99/editar")
    assert respuesta.status_code == 302 and respuesta.headers["Location"].endswith("/docentes")

def test_regla07_guardar_un_docente_que_no_existe_no_crea_nada():
    datos_nuevos()
    corregir_docente(99, nombre="Fantasma", correo="f@certus.edu.pe")
    assert almacen.leer("docentes") == []


# ============ REGLA 08: solo entra quien está registrado con un rol ============
def test_regla08_entra_el_administrador_inicial():
    datos_nuevos()
    entra = ingresar("admin@certus.edu.pe")
    assert entra == True

def test_regla08_no_entra_un_correo_de_certus_sin_rol():
    datos_nuevos()
    entra = ingresar("ana@certus.edu.pe")
    assert entra == False

def test_regla08_no_abre_la_lista_sin_haber_ingresado():
    datos_nuevos()
    sin_ingresar = legajo.app.test_client()
    assert puede_abrir(sin_ingresar, "/docentes") == False

def test_regla08_entra_un_registrado_aunque_escriba_mayusculas():
    datos_nuevos()
    usuario_registrado("ana@certus.edu.pe", "gestor")
    entra = ingresar("  ANA@CERTUS.EDU.PE ")
    assert entra == True


# ============ REGLA 09: cada persona ve solo lo de su rol ============
def test_regla09_el_gestor_entra_a_la_lista_de_docentes():
    datos_nuevos()
    assert puede_abrir(cliente_con_rol("gestor"), "/docentes") == True

def test_regla09_el_gestor_no_entra_a_usuarios():
    datos_nuevos()
    assert puede_abrir(cliente_con_rol("gestor"), "/usuarios") == False

def test_regla09_el_docente_no_entra_a_usuarios():
    datos_nuevos()
    assert puede_abrir(cliente_con_rol("docente"), "/usuarios") == False

def test_regla09_el_docente_no_entra_a_la_lista_de_docentes():
    datos_nuevos()
    assert puede_abrir(cliente_con_rol("docente"), "/docentes") == False

def test_regla09_el_docente_no_entra_a_reportes():
    datos_nuevos()
    assert puede_abrir(cliente_con_rol("docente"), "/reportes") == False


# ============ REGLA 10: un docente solo ve su propia ficha ============
def test_regla10_el_docente_ve_su_propia_ficha():
    datos_nuevos()
    registrar_docente(nombre="Ana", correo="ana@certus.edu.pe")           # ficha número 1
    ana = cliente_con_rol("docente", "ana@certus.edu.pe")
    assert puede_abrir(ana, "/docentes/1/ficha") == True

def test_regla10_el_docente_no_ve_la_ficha_de_otro():
    datos_nuevos()
    registrar_docente(nombre="Ana", correo="ana@certus.edu.pe")           # ficha número 1
    registrar_docente(nombre="Beto", correo="beto@certus.edu.pe")         # ficha número 2
    ana = cliente_con_rol("docente", "ana@certus.edu.pe")
    assert puede_abrir(ana, "/docentes/2/ficha") == False

def test_regla10_un_docente_sin_ficha_no_entra():
    datos_nuevos()
    usuario_registrado("beto@certus.edu.pe", "docente")                   # tiene rol, pero no tiene ficha
    entra = ingresar("beto@certus.edu.pe")
    assert entra == False


# ============ REGLA 11: solo el administrador registra usuarios, y el rol es uno de los tres ============
def test_regla11_el_administrador_registra_un_usuario():
    datos_nuevos()
    guardado = registrar_usuario(correo="ana@certus.edu.pe", rol="gestor", quien="administrador")
    assert guardado == True

def test_regla11_el_gestor_no_puede_registrar_usuarios():
    datos_nuevos()
    guardado = registrar_usuario(correo="ana@certus.edu.pe", quien="gestor")
    assert guardado == False

def test_regla11_no_registra_un_rol_que_no_existe():
    datos_nuevos()
    guardado = registrar_usuario(rol="jefe")
    assert guardado == False

def test_regla11_no_registra_un_correo_que_no_es_de_certus():
    datos_nuevos()
    guardado = registrar_usuario(correo="ana@gmail.com")
    assert guardado == False


# ============ REGLA 12: no hay dos usuarios con el mismo correo ============
def test_regla12_no_registra_un_correo_repetido():
    datos_nuevos()
    registrar_usuario(correo="ana@certus.edu.pe")
    guardado = registrar_usuario(nombre="Otra Persona", correo="ana@certus.edu.pe")
    assert guardado == False

def test_regla12_no_registra_el_mismo_correo_en_mayusculas():
    datos_nuevos()
    registrar_usuario(correo="ana@certus.edu.pe")
    guardado = registrar_usuario(nombre="Otra Persona", correo="ANA@CERTUS.EDU.PE")
    assert guardado == False


# ============ REGLA 13 (SC-01): el teléfono y la fecha de ingreso son obligatorios ============
def test_regla13_no_registra_sin_telefono_ni_fecha():
    datos_nuevos()
    guardado = registrar_docente(telefono="", ingreso="")
    assert guardado == False

def test_regla13_no_registra_sin_telefono_con_fecha():
    datos_nuevos()
    guardado = registrar_docente(telefono="", ingreso="2019-03-01")
    assert guardado == False

def test_regla13_registra_con_telefono_y_fecha():
    datos_nuevos()
    guardado = registrar_docente(telefono="987 654 321", ingreso="2019-03-01")
    assert guardado == True

# ============ REGLA 14 (paso 8): la nota va de 0 a 20 ============
def test_regla14_acepta_la_nota_0():
    datos_nuevos()
    registrar_docente()                              # ficha número 1
    guardado = agregar_nota(1, "2025-I", 0)
    assert guardado == True

def test_regla14_acepta_la_nota_20():
    datos_nuevos()
    registrar_docente()
    guardado = agregar_nota(1, "2025-I", 20)
    assert guardado == True

def test_regla14_no_acepta_la_nota_21():
    datos_nuevos()
    registrar_docente()
    guardado = agregar_nota(1, "2025-I", 21)
    assert guardado == False

def test_regla14_no_acepta_una_nota_negativa():
    datos_nuevos()
    registrar_docente()
    guardado = agregar_nota(1, "2025-I", -1)
    assert guardado == False


# ============ REGLA 15 (paso 8): no se repite un periodo por docente ============
def test_regla15_no_repite_el_periodo_del_mismo_docente():
    datos_nuevos()
    registrar_docente()
    agregar_nota(1, "2025-I", 17.5)
    guardado = agregar_nota(1, "2025-I", 16)
    assert guardado == False

def test_regla15_otro_docente_si_puede_usar_ese_periodo():
    datos_nuevos()
    registrar_docente(nombre="Ana", correo="ana@certus.edu.pe")          # ficha número 1
    registrar_docente(nombre="Beto", correo="beto@certus.edu.pe")        # ficha número 2
    agregar_nota(1, "2025-I", 17.5)
    guardado = agregar_nota(2, "2025-I", 14)
    assert guardado == True


# ============ REGLA 16 (paso 8): el promedio se calcula bien ============
def test_regla16_promedio_de_17_5_y_18_es_17_8():
    datos_nuevos()
    registrar_docente()
    agregar_nota(1, "2025-I", 17.5)
    agregar_nota(1, "2025-II", 18)
    pantalla = ficha_en_pantalla(1)
    assert "Promedio: <strong>17.8</strong>" in pantalla

def test_regla16_con_una_sola_nota_el_promedio_es_esa_nota():
    datos_nuevos()
    registrar_docente()
    agregar_nota(1, "2025-I", 15)
    pantalla = ficha_en_pantalla(1)
    assert "Promedio: <strong>15.0</strong>" in pantalla

def test_regla16_sin_notas_no_hay_promedio():
    datos_nuevos()
    registrar_docente()
    pantalla = ficha_en_pantalla(1)
    assert "Promedio: <strong>—</strong>" in pantalla

# ============ REGLA 17 (paso 9): la supervisión se registra completa ============
def test_regla17_registra_una_supervision_completa():
    datos_nuevos()
    registrar_docente()                              # ficha número 1
    guardado = agregar_supervision(1)
    assert guardado == True
 
def test_regla17_no_registra_sin_fecha():
    datos_nuevos()
    registrar_docente()
    guardado = agregar_supervision(1, fecha="")
    assert guardado == False
 
def test_regla17_no_registra_sin_supervisor():
    datos_nuevos()
    registrar_docente()
    guardado = agregar_supervision(1, supervisor="")
    assert guardado == False
 
def test_regla17_no_registra_sin_comentario():
    datos_nuevos()
    registrar_docente()
    guardado = agregar_supervision(1, comentario="")
    assert guardado == False

# ============ REGLA 18 (paso 9): el puntaje de la encuesta va de 0 a 5 ============
def test_regla18_acepta_el_puntaje_0():
    datos_nuevos()
    registrar_docente()
    guardado = agregar_encuesta(1, "2025-II", 0)
    assert guardado == True
 
def test_regla18_acepta_el_puntaje_5():
    datos_nuevos()
    registrar_docente()
    guardado = agregar_encuesta(1, "2025-II", 5)
    assert guardado == True
 
def test_regla18_no_acepta_el_puntaje_6():
    datos_nuevos()
    registrar_docente()
    guardado = agregar_encuesta(1, "2025-II", 6)
    assert guardado == False
 
def test_regla18_no_acepta_un_puntaje_negativo():
    datos_nuevos()
    registrar_docente()
    guardado = agregar_encuesta(1, "2025-II", -1)
    assert guardado == False

# ============ REGLA 19 (paso 9): no se repite un periodo en las encuestas de un docente ============
def test_regla19_no_repite_el_periodo_del_mismo_docente():
    datos_nuevos()
    registrar_docente()
    agregar_encuesta(1, "2025-II", 4.6)
    guardado = agregar_encuesta(1, "2025-II", 3)
    assert guardado == False
 
def test_regla19_otro_docente_si_puede_usar_ese_periodo():
    datos_nuevos()
    registrar_docente(nombre="Ana", correo="ana@certus.edu.pe")          # ficha número 1
    registrar_docente(nombre="Beto", correo="beto@certus.edu.pe")        # ficha número 2
    agregar_encuesta(1, "2025-II", 4.6)
    guardado = agregar_encuesta(2, "2025-II", 3.9)
    assert guardado == True

# ============ REGLA 20 (paso 9): el promedio de la encuesta se calcula bien ============
def test_regla20_promedio_de_4_5_y_4_es_4_3():
    datos_nuevos()
    registrar_docente()
    agregar_encuesta(1, "2025-I", 4.5)
    agregar_encuesta(1, "2025-II", 4)
    pantalla = ficha_en_pantalla(1)
    assert "Promedio: <strong>4.3 / 5</strong>" in pantalla
 
def test_regla20_sin_encuestas_no_hay_promedio():
    datos_nuevos()
    registrar_docente()
    agregar_nota(1, "2025-I", 15)    # para que las notas no den «—»
    pantalla = ficha_en_pantalla(1)
    assert "Promedio: <strong>—</strong>" in pantalla

# ============ REGLA 21 (SC-02): el periodo se escribe como AAAA-I o AAAA-II ============
def test_regla21_acepta_un_periodo_con_formato_valido():
    datos_nuevos()
    registrar_docente()
    guardado = agregar_nota(1, "2025-I", 17.5)
    assert guardado == True
 
def test_regla21_acepta_el_periodo_en_minusculas():
    datos_nuevos()
    registrar_docente()
    guardado = agregar_nota(1, "2025-ii", 17.5)
    assert guardado == True
 
def test_regla21_no_acepta_hola_como_periodo_de_la_nota():
    datos_nuevos()
    registrar_docente()
    guardado = agregar_nota(1, "HOLA", 17.5)
    assert guardado == False
 
def test_regla21_no_acepta_el_periodo_2025_iii_en_la_nota():
    datos_nuevos()
    registrar_docente()
    guardado = agregar_nota(1, "2025-III", 17.5)
    assert guardado == False
 
def test_regla21_no_acepta_hola_como_periodo_de_la_encuesta():
    datos_nuevos()
    registrar_docente()
    guardado = agregar_encuesta(1, "HOLA", 4.6)
    assert guardado == False
 
def test_regla21_no_acepta_el_periodo_2025_iii_en_la_encuesta():
    datos_nuevos()
    registrar_docente()
    guardado = agregar_encuesta(1, "2025-III", 4.6)
    assert guardado == False

# ============ REGLA 22 (paso 10): la ficha reúne el legajo ============
def test_regla22_la_ficha_muestra_los_datos_personales():
    datos_nuevos()
    registrar_docente()
    pantalla = ficha_en_pantalla(1)
    esperado = ["Ana Ruiz", "ana@certus.edu.pe", "Sistemas",
                "987 654 321", "2019-03-01"]
    assert aparece_todo(pantalla, esperado) == True
 
def test_regla22_la_ficha_muestra_notas_supervision_y_encuesta():
    datos_nuevos()
    registrar_docente()
    llenar_legajo(1)
    pantalla = ficha_en_pantalla(1)
    esperado = ["17.5", "Dir. Académica", "4.6 / 5"]
    assert aparece_todo(pantalla, esperado) == True

# ============ REGLA 23 (paso 10): la ficha tiene el botón de imprimir ============
def test_regla23_el_gestor_ve_el_boton_de_imprimir():
    datos_nuevos()
    registrar_docente()
    pantalla = ficha_en_pantalla(1)
    assert 'onclick="window.print()"' in pantalla
 
def test_regla23_el_docente_ve_el_boton_de_imprimir_en_su_ficha():
    datos_nuevos()
    registrar_docente()
    pantalla = ficha_en_pantalla(1, "docente", "ana@certus.edu.pe")
    assert 'onclick="window.print()"' in pantalla

# ============ REGLA 24 (paso 10): al imprimir sale solo la ficha ============
def test_regla24_el_menu_superior_no_se_imprime():
    datos_nuevos()
    registrar_docente()
    pantalla = ficha_en_pantalla(1)
    assert "bg-primary d-print-none" in pantalla
 
def test_regla24_los_botones_volver_e_imprimir_no_se_imprimen():
    datos_nuevos()
    registrar_docente()
    pantalla = ficha_en_pantalla(1)
    assert 'class="row g-2 mb-3 d-print-none"' in pantalla
 
def test_regla24_el_formulario_de_evaluaciones_no_se_imprime():
    datos_nuevos()
    registrar_docente()
    pantalla = ficha_en_pantalla(1)
    assert 'evaluaciones" class="d-print-none"' in pantalla
 
def test_regla24_el_formulario_de_supervisiones_no_se_imprime():
    datos_nuevos()
    registrar_docente()
    pantalla = ficha_en_pantalla(1)
    assert 'supervisiones" class="d-print-none"' in pantalla
 
def test_regla24_el_formulario_de_encuestas_no_se_imprime():
    datos_nuevos()
    registrar_docente()
    pantalla = ficha_en_pantalla(1)
    assert 'encuestas" class="d-print-none"' in pantalla
 
def test_regla24_el_boton_eliminar_docente_no_se_imprime():
    datos_nuevos()
    registrar_docente()
    pantalla = ficha_en_pantalla(1)
    assert "btn-outline-danger d-print-none" in pantalla

# ============ REGLA 25 (paso 10): ancho del botón de imprimir ============
def test_regla25_el_docente_ve_imprimir_a_todo_el_ancho():
    datos_nuevos()
    registrar_docente()
    pantalla = ficha_en_pantalla(1, "docente", "ana@certus.edu.pe")
    assert 'class="col-12 d-grid"' in pantalla
 
def test_regla25_el_gestor_ve_volver_e_imprimir_a_medio_ancho():
    datos_nuevos()
    registrar_docente()
    pantalla = ficha_en_pantalla(1)
    assert pantalla.count('class="col-12 col-md-6 d-grid"') == 2


# ============ REGLA 26 (paso 11): el reporte muestra a todos los docentes ============
def test_regla26_sin_filtros_salen_todos_los_docentes():
    preparar_reporte()
    pantalla = reporte_en_pantalla()
    esperado = ["Ana Ruiz", "Beto Paz", "Carla Soto"]
    assert nombres_en_tabla(pantalla) == esperado

def test_regla26_sin_docentes_el_reporte_sale_en_cero():
    datos_nuevos()
    pantalla = reporte_en_pantalla()
    assert indicadores(pantalla) == ["0", "—", "—", "0"]

# ============ REGLA 27 (paso 11): el filtro por carrera ============
def test_regla27_sistemas_no_muestra_a_contabilidad():
    preparar_reporte()
    pantalla = reporte_en_pantalla(carrera="Sistemas")
    assert nombres_en_tabla(pantalla) == ["Ana Ruiz", "Beto Paz"]

def test_regla27_los_indicadores_se_recalculan_con_la_carrera():
    preparar_reporte()
    pantalla = reporte_en_pantalla(carrera="Sistemas")
    assert indicadores(pantalla) == ["2", "15.5", "4.0", "3"]

# ============ REGLA 28 (paso 11): el filtro por periodo ============
def test_regla28_el_periodo_usa_solo_las_notas_de_ese_periodo():
    preparar_reporte()
    pantalla = reporte_en_pantalla(periodo="2025-II")
    fila = fila_de(pantalla, "Ana Ruiz")
    assert fila == ["Ana Ruiz", "Sistemas", "18.0", "4.5", "2"]

def test_regla28_no_sale_quien_no_tiene_datos_en_ese_periodo():
    preparar_reporte()
    pantalla = reporte_en_pantalla(periodo="2025-II")
    assert nombres_en_tabla(pantalla) == ["Ana Ruiz", "Beto Paz"]

# ============ REGLA 29 (paso 11): los indicadores se calculan bien ============
def test_regla29_la_nota_promedio_sale_de_los_promedios():
    preparar_reporte()
    pantalla = reporte_en_pantalla()
    assert indicadores(pantalla)[1] == "15.3"

def test_regla29_la_encuesta_solo_cuenta_a_quien_la_tiene():
    preparar_reporte()
    pantalla = reporte_en_pantalla()
    assert indicadores(pantalla)[2] == "4.0"
    assert fila_de(pantalla, "Carla Soto")[3] == "—"

# ============ REGLA 30 (paso 11): las supervisiones no tienen periodo ============
def test_regla30_el_periodo_no_filtra_las_supervisiones():
    preparar_reporte()
    pantalla = reporte_en_pantalla(periodo="2025-II")
    assert fila_de(pantalla, "Ana Ruiz")[4] == "2"
    assert indicadores(pantalla)[3] == "3"

def test_regla30_la_pantalla_avisa_que_se_cuentan_completas():
    preparar_reporte()
    pantalla = reporte_en_pantalla()
    aviso = "se cuentan completas porque no tienen periodo"
    assert aparece_todo(pantalla, ["Supervisiones (total)", aviso])

# ============ REGLA 31 (paso 11): carrera y periodo juntos ============
def test_regla31_sistemas_y_2025_ii_dan_dos_docentes():
    preparar_reporte()
    pantalla = reporte_en_pantalla("Sistemas", "2025-II")
    assert indicadores(pantalla) == ["2", "16.0", "4.0", "3"]

def test_regla31_una_combinacion_sin_docentes_sale_en_cero():
    preparar_reporte()
    pantalla = reporte_en_pantalla("Contabilidad", "2025-II")
    assert indicadores(pantalla) == ["0", "—", "—", "0"]

# ============ REGLA 32 (paso 11): la lista de periodos sale de los datos ============
def test_regla32_la_lista_de_periodos_sale_de_los_datos():
    preparar_reporte()
    pantalla = reporte_en_pantalla()
    assert "<option>2025-II</option>" in pantalla
    assert "<option>2026-I</option>" not in pantalla

def test_regla32_sale_un_periodo_que_solo_tiene_encuesta():
    preparar_reporte()
    agregar_encuesta(3, "2026-I", 4.0)
    pantalla = reporte_en_pantalla()
    assert "<option>2026-I</option>" in pantalla

# ============ REGLA 33 (paso 11): el reporte se adapta al celular ============
def test_regla33_la_tabla_se_desliza_en_el_celular():
    preparar_reporte()
    pantalla = reporte_en_pantalla()
    assert 'class="table-responsive"' in pantalla

def test_regla33_los_indicadores_van_en_dos_columnas_en_celular():
    preparar_reporte()
    pantalla = reporte_en_pantalla()
    assert pantalla.count('class="col-6 col-md-3"') == 4


# ============ funciones del paso 11B ============
def eliminar_docente(docente_id, rol="gestor"):
    """Pulsa 'Eliminar docente'. Devuelve True si el sistema vuelve a la lista."""
    respuesta = cliente_con_rol(rol).post(f"/docentes/{docente_id}/eliminar")
    assert respuesta.status_code != 404, "la pantalla de eliminar no existe"
    return respuesta.status_code == 302 and respuesta.headers["Location"].endswith("/docentes")


def cuantos_registros(docente_id):
    """Cuántas notas, supervisiones y encuestas tiene guardadas ese docente."""
    return [len(legajo.registros_de(n, docente_id)) for n in ["evaluaciones", "supervisiones", "encuestas"]]


def enviar_como_docente(parte, datos):
    """Un docente intenta guardar algo en su propia ficha (número 1)."""
    cliente_con_rol("docente", "ana@certus.edu.pe").post(f"/docentes/1/{parte}", data=datos)


# ============ REGLA 34 (paso 11B): quién puede eliminar un docente ============
def test_regla34_el_gestor_elimina_un_docente():
    datos_nuevos()
    registrar_docente()
    eliminar_docente(1, "gestor")
    assert ids_guardados() == []

def test_regla34_el_administrador_elimina_un_docente():
    datos_nuevos()
    registrar_docente()
    eliminar_docente(1, "administrador")
    assert ids_guardados() == []

def test_regla34_el_docente_no_puede_eliminar():
    datos_nuevos()
    registrar_docente()
    eliminar_docente(1, "docente")
    assert ids_guardados() == [1]

# ============ REGLA 35 (paso 11B): al eliminar se borra su legajo ============
def test_regla35_se_borran_sus_notas_supervisiones_y_encuestas():
    datos_nuevos()
    registrar_docente()
    llenar_legajo(1)
    eliminar_docente(1)
    assert cuantos_registros(1) == [0, 0, 0]

def test_regla35_no_se_toca_el_legajo_de_otro_docente():
    datos_nuevos()
    registrar_docente(nombre="Ana", correo="ana@certus.edu.pe")
    registrar_docente(nombre="Beto", correo="beto@certus.edu.pe")
    llenar_legajo(2)
    eliminar_docente(1)
    assert cuantos_registros(2) == [1, 1, 1]

# ============ REGLA 36 (paso 11B): lo que se conserva ============
def test_regla36_el_usuario_del_docente_no_se_borra():
    datos_nuevos()
    usuario_registrado("ana@certus.edu.pe", "docente")
    registrar_docente()
    eliminar_docente(1)
    assert legajo.buscar_usuario("ana@certus.edu.pe") is not None

def test_regla36_el_numero_eliminado_no_se_reusa():
    datos_nuevos()
    registrar_docente()
    eliminar_docente(1)
    registrar_docente()
    assert ids_guardados() == [2]

def test_regla36_eliminar_uno_que_no_existe_no_borra_nada():
    datos_nuevos()
    registrar_docente()
    vuelve = eliminar_docente(99)
    assert vuelve == True and ids_guardados() == [1]

# ============ REGLA 37 (paso 11B): el botón pide confirmación ============
def test_regla37_el_boton_pide_confirmacion():
    datos_nuevos()
    registrar_docente()
    pantalla = ficha_en_pantalla(1)
    assert 'onsubmit="return confirm(' in pantalla

def test_regla37_el_docente_no_ve_el_boton_eliminar():
    datos_nuevos()
    registrar_docente()
    pantalla = ficha_en_pantalla(1, "docente", "ana@certus.edu.pe")
    assert "/docentes/1/eliminar" not in pantalla

# ============ REGLA 38 (paso 11B): el docente solo mira ============
def test_regla38_el_docente_no_guarda_notas():
    datos_nuevos()
    registrar_docente()
    enviar_como_docente("evaluaciones", {"periodo": "2025-I", "nota": "20"})
    assert almacen.leer("evaluaciones") == []

def test_regla38_el_docente_no_guarda_supervisiones():
    datos_nuevos()
    registrar_docente()
    enviar_como_docente("supervisiones", {"fecha": "2025-05-12", "supervisor": "Yo", "comentario": "Bien"})
    assert almacen.leer("supervisiones") == []

def test_regla38_el_docente_no_guarda_encuestas():
    datos_nuevos()
    registrar_docente()
    enviar_como_docente("encuestas", {"periodo": "2025-II", "puntaje": "5"})
    assert almacen.leer("encuestas") == []


# ============ Ejecutor simple: no necesita pytest ============
if __name__ == "__main__":
    pruebas = [(n, f) for n, f in globals().items() if n.startswith("test_")]
    pruebas.sort(key=lambda p: p[1].__code__.co_firstlineno)
    verdes = 0
    for i, (nombre, f) in enumerate(pruebas, 1):
        try:
            f(); estado = "VERDE"; verdes += 1
        except AssertionError:
            estado = "ROJO "
        except Exception as e:
            estado = "ERROR"
        regla = nombre.split("_")[1].replace("regla", "Regla ")
        print(f"PU-{i:02d}  {regla}  {estado}  {nombre[len('test_regla00_'):]}")
    print(f"\n{verdes} verdes y {len(pruebas) - verdes} en rojo, de {len(pruebas)} pruebas")
