from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_compras.ImpuestoDao import ImpuestoDao

impuesto_mod = Blueprint('impuestomod',__name__,template_folder='templates')
@impuesto_mod.route('/index-impuestos')
def index_impuestos():
    segment = get_segment(request)
    impuesDao = ImpuestoDao()
    dicc_impuesto = []
    try:
        lista_impue = impuesDao.getImpuestos()
        if lista_impue:
            for item in lista_impue:
                dicc_impuesto.append({
                     'id_impuesto': item[0], 
                     'descripcion': item[1],
                     'porcentaje': formato_py(item[2]),
                     'factor_aplicacion': formato_py(item[3]),
                     'divisor_incluido': formato_py(item[4])
                })
        return render_template(
            'index-impuestos.html',
            segment = segment,
            dicc_impuestos = dicc_impuesto
        )
    except Exception as e:
        flash(f'Error al cargar los impuestos: {str(e)}', 'error')
        return render_template(
            'index-impuestos.html',
            segment = segment,
            dicc_impuestos = []
            )
    
def formato_py(numero):
    if numero is None:
        return ''
    valor = '{:,.2f}'.format(numero)
    return valor.replace(',', 'X').replace('.', ',').replace('X', '.')
