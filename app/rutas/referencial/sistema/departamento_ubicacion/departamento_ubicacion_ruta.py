from flask import  Blueprint, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_sistema.DepartamentoUbicacionDao import DepartamentoUbicacionDao
from app.dao.ref_sistema.PaisDao import PaisDao


deparubimod = Blueprint('deparubimod',__name__, template_folder='templates')

@deparubimod.route('/index-departamento-ubicacion')
def index_departamento_ubicacion():
    segment = get_segment(request)
    departamentoUbicacionDao = DepartamentoUbicacionDao()
    paisDao = PaisDao()
    departamentos = departamentoUbicacionDao.getDepartamentoUbicacion()
    paises = paisDao.getPais()
    diccionario = []
    diccionario_pais = []
    try:
        if departamentos:
            for item in departamentos:
                diccionario.append({
                    'id_departamento': item[0],
                    'nombre_departamento': item[1],
                    'id_pais': item[2],
                    'nombre_pais': item[3]
                })
        if paises:
              for item in paises:
                diccionario_pais.append({
                    'id_pais': item[0],
                    'nombre_pais': item[1]
                })

        return render_template(
            'index-departamento-ubi.html',
            segment=segment,
            departamentos = diccionario,
            paises = diccionario_pais
        )
    except Exception as e:
        flash(f'Error al cargar departamentos: {str(e)}', 'error')
        return render_template('index-departamento-ubi.html',
            segment=segment,
            departamentos = [],
            paises = [])
    

@deparubimod.route('/agregar-departamento-ubi', methods=['POST'])
def agregar_departamento():
    try:
        nombre_departamento = request.form['nombre_departamento']
        id_pais = request.form['id_pais']
        departamento = DepartamentoUbicacionDao()
        id_depar = departamento.insertDepartamento(nombre_departamento, id_pais)
        if id_depar:
            flash('Departamento agregado correctamente', 'success')
        else:
            flash('Error al agregar departamento', 'error')
    except ValueError as ve:
        flash(f'Error al agregar departamento: {str(ve)}', 'error')
    except Exception as e:
        flash(f'Error al agregar departamento: {str(e)}', 'error')
    
    return redirect(url_for('deparubimod.index_departamento_ubicacion'))


@deparubimod.route('/editar-departamento-ubi', methods=['POST'])
def editar_departamento_ubi():
    try:
        id_departamento = request.form['id_departamento']
        nombre_departamento = request.form['nombre_departamento']
        id_pais = request.form['id_pais']
        departamento = DepartamentoUbicacionDao()
        update_depar = departamento.updateDepartamento(id_departamento, nombre_departamento,id_pais)
        if update_depar:
            flash('Departamento actualizado correctamente', 'success')
        else:
            flash('Error al actualizar departamento', 'error')
    except ValueError as e:
        flash(f'Error al actualizar departamento: {str(e)}', 'error')
    except Exception as e:
        flash(f'Error al actualizar departamento: {str(e)}', 'error')

    return redirect(url_for('deparubimod.index_departamento_ubicacion'))
#Definicmos rutas url#
@deparubimod.route('/eliminar-departamento-ubi', methods = ['POST'])
def eliminar_departamento():
    try:
        id_departamento = request.form['id_departamento']
        departamento = DepartamentoUbicacionDao()
        eliminar_depar = departamento.deleteDepartamento(id_departamento)
        if eliminar_depar:
            flash('Departamento eliminado correctamente', 'success')
        else:
            flash('Error al eliminar departamento', 'error')
    except ValueError as ve:
        flash(f'Error al eliminar departamento: {str(ve)}', 'error')
    except Exception as v:
        flash(f'Error al eliminar departamento: {str(v)}', 'error')
    return redirect(url_for('deparubimod.index_departamento_ubicacion'))
        

    p