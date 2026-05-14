from flask import Blueprint, render_template, request, jsonify
from app.router import get_segment
from app.dao.ref_compras.ProveedorDao import ProveedorDao
from app.dao.ref_sistema.PaisDao import PaisDao
from app.dao.ref_sistema.DepartamentoUbicacionDao import DepartamentoUbicacionDao
from app.dao.ref_sistema.CiudadDao import CiudadDao

proveedor_mod = Blueprint('proveedord', __name__, template_folder='templates')


@proveedor_mod.route('/index-proveedores')
def index_proveedores():
    segment = get_segment(request)
    return render_template('index-proveedores.html', segment=segment)


@proveedor_mod.route('/list-proveedores', methods=['GET'])
def list_proveedores():
    try:
        dao = ProveedorDao()
        lista = dao.getProveedor()

        return jsonify({
            'success': True,
            'data': lista
        })

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@proveedor_mod.route('/get-proveedor/<int:id>', methods=['GET'])
def get_proveedor(id):
    try:
        dao = ProveedorDao()
        proveedor = dao.getProveedor_by_id(id)

        if proveedor:
            return jsonify({'success': True, 'data': proveedor})

        return jsonify({'success': False, 'message': 'No encontrado'}), 404

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@proveedor_mod.route('/datos-alta-proveedor', methods=['GET'])
def datos_alta_proveedor():
    try:
        pais_dao = PaisDao()
        paises = pais_dao.getPais()

        return jsonify({
            'success': True,
            'data': {
                'paises': [
                    {
                        'id': row[0],
                        'descripcion': row[1]
                    }
                    for row in paises
                ]
            }
        })

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@proveedor_mod.route('/departamentos-by-pais/<int:id_pais>', methods=['GET'])
def departamentos_by_pais(id_pais):
    try:
        dao = DepartamentoUbicacionDao()
        departamentos = dao.getDepartamentoUbicacionByPais(id_pais)

        return jsonify({
            'success': True,
            'data': departamentos
        })

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@proveedor_mod.route('/ciudades-by-departamento/<int:id_departamento>', methods=['GET'])
def ciudades_by_departamento(id_departamento):
    try:
        dao = CiudadDao()
        ciudades = dao.getCiudadUbicacionByDepar(id_departamento)

        return jsonify({
            'success': True,
            'data': ciudades
        })

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@proveedor_mod.route('/barrios-by-ciudad/<int:id_ciudad>', methods=['GET'])
def barrios_by_ciudad(id_ciudad):
    try:
        dao = CiudadDao()
        barrios = dao.getBarrioUbicacionByCiudad(id_ciudad)

        return jsonify({
            'success': True,
            'data': barrios
        })

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@proveedor_mod.route('/save-proveedor', methods=['POST'])
def save_proveedor():
    try:
        data = request.get_json()
        dao = ProveedorDao()

        id_proveedor = data.get('id_proveedor')

        if dao.existe_ruc(data.get('ruc'), id_proveedor):
            return jsonify({
                'success': False,
                'message': 'Ya existe un proveedor con ese RUC'
            }), 400

        if id_proveedor:
            ok = dao.actualizarProveedor(id_proveedor, data)
            msg = "Proveedor actualizado"
        else:
            new_id = dao.guardarProveedor(data)
            ok = new_id is not None
            msg = "Proveedor creado"

        return jsonify({
            'success': ok,
            'message': msg
        })

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@proveedor_mod.route('/delete-proveedor/<int:id>', methods=['POST'])
def delete_proveedor(id):
    try:
        dao = ProveedorDao()
        ok = dao.eliminarProveedor(id)

        return jsonify({
            'success': ok,
            'message': 'Proveedor eliminado' if ok else 'No se pudo eliminar'
        })

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500