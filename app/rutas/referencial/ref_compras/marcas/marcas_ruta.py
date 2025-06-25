from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_compras.MarcaDao import MarcaDao

marca_mod = Blueprint('marcamod',__name__,template_folder='templates')
@marca_mod.route('/index-marcas')
def index_marcas():
    segment = get_segment(request)
    marDao = MarcaDao()
    dicc_marca = []
    try:
        lista_marca = marDao.getMarcas()
        if lista_marca:
            for item in lista_marca:
                dicc_marca.append({
                    'id_marca': item[0],
                    'marca': item[1]
                })
        return render_template(
            'index-marcas.html',
            segment = segment,
            dicc_marcas = dicc_marca
        )
    except Exception as e:
        flash(f'Error al cargar las marcas: {str(e)}', 'error')
        return render_template(
            'index-marcas.html',
            segment = segment,
            dicc_marcas = []
        ) 