from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_compras.CategoriaDao import CategoriaDao

categoria_mod = Blueprint('categomod',__name__,template_folder='templates')
@categoria_mod.route('/index-categorias')
def index_categorias():
    segme = get_segment(request)
    cateDao = CategoriaDao()
    diccion_categoria = []
    try:
        lista_categoria = cateDao.getCategorias()
        if lista_categoria:
            for item in lista_categoria:
                diccion_categoria.append({
                    'id_cate': item[0],
                    'descripcion':item[1],
                     'abreviatura': item[2]
                })
        return render_template(
            'index-categorias.html',
            segment = segme,
            dicc_cate = diccion_categoria
        )
    except Exception as e:
        flash(f'Error al cargar las categorias {str(e)}','error')
        return render_template(
            'index-categorias.html',
            segment = segme,
            dicc_cate = []
        )



