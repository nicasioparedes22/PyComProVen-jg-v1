from flask import Blueprint,session, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_sistema.EstadoDao import EstadoDao
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date
from app.rutas.referencial.sistema.complementos.complementos import comple_to_option
from app.dao.compras.presupuesto_proveedor_dao import PresupuestoProveedorDAO

presupuesto_proveedor_blueprint = Blueprint('presupuesto_proveedor', __name__, template_folder='templates')

@presupuesto_proveedor_blueprint.route('index-presupuesto-proveedor')
def index_presupuesto_proveedor():
    segment = get_segment(request)
    dicc_estados = []
    modo = "alta_pedido_proveedor"
    estadoDao = EstadoDao()
    try:
        lista_estados_sin_filtro = estadoDao.getEstado()
        lista_estados = [ item for item in lista_estados_sin_filtro if item[1].lower() in ['creado','generado','anular','aprobado'] ]
        if lista_estados:
               for item in lista_estados:
                   dicc_estados.append({
                        'id_estado': item[0],
                        'estado': item[1]
                        })

        return render_template('index-presupuesto-proveedor.html',
                                segment = segment,
                                estados = dicc_estados,
                                modo = modo,
                                )
    except Exception as e:
        flash(f"Error al cargar la página: {str(e)}", "danger")
        return render_template('index-presupuesto-proveedor.html',
                           segment = segment,
                           estados = dicc_estados,
                           modo = modo,
                        )