from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash
establemod = Blueprint('establemod', __name__, template_folder='templates')
from app.router import get_segment
from app.dao.ref_sistema.EstablecimeintoDao import EstablecimientoDao

@establemod.route('/index-establecimiento')
def index_establecimiento():
    segment = get_segment(request)
    estableDao = EstablecimientoDao()
        # Obtener lista de establecimientos
    lista = estableDao.getEstablecimiento()
    diccionario = []
    try:
        if len(lista) > 0:
                for item in lista:
                    diccionario.append({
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
                return render_template(
                'index-establecimiento.html', 
                establecimientos=diccionario,segment=segment)
        else:
            return render_template('index-establecimiento.html', establecimientos=[],segment=segment)
        
    except Exception as e:
        # Manejar cualquier error que pueda ocurrir
        flash(f'Error al cargar establecimientos: {str(e)}', 'error')
        return render_template('index-establecimiento.html', establecimientos=[],segment=segment)

