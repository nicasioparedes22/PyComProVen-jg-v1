from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_sistema.SucursalDao import SucursalDao
from app.dao.ref_sistema.CiudadDao import CiudadDao
from app.dao.ref_sistema.EstablecimeintoDao import EstablecimientoDao
sucursalmod = Blueprint('sucursalmod', __name__, template_folder='templates')

@sucursalmod.route('/index-sucursales')
def index_sucursales():
    segment = get_segment(request)
    sucursal_dao = SucursalDao()
    ciudad_dao = CiudadDao()
    establecimiento_dao = EstablecimientoDao()
    sucursales = sucursal_dao.get_all_sucursales()
    lista_ciudades = ciudad_dao.getCiudadesCombinaDepartamento()
    listar_establecimientos = establecimiento_dao.getEstablecimiento()
    diccionario_sucursales = []
    diccionario_ciudades = []
    diccionario_establecimientos = []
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
                'activo': item[7],
                'nombre_establecimiento': item[8],
                'ciudad_id': item[9],
                'punto_expedicion': item[10]
            })
        for item in listar_establecimientos:
            diccionario_establecimientos.append({
                   'id_establecimiento': item[0],
                        'nombre_establecimiento': item[1],
                        'locacion': item[2],
                        'nombre_propietario': item[3],
                        'ruc': item[4],
                        'razon_social': item[5],
                        'ciudad': item[6],
                        'rubro': item[7],
                        'telefono': item[8],
                        'correo_electronico': item[9]
            })

        for item_ciudad in lista_ciudades:
            diccionario_ciudades.append({
                'id_ciudad': item_ciudad[0],
                'nombre_ciudad': item_ciudad[1]
            })
        return render_template('index-sucursales.html',
                                   segment=segment,
                                   dicc_sucursal=diccionario_sucursales, 
                                   dicc_ciudad = diccionario_ciudades,
                                   dicc_establecimiento=diccionario_establecimientos)
    except Exception as e:
        flash(f'Error al cargar sucursales: {str(e)}', 'error')
        return render_template('index-sucursales.html',
                               segment=segment,
                               dicc_sucursal =  [], dicc_ciudad= [], dicc_establecimiento = [])
    
@sucursalmod.route('/agregar-sucursal', methods=['POST'])
def agregar_sucursal():
    try:
        id_establecimiento = request.form.get('selestablecimiento')
        nombre_sucursal = request.form.get('selnombre_sucursal')
        direccion = request.form.get('seldireccion')
        ciudad = request.form.get('selciudad')
        telefono = request.form.get('seltelefono')
        correo = request.form.get('selcorreo')
        punto_expedicion = request.form.get('selpunto_expedicion')

        sucursal_dao = SucursalDao()
        id_sucursal = sucursal_dao.insert_sucursal(id_establecimiento, nombre_sucursal, direccion, ciudad, telefono, correo,punto_expedicion)
        if  id_sucursal:
            flash('Sucursal agregada exitosamente', 'success')
        else:
            flash('El nombre de la Sucursal no puede estar duplicado', 'error')
    except ValueError as e:
        flash(f'Error al editar ciudad: {str(e)}', 'error')
    except Exception as e:
         flash(f'Error al agregar ciudad: {str(e)}', 'error')  

    return redirect(url_for('sucursalmod.index_sucursales'))


@sucursalmod.route('/editar-sucursal', methods=['POST'])
def editar_sucursal():
    try:
        id_sucursal = request.form.get('id_sucursal')
        id_establecimiento = request.form.get('sel_edi_establecimiento')
        punto_expedicion = request.form.get('sel_edi_punto_expedicion')
        nombre_sucursal = request.form.get('sel_edi_nombre_sucursal')
        direccion = request.form.get('sel_edi_direccion')
        ciudad = request.form.get('sel_edi_ciudad')
        telefono = request.form.get('sel_edi_telefono')
        correo = request.form.get('sel_edi_correo')
        activo = request.form.get('sel_edi_activo')

        sucursal_dao = SucursalDao()
        if sucursal_dao.update_sucursal(id_sucursal, id_establecimiento, nombre_sucursal, direccion, ciudad, telefono, correo, punto_expedicion):
            flash('Sucursal editada exitosamente', 'success')
        else:
            flash('Error al editar la sucursal', 'error')
    except ValueError as e:
        flash(f'Error al editar sucursal: {str(e)}', 'error')
    except Exception as e:
         flash(f'Error al editar sucursal: {str(e)}', 'error')  

    return redirect(url_for('sucursalmod.index_sucursales'))
    




@sucursalmod.route('/eliminar-sucursal', methods=['POST'])
def eliminar_sucursal():
    try:
        id_sucursal = request.form.get('id_sucursal')
        sucursal_dao = SucursalDao()
        if sucursal_dao.delete_sucursal(id_sucursal):
            flash('Sucursal eliminada exitosamente', 'success')
        else:
            flash('Error al eliminar la sucursal', 'error')
    except ValueError as e:
        flash(f'Error al eliminar sucursal: {str(e)}', 'error')
    except Exception as e:
         flash(f'Error al eliminar sucursal: {str(e)}', 'error')  

    return redirect(url_for('sucursalmod.index_sucursales'))
