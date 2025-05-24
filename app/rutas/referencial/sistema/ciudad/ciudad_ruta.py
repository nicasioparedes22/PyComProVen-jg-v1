from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_sistema.PaisDao import PaisDao
from app.dao.ref_sistema.DepartamentoUbicacionDao import DepartamentoUbicacionDao
from app.dao.ref_sistema.CiudadDao import CiudadDao

ciudadmod =  Blueprint('ciudadmod',__name__, template_folder='templates')

@ciudadmod.route('/index-ciudades')
def index_ciudades():
    segment = get_segment(request)
    paidao = PaisDao()
    DepartUbiDao = DepartamentoUbicacionDao()
    ciudao = CiudadDao()
    diccionario_pais = []
    diccionario_depar_ubi = []
    diccionario_ciudad = []
    try:
        paises = paidao.getPais()
        lista_depar = DepartUbiDao.getDepartamentoUbicacion()
        lista_ciudad = ciudao.getCiudades()
        for item_p in paises:
            diccionario_pais.append({'id_pais': item_p[0], 'nombre_pais': item_p[1]})

    
        for item in lista_depar:
            diccionario_depar_ubi.append({'id_departamento': item[0], 'nombre_departamento': item[1]})

        if lista_ciudad:
            for item in lista_ciudad:
                diccionario_ciudad.append({'id_ciudad': item[0],
                                           'nombre_ciudad': item[1],
                                           'id_depar_ubi': item[2],
                                           'nombre_departamento': item[3],
                                           'id_pais': item[4],
                                           'paises': item[5]})
        return render_template(
            'index-ciudades.html',
            segment=segment,
            paises=diccionario_pais,
            departamentos=diccionario_depar_ubi,
            ciudades=diccionario_ciudad
        )
    except Exception as e:
        flash(f'Error al cargar ciudad: {str(e)}', 'error')
        return render_template(
            'index-ciudades.html',
            segment=segment,
            paises=[],
            departamentos=[],
            ciudades=[]
        )


# agregar ciudad 
@ciudadmod.route('/agregar-ciudad', methods=['POST'])
def agregar_ciudad():
    try:
        nombre_ciudad = request.form['nombre_ciudad']
        id_departamento = request.form['seldepartamento']
        ciudad = CiudadDao()
        id_ciudad = ciudad.insertCiudad(nombre_ciudad, id_departamento)
        if id_ciudad:
              flash('Ciudad agregada correctamente', 'success')
        else:
             flash('Error al agregar ciudad', 'error')
    except ValueError as e:
        flash(f'Error al editar ciudad: {str(e)}', 'error')
    except Exception as e:
         flash(f'Error al agregar ciudad: {str(e)}', 'error')   
    return redirect(url_for('ciudadmod.index_ciudades'))
              

#editarciudad

@ciudadmod.route('/editar-ciudad', methods=['POST'])
def editar_ciudad():
    try:
        id_ciudad = request.form['edit_id_ciudad']
        nombre_ciudad = request.form['nombre_ciudad']
        ediselpais = request.form['edi_selpais']
        id_departamento = request.form['edi_seldepartamento']
        ciudad = CiudadDao()
        id_ciud = ciudad.editarCiudad(id_ciudad, nombre_ciudad, id_departamento)
        if id_ciud:
            flash('Ciudad editada correctamente', 'success')
        else:
            flash('Error al editar ciudad', 'error')
    except ValueError as e:
        flash(f'Error al editar ciudad: {str(e)}', 'error')
    except Exception as e:
        flash(f'Error al editar ciudad: {str(e)}', 'error')
    return redirect(url_for('ciudadmod.index_ciudades'))


# elmiminar ciudad

@ciudadmod.route('/eliminar-ciudad', methods=['POST'])
def eliminar_ciudad():
    try:
        id_ciudad = request.form['id_ciudad']
        ciudad = CiudadDao()
        id_ciud = ciudad.eliminarCiudad(id_ciudad)
        if id_ciud:
            flash('Ciudad eliminada correctamente', 'success')
        else:
            flash('Error al eliminar ciudad', 'error')
    except ValueError as e:
        flash(f'Error al eliminar ciudad: {str(e)}', 'error')
    except Exception as e:
        flash(f'Error al eliminar ciudad: {str(e)}', 'error')
    return redirect(url_for('ciudadmod.index_ciudades'))




# REST  
@ciudadmod.route('/get-departamento-by-idpais/<id>')
def get_depar_by_id_pais(id):
    DepartUbiDao = DepartamentoUbicacionDao()
    listar_depar_por_pais = DepartUbiDao.getDepartamentoUbicacionByPais(id)
    return jsonify([{ 'id':item['id'], 'text': item['nombre_depar']} for item in listar_depar_por_pais]), 200 if listar_depar_por_pais else 400


