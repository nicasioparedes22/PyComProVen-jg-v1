from flask import Blueprint, session, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_sistema.EstadoDao import EstadoDao
from app.dao.ref_compras.ItemDao import ItemDao
from app.rutas.referencial.sistema.complementos.fechas import  to_iso_date,fecha_hora_actual_gmt,validar_rango_fechas
from app.rutas.referencial.sistema.complementos.complementos import comple_to_option, redondear_guaranies
from app.dao.ref_sistema.EstablecimeintoDao import EstablecimientoDao
from app.dao.ref_compras.ItemDao import ItemDao
from app.dao.produccion.programa_produccion_dao import ProgramaProduccionDao





programa_rutas = Blueprint('programa_rutas', __name__, template_folder='templates')

@programa_rutas.route('index-programa-produccion')
def index_programa_produccion():
    segmento = get_segment(request)
    page_title = "Gestionar Programa Produccion"
    modo = "alta_programa"
    username_logeado = session.get('username')
    estable = EstablecimientoDao()
    estadoDao = EstadoDao()
    itemDao = ItemDao()

    dic_esta = []
    dicc_estados = []
    diccionario_item = []
    
    lista_estados_sin_filtro = estadoDao.getEstado()
    establecimiento = estable.getEstablecimiento()

    lista_estados = [ item for item in lista_estados_sin_filtro if item[1].lower() in ['pendiente','solicitado','anulado','utilizado'] ]
    if lista_estados:
               for item in lista_estados:
                   dicc_estados.append({
                        'id_estado': item[0],
                        'estado': item[1]
                        })
    fecha_actual, hora = fecha_hora_actual_gmt(-3)
    
    if establecimiento:
        for item in establecimiento:
            dic_esta.append({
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

    lista_items = itemDao.getItemsPtProduccion()

    
    return render_template('index-programa-produccion.html',
                           segment=segmento,
                           page_title=page_title,
                           modo=modo,
                           username_logeado=username_logeado,
                           establecimientos=dic_esta,
                           fecha_actual=fecha_actual,
                           estados=dicc_estados,
                           dicc_items = lista_items
                          )

# guardar produccion api

@programa_rutas.route('/guardar-programa-produccion', methods=['POST'])
def guardar_programa_produccion():
    try:
            if request.method == 'POST':
                datos = request.get_json()
                accion = datos.get('accion')
                username_creado = session.get('username')
                id_usuario = session.get('id_usuario', 0)
                
                if not accion:
                    return jsonify({'success': False, 'message': 'Falta la acción'}), 400
                
                # Validar que la acción sea válida
                if accion not in ['guardar_programa', 'actualizar_programa']:
                    return jsonify({'success': False, 'message': 'Acción no válida'}), 400
                
                # Validar campos requeridos
                campos_requeridos = {
                    'nombre_produccion': 'El nombre del programa es obligatorio',
                    'periodo_producir': 'El periodo a producir es obligatorio',
                    'fecha_programa': 'La fecha del programa es obligatoria',
                    'id_estado': 'El estado del programa es obligatorio',
                    'total_producir': 'El total a producir es obligatorio',
                    'detalle': 'Debe agregar al menos un producto',
                    'establecimiento_id': 'El establecimiento es obligatorio'
                }

                for campo, mensaje in campos_requeridos.items():
                    valor = datos.get(campo)
                    if not valor or (campo == 'detalle' and len(valor) == 0):
                        return jsonify({'success': False, 'message': mensaje}), 400
                
                # Preparar datos del programa
                datos_programa = {
                    'id_programa': datos.get('id_programa', 0) or 0,
                    'nombre_produccion': datos['nombre_produccion'],
                    'periodo_producir': datos['periodo_producir'],
                    'fecha_programa': datos['fecha_programa'],
                    'id_estado': datos.get('id_estado', 5),
                    'total_producir': datos['total_producir'],
                    'usuario_creador': id_usuario,
                    'username_creador': username_creado,
                    'establecimiento_id': datos['establecimiento_id'],
                    'detalle': datos['detalle']
                }
        
                # Instanciar DAO
                programaProduccionDao = ProgramaProduccionDao()
                
                # Determinar si es inserción o actualización
                if accion == 'guardar_programa' and (not datos_programa['id_programa'] or datos_programa['id_programa'] == 0):
                    # INSERTAR nuevo programa
                    resultado = programaProduccionDao.registrar_programa_produccion(datos_programa)
                    if resultado['success']:
                        return jsonify({
                            'success': True, 
                            'message': resultado['message'], 
                            'id_programa': resultado['id_programa']
                        }), 200
                    else:
                        return jsonify({'success': False, 'message': resultado['message']}), 400
                
                elif accion == 'actualizar_programa' and datos_programa['id_programa'] and datos_programa['id_programa'] != 0:
                    # ACTUALIZAR programa existente
                    resultado = programaProduccionDao.actualizar_programa_produccion(datos_programa)
                    if resultado['success']:
                        return jsonify({
                            'success': True, 
                            'message': resultado['message'], 
                            'id_programa': resultado['id_programa']
                        }), 200
                    else:
                        return jsonify({'success': False, 'message': resultado['message']}), 400
                
                else:
                    return jsonify({
                        'success': False, 
                        'message': 'Acción no válida o ID de programa incorrecto'
                    }), 400

    except Exception as e:
            print(f'Error al guardar/actualizar programa: {str(e)}')
            return jsonify({
                'success': False, 
                'message': f'Error al procesar la solicitud: {str(e)}'
            }), 500
    

#listar programa de produccion
@programa_rutas.route('listar-programa-produccion', methods=['GET'])
def listar_programa_produccion():
    programaProduccionDao = ProgramaProduccionDao()

    try:
        establecimiento_id = request.args.get('establecimiento_id')
        nombre = request.args.get('nombre', '')
        periodo = request.args.get('periodo', '')
        id_estado = request.args.get('id_estado', '')
        dicc_programas = programaProduccionDao.listar_programas_pro(establecimiento_id, nombre, periodo, id_estado)
        return jsonify(dicc_programas), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
        
     

@programa_rutas.route('obtener-programa-produccion/<int:id_programa>', methods=['GET'])
def obtener_programa_produccion(id_programa):
    programaProduccionDao = ProgramaProduccionDao()
    try:
        resultado = programaProduccionDao.obtener_programa_completo(id_programa)
        return jsonify(resultado), 200
    except Exception as e:
        print(f"Error en obtener_programa_produccion: {str(e)}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500
    

#anular programa produccion
@programa_rutas.route('anular-programa-produccion', methods=['POST'])
def anular_programa_produccion():
    programaProduccionDao = ProgramaProduccionDao()
    try:
        datos = request.get_json()
        id_programa = datos.get('id_programa')
        if not id_programa:
            return jsonify({'success': False, 'message': 'Falta el ID del programa'}), 400
        resultado = programaProduccionDao.anular_programa(id_programa)
        return jsonify(resultado), 200
    except Exception as e:
        print(f"Error en anular_programa_produccion: {str(e)}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500
    
#finalizar programa
