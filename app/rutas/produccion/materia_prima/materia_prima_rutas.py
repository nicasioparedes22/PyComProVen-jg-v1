from flask import Blueprint, session, render_template, request, jsonify ,send_file
from app.router import get_segment
from app.dao.ref_sistema.EstadoDao import EstadoDao
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date, to_human_date
from app.dao.produccion.gestionar_materia_prima_dao import GestionarMateriaPrimaDao
from app.dao.ref_sistema.EstablecimeintoDao import EstablecimientoDao
from app.dao.produccion.programa_produccion_dao import ProgramaProduccionDao
from app.dao.compras.factura_compra_dao import FacturaCompraDAO
from weasyprint import HTML
from datetime import datetime
from io import BytesIO
from jinja2 import Environment, FileSystemLoader
import os

materia_prima_rutas = Blueprint('materia_prima_rutas', __name__, template_folder='templates')

# ===========================================================
# INDEX - Página principal
# ===========================================================
@materia_prima_rutas.route('index-gestionar-materia-prima')
def index_gestionar_materia_prima():
    segmento = get_segment(request)
    page_title = "Gestión de Pedidos - Materia Prima"
    modo = "alta_pedido_mp"

    mp_dao = GestionarMateriaPrimaDao()
    estado_dao = EstadoDao()
    estable = EstablecimientoDao()

    # establecimiento 
    establecimiento = estable.getEstablecimiento()
    dic_esta = []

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


    # ---------- ESTADOS ----------
    dicc_estado = []
    estados = estado_dao.getEstado()
    if estados:
        for e in estados:
            if e[1].lower() in ['pendiente', 'completado', 'anulado']:
                dicc_estado.append({'id': e[0], 'descripcion': e[1]})
    else:
        dicc_estado.append({'id': 0, 'descripcion': 'No hay estados cargados'})

    # ---------- TIPOS DOCUMENTO ----------
    dicc_tipos_documento = []
    tipos_doc = mp_dao.obtener_tipos_documento()
   
    if tipos_doc:
        for t in tipos_doc:
            dicc_tipos_documento.append({'id_tipo_documento': t[0], 'tipo_documen': t[1]})
    else:
        dicc_tipos_documento.append({'id': 0, 'descripcion': 'No hay tipos cargados'})
 
    # ---------- DEPÓSITOS (DESTINO) ----------
    dicc_destinos_produccion = []
    depositos = mp_dao.obtener_destinos_produccion()
    if depositos:
        for d in depositos:
            dicc_destinos_produccion.append({'id': d[0], 'nombre': d[1]})
    else:
        dicc_destinos_produccion.append({'id': 0, 'nombre': 'No hay destinos cargados'})

    # ---------- PROGRAMAS PRODUCCIÓN ----------
    dicc_programas_produccion = []
    programas = mp_dao.obtener_programas_produccion()
    if programas:
        for p in programas:
            dicc_programas_produccion.append({
                'id': p[0],
                'nombre_produccion': p[1],
                'periodo_producir': p[2]
            })

   

    # ---------- FÓRMULAS ----------
    dicc_formulas = []
    formulas = mp_dao.obtener_formulas()
    if formulas:
        for f in formulas:
            dicc_formulas.append({'id': f[0], 'nombre_formula': f[1], 'version_formula': f[2]})
    else:
        dicc_formulas.append({'id': 0, 'nombre': 'No hay fórmulas cargadas'})

    return render_template(
        'index-gestionar-materia-prima.html',
        segment=segmento,
        page_title=page_title,
        modo=modo,
        estados=dicc_estado,
        tipos_documento=dicc_tipos_documento,
        depositos=dicc_destinos_produccion,
        programas_produccion=dicc_programas_produccion,
        formulas=dicc_formulas,
        establecimientos=dic_esta
    )


# ===========================================================
# OBTENER VERSIONES DE UNA FÓRMULA
# ===========================================================

@materia_prima_rutas.route('obtener-versiones-formula', methods=['GET'])
def obtener_versiones_formula():
    try:
        # Obtener parámetros desde la query string
 
        programa_id = request.args.get('programa_id', type=int)
        codigo_item = request.args.get('seleccionado_pt', type=int)  # opcional, si lo usas

        # Validar parámetros obligatorios
        if not codigo_item:
            return jsonify({'success': False, 'message': 'Falta ID de codigo_item'}), 400

        if not programa_id:
            return jsonify({'success': False, 'message': 'Falta ID de programa'}), 400

        # Instanciar DAO y obtener datos
        mp_dao = GestionarMateriaPrimaDao()
        versiones = mp_dao.obtener_versiones_formula(codigo_item, programa_id)
        print(versiones)

        # Verificar si el DAO devolvió éxito
        if versiones.get('success'):
            return jsonify(versiones), 200
        else:
            return jsonify({
                'success': False,
                'message': versiones.get('message', 'No se pudieron obtener las versiones')
            }), 500

    except Exception as e:
        print(f"Error en obtener_versiones_formula: {e}")
        return jsonify({
            'success': False,
            'message': str(e),
            'versiones': [],
            'detalle_cantidad': []
        }), 500

# ===========================================================
# OBTENER DETALLE DE UNA FÓRMULA
# ===========================================================
@materia_prima_rutas.route('obtener-detalle-formula', methods=['GET'])
def obtener_detalle_formula():
    try:
        formula_id = request.args.get('formula_id')
        cantidad = float(request.args.get('cantidad', 0))


        if not formula_id or not cantidad:
            return jsonify({'success': False, 'message': 'Parámetros incompletos', 'detalles': []}), 400

        mp_dao = GestionarMateriaPrimaDao()
        detalles = mp_dao.obtener_detalle_formula(formula_id, cantidad)


        if detalles['success']:
            return jsonify({'success': True, 'detalles': detalles['detalles']}), 200
        else:
            return jsonify({'success': False, 'message': detalles['message'], 'detalles': []}), 500
    except Exception as e:
        print(f"Error en obtener_detalle_formula: {e}")
        return jsonify({'success': False, 'message': str(e), 'detalles': []}), 500


# ===========================================================
# GUARDAR PEDIDO MATERIA PRIMA
# ===========================================================
@materia_prima_rutas.route('guardar-pedido-mp', methods=['POST'])
def guardar_pedido_mp():
    try:
        data = request.get_json()
        id_usuario = session.get('id_usuario')
        if not id_usuario:
            return jsonify({'success': False, 'message': 'Usuario no autenticado'}), 401

        print("Datos recibidos para guardar pedido MP:", data)
        mp_dao = GestionarMateriaPrimaDao()
        resultado = mp_dao.guardar_pedido_mp(data, id_usuario)

        if resultado.get('success'):
            return jsonify({
                'success': True,
                'message': resultado.get('message', 'Pedido guardado correctamente'),
                'id_pedido': resultado.get('id_pedido'),
                'nro_pedido': resultado.get('nro_pedido')
            }), 200
        else:
            # 🔹 Cambiar 'error' por 'message' para que muestre el mensaje real del DAO
            return jsonify({
                'success': False,
                'message': resultado.get('message', 'Error al guardar')
            }), 200

    except Exception as e:
        print(f"Error en guardar_pedido_mp: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

# ===========================================================
# LISTAR PEDIDOS (PARA DATATABLE)
# ===========================================================
@materia_prima_rutas.route('listar-pedidos-ajax', methods=['GET'])
def listar_pedidos_ajax():
    try:
        mp_dao = GestionarMateriaPrimaDao()
        pedidos = mp_dao.listar_pedidos()
        return jsonify({'data': pedidos or []}), 200

    except Exception as e:
        print(f"Error en listar_pedidos_ajax: {e}")
        return jsonify({'data': [], 'success': False, 'message': str(e)}), 500


# ===========================================================
# OBTENER DETALLE DE PEDIDO EXISTENTE
# ===========================================================
@materia_prima_rutas.route('obtener-pedido-detalle', methods=['GET'])
def obtener_pedido_detalle():
    """
    Obtiene el detalle completo de un pedido de materia prima
    """
    try:
        id_pedido = request.args.get('id', None)
        
        if not id_pedido:
            return jsonify({
                'success': False, 
                'message': 'ID de pedido requerido'
            }), 400

        mp_dao = GestionarMateriaPrimaDao()
        resultado = mp_dao.obtener_pedido_detalle(int(id_pedido))

        if resultado and resultado.get('success'):
            # ✅ CORRECCIÓN: Devolver productos e insumos en lugar de detalle
            return jsonify({
                'success': True,
                'cabecera': resultado.get('cabecera'),
                'productos': resultado.get('productos'),  # ✅ CAMBIO: antes era 'detalle'
                'insumos': resultado.get('insumos')       # ✅ NUEVO: agregar insumos
            }), 200

        return jsonify({
            'success': False, 
            'message': resultado.get('message', 'Pedido no encontrado')
        }), 404

    except Exception as e:
        import traceback
        traceback.print_exc()
        
        return jsonify({
            'success': False, 
            'message': f'Error al obtener detalle: {str(e)}'
        }), 500


# ===========================================================
# APROBAR PEDIDO
# ===========================================================
@materia_prima_rutas.route('aprobar-pedido-mp', methods=['POST'])
def aprobar_pedido_mp():
    try:
        id_usuario = session.get('id_usuario')
        if not id_usuario:
            return jsonify({'success': False, 'message': 'Usuario no autenticado'}), 401

        data = request.get_json()
        id_pedido = data.get('id_pedido')
        if not id_pedido:
            return jsonify({'success': False, 'message': 'ID de pedido no recibido'}), 400

        mp_dao = GestionarMateriaPrimaDao()
        resultado = mp_dao.aprobar_pedido(id_pedido, id_usuario)

        return jsonify(resultado), 200

    except Exception as e:
        print(f"Error en aprobar_pedido_mp: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

# programa de produccion 
@materia_prima_rutas.route('obtener-pt-programa-produccion', methods=['GET'])
def obtener_pt_programa_produccion():
    programacion_id = request.args.get('id')  # Tomar parámetro desde query string
    # Validar parámetro
    if not programacion_id:
        return jsonify({
            'success': False,
            'message': 'ID de programa no recibido'
        }), 400

    try:
        programacion_dao = GestionarMateriaPrimaDao()
        programacion = programacion_dao.obtener_producto_por_programa_produccion(programacion_id)

        if not programacion:
            return jsonify({
                'success': False,
                'message': f'No se encontró programa con ID {programacion_id}'
            }), 404

        print(programacion)
        return jsonify({
            'success': True,
            'data': programacion
        }), 200

    except Exception as e:
        print(f"Error en obtener_programa: {e}")
        return jsonify({
            'success': False,
            'message': 'Error interno del servidor'
        }), 500






# ============================================
# RUTAS PARA PROCESAR TRANSFERENCIAS
# ============================================

@materia_prima_rutas.route('index-procesar-transferencia', methods=['GET'])
def index_procesar_transferencia():
    """
    Vista para procesar transferencias de materia prima
    """
    page_title='Procesar Transferencia - Materia Prima'
    depositos = []
    try:
        # Obtener depósitos activos
        deposito_dao = FacturaCompraDAO()
        depositos = deposito_dao.get_depositos_activos_sin_depo_produccion(1)
        
        return render_template(
            'index-procesar-transferencia.html',
            depositos=depositos,
            page_title=page_title
        )
    except Exception as e:
        print(f"Error en procesar_transferencia_view: {e}")
        return render_template(
            'index-procesar-transferencia.html',
            depositos=depositos,
            page_title=page_title
        )


@materia_prima_rutas.route('listar-pedidos-pendientes', methods=['GET'])
def listar_pedidos_pendientes():
    """
    Lista todos los pedidos en estado Pendiente
    """
    try:
        mp_dao = GestionarMateriaPrimaDao()
        pedidos = mp_dao.listar_pedidos_pendientes()
        
        return jsonify({
            'success': True,
            'data': pedidos
        }), 200
    except Exception as e:
        print(f"Error en listar_pedidos_pendientes: {e}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@materia_prima_rutas.route('obtener-lotes-disponibles', methods=['GET'])
def obtener_lotes_disponibles():
    """
    Obtiene los lotes disponibles de un item en un depósito
    """
    try:
        item_id = request.args.get('item_id')
        deposito_id = request.args.get('deposito_id')
        
        if not item_id or not deposito_id:
            return jsonify({
                'success': False,
                'message': 'Parámetros requeridos: item_id, deposito_id'
            }), 400
        
        mp_dao = GestionarMateriaPrimaDao()
        lotes = mp_dao.obtener_lotes_disponibles(
            item_id=int(item_id),
            deposito_id=int(deposito_id)
        )
        
        return jsonify({
            'success': True,
            'lotes': lotes
        }), 200
    except Exception as e:
        print(f"Error en obtener_lotes_disponibles: {e}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@materia_prima_rutas.route('validar-stock-deposito', methods=['POST'])
def validar_stock_deposito():
    deposito_dao = FacturaCompraDAO()
    try:
        data = request.get_json()
        
        if not data or 'id_pedido' not in data or 'deposito_id' not in data:
            return jsonify({
                'success': False,
                'message': 'Datos incompletos. Se requiere id_pedido y deposito_id'
            }), 400
        
        id_pedido = data['id_pedido']
        deposito_id = data['deposito_id']
        
        mp_dao = GestionarMateriaPrimaDao()
        
        # ⭐ CASO 1: Consultar TODOS los depósitos (FIFO global)
        if deposito_id == 'ALL':
            print(f"\n🌍 Consultando TODOS los depósitos para pedido {id_pedido}")
            
            # Importar el DAO de depósitos
          
            
            # Obtener todos los depósitos activos
            depositos = deposito_dao.get_depositos_activos_sin_depo_produccion(1)
            
            if not depositos or len(depositos) == 0:
                return jsonify({
                    'success': False,
                    'message': 'No hay depósitos activos disponibles'
                }), 400
            
            resultado = {
                'success': True,
                'depositos': []
            }
            
            # Consultar stock en cada depósito
            for deposito in depositos:
                # Ajusta según la estructura que retorna tu método
                # Puede ser deposito['id'] o deposito.id según si es dict u objeto
                dep_id = deposito['id'] if isinstance(deposito, dict) else deposito.id
                dep_nombre = deposito['nombre'] if isinstance(deposito, dict) else deposito.nombre
                
                print(f"  📦 Consultando depósito: {dep_nombre} (ID: {dep_id})")
                
                stock_info = mp_dao.validar_stock_deposito(id_pedido, dep_id)
                
                if stock_info['success']:
                    resultado['depositos'].append({
                        'deposito_id': dep_id,
                        'deposito_nombre': dep_nombre,
                        'insumos': stock_info.get('insumos', []),
                        'todo_cubierto': stock_info.get('todo_cubierto', False)
                    })
            
            print(f"✅ Consultados {len(resultado['depositos'])} depósitos")
            return jsonify(resultado), 200
        
        # ⭐ CASO 2: Consultar un depósito específico (comportamiento original)
        else:
            print(f"\n🔍 Validando stock para pedido {id_pedido} en depósito {deposito_id}")
            
            resultado = mp_dao.validar_stock_deposito(id_pedido, deposito_id)
            
            if not resultado['success']:
                return jsonify(resultado), 400
            
            return jsonify(resultado), 200
        
    except Exception as e:
        print(f"❌ Error en validar_stock_deposito: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'Error al validar stock: {str(e)}'
        }), 500


@materia_prima_rutas.route('procesar-transferencia-mp', methods=['POST'])
def procesar_transferencia_mp():
    """
    Procesa la transferencia de materia prima desde uno o múltiples depósitos origen
    hacia el depósito destino del pedido
    
    Request JSON:
    {
        "id_pedido": 123,
        "depositos_origen": [
            {
                "deposito_id": 5,
                "asignaciones": [
                    {
                        "item_id": 123,
                        "item_descripcion": "Harina",
                        "cantidad_necesaria": 100.0,
                        "cantidad_cubierta": 80.0,
                        "cantidad_faltante": 20.0,
                        "lotes_asignados": [
                            {
                                "id_registro_stock": 456,
                                "lote": "L001",
                                "cantidad_a_transferir": 50.0,
                                "fecha_vencimiento": "2025-12-31"
                            }
                        ]
                    }
                ]
            }
        ],
        "fecha_transferencia": "2025-10-29",
        "observaciones": "Transferencia para producción"
    }
    """
    try:
        id_usuario = session.get('id_usuario')
        if not id_usuario:
            return jsonify({
                'success': False,
                'message': 'Usuario no autenticado'
            }), 401

        datos = request.get_json()
        
        if not datos:
            return jsonify({
                'success': False,
                'message': 'No se recibieron datos'
            }), 400
        
        # Validaciones
        if not datos.get('id_pedido'):
            return jsonify({
                'success': False,
                'message': 'El ID del pedido es requerido'
            }), 400
        
        # Verificar si viene en el formato nuevo (múltiples depósitos)
        if 'depositos_origen' in datos:
            # Formato nuevo: múltiples depósitos
            if not datos.get('depositos_origen') or len(datos.get('depositos_origen')) == 0:
                return jsonify({
                    'success': False,
                    'message': 'Debe seleccionar al menos un depósito origen'
                }), 400
            
            print(f"\n🔄 Procesando transferencia desde MÚLTIPLES depósitos:")
            print(f"   - Pedido ID: {datos['id_pedido']}")
            print(f"   - Depósitos origen: {len(datos['depositos_origen'])}")
            
            # Procesar transferencia con múltiples depósitos
            mp_dao = GestionarMateriaPrimaDao()
            resultado = mp_dao.procesar_transferencia_mp_multiple_depositos(
                id_pedido=datos['id_pedido'],
                depositos_origen=datos['depositos_origen'],
                id_usuario=id_usuario,
                datos_transferencia={
                    'fecha_transferencia': datos.get('fecha_transferencia'),
                    'observaciones': datos.get('observaciones', '')
                }
            )
            
        else:
            # Formato anterior: un solo depósito con detalles manuales
            if not datos.get('deposito_origen_id'):
                return jsonify({
                    'success': False,
                    'message': 'El depósito origen es requerido'
                }), 400
            
            if not datos.get('detalles') or len(datos.get('detalles')) == 0:
                return jsonify({
                    'success': False,
                    'message': 'Debe incluir al menos un insumo'
                }), 400
            
            print(f"\n🔄 Procesando transferencia desde UN depósito:")
            print(f"   - Pedido ID: {datos['id_pedido']}")
            print(f"   - Depósito origen: {datos['deposito_origen_id']}")
            
            # Procesar transferencia tradicional
            mp_dao = GestionarMateriaPrimaDao()
            resultado = mp_dao.procesar_transferencia_mp(
                id_pedido=datos['id_pedido'],
                id_usuario=id_usuario,
                datos_transferencia=datos
            )
        
        if resultado['success']:
            return jsonify(resultado), 200
        else:
            return jsonify(resultado), 400

    except Exception as e:
        print(f"❌ Error en procesar_transferencia_mp: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'Error al procesar: {str(e)}'
        }), 500


@materia_prima_rutas.route('anular-pedido-mp', methods=['POST'])
def anular_pedido_mp():
    """
    Anula un pedido de materia prima
    """
    try:
        data = request.get_json()
        
        if not data or 'id_pedido' not in data:
            return jsonify({
                'success': False,
                'message': 'ID de pedido no proporcionado'
            }), 400
        
        id_pedido = data['id_pedido']
        motivo_anulacion = data.get('motivo', 'Sin motivo especificado')
        
        # Obtener usuario de la sesión
        id_usuario = session.get('id_usuario')
        
        if not id_usuario:
            return jsonify({
                'success': False,
                'message': 'Usuario no autenticado'
            }), 401
        
        mp_dao = GestionarMateriaPrimaDao()
        resultado = mp_dao.anular_pedido_mp(id_pedido, motivo_anulacion, id_usuario)
        
        if not resultado['success']:
            return jsonify(resultado), 400
        
        return jsonify(resultado), 200
        
    except Exception as e:
        print(f"Error en anular_pedido_mp: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'Error interno: {str(e)}'
        }), 500
    
#pdf generar reporte pedido mp
@materia_prima_rutas.route('generar-pdf-pedido-mp', methods=['GET'])
def generar_pdf_pedido_mp():
    """
    Genera un PDF con los datos del pedido de materia prima.
    """
    try:
        id_pedido = request.args.get('id_pedido', type=int)
        if not id_pedido:
            return jsonify({'success': False, 'message': 'Falta ID de pedido'}), 400

        mp_dao = GestionarMateriaPrimaDao()
        pedido = mp_dao.obtener_pedido_detalle(id_pedido)

        if not pedido or not pedido.get('success'):
            return jsonify({'success': False, 'message': 'Pedido no encontrado'}), 404

        # Render HTML
        template_dir = os.path.join(os.path.dirname(__file__), 'templates')
        env = Environment(loader=FileSystemLoader(template_dir), autoescape=True)
        template = env.get_template('pedido-mp-pdf.html')

        html_renderizado = template.render(
            pedido=pedido,
            fecha_generacion=datetime.now().strftime('%d/%m/%Y %H:%M:%S'),
            to_human_date=to_human_date
        )

        # Generar PDF en memoria
        pdf_bytes = BytesIO()
        HTML(string=html_renderizado).write_pdf(pdf_bytes)
        pdf_bytes.seek(0)

        nombre_pdf = f"pedido_mp_{id_pedido}.pdf"
        response = send_file(
            pdf_bytes,
            mimetype='application/pdf',
            as_attachment=False,  # 👈 abrir en navegador
            download_name=nombre_pdf
        )
        response.headers['Content-Disposition'] = f'inline; filename="{nombre_pdf}"'
        return response

    except Exception as e:
        print(f"Error al generar PDF: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500
