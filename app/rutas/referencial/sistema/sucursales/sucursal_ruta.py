from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_sistema.SucursalDao import SucursalDao
from app.dao.ref_sistema.CiudadDao import CiudadDao
sucursalmod = Blueprint('sucursalmod', __name__, template_folder='templates')

@sucursalmod.route('/index-sucursales')
def index_sucursales():
    segment = get_segment(request)
    sucursal_dao = SucursalDao()
    ciudad_dao = CiudadDao()
    sucursales = sucursal_dao.get_all_sucursales()
    lista_ciudades = ciudad_dao.getCiudadesCombinaDepartamento()
    diccionario_sucursales = []
    diccionario_ciudades = []
    try:
        for item in sucursales:
            diccionario_sucursales.append({
                'id_sucursal': item[0],
                'id_establecimiento': item[1],
                'nombre_sucursal': item[2],
                'direccion': item[3],
                'ciudad': item[4],
                'telefono': item[5],
                'correo': item[6],
                'activo': item[7]
            })
        for item_ciudad in lista_ciudades:
            diccionario_ciudades.append({
                'id_ciudad': item_ciudad[0],
                'nombre_ciudad': item_ciudad[1]
            })
        return render_template('index-sucursales.html',
                                   segment=segment,
                                   dicc_sucursal=diccionario_sucursales, dicc_ciudad = diccionario_ciudades)
    except Exception as e:
        flash(f'Error al cargar sucursales: {str(e)}', 'error')
        return render_template('index-sucursales.html',
                               segment=segment,
                               dicc_sucursal=[], dicc_ciudad= [])
    
@sucursalmod.route('/agregar-sucursal', methods=['POST'])
def agregar_sucursal():
    pass 

@sucursalmod.route('/editar-sucursal', methods=['POST'])
def editar_sucursal(id_sucursal):
    pass

@sucursalmod.route('/eliminar-sucursal', methods=['POST'])
def eliminar_sucursal(id_sucursal):
    pass
