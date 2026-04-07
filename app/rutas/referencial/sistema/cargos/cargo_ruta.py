from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.router import get_segment
from app.dao.ref_sistema.CargoDao import CargoDao
from app.dao.ref_sistema.DepartamentoDao import DepartamentoDao

cargomod = Blueprint('cargomod', __name__, template_folder='templates')

@cargomod.route('/index-cargos')
def index_cargos():
    segment = get_segment(request)
    cargo_dao = CargoDao()
    departamento_dao = DepartamentoDao()
    try:
        cargos = cargo_dao.getCargos()
        departamentos = departamento_dao.getDepartamentos()  # lista de tuplas (id, nombre)
        # Convertir a diccionario para el template
        lista_departamentos = [{'id': d[0], 'nombre': d[1]} for d in departamentos] if departamentos else []
        return render_template(
            'index-cargos.html',
            segment=segment,
            cargos=cargos,
            departamentos=lista_departamentos
        )
    except Exception as e:
        flash(f'Error al cargar cargos: {str(e)}', 'error')
        return render_template('index-cargos.html', segment=segment, cargos=[], departamentos=[])

@cargomod.route('/agregar-cargo', methods=['POST'])
def agregar_cargo():
    try:
        nombre = request.form['nombre']
        departamento_id = request.form['departamento_id']
        es_jefe = 'es_jefe' in request.form
        es_gerente = 'es_gerente' in request.form
        es_gerente_general = 'es_gerente_general' in request.form

        dao = CargoDao()
        resultado = dao.insertCargo(nombre, departamento_id, es_jefe, es_gerente, es_gerente_general)
        if resultado:
            flash('Cargo agregado correctamente', 'success')
        else:
            flash('Error: ya existe un cargo con ese nombre', 'error')
    except Exception as e:
        flash(f'Error al agregar cargo: {str(e)}', 'error')
    return redirect(url_for('cargomod.index_cargos'))

@cargomod.route('/editar-cargo', methods=['POST'])
def editar_cargo():
    try:
        id_cargo = request.form['id_cargo']
        nombre = request.form['nombre']
        departamento_id = request.form['departamento_id']
        es_jefe = 'es_jefe' in request.form
        es_gerente = 'es_gerente' in request.form
        es_gerente_general = 'es_gerente_general' in request.form

        dao = CargoDao()
        resultado = dao.updateCargo(id_cargo, nombre, departamento_id, es_jefe, es_gerente, es_gerente_general)
        if resultado:
            flash('Cargo actualizado correctamente', 'success')
        else:
            flash('Error: ya existe otro cargo con ese nombre', 'error')
    except Exception as e:
        flash(f'Error al editar cargo: {str(e)}', 'error')
    return redirect(url_for('cargomod.index_cargos'))

@cargomod.route('/eliminar-cargo', methods=['POST'])
def eliminar_cargo():
    try:
        id_cargo = request.form['id_cargo']
        dao = CargoDao()
        if dao.deleteCargo(id_cargo):
            flash('Cargo eliminado correctamente', 'success')
        else:
            flash('Error al eliminar cargo (posiblemente tenga dependencias)', 'error')
    except Exception as e:
        flash(f'Error al eliminar cargo: {str(e)}', 'error')
    return redirect(url_for('cargomod.index_cargos'))