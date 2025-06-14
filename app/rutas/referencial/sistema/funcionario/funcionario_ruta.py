from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_sistema.FuncionarioDao import FuncionarioDao
from app.dao.ref_sistema.GerenciaDao import GerenciaDao
from app.dao.ref_sistema.DepartamentoDao import DepartamentoDao
from app.dao.ref_sistema.CargoDao import CargoDao
from app.dao.ref_sistema.PersonaDao import PersonaDao
from app.dao.ref_sistema.SacursalDao import SacursalDao



funcionariomod = Blueprint('funcionariomod', __name__, template_folder='templates')

@funcionariomod.route('index-funcionario')
def index_funcionarios():
    segment = get_segment(request)
    funcDao = FuncionarioDao()
    gerenciaDao = GerenciaDao()
    persoDao = PersonaDao()
    sucurDao = SacursalDao()
    dicc_perso = []
    dicc_funcionario = []
    dicc_gerencia = []
    dicc_sucursal = []
    try:
        estados = ['activo', 'inactivo', 'suspendido', 'jubilado', 'renuncia']
        lista_funcionario = funcDao.getFuncionarios()
        lista_gerencia = gerenciaDao.getGerencias()
        lista_persona = persoDao.getPersonasFuncionarios()
        lista_sucursal = sucurDao.get_all_sucursales()
        if lista_sucursal:
            for item in lista_sucursal:
                dicc_sucursal.append({
                    'id_sucursal': item[0],
                    'nombre_sucursal': item[2]
                })
        if lista_persona:
            for item in lista_persona:
                dicc_perso.append({
                    'id_persona': item[0],
                    'nombre_apellido': item[1]
                })
        if lista_gerencia:
            for item in lista_gerencia:
                dicc_gerencia.append({
                    'id_gerencia': item[0],
                    'nombre_gerencia': item[1]
                })
        if lista_funcionario:
            for item in lista_funcionario:
                dicc_funcionario.append({
                    'funcionario_id': item[0],
                    'id_persona': item[1],
                    'nombres': item[2],
                    'apellidos': item[3],
                    'nro_legajo': item[4],
                    'fecha_ingreso': item[5],
                    'fecha_egreso': item[6],
                    'estado': item[7],
                    'es_jefe': item[8],
                    'es_gerente': item[9],
                    'id_gerencia': item[10],
                    'nombre_gerencia': item[11],
                    'id_departamento': item[12],
                    'nombre_departamento': item[13],
                    'id_cargo': item[14],
                    'nombre_cargo': item[15],
                    'es_gerente_general': item[16],
                    'cedula': item[17],
                    'id_sucursal': item[18],
                    'nombre_sucursal': item[19]
                })
        return render_template(
            'index-funcionario.html',
            segment=segment,
            diccionario_funcionario=dicc_funcionario,
            diccionario_gerencia = dicc_gerencia,
            diccionario_persona = dicc_perso,
            estados = estados,
            diccionario_sucursal = dicc_sucursal  # ✅ nombre correcto aquí
        )
    except Exception as e:
        flash(f'Error en la ruta de funcionario index_funcionario: {str(e)}', 'error')
        return render_template(
            'index-funcionario.html',
            segment=segment,
            diccionario_funcionario = [],
            diccionario_gerencia = [],
            diccionario_persona = [],
            estados=estados  # ✅ nombre correcto aquí
        )
    



@funcionariomod.route('/agregar-funcionario', methods=['POST'])
def agregar_funcionario():
    try:
        persona_id = request.form['persona_id']
        gerencia_id = request.form['gerencia_id']
        departamento_id = request.form['departamento_id']
        sucursal_id = request.form['sucursal_id']
        cargo_id = request.form['cargo_id']
        nro_legajo = request.form['nro_legajo']
        fecha_ingreso_id = request.form['fecha_ingreso_id']
        estado = "activo"

        # Validación simple de campos vacíos
        if not all([persona_id, gerencia_id, departamento_id, cargo_id, nro_legajo, fecha_ingreso_id,sucursal_id]):
            flash('Todos los campos son obligatorios.', 'error')
            return redirect(url_for('funcionariomod.index_funcionarios'))

        # Inserción con validaciones internas
        funcDao = FuncionarioDao()
        resultado = funcDao.insertFuncionario(
            persona_id, 
            gerencia_id, 
            departamento_id, 
            cargo_id, 
            nro_legajo, 
            fecha_ingreso_id, 
            estado,
            sucursal_id,
        )

        # Manejo de respuesta
        if isinstance(resultado, dict) and 'error' in resultado:
            flash(f'Error al agregar funcionario: {resultado["error"]}', 'error')
        else:
            flash('Funcionario agregado correctamente', 'success')

    except ValueError as e:
        flash(f'Error en los datos del formulario: {str(e)}', 'error')
    except Exception as e:
        flash(f'Error inesperado al agregar funcionario: {str(e)}', 'error')

    return redirect(url_for('funcionariomod.index_funcionarios'))

# editar funcionario
@funcionariomod.route('/editar-funcionario', methods=['POST'])
def editar_funcionario():
    try:
        id_funcionario = request.form.get('id_funcionario_edi')
        persona_id = request.form.get('id_persona_edi')
        gerencia_id = request.form.get('id_gerencia_edi')  # lo agregaste al formulario también
        departamento_id = request.form.get('id_departamento_edi')
        sucursal_id = request.form.get('id_sucursal_edi')
        cargo_id = request.form.get('id_cargo_edi')
        nro_legajo = request.form.get('nro_legajo_edi')
        fecha_ingreso = request.form.get('id_fecha_ingreso_edi')
        estado = request.form.get('estado_edi')
        # Validación simple de campos vacíos
        if not all([id_funcionario, persona_id, departamento_id, cargo_id, nro_legajo, fecha_ingreso, sucursal_id]):
            flash('Todos los campos son obligatorios.', 'error')
            return redirect(url_for('funcionariomod.index_funcionarios'))

        # Actualización con validaciones internas
        funcDao = FuncionarioDao()
        resultado = funcDao.updateFuncionario(
            id_funcionario, 
            persona_id, 
            gerencia_id,
            departamento_id, 
            cargo_id, 
            nro_legajo, 
            fecha_ingreso, 
            estado,
            sucursal_id
        )

        # Manejo de respuesta
        if isinstance(resultado, dict) and 'error' in resultado:
            flash(f'Error al editar funcionario: {resultado["error"]}', 'error')
        else:
            flash('Funcionario editado correctamente', 'success')

    except ValueError as e:
        flash(f'Error en los datos del formulario: {str(e)}', 'error')
    except Exception as e:
        flash(f'Error inesperado al editar funcionario: {str(e)}', 'error')

    return redirect(url_for('funcionariomod.index_funcionarios'))


#rest departaemnto_por_gerencia
@funcionariomod.route('/get_departamento_by_gerencia/<id>')
def get_departamentos_por_gerencia(id):
    try:
        depDao = DepartamentoDao()
        lista_departamentos = depDao.getDepartamentosPorGerencia(id)
        return jsonify([{'departamento_id': dep[0], 'nombre': dep[1]} for dep in lista_departamentos]), 200 if lista_departamentos else 400
    except Exception as e:
        flash(f'Error al obtener departamentos por gerencia: {str(e)}', 'error')
        return jsonify([]), 500
    

# rest de carga
@funcionariomod.route('/get_cargo_by_depar/<id_depar>')
def get_cargos_por_departamento(id_depar):
    try:
        cargoDao = CargoDao()
        lista_cargos = cargoDao.getCargosPorDepartamento(id_depar)
        return jsonify([{'id_cargo': cargo[0], 'nombre': cargo[1]} for cargo in lista_cargos]), 200 if lista_cargos else 400
    except ValueError as e:
        flash(f'Error en la ruta de cargo_depar: {str(e)}', 'error')
    except Exception as e:
        flash(f'Error al obtener cargos por departamento: {str(e)}', 'error')
        return jsonify([]), 500
    

#validaciones de gerente genera gerent y jefe 

