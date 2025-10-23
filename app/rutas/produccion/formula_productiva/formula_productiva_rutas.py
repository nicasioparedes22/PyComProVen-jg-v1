from flask import Blueprint, render_template, request, jsonify, session
from app.dao.produccion.formula_productiva_dao import FormulaProductivaDao
from app.dao.ref_sistema.EstadoDao import EstadoDao
from app.dao.ref_sistema.EstablecimeintoDao import EstablecimientoDao
from app.dao.ref_compras.ItemDao import ItemDao
from app.dao.ref_produccion.versiones_dao import VersionesDao
from app.dao.ref_compras.TipoInsumoDao import TipoInsumoDao
from app.dao.ref_compras.UnidadMedidaDao import UnidadMedidaDao
from app.rutas.referencial.sistema.complementos.fechas import fecha_hora_actual_gmt
from app.router import get_segment

# ----------------------------------------------------------------------
# DEFINICIÓN DEL BLUEPRINT
# ----------------------------------------------------------------------
formula_productiva_rutas = Blueprint('formula_productiva_rutas', __name__, template_folder='templates')


# ----------------------------------------------------------------------
# VISTA PRINCIPAL
# ----------------------------------------------------------------------
@formula_productiva_rutas.route('index-formula-productiva')
def index_formula_productiva():
    """
    Renderiza la vista principal de gestión de Fórmulas Productivas
    """
    segmento = get_segment(request)
    page_title = "Gestión de Fórmulas Productivas"
    username_logeado = session.get('username')

    ##variables 
    dicc_establecimiento = []

    # Instancias DAO referenciales
    estadoDao = EstadoDao()
    estableDao = EstablecimientoDao()
    itemDao = ItemDao()
    versionDao = VersionesDao()
    tipoInsumoDao = TipoInsumoDao()
    unidadMedidaDao = UnidadMedidaDao()
    #variable dicc_tipo_insumo


    # Obtener datos base
    estados = estadoDao.getEstado()
    establecimientos = estableDao.getEstablecimiento()
    productos = itemDao.getItemsPtProduccion()       # productos finales
    materia_prima  = itemDao.getItemsMateriaPrimaPt() # materia prima
    versiones = versionDao.getVersionesFormula()     # versiones activas
    unidades = unidadMedidaDao.getUnidadesMedidaConversion()  # kg, lt, unid, etc.
    fecha_actual, _ = fecha_hora_actual_gmt(-3)
    #pasar a diccionario el establecimiento 
    if establecimientos:
        for item in establecimientos:
            dicc_establecimiento.append({
                'id_establecimiento': item[0],
                'nombre_establecimiento': item[1],
                'ciudad': item[2],
                'direccion': item[3],
                'telefono': item[4],
                'correo': item[5],
                'activo': item[6]
            })



    return render_template(
        'index-formula-productiva.html',
        segment=segmento,
        page_title=page_title,
        username_logeado=username_logeado,
        estados=estados,
        establecimientos=dicc_establecimiento,
        productos=productos,
        materia_prima=materia_prima,
        versiones=versiones,
        unidades=unidades,
        fecha_actual=fecha_actual
    )



@formula_productiva_rutas.route('guardar-formula-productiva', methods=['POST'])
def guardar_formula_productiva():
    """
    Inserta o actualiza una fórmula productiva
    """
    try:
        datos = request.get_json()
        accion = datos.get('accion')
        id_usuario = session.get('id_usuario', 0)
        username = session.get('username', '')

        dao = FormulaProductivaDao()

        # Validación básica
        campos_obligatorios = ['nombre_formula', 'id_producto_final', 'id_version', 'establecimiento_id', 'fecha_formula', 'detalle']
        for campo in campos_obligatorios:
            if not datos.get(campo):
                return jsonify({'success': False, 'message': f'Falta completar el campo {campo}'})

        datos['usuario_creador_id'] = id_usuario
        datos['username_creador'] = username

        if accion == 'guardar':
            resultado = dao.registrar_formula_productiva(datos)
        elif accion == 'actualizar':
            resultado = dao.actualizar_formula_productiva(datos)
        else:
            return jsonify({'success': False, 'message': 'Acción no reconocida'})

        return jsonify(resultado)

    except Exception as e:
        print(f"Error en guardar_formula_productiva: {str(e)}")
        return jsonify({'success': False, 'message': str(e)})


@formula_productiva_rutas.route('listar-formula-productiva', methods=['GET'])
def listar_formula_productiva():
    """
    Lista las fórmulas productivas registradas con filtros
    """
    try:
        establecimiento_id = request.args.get('establecimiento_id')
        nombre = request.args.get('nombre')
        producto = request.args.get('producto')
        version = request.args.get('version')
        estado = request.args.get('estado')

        dao = FormulaProductivaDao()
        resultado = dao.listar_formulas(establecimiento_id, nombre, producto, version, estado)

        return jsonify(resultado)

    except Exception as e:
        print(f"Error en listar_formula_productiva: {str(e)}")
        return jsonify({'success': False, 'message': str(e)})



@formula_productiva_rutas.route('obtener-formula-productiva/<int:id_formula>', methods=['GET'])
def obtener_formula_productiva(id_formula):
    """
    Obtiene la cabecera y el detalle de una fórmula específica
    """
    try:
        dao = FormulaProductivaDao()
        resultado = dao.obtener_formula_completa(id_formula)
        return jsonify(resultado),200
    except Exception as e:
        print(f"Error en obtener_formula_productiva: {str(e)}")
        return jsonify({'success': False, 'message': str(e)})


@formula_productiva_rutas.route('anular-formula-productiva', methods=['POST'])
def anular_formula_productiva():
    """
    Cambia el estado de una fórmula a ANULADA
    """
    try:
        datos = request.get_json()
        id_formula = datos.get('id_formula')

        if not id_formula:
            return jsonify({'success': False, 'message': 'Falta el ID de la fórmula'})

        dao = FormulaProductivaDao()
        resultado = dao.anular_formula(id_formula)
        return jsonify(resultado)

    except Exception as e:
        print(f"Error en anular_formula_productiva: {str(e)}")
        return jsonify({'success': False, 'message': str(e)})


## crear api par abtener producto tipo_insumo_por_idpro: "{{ url_for('formula_productiva_rutas.obtener_tipo_insumo_por_id', id_producto=0) }}".replace('/0', ''),

@formula_productiva_rutas.route('obtener-tipo-insumo-por-id/<int:id_producto>', methods=['GET'])
def obtener_tipo_insumo_por_id(id_producto):
    try:
        dao = FormulaProductivaDao()
        tipo_insumo = dao.getTipoInsumosPorIdProducto(id_producto)
        return jsonify(tipo_insumo),200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    
    

