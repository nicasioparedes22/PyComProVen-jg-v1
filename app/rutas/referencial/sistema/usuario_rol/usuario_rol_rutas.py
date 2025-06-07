from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from app.dao.ref_sistema.UsuarioDao import UsuarioDao
from app.dao.ref_sistema.RolesDao import RolesDao
from app.dao.ref_sistema.UsuarioRolDao import UsuarioRolDao
from app.router import get_segment

usuario_roles_bp = Blueprint('usuario_roles_bp', __name__, template_folder='templates')


@usuario_roles_bp.route('/index-asignar-rol')
def index_asignar_roles():
    segment = get_segment(request)

    usuario_dao = UsuarioDao()
    rol_dao = RolesDao()
    usuario_rol_dao = UsuarioRolDao()

    try:
        usuarios = usuario_dao.getUsuarios()
        roles = rol_dao.getRoles()

        for u in usuarios:
            u['roles'] = usuario_rol_dao.get_roles_by_usuario(u['id_usuario'])
    
        return render_template(
            'index-asignar-rol.html',
            segment=segment,
            usuarios=usuarios,
            roles=[{'id_rol': r[0], 'nombre': r[1]} for r in roles]
        )
    except Exception as e:
        flash(f"Error al cargar asignaciones: {e}", "error")
        return render_template('index-asignar-roles.html', usuarios=[], roles=[], segment=segment)


# 🔁 Obtener roles asignados vía AJAX
@usuario_roles_bp.route('/get_roles_usuario/<int:id_usuario>')
def get_roles_usuario(id_usuario):
    dao = UsuarioRolDao()
    try:
        roles = dao.get_roles_by_usuario(id_usuario)
        return jsonify(roles)
    except Exception as e:
        return jsonify([]), 500


# ➕ Asignar nuevos roles
@usuario_roles_bp.route('/guardar-roles-usuario', methods=['POST'])
def guardar_roles_usuario():
    id_usuario = request.form.get('id_usuario')
    lista_roles = request.form.getlist('roles[]') or request.form.getlist('roles')

    dao = UsuarioRolDao()
    try:
        dao.delete_roles_usuario(id_usuario)  # Limpiar anteriores
        if lista_roles:
            dao.insert_roles_usuario(id_usuario, [int(r) for r in lista_roles])
        flash("Roles asignados correctamente", "success")
    except Exception as e:
        flash(f"Error al asignar roles: {e}", "error")

    return redirect(url_for('usuario_roles_bp.index_asignar_roles'))


# ✏️ Actualizar roles existentes
@usuario_roles_bp.route('/actualizar-roles-usuario', methods=['POST'])
def actualizar_roles_usuario():
    id_usuario = request.form.get('id_usuario')
    nuevos_roles = request.form.getlist('roles[]') or request.form.getlist('roles')

    dao = UsuarioRolDao()
    try:
        dao.delete_roles_usuario(id_usuario)
        if nuevos_roles:
            dao.insert_roles_usuario(id_usuario, [int(r) for r in nuevos_roles])
        flash("Roles actualizados correctamente", "success")
    except Exception as e:
        flash(f"Error al actualizar roles: {e}", "error")

    return redirect(url_for('usuario_roles_bp.index_asignar_roles'))
