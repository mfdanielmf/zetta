# AUTH
class CorreoYaUsadoException(Exception):
    pass


class UsuarioNoAutenticadoException(Exception):
    pass


# USUARIOS
class UsuarioNoEncontradoException(Exception):
    pass


class ContraseñaIncorrectaException(Exception):
    pass


# ARCHIVOS
class TamañoExcedidoException(Exception):
    pass


class CuotaExcedidaException(Exception):
    pass


class TamañoZipExcedidoException(Exception):
    pass


class TipoArchivoNoPermitidoException(Exception):
    pass


class ArchivoNoEncontradoException(Exception):
    pass


class ArchivoPapeleraException(Exception):
    pass


# CARPETAS
class CarpetaNoEncontradaException(Exception):
    pass


class CarpetaPapeleraException(Exception):
    pass


# COMPARTIDOS
class PropietarioException(Exception):
    pass


class YaCompartidoException(Exception):
    pass


# GENERAL
class IdYaUsadaException(Exception):
    pass


class NombreYaUsadoException(Exception):
    pass


class NombreInvalidoException(Exception):
    pass


class MovimientoInvalidoException(Exception):
    pass


class MovimientoStorageException(Exception):
    pass


class EliminarDiscoException(Exception):
    pass
