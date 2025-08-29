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