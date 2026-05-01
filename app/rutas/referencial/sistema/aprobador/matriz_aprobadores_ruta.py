from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_sistema.MatrizAprobadoresDAO import MatrizAprobadoresDAO


matriz_aprobadores_mod = Blueprint('matriz_aprobadores_mod', __name__, template_folder='templates')


@matriz_aprobadores_mod.route('index-matriz-aprobadores')
def index_matriz_aprobadores():
    segment = get_segment(request)
    dao = MatrizAprobadoresDAO()

    dicc_matriz       = []
    dicc_gerencia     = []
    dicc_funcionarios = []

    try:
        lista_matriz       = dao.getMatrizAprobadores()
        lista_gerencias    = dao.getGerencias()
        lista_funcionarios = dao.getFuncionariosActivos()

        if lista_gerencias:
            for item in lista_gerencias:
                dicc_gerencia.append({
                    'id_gerencia':     item[0],
                    'nombre_gerencia': item[1]
                })

        if lista_funcionarios:
            for item in lista_funcionarios:
                dicc_funcionarios.append({
                    'id_funcionario':  item[0],
                    'nombre_completo': item[1]
                })

        if lista_matriz:
            for item in lista_matriz:
                dicc_matriz.append({
                    'id':                         item[0],
                    'tipo_proceso':               item[1],
                    'id_gerencia':                item[2],
                    'nombre_gerencia':            item[3] or '—',
                    'id_departamento':            item[4],
                    'nombre_departamento':        item[5] or '—',
                    'id_funcionario_solicitante': item[6],
                    'nombre_solicitante':         f"{item[7] or ''} {item[8] or ''}".strip() or '— Todos —',
                    'id_funcionario_aprobador':   item[9],
                    'nombre_aprobador':           f"{item[10] or ''} {item[11] or ''}".strip(),
                    'activo':                     item[12],
                })

        return render_template(
            'index-matriz-aprobadores.html',
            segment=segment,
            diccionario_matriz=dicc_matriz,
            diccionario_gerencia=dicc_gerencia,
            diccionario_funcionarios=dicc_funcionarios,
        )

    except Exception as e:
        flash(f'Error en la ruta index_matriz_aprobadores: {str(e)}', 'error')
        return render_template(
            'index-matriz-aprobadores.html',
            segment=segment,
            diccionario_matriz=[],
            diccionario_gerencia=[],
            diccionario_funcionarios=[],
        )


@matriz_aprobadores_mod.route('/agregar-matriz-aprobador', methods=['POST'])
def agregar_matriz_aprobador():
    try:
        tipo_proceso               = request.form.get('tipo_proceso', '').strip()
        id_gerencia                = request.form.get('id_gerencia')
        id_departamento            = request.form.get('id_departamento')
        id_funcionario_solicitante = request.form.get('id_funcionario_solicitante')
        id_funcionario_aprobador   = request.form.get('id_funcionario_aprobador')

        if not all([tipo_proceso, id_funcionario_aprobador]):
            flash('El tipo de proceso y el aprobador son obligatorios.', 'error')
            return redirect(url_for('matriz_aprobadores_mod.index_matriz_aprobadores'))

        dao = MatrizAprobadoresDAO()
        resultado = dao.insertMatrizAprobador(
            tipo_proceso,
            id_gerencia,
            id_departamento,
            id_funcionario_solicitante,
            id_funcionario_aprobador
        )

        if isinstance(resultado, dict) and 'error' in resultado:
            flash(f'Error al agregar: {resultado["error"]}', 'error')
        else:
            flash('Regla de aprobación agregada correctamente.', 'success')

    except ValueError as e:
        flash(f'Error en los datos del formulario: {str(e)}', 'error')
    except Exception as e:
        flash(f'Error inesperado al agregar: {str(e)}', 'error')

    return redirect(url_for('matriz_aprobadores_mod.index_matriz_aprobadores'))


@matriz_aprobadores_mod.route('/editar-matriz-aprobador', methods=['POST'])
def editar_matriz_aprobador():
    try:
        id_registro                = request.form.get('id_matriz_edi')
        tipo_proceso               = request.form.get('tipo_proceso_edi', '').strip()
        id_gerencia                = request.form.get('id_gerencia_edi')
        id_departamento            = request.form.get('id_departamento_edi')
        id_funcionario_solicitante = request.form.get('id_funcionario_solicitante_edi')
        id_funcionario_aprobador   = request.form.get('id_funcionario_aprobador_edi')
        activo                     = request.form.get('activo_edi') == '1'

        if not all([id_registro, tipo_proceso, id_funcionario_aprobador]):
            flash('El tipo de proceso y el aprobador son obligatorios.', 'error')
            return redirect(url_for('matriz_aprobadores_mod.index_matriz_aprobadores'))

        dao = MatrizAprobadoresDAO()
        resultado = dao.updateMatrizAprobador(
            id_registro,
            tipo_proceso,
            id_gerencia,
            id_departamento,
            id_funcionario_solicitante,
            id_funcionario_aprobador,
            activo
        )

        if isinstance(resultado, dict) and 'error' in resultado:
            flash(f'Error al editar: {resultado["error"]}', 'error')
        else:
            flash('Regla de aprobación actualizada correctamente.', 'success')

    except ValueError as e:
        flash(f'Error en los datos del formulario: {str(e)}', 'error')
    except Exception as e:
        flash(f'Error inesperado al editar: {str(e)}', 'error')

    return redirect(url_for('matriz_aprobadores_mod.index_matriz_aprobadores'))


@matriz_aprobadores_mod.route('/eliminar-matriz-aprobador', methods=['POST'])
def eliminar_matriz_aprobador():
    try:
        id_registro = request.form.get('id_matriz_del')
        dao = MatrizAprobadoresDAO()
        resultado = dao.deleteMatrizAprobador(id_registro)

        if isinstance(resultado, dict) and 'error' in resultado:
            flash(f'No se pudo eliminar: {resultado["error"]}', 'error')
        else:
            flash('Registro eliminado correctamente.', 'success')

    except ValueError as e:
        flash(f'Error en los datos del formulario: {str(e)}', 'error')
    except Exception as e:
        flash(f'Error inesperado al eliminar: {str(e)}', 'error')

    return redirect(url_for('matriz_aprobadores_mod.index_matriz_aprobadores'))


# AJAX: departamentos por gerencia
@matriz_aprobadores_mod.route('/get_departamento_by_gerencia_ma/<id>')
def get_departamentos_por_gerencia_ma(id):
    try:
        dao = MatrizAprobadoresDAO()
        lista = dao.getDepartamentosPorGerencia(id)
        return jsonify([{'departamento_id': d[0], 'nombre': d[1]} for d in lista]), 200 if lista else 400
    except Exception as e:
        flash(f'Error al obtener departamentos: {str(e)}', 'error')
        return jsonify([]), 500