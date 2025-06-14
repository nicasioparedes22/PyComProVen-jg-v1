from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from app.dao.ref_sistema.PermisosItemDao import PermisosItemDao
from app.dao.ref_sistema.RolesDao import RolesDao
from app.router import get_segment

permisos_roles_bp = Blueprint('permisos_roles_bp', __name__, template_folder='templates')


#  Vista principal: muestra select de roles y tabla vacía
@permisos_roles_bp.route('/asignar-permisos', methods=['GET'])
def index_asignar_permisos():
    dao_roles = RolesDao()
    roles = dao_roles.getRoles()
    roles_dict = [{'id_rol': r[0], 'nombre': r[1]} for r in roles]

    id_rol = request.args.get('id_rol') or (roles_dict[0]['id_rol'] if roles_dict else None)

    dao_permisos = PermisosItemDao()
    permisos_raw = dao_permisos.getItemsConPermisosPorRol(id_rol)

    items = []
    permisos_asignados = {}

    for r in permisos_raw:
        items.append({
            'id_item': r[0],
            'nombre': r[1],
            'url': r[2]
        })
        permisos_asignados[r[0]] = {
            'ver': bool(r[3]),
            'crear': bool(r[4]),
            'editar': bool(r[5]),
            'eliminar': bool(r[6])
        }

    segment = get_segment(request)
    return render_template(
        'index-permisos-roles.html',
        roles=roles_dict,
        id_rol=id_rol,
        items=items,
        permisos_asignados=permisos_asignados,
        segment=segment
    )


#  API: devuelve JSON con permisos por ítem según rol (AJAX)
@permisos_roles_bp.route('/permisos-rol/<int:id_rol>', methods=['GET'])
def api_get_permisos_por_rol(id_rol):
    try:
        dao = PermisosItemDao()
        data = dao.getItemsConPermisosPorRol(id_rol) or []

        items = []
        for r in data:
            items.append({
                'id_item': r[0],
                'nombre': r[1],
                'url': r[2],
                'puede_ver': bool(r[3]) if len(r) > 3 else False,
                'puede_crear': bool(r[4]) if len(r) > 4 else False,
                'puede_editar': bool(r[5]) if len(r) > 5 else False,
                'puede_eliminar': bool(r[6]) if len(r) > 6 else False
            })

        return jsonify({'items': items})

    except Exception as e:
        return jsonify({'error': f'Error al obtener permisos: {str(e)}'}), 500




#  POST: guardar permisos asignados por ítem para un rol
@permisos_roles_bp.route('/guardar-permisos', methods=['POST'])
def guardar_permisos():
    try:
        id_rol = request.form.get('id_rol')
        if not id_rol:
            flash("Debe seleccionar un rol para asignar permisos.", 'error')
            return redirect(url_for('permisos_roles_bp.index_asignar_permisos'))

        permisos_dict = {}

        # Parsear claves tipo permisos[3][ver]
        for key, value in request.form.items():
            if key.startswith("permisos["):
                try:
                    item_id = key.split("[")[1].split("]")[0]
                    permiso = key.split("[")[2].split("]")[0]

                    if item_id not in permisos_dict:
                        permisos_dict[item_id] = {
                            'ver': False, 'crear': False, 'editar': False, 'eliminar': False
                        }

                    permisos_dict[item_id][permiso] = True
                except (IndexError, ValueError):
                    continue  # Claves mal formateadas

        dao = PermisosItemDao()
        resultado = dao.guardarPermisosPorRol(id_rol, permisos_dict)

        if isinstance(resultado, dict) and resultado.get('error'):
            flash(f'Error al guardar permisos: {resultado["error"]}', 'error')
        else:
            flash('Permisos guardados correctamente.', 'success')

    except Exception as e:
        flash(f'Error inesperado al guardar permisos: {str(e)}', 'error')

    return redirect(url_for('permisos_roles_bp.index_asignar_permisos'))
