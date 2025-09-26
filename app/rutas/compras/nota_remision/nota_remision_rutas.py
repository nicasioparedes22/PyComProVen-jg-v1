from flask import Blueprint,session, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment 
from app.dao.ref_sistema.EstadoDao import EstadoDao
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date
from app.rutas.referencial.sistema.complementos.complementos import comple_to_option,redondear_guaranies
from app.dao.compras.factura_compra_dao import FacturaCompraDAO
from app.dao.compras.nota_remision_compra_dao import NotaRemisionCompraDao

nota_remision_compra_rutas = Blueprint('nota_remision_compra_rutas', __name__, template_folder='templates')

@nota_remision_compra_rutas.route('index-nota-remision')
def index_nota_remision():
    segmento = get_segment(request)
    return render_template('index-nota-remision.html',segment=segmento)


@nota_remision_compra_rutas.route('get-fact-nota-remision', methods=['GET'])
def get_fact_nota_remision():
    facturaDao = FacturaCompraDAO()
    facturas = facturaDao.get_facturas_compra_registradas()
    if facturas is not None:
            # DataTable espera un objeto con 'data'
            return jsonify({'data': facturas}), 200
    else:
            # También devolver en formato esperado incluso cuando está vacío
            return jsonify({'data': []}), 200
    

@nota_remision_compra_rutas.route('get-factura-compra-detalle/<int:id>', methods=['GET'])
def get_factura_compra_detalle(id):
    nota_remision_Dao = NotaRemisionCompraDao()
    factura = nota_remision_Dao.obtener_factura_detalle_por_id(id)
    if factura is not None:
        return jsonify({'data': factura}), 200

    else:
        return jsonify({'error': 'Factura no encontrada'}), 404


@nota_remision_compra_rutas.route('get-stock-actual-items', methods=['GET'])
def get_stock_actual_items():
    pass
@nota_remision_compra_rutas.route('guardar-verificacion-remision', methods=['POST'])
def guardar_verificacion_remision():
    data = request.get_json()
    id_usuario = session.get('id_usuario')
    if not id_usuario:
        return jsonify({'error': 'Usuario no autenticado'}), 401
    username = session.get('username')
    data['id_usuario'] = id_usuario
    data['username'] = username
    data['id_tipo_documento'] = 6  # Tipo de documento para Nota de Remisión
    print("Datos recibidos para guardar verificación:", data)
    nota_remision_Dao = NotaRemisionCompraDao()
    resultado = nota_remision_Dao.guardar_verificacion_remision(data)

    if resultado['success']:
        return jsonify({'message': 'Verificación guardada con éxito'}), 200
    else:
        return jsonify({'error': resultado.get('error', 'Error al guardar la verificación')}), 400


@nota_remision_compra_rutas.route('procesar-ajustes-stock', methods=['POST'])
def procesar_ajustes_stock():
    pass
@nota_remision_compra_rutas.route('consultar-verificaciones', methods=['GET'])
def consultar_verificaciones():
    pass


