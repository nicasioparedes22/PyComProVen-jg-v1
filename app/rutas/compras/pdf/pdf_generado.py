from weasyprint import HTML
from datetime import datetime
from io import BytesIO
import os
from jinja2 import Environment, FileSystemLoader
from app.dao.compras.pedido_proveedor_dao import PedidoProveedorDAO
from app.dao.ref_compras.ItemDao import ItemDao
from app.dao.compras.orden_de_compra_dao import OrdenDeCompraDAO
from app.rutas.referencial.sistema.complementos.fechas import to_human_date


def generar_pdf_pedido(id_pedido):
    # DAO para datos
    pedido_proveedor_dao = PedidoProveedorDAO()

    pedido = pedido_proveedor_dao.get_pedido_proveedor_completo_by_id(id_pedido)

    # Procesar detalle: ahora ya TIENES todo lo necesario, así que puedes armar los campos directo:
    for item in pedido['detalle']:
        item['nombre'] = f"({item['codigo_item']}) {item['descripcion']}"
        item['unidad_medida'] = item['unidad_medida']
        # Si tu consulta ya trae 'impuesto_descripcion' o 'impuesto', usa el que corresponda:
        item['impuesto'] = item.get('impuesto_descripcion', '-')

    # Preparar datos para plantilla
    fecha_generacion = datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    total = sum([item['cantidad'] for item in pedido['detalle']])

    # Ruta al template
    template_dir = os.path.join(os.path.dirname(__file__), 'templates')
    env = Environment(loader=FileSystemLoader(template_dir), autoescape=True)
    template = env.get_template('pedido-compra.html')

    # Renderizar HTML con datos
    html_renderizado = template.render(
        pedido=pedido,
        fecha_generacion=fecha_generacion,
        total=total,
        to_human_date=to_human_date
    )

    # Generar PDF
    pdf_bytes = BytesIO()
    HTML(string=html_renderizado).write_pdf(pdf_bytes)
    pdf_bytes.seek(0)

    return pdf_bytes


  
def generar_pdf_orden_comprar(id_orden_compra):
        """
        Prepara los datos y genera el PDF para una Orden de Compra.
        """
        # 1. Obtener los datos desde el DAO
        orden_compra_dao = OrdenDeCompraDAO()
        datos_oc_pdf = orden_compra_dao.get_orden_compra_by_id_pdf(id_orden_compra)
        
        # Validar que la orden de compra exista
        if not datos_oc_pdf:
            raise ValueError(f"Orden de compra con ID {id_orden_compra} no encontrada.")
         # Preparar datos para plantilla
        fecha_generacion = datetime.now().strftime('%d/%m/%Y %H:%M:%S')

        template_dir = os.path.join(os.path.dirname(__file__), 'templates')
        env = Environment(loader=FileSystemLoader(template_dir), autoescape=True)
        template = env.get_template('orden-compra-pdf.html')

        # Renderizar HTML con datos
        html_renderizado = template.render(
            oc=datos_oc_pdf,
            fecha_generacion=fecha_generacion,
            to_human_date=to_human_date
        )

        # Generar PDF
        pdf_bytes = BytesIO()
        HTML(string=html_renderizado).write_pdf(pdf_bytes)
        pdf_bytes.seek(0)

        return pdf_bytes




