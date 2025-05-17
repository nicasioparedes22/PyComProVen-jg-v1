from flask import  Blueprint, render_template, request, redirect, url_for, jsonify, flash
deparubimod = Blueprint('deparubimod',__name__, template_folder='templates')
from app.router import get_segment
from app.dao.ref_sistema.DepartamentoUbicacionDao import DepartamentoUbicacionDao
from app.dao.ref_sistema.PaisDao import PaisDao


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
    pass

@deparubimod.route('/editar-departamento-ubi', methods=['POST'])
def editar_departamento_ubi():
    pass

#Definicmos rutas url#
@deparubimod.route('/eliminar-departamento-ubi', methods = ['POST'])
def eliminar_departamento():
    pass