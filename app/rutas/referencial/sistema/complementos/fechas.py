# complementos/fechas.py

from datetime import datetime, date , timezone, timedelta

def to_iso_date(value):
    """
    Convierte `value` (str 'DD/MM/YYYY' o date/datetime) a cadena ISO 'YYYY-MM-DD'.
    Devuelve None si `value` es falsy.
    """
    if not value:
        return None

    # Si viene como string 'DD/MM/YYYY'
    if isinstance(value, str):
        try:
            dt = datetime.strptime(value, '%d/%m/%Y')
        except ValueError:
            raise ValueError(f"Cadena no coincide con DD/MM/YYYY: {value}")
    # Si ya es date o datetime
    elif isinstance(value, (date, datetime)):
        dt = value
    else:
        raise TypeError(f"Formato de fecha no soportado: {type(value)}")

    return dt.strftime('%Y-%m-%d')


def from_iso_date(value):
    """
    Convierte cadena ISO 'YYYY-MM-DD' a datetime.date.
    Devuelve None si `value` es falsy.
    """
    if not value:
        return None
    if not isinstance(value, str):
        raise TypeError(f"Se esperaba string YYYY-MM-DD, vino {type(value)}")
    return datetime.strptime(value, '%Y-%m-%d').date()

def to_human_date(value):
    """
    Convierte date, datetime o cadena ISO 'YYYY-MM-DD' a formato 'DD/MM/YYYY'
    """
    if not value:
        return ''
    if isinstance(value, str):
        try:
            dt = datetime.strptime(value, '%Y-%m-%d')
        except ValueError:
            return value  # Si ya está en formato humano
    elif isinstance(value, (datetime, date)):
        dt = value
    else:
        return str(value)
    return dt.strftime('%d/%m/%Y')

def fecha_hora_actual_gmt(offset_horas=0):
    """
    Devuelve la fecha y hora actual en GMT con offset.
    
    :param offset_horas: entero, ej: -3 para GMT-3
    :return: tupla (fecha_iso, hora_24h)
        - fecha_iso: 'YYYY-MM-DD'
        - hora_24h: 'HH:MM:SS'
    """
    tz = timezone(timedelta(hours=offset_horas))
    ahora = datetime.now(tz)
    fecha = ahora.strftime('%Y-%m-%d')
    hora = ahora.strftime('%H:%M:%S')  # formato 24h
    return fecha, hora
