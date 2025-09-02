from flask import Blueprint, send_file, jsonify
from app.rutas.compras.pdf.pdf_generado import generar_pdf_pedido  # Importa la lógica de generación
from app.rutas.compras.pdf.pdf_generado import generar_pdf_orden_comprar

from app.dao.compras.pedido_proveedor_dao import PedidoProveedorDAO


pdfcomprasmod = Blueprint('pdfcomprasmod', __name__, template_folder='templates')

@pdfcomprasmod.route('/generar-pdf-pedido-proveedor/<int:id_pedido>', methods=['GET'])
def generar_pdf_pedido_proveedor(id_pedido):
    pedido_proveedor_dao = PedidoProveedorDAO()
    try:
        # actualizar el estado del pedido a "Generado"
        id_estado_generado = 7  # Asumiendo que el ID del estado "Generado" es 7
        pedido_proveedor_dao.actualizar_estado_pedido(id_pedido, id_estado_generado )

        pdf_file = generar_pdf_pedido(id_pedido)
        return send_file(
            pdf_file,
            download_name=f'pedido_{id_pedido}.pdf',
            mimetype='application/pdf'
        )
    except Exception as e:
        print(f"Error al generar PDF: {e}")
        return jsonify({"error": "No se pudo generar el PDF"}), 500
    
### NUEVA RUTA PARA ORDEN DE COMPRA
@pdfcomprasmod.route('/generar-pdf-orden-compra/<int:id_orden_compra>', methods=['GET'])
def generar_pdf_orden_compra(id_orden_compra):
    try:
        pdf_file = generar_pdf_orden_comprar(id_orden_compra)
        return send_file(
            pdf_file,
            download_name=f'orden_compra_{id_orden_compra}.pdf',
            mimetype='application/pdf'
        )
    except Exception as e:
        print(f"Error al generar PDF de orden de compra: {e}")
        return jsonify({"error": "No se pudo generar el PDF de orden de compra"}), 500
    
