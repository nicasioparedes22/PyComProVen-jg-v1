from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_sistema.FuncionarioDao import FuncionarioDao
from app.dao.ref_sistema.GerenciaDao import GerenciaDao
from app.dao.ref_sistema.DepartamentoDao import DepartamentoDao
from app.dao.ref_sistema.CargoDao import CargoDao
from app.dao.ref_sistema.PersonaDao import PersonaDao
from app.dao.ref_sistema.SucursalDao import SucursalDao
from app.dao.compras.PedidosInternosDAO import PedidosInternosDAO


pedidointmod = Blueprint('pedidointmod', __name__, template_folder='templates')

@pedidointmod.route('index-pedidos-interno')
def index_pedidos_interno():
    segment = get_segment(request)
    dicc_pedido_interno = []
    pedidoInterno = PedidosInternosDAO()
    try:

        lista_pedido = pedidoInterno.getPedidoInternos()
        if lista_pedido:
            for item in lista_pedido:
                dicc_pedido_interno.append({
                    'id_solicitud': item[0],
                    'nro_solicitud': item[1]
                })
        return render_template('index-pedidos-interno.html',
                           segment = segment,
                           dicc_pedido_interno = dicc_pedido_interno
                           )
    except Exception as e:
        flash(f'Error en la ruta de inde_pedido_interno: {str(e)}', 'error')
        return render_template('index-pedidos-interno.html',
                           segment = segment,
                           dicc_pedido_interno = []
                           )
