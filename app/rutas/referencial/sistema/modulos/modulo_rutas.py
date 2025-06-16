from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.router import get_segment
from app.dao.ref_sistema.ModuloDao import ModulosDao

modulosmod = Blueprint('modulosmod', __name__, template_folder='templates')

@modulosmod.route('/index-modulos')
def index_modulos():
    segment = get_segment(request)
    dao = ModulosDao()
    lista = dao.getModulos()
    modulos = []

    try:
        for item in lista:
            modulos.append({
                'id_modulo': item[0],
                'nombre': item[1],
                'descripcion': item[2]
            })
        return render_template('index-modulos.html', segment=segment, modulos=modulos)
    except Exception as e:
        flash(f'Error al cargar módulos: {str(e)}', 'error')
        return render_template('index-modulos.html', modulos=[], segment=segment)


@modulosmod.route('/agregar-modulo', methods=['POST'])
def agregar_modulo():
    try:
        nombre = request.form['nombre']
        descripcion = request.form.get('descripcion', '')

        if not nombre:
            raise ValueError("El nombre del módulo no puede estar vacío")

        dao = ModulosDao()
        insertado = dao.insertModulo(nombre, descripcion)

        if insertado:
            flash('Módulo agregado exitosamente', 'success')
        else:
            flash('Ya existe un módulo con ese nombre o ocurrió un error', 'error')

    except ValueError as ve:
        flash(str(ve), 'error')
    except Exception as e:
        flash(f'Error al agregar módulo: {str(e)}', 'error')

    return redirect(url_for('modulosmod.index_modulos'))


@modulosmod.route('/editar-modulo', methods=['POST'])
def editar_modulo():
    try:
        id_modulo = request.form['id_modulo']
        nombre = request.form['nombre']
        descripcion = request.form.get('descripcion', '')

        if not nombre:
            raise ValueError("El nombre del módulo no puede estar vacío")

        dao = ModulosDao()
        actualizado = dao.updateModulo(id_modulo, nombre, descripcion)

        if actualizado:
            flash('Módulo actualizado exitosamente', 'success')
        else:
            flash('Ya existe otro módulo con ese nombre o error al actualizar', 'error')

    except ValueError as ve:
        flash(str(ve), 'error')
    except Exception as e:
        flash(f'Error al actualizar módulo: {str(e)}', 'error')

    return redirect(url_for('modulosmod.index_modulos'))


@modulosmod.route('/eliminar-modulo', methods=['POST'])
def eliminar_modulo():
    try:
        id_modulo = request.form['id_modulo']
        dao = ModulosDao()
        eliminado = dao.deleteModulo(id_modulo)

        if eliminado:
            flash('Módulo eliminado exitosamente', 'success')
        else:
            flash('Error al eliminar el módulo', 'error')
    except Exception as e:
        flash(f'Error al eliminar módulo: {str(e)}', 'error')

    return redirect(url_for('modulosmod.index_modulos'))
