def comple_to_option(i):
    """Convierte un registro de la BD en un dict apto para el <select>."""
    return {
        "id":   i["codigo_item"],
        "text": f'{i["descripcion"]} ({i["marca"]})',
        "uni_abre": f'({i["uni_abre"]}) {i["unidad_medida"]}',
        "impuesto_descripcion": i["impuesto_descripcion"],    # <-- AGREGADO
        "codigo_item": i["codigo_item"] # Correcto
    }