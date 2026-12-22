import os

LONGITUD_MAXIMA: int = 200
MAX_LONGITUD_NOMBRE: int = 100
CARACTERES_PROHIBIDOS: tuple[str, ...] = ("/", "\\", "\x00")


def validar_nombre(nombre: str) -> str:
    if not nombre or not nombre.strip():
        raise ValueError("El nombre no puede estar vacío ni contener solo espacios")

    if len(nombre) > MAX_LONGITUD_NOMBRE:
        raise ValueError(
            f"El nombre no puede superar los {MAX_LONGITUD_NOMBRE} caracteres"
        )

    for caracter in nombre:
        if caracter in CARACTERES_PROHIBIDOS:
            raise ValueError("El nombre contiene caracteres no permitidos")

    nombre_limpio = nombre.strip()

    if nombre_limpio in (".", ".."):
        raise ValueError("El nombre no es válido")

    return nombre_limpio


def sanear_nombre_archivo_zip(name: str | None) -> str:
    """
    Sanear nombres de archivos para usar dentro de ZIP
    """
    if not name:
        return "unnamed"

    # Bytes nulos.
    name = name.replace("\x00", "")

    name = name.replace("/", "_").replace("\\", "_")

    name = name.strip(". ")

    if not name or name == "." or name == "..":
        return "unnamed"

    if len(name) > LONGITUD_MAXIMA:
        name = name[:LONGITUD_MAXIMA].rsplit(".", 1)[0]
        if not name:
            name = "unnamed"

    return name


def obtener_nombre_unico_zip(
    nombre: str,
    path_base: str,
    nombres_usados: set[str],
    es_carpeta: bool = False,
) -> str:
    # Si el nombre de archivo ya existe dentro del zip, añade (1) (2)...
    if es_carpeta:
        sufijo_carpeta = "/"
    else:
        sufijo_carpeta = ""
    
    candidato = f"{path_base}{nombre}{sufijo_carpeta}"

    if candidato not in nombres_usados:
        nombres_usados.add(candidato)

        return candidato

    if es_carpeta:
        base, ext = nombre, ""
    else:
        base, ext = os.path.splitext(nombre)

    contador: int = 1
    while True:
        candidato = f"{path_base}{base} ({contador}){ext}{sufijo_carpeta}"

        if candidato not in nombres_usados:
            nombres_usados.add(candidato)

            return candidato
            
        contador += 1
