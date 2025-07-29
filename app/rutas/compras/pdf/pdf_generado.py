from weasyprint import HTML
from datetime import datetime
from io import BytesIO
import os
from jinja2 import Environment, FileSystemLoader
from app.dao.compras.pedido_proveedor_dao import PedidoProveedorDAO
from app.dao.ref_compras.ItemDao import ItemDao
from app.rutas.referencial.sistema.complementos.fechas import to_human_date


def generar_pdf_pedido(id_pedido):
    # DAO para datos
    pedido_proveedor_dao = PedidoProveedorDAO()
    insumo_dao = ItemDao()

    pedido = pedido_proveedor_dao.get_pedido_proveedor_completo_by_id(id_pedido)

    columnas = [
        'codigo_item', 'descripcion', 'costo', 'codigo_de_barras',
        'stock_minimo', 'stock_maximo', 'fecha_vecimiento',
        'id_tipo_insumo', 'tipo_insumo', 'id_unidad_medida',
        'unidad_medida', 'id_impuesto', 'impuesto', 'porcentaje',
        'id_categoria', 'categoria', 'id_marca', 'marca',
        'id_estado', 'estado', 'observaciones', 'fecha_alta'
    ]

    # Procesar detalle
    for item in pedido['detalle']:
        resultado = insumo_dao.getItemsById(item['id_insumo'])
        if resultado and len(resultado) > 0:
            fila_dict = dict(zip(columnas, resultado[0]))
            item['nombre'] = f"({fila_dict['codigo_item']}) {fila_dict['descripcion']}"
            item['unidad'] = fila_dict['unidad_medida']
        else:
            item['nombre'] = 'Desconocido'
            item['unidad'] = '-'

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
