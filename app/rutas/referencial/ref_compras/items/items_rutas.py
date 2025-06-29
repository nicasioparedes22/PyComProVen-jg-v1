from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_compras.ItemDao import ItemDao
from app.dao.ref_compras.CategoriaDao import CategoriaDao
from app.dao.ref_compras.TipoInsumoDao import TipoInsumoDao
from app.dao.ref_compras.UnidadMedidaDao import UnidadMedidaDao
from app.dao.ref_compras.MarcaDao import MarcaDao
from app.dao.ref_compras.ImpuestoDao import ImpuestoDao
from app.dao.ref_sistema.EstadoDao import EstadoDao


items_insu_pro_pt = Blueprint('items_insu_pro_pt', __name__, template_folder='templates')
@items_insu_pro_pt.route('/index-compra-items')
def index_compra_items():
    segment = get_segment(request)
    itemDao = ItemDao()
    diccionario_item = []
    try:
        lista_items = itemDao.getItems()
        if lista_items:
            for item in lista_items:
                diccionario_item.append({
                    'codigo_item': item[0],
                    'descripcion': item[1],
                    'costo': item[2],
                    'codigo_de_barras': item[3],
                    'stock_minimo': item[4],
                    'stock_maximo': item[5],
                    'fecha_vecimiento': item[6],
                    'tipo_insumo': item[7],
                    'unidad_medida': item[8],
                    'impuesto_descripcion': item[9],
                    'impuesto_porcentaje': item[10],
                    'categoria': item[11],
                    'marca': item[12],
                    'estado': item[13],
                    'observaciones': item[14],
                    'fecha_alta': item[15]
                    })
        return render_template(
            'index-compra-items.html',
            segment=segment,
            diccionario_items = diccionario_item
        )
    except Exception as e:
        flash(f'Error al cargar los items: {str(e)}', 'error')
        return render_template(
            'index-compra-items.html',
            segment=segment,
            diccionario_items=[]
        )
    
@items_insu_pro_pt.route('/alta-items')
def alta_items():
    segment = get_segment(request)
    categoriaDao = CategoriaDao()
    tipoInsumoDao = TipoInsumoDao()
    unidadMedidaDao = UnidadMedidaDao()
    marcaDao = MarcaDao()
    impuestoDao = ImpuestoDao()
    estadoDao = EstadoDao()
    dicc_categorias = []
    dicc_tipo_insumos = []
    dicc_unidades_medida = []   
    dicc_marcas = []
    dicc_impuestos = []
    dicc_estados = []
    try:
        lista_categorias = categoriaDao.getCategorias()
        lista_tipo_insumos = tipoInsumoDao.getTipoInsumos()
        lista_unidades_medida = unidadMedidaDao.getUnidadesMedida()
        lista_marcas = marcaDao.getMarcas()
        lista_impuestos = impuestoDao.getImpuestos()
        lista_estados = estadoDao.getEstado()
        if lista_categorias:
            for item in lista_categorias:
                dicc_categorias.append({
                    'id_categoria': item[0],
                    'categoria': item[1],
                    'abreviatura': item[2]
                })
        if lista_tipo_insumos:
            for item in lista_tipo_insumos:
                dicc_tipo_insumos.append({
                    'id_tipo_insumo': item[0],
                    'tipo_insumo': item[1],
                    'descrip_corta': item[2]
                })
        if lista_unidades_medida:
            for item in lista_unidades_medida:
                dicc_unidades_medida.append({
                    'id_unidad_medida': item[0],
                    'unidad_medida': item[1],
                    'abreviatura': item[2]
                })
        if lista_marcas:
            for item in lista_marcas:
                dicc_marcas.append({
                    'id_marca': item[0],
                    'marca': item[1]
                })
        if lista_impuestos:
            for item in lista_impuestos:
                dicc_impuestos.append({
                    'id_impuesto': item[0],
                    'impuesto': item[1],
                    'porcentaje': item[2],
                    'factor_aplicacion': item[3]
                })
        if lista_estados:
            for item in lista_estados:
                dicc_estados.append({
                    'id_estado': item[0],
                    'estado': item[1]
                })

        return render_template(
            'alta-items.html',
            segment=segment,
            dicc_categorias=dicc_categorias,
            dicc_tipo_insumos=dicc_tipo_insumos,
            dicc_unidades_medida=dicc_unidades_medida,
            dicc_marcas=dicc_marcas,
            dicc_impuestos=dicc_impuestos,
            dicc_estados=dicc_estados
        )
    except Exception as e:
        flash(f'Error al cargar el formulario de alta de item: {str(e)}', 'error')
        return render_template(
            'alta-items.html',
            segment=segment,
            dicc_categorias=[],
            dicc_tipo_insumos=[],
            dicc_unidades_medida=[],
            dicc_marcas=[],
            dicc_impuestos=[],
            dicc_estados=[]
        )
    
@items_insu_pro_pt.route('/agregar-item', methods=['POST'])
def agregar_item():
        # —————————————————————
    # 1) Cargar segment y DAOs
    # —————————————————————
    segment = get_segment(request)
    categoriaDao     = CategoriaDao()
    tipoInsumoDao    = TipoInsumoDao()
    unidadMedidaDao  = UnidadMedidaDao()
    marcaDao         = MarcaDao()
    impuestoDao      = ImpuestoDao()
    estadoDao        = EstadoDao()

    # —————————————————————
    # 2) Construir tus dicc_... usando tu snippet
    # —————————————————————
    dicc_categorias      = []
    dicc_tipo_insumos    = []
    dicc_unidades_medida = []
    dicc_marcas          = []
    dicc_impuestos       = []
    dicc_estados         = []
    try:
        lista_categorias      = categoriaDao.getCategorias()
        lista_tipo_insumos    = tipoInsumoDao.getTipoInsumos()
        lista_unidades_medida = unidadMedidaDao.getUnidadesMedida()
        lista_marcas          = marcaDao.getMarcas()
        lista_impuestos       = impuestoDao.getImpuestos()
        lista_estados         = estadoDao.getEstado()

        if lista_categorias:
            for item in lista_categorias:
                dicc_categorias.append({
                    'id_categoria': item[0],
                    'categoria':    item[1],
                    'abreviatura':  item[2]
                })
        if lista_tipo_insumos:
            for item in lista_tipo_insumos:
                dicc_tipo_insumos.append({
                    'id_tipo_insumo': item[0],
                    'tipo_insumo':    item[1],
                    'descrip_corta':  item[2]
                })
        if lista_unidades_medida:
            for item in lista_unidades_medida:
                dicc_unidades_medida.append({
                    'id_unidad_medida': item[0],
                    'unidad_medida':     item[1],
                    'abreviatura':       item[2]
                })
        if lista_marcas:
            for item in lista_marcas:
                dicc_marcas.append({
                    'id_marca': item[0],
                    'marca':    item[1]
                })
        if lista_impuestos:
            for item in lista_impuestos:
                dicc_impuestos.append({
                    'id_impuesto':         item[0],
                    'impuesto':            item[1],
                    'porcentaje':          item[2],
                    'factor_aplicacion':   item[3]
                })
        if lista_estados:
            for item in lista_estados:
                dicc_estados.append({
                    'id_estado': item[0],
                    'estado':    item[1]
                })
    except Exception as e:
        flash(f'Error cargando opciones: {e}', 'danger')

    # Si es POST, procesamos el envío
    if request.method == 'POST':
        form = request.form.to_dict()

        # Extraer valores
        codigo_de_barra   = form.get('sel_codigo_de_barras', '')
        descripcion       = form.get('sel_descripcion') or None
        categoria_id      = form.get('sel_id_categoria')
        tipo_insumo_id    = form.get('sel_id_tipo_insumo')
        unidad_medida_id  = form.get('sel_id_unidad_medida')
        marca_id          = form.get('sel_id_marca')
        imp_id            = form.get('sel_id_impuesto')
        estado_id         = form.get('sel_id_estado')
        sel_observaciones = form.get('sel_observaciones', '')
        sel_stock_minimo  = form.get('sel_stock_minimo', 0)
        sel_stock_maximo  = form.get('sel_stock_maximo', 0)
        costo             = 0
        fecha_vecimiento  = form.get('sel_fecha_vecimiento', None)

        if sel_stock_minimo >= sel_stock_maximo:
            flash('El stock mínimo debe ser menor que el stock máximo.', 'danger')
            return render_template(
                'alta-items.html',
                segment=segment,
                dicc_categorias=dicc_categorias,
                dicc_tipo_insumos=dicc_tipo_insumos,
                dicc_unidades_medida=dicc_unidades_medida,
                dicc_marcas=dicc_marcas,
                dicc_impuestos=dicc_impuestos,
                dicc_estados=dicc_estados,
                **form
            )

        # 3) Validación de obligatorios
        if not all([
            descripcion,
            categoria_id,
            tipo_insumo_id,
            unidad_medida_id,
            marca_id,
            imp_id,
            estado_id,
            fecha_vecimiento
        ]):
            flash('Todos los campos son obligatorios.', 'danger')
            return render_template(
                'alta-items.html',
                segment=segment,
                dicc_categorias=dicc_categorias,
                dicc_tipo_insumos=dicc_tipo_insumos,
                dicc_unidades_medida=dicc_unidades_medida,
                dicc_marcas=dicc_marcas,
                dicc_impuestos=dicc_impuestos,
                dicc_estados=dicc_estados,
                **form
            )

        # 4) Intentar inserción
        resultado = ItemDao().agregarItem(
            codigo_de_barra, descripcion, costo,
            sel_stock_minimo, sel_stock_maximo,
            fecha_vecimiento, tipo_insumo_id,
            unidad_medida_id, imp_id, categoria_id,
            marca_id, estado_id, sel_observaciones
        )

        # 5) Resultado del DAO
        if resultado.get('status') == 'ok':
            flash(f"Item agregado correctamente. ID: {resultado['codigo_item']}", 'success')
            return redirect(url_for('items_insu_pro_pt.index_compra_items'))
        else:
            flash(resultado.get('message', 'Error al agregar el item.'), 'danger')
            return render_template(
                'alta-items.html',
                segment=segment,
                dicc_categorias=dicc_categorias,
                dicc_tipo_insumos=dicc_tipo_insumos,
                dicc_unidades_medida=dicc_unidades_medida,
                dicc_marcas=dicc_marcas,
                dicc_impuestos=dicc_impuestos,
                dicc_estados=dicc_estados,
                **form
            )

    # Si es GET, mostramos el formulario vacío (solo con las listas)
    return render_template(
        'alta-items.html',
        segment=segment,
        dicc_categorias=dicc_categorias,
        dicc_tipo_insumos=dicc_tipo_insumos,
        dicc_unidades_medida=dicc_unidades_medida,
        dicc_marcas=dicc_marcas,
        dicc_impuestos=dicc_impuestos,
        dicc_estados=dicc_estados
    )
