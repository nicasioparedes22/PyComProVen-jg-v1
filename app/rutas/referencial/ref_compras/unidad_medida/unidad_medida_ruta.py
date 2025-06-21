from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_compras.UnidadMedidaDao import UnidadMedidaDao

unidadmod = Blueprint('unidadmod', __name__, template_folder='templates')
@unidadmod.route('/index-unidad-medida')
def index_unidad_medida():
    segment = get_segment(request)
    unidadmedida_dao = UnidadMedidaDao()
    diccionario_unidad = []
    try:
        lista_unidad = unidadmedida_dao.getUnidadesMedida()
        if lista_unidad:
            for item in lista_unidad:
                diccionario_unidad.append({
                    'id_unidad_medida': item[0],
                    'descripcion': item[1],
                    'abreviatura': item[2]
                })
        return render_template(
            'index-unidad-medida.html',
            segment=segment,
            dicc_unidad = diccionario_unidad
        )
    except Exception as e:
        flash(f'Error al cargar las unidades de medida: {str(e)}', 'error')
        return render_template(
            'index-unidad-medida.html',
            segment = segment,
            dicc_unidad = []
        )