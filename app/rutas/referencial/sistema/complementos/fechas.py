# complementos/fechas.py

from datetime import datetime, date, timezone, timedelta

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


def validar_rango_fechas(fecha_entrega, fecha_vigencia, fecha_vencimiento):
    """
    Verifica que la fecha de entrega esté dentro del rango de vigencia y vencimiento.
    
    :return: True si es válido, False si no lo es
    """
    # Si la fecha está fuera del rango, retorna False
    if fecha_entrega < fecha_vigencia or fecha_entrega > fecha_vencimiento:
        return False

    return True


def to_iso_date_comparar(value):
    """
    Convierte una cadena de fecha a un objeto datetime en el formato ISO.
    Intenta el formato DD/MM/YYYY y, si falla, intenta el formato YYYY-MM-DD.

    :param value: Cadena de fecha a convertir (ej: '29/09/2025' o '2025-09-29').
    :return: Objeto datetime.date.
    :raises ValueError: Si la cadena no coincide con ninguno de los formatos esperados.
    """
    if not value:
        return None
    
    # 1. Intentar el formato 'DD/MM/YYYY' primero
    try:
        dt = datetime.strptime(value, '%d/%m/%Y')
        return dt.date()
    except ValueError:
        pass  # Si falla, continuar al siguiente intento
    
    # 2. Intentar el formato 'YYYY-MM-DD' (ISO format)
    try:
        dt = datetime.strptime(value, '%Y-%m-%d')
        return dt.date()
    except ValueError:
        # Si ambos intentos fallan, lanzamos un error claro
        raise ValueError(
            f"Cadena de fecha '{value}' no coincide con los formatos "
            f"esperados: DD/MM/YYYY o YYYY-MM-DD"
        )


def to_human_datetime(value):
    """
    Convierte datetime o cadena ISO a formato 'DD/MM/YYYY HH:MM'
    Acepta formatos: '2025-11-16T22:37:49.707518' o datetime object
    """
    if not value:
        return '-'
    
    # Si es string ISO
    if isinstance(value, str):
        try:
            # Intentar parsear formato completo con microsegundos
            if 'T' in value:
                # Remover timezone si existe (+00:00, Z, etc)
                value_clean = value.split('+')[0].split('Z')[0]
                # Parsear con o sin microsegundos
                if '.' in value_clean:
                    dt = datetime.strptime(value_clean, '%Y-%m-%dT%H:%M:%S.%f')
                else:
                    dt = datetime.strptime(value_clean, '%Y-%m-%dT%H:%M:%S')
            else:
                # Formato sin T
                dt = datetime.strptime(value, '%Y-%m-%d %H:%M:%S')
        except ValueError:
            return str(value)  # Si no se puede parsear, devolver original
    # Si ya es datetime
    elif isinstance(value, datetime):
        dt = value
    else:
        return str(value)
    
    return dt.strftime('%d/%m/%Y %H:%M')


def format_time_field(time_value):
    """
    Convierte campos de hora que pueden ser TIME, TIMESTAMP o timedelta a string HH:MM:SS
    
    Args:
        time_value: Puede ser datetime, time, timedelta o string
        
    Returns:
        String en formato 'HH:MM:SS' o None si time_value es None
    """
    if not time_value:
        return None
    
    # Si es TIMESTAMP (datetime)
    if hasattr(time_value, 'strftime'):
        return time_value.strftime('%H:%M:%S')
    
    # Si es timedelta
    if hasattr(time_value, 'total_seconds'):
        total_seconds = int(time_value.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    
    # Si ya es string
    return str(time_value)