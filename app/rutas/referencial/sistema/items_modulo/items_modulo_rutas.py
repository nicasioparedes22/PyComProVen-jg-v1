from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from app.router import get_segment
from app.dao.ref_sistema.ItemsModuloDao import ItemsModuloDao
from app.dao.ref_sistema.ModuloDao import ModulosDao

itemsmod = Blueprint('itemsmod', __name__, template_folder='templates')


@itemsmod.route('/index-items')
def index_items():
    segment = get_segment(request)
    dao_item = ItemsModuloDao()
    dao_modulo = ModulosDao()
    try:
        lista_items = dao_item.getItems()
        lista_modulos = dao_modulo.getModulos()
        modulos = []
        item_dict = []
        for items in lista_items:
            item_dict.append({
                'id_item': items[0],
                'nombre': items[1],
                'descripcion': items[2],
                'url': items[3],
                'id_modulo': items[4],
                'nombre_modulo': items[5]
            })
            

        for item in lista_modulos:
            modulos.append({
                'id_modulo': item[0],
                'nombre': item[1],
                'descripcion': item[2]
            })

        return render_template(
            'index-items.html',
            segment=segment,
            items=item_dict,
            modulos=modulos
        )
    except Exception as e:
        
        flash(f"Error al cargar los items: {str(e)}", "error")
        return render_template('index-items.html', items=[], modulos=[], segment=segment)


@itemsmod.route('/agregar-item', methods=['POST'])
def agregar_item():
    try:
        id_modulo = request.form.get('id_modulo')
        nombre = request.form.get('nombre')
        descripcion = request.form.get('descripcion')
        url = request.form.get('url')

        dao = ItemsModuloDao()
        resultado = dao.insertItem(id_modulo, nombre, descripcion, url)
        if 'error' in resultado:
            flash(f" Error al agregar item: {resultado['error']}", "error")
        else:
            flash(" Item agregado correctamente", "success")
    except Exception as e:
        flash(f"Error al agregar item: {str(e)}", "error")
    return redirect(url_for('itemsmod.index_items'))


@itemsmod.route('/editar-item', methods=['POST'])
def editar_item():
    try:
        id_item = request.form.get('id_item')
        id_modulo = request.form.get('id_modulo')
        nombre = request.form.get('nombre')
        descripcion = request.form.get('descripcion')
        url = request.form.get('url')
        dao = ItemsModuloDao()
        resultado = dao.updateItem(id_item, id_modulo, nombre, descripcion, url)
        if isinstance(resultado, dict) and resultado.get("success"):
            flash(" Item actualizado correctamente", "success")
        else:
            mensaje_error = resultado.get("error", "No se pudo actualizar el item.")
            flash(f"Error al editar item: {mensaje_error}", "error")
        
    except Exception as e:
        flash(f"Error al editar item: {str(e)}", "error")
    return redirect(url_for('itemsmod.index_items'))


@itemsmod.route('/eliminar-item', methods=['POST'])
def eliminar_item():
    try:
        id_item = request.form.get('id_item')
        dao = ItemsModuloDao()
        dao.deleteItem(id_item)
        flash("Item eliminado correctamente", "success")
    except Exception as e:
        flash(f"Error al eliminar item: {str(e)}", "error")
    return redirect(url_for('itemsmod.index_items'))
