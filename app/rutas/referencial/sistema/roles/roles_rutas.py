from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.router import get_segment
from app.dao.ref_sistema.RolesDao import RolesDao

rolesmod = Blueprint('rolesmod', __name__, template_folder='templates')

@rolesmod.route('/index-roles')
def index_roles():
    segment = get_segment(request)
    dao = RolesDao()
    roles_data = dao.getRoles()
    roles = []

    try:
        for r in roles_data:
            roles.append({
                'id_rol': r[0],
                'nombre': r[1],
                'descripcion': r[2]
            })
        return render_template('index-roles.html', segment=segment, roles=roles)
    except Exception as e:
        flash(f'Error al cargar roles: {str(e)}', 'error')
        return render_template('index-roles.html', segment=segment, roles=[])


@rolesmod.route('/agregar-rol', methods=['POST'])
def agregar_rol():
    try:
        nombre = request.form['nombre']
        descripcion = request.form.get('descripcion', '')

        if not nombre:
            raise ValueError("El nombre del rol no puede estar vacío")

        dao = RolesDao()
        id_rol = dao.insertRol(nombre, descripcion)

        if id_rol:
            flash('Rol agregado exitosamente', 'success')
        else:
            flash('Ya existe un rol con ese nombre o ocurrió un error', 'error')
    except ValueError as ve:
        flash(str(ve), 'error')
    except Exception as e:
        flash(f'Error al agregar rol: {str(e)}', 'error')

    return redirect(url_for('rolesmod.index_roles'))


@rolesmod.route('/editar-rol', methods=['POST'])
def editar_rol():
    try:
        id_rol = request.form['id_rol']
        nombre = request.form['nombre']
        descripcion = request.form.get('descripcion', '')

        if not nombre:
            raise ValueError("El nombre del rol no puede estar vacío")

        dao = RolesDao()
        actualizado = dao.updateRol(id_rol, nombre, descripcion)

        if actualizado:
            flash('Rol actualizado exitosamente', 'success')
        else:
            flash('Ya existe otro rol con ese nombre o error al actualizar', 'error')
    except ValueError as ve:
        flash(str(ve), 'error')
    except Exception as e:
        flash(f'Error al actualizar rol: {str(e)}', 'error')

    return redirect(url_for('rolesmod.index_roles'))


@rolesmod.route('/eliminar-rol', methods=['POST'])
def eliminar_rol():
    try:
        id_rol = request.form['id_rol']
        dao = RolesDao()
        eliminado = dao.deleteRol(id_rol)

        if eliminado:
            flash('Rol eliminado exitosamente', 'success')
        else:
            flash('Error al eliminar el rol', 'error')
    except Exception as e:
        flash(f'Error al eliminar rol: {str(e)}', 'error')

    return redirect(url_for('rolesmod.index_roles'))
