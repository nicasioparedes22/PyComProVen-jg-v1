from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_compras.TipoInsumoDao import TipoInsumoDao

tipo_insumo_mod = Blueprint('tipoinsumod', __name__, template_folder='templates')
@tipo_insumo_mod.route('/index-tipo-insumos')
def index_tipo_insumo():
    segment = get_segment(request)
    tipoinsumoDao = TipoInsumoDao()
    diccionario_tipo_insumo = []
    try:
        lista_tipo_insu = tipoinsumoDao.getTipoInsumos()
        if lista_tipo_insu:
            for item in lista_tipo_insu:
                diccionario_tipo_insumo.append({
                    'id_tipo_insumo': item[0],
                    'descripcion': item[1],
                    'abreviatura': item[2]
                })
        return render_template(
        'index-tipo-insumos.html',
        segment = segment,
        dicc_tipo_insumo = diccionario_tipo_insumo)
    except Exception as e:
        flash(f'Error al cargar los tipo de insumos: {str(e)}', 'error')
        return render_template(
            'index-tipo-insumos,html', 
            segment = segment,
            diccionario_tipo_insumo = []
        )


