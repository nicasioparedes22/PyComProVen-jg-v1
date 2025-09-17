from decimal import Decimal
import decimal
import math

def comple_to_option(i):
    """Convierte un registro de la BD en un dict apto para el <select>."""
    return {
        "id":   i["codigo_item"],
        "text": f'{i["descripcion"]} ({i["marca"]})',
        "uni_abre": f'({i["uni_abre"]}) {i["unidad_medida"]}',
        "impuesto_descripcion": i["impuesto_descripcion"],    # <-- AGREGADO
        "codigo_item": i["codigo_item"] # Correcto
    }

def redondear_guaranies(monto):
  """
  Redondea un monto en guaraníes al múltiplo de 50 más cercano.
  """
  # 1. Divide el monto por 50.
  # 2. Redondea el resultado al entero más cercano.
  # 3. Multiplica el resultado de vuelta por 50.
  return int(round(monto / 50) * 50)

def redondear_dos_decimales(monto):
    """
    Redondea un monto a dos decimales de forma precisa.

    Args:
        monto (float o decimal): El valor numérico a redondear.

    Returns:
        decimal: El monto redondeado a dos decimales.
    """
    # 1. Convertir el monto a un objeto Decimal para cálculos precisos.
    #    Se usa un string para evitar errores de precisión de punto flotante.
    monto_decimal = decimal.Decimal(str(monto))
    
    # 2. Redondear a dos decimales usando ROUND_HALF_UP (regla de redondeo común).
    #    '0.00' es el patrón que define la precisión.
    return monto_decimal.quantize(decimal.Decimal('0.00'), rounding=decimal.ROUND_HALF_UP)

import math

def calcular_impuesto_item(item):
    """
    Calcula los impuestos y totales para un ítem, redondeando a enteros.
    
    Args:
        item (dict): Un diccionario que contiene los datos del ítem.

    Returns:
        dict: Un diccionario con los valores de subtotal, IVA, y total calculados.
    """
    if not item:
        return {
            'subtotal_sin_iva': 0,
            'monto_iva': 0,
            'total': 0,
            'precio_unitario_sin_iva': 0
        }

    # Validar y convertir valores numéricos
    cantidad = float(item.get('cantidad_recibida', 0))
    precio_unitario_con_iva = float(item.get('precio_unitario', 0))

    if cantidad == 0 or precio_unitario_con_iva == 0:
        return {
            'subtotal_sin_iva': 0,
            'monto_iva': 0,
            'total': 0,
            'precio_unitario_sin_iva': 0
        }

    # Obtener el porcentaje de IVA
    porcentaje_iva = float(item.get('porcentaje', 10))

    # Calcular precio unitario sin IVA y subtotales
    subtotal_con_iva = cantidad * precio_unitario_con_iva
    
    if porcentaje_iva == 0:
        # Exento de IVA
        precio_unitario_sin_iva = precio_unitario_con_iva
        subtotal_sin_iva = subtotal_con_iva
        monto_iva = 0
    else:
        # Usar el divisor_incluido o factor_aplicacion si están disponibles
        if item.get('divisor_incluido'):
            divisor = float(item['divisor_incluido'])
            multiplicador = divisor - 1
            precio_unitario_sin_iva = (precio_unitario_con_iva / divisor) * multiplicador
            subtotal_sin_iva = (subtotal_con_iva / divisor) * multiplicador
        elif item.get('factor_aplicacion'):
            factor = float(item['factor_aplicacion'])
            precio_unitario_sin_iva = precio_unitario_con_iva / factor
            subtotal_sin_iva = subtotal_con_iva / factor
        else:
            # Cálculo estándar si no hay divisor_incluido ni factor_aplicacion
            divisor = 1 + (porcentaje_iva / 100)
            precio_unitario_sin_iva = precio_unitario_con_iva / divisor
            subtotal_sin_iva = subtotal_con_iva / divisor
        
        monto_iva = subtotal_con_iva - subtotal_sin_iva

    # Redondear a enteros (similar a Math.round() en JS)
    # También puedes usar int() para truncar
    precio_unitario_sin_iva = round(precio_unitario_sin_iva)
    subtotal_sin_iva = round(subtotal_sin_iva)
    monto_iva = round(monto_iva)
    
    # El total siempre es la suma del subtotal sin IVA más el IVA
    total_con_iva = subtotal_sin_iva + monto_iva

    # Retornar diccionario con todos los valores calculados
    return {
        'subtotal_sin_iva': subtotal_sin_iva,
        'monto_iva': monto_iva,
        'total': total_con_iva,
        'precio_unitario_sin_iva': precio_unitario_sin_iva
    }
