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
                    'fecha_alta': item[15],
                    'requiere_lote': 'SI' if item[17] is True else 'NO'    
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
        lista_estados_sin_filtro = estadoDao.getEstado()
        lista_estados = [ item for item in lista_estados_sin_filtro if item[1].lower() in ['activo', 'inactivo']]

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

         # Filtrar solo las unidades que pueden ser destino (kg y unid)
        unidades_destino_permitidas = ['kg', 'unid']
        dicc_unidades_destino = []
        id_kg = None
        id_unid = None
        for u in dicc_unidades_medida:
            if u['abreviatura'].lower() in unidades_destino_permitidas:
                dicc_unidades_destino.append(u)
            if u['abreviatura'].lower() == 'kg':
                id_kg = u['id_unidad_medida']
            elif u['abreviatura'].lower() == 'unid':
                id_unid = u['id_unidad_medida']
    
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
            dicc_estados=dicc_estados,
              conversiones=[],                           # ← AGREGAR
            dicc_unidades_destino=dicc_unidades_destino,  # ← AGREGAR
            id_kg=id_kg,                              # ← AGREGAR
            id_unid=id_unid  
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
            dicc_estados=[],
            conversiones=[],   # <--- NUEVO
            dicc_unidades_destino=dicc_unidades_destino,  # <--- AGREGAR
            id_kg=id_kg,                              # <--- AGREGAR
            id_unid=id_unid  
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
        lista_estados_sin_filtro         = estadoDao.getEstado()
        lista_estados = [ item for item in lista_estados_sin_filtro if item[1].lower() in ['activo', 'inactivo']]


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

         # Unidades permitidas para destino (por ejemplo, kg y unidad)
        unidades_destino_permitidas = ['kg', 'unid']  # puedes ajustar los nombres según tu BD
        dicc_unidades_destino = []
        for u in dicc_unidades_medida:
            if u['abreviatura'].lower() in unidades_destino_permitidas:
                dicc_unidades_destino.append(u)
                    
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
        sel_stock_minimo  = int(form.get('sel_stock_minimo', 0))
        sel_stock_maximo  = int(form.get('sel_stock_maximo', 0))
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
                dicc_unidades_destino = dicc_unidades_destino,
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
                dicc_unidades_destino =  dicc_unidades_destino,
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
             codigo_item_nuevo = resultado['codigo_item']
             origenes = request.form.getlist('conversion_origen[]')
             destinos = request.form.getlist('conversion_destino[]')
             factores = request.form.getlist('conversion_factor[]')
             obs = request.form.getlist('conversion_obs[]')
             conversiones = []
             for i in range(len(origenes)):
                if origenes[i] and destinos[i] and factores[i]:
                    conversiones.append({
                        'unidad_origen_id': int(origenes[i]),
                        'unidad_destino_id': int(destinos[i]),
                        'factor': float(factores[i]),
                        'observacion': obs[i] if i < len(obs) else ''
                    })
             item_dao = ItemDao()
             item_dao.guardarConversiones(codigo_item_nuevo, conversiones)
    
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
                dicc_unidades_destino= dicc_unidades_destino,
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
        dicc_estados=dicc_estados,
        dicc_unidades_destino= dicc_unidades_destino,
    )


@items_insu_pro_pt.route('/get-editar-items/<codigo_item>')
def get_editar_items(codigo_item):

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
    dicc_items = []

    try:
        lista_categorias = categoriaDao.getCategorias()
        lista_tipo_insumos = tipoInsumoDao.getTipoInsumos()
        lista_unidades_medida = unidadMedidaDao.getUnidadesMedida()
        lista_marcas = marcaDao.getMarcas()
        lista_impuestos = impuestoDao.getImpuestos()
        lista_estados_sin_filtro = estadoDao.getEstado()
        lista_estados = [item for item in lista_estados_sin_filtro if item[1].lower() in ['activo', 'inactivo']]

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

        # 🔥 Construir dicc_unidades_destino (solo kg y unid) y obtener id_kg, id_unid
        unidades_destino_permitidas = ['kg', 'unid']
        dicc_unidades_destino = []
        id_kg = None
        id_unid = None
        for u in dicc_unidades_medida:
            if u['abreviatura'].lower() in unidades_destino_permitidas:
                dicc_unidades_destino.append(u)
            if u['abreviatura'].lower() == 'kg':
                id_kg = u['id_unidad_medida']
            elif u['abreviatura'].lower() == 'unid':
                id_unid = u['id_unidad_medida']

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

        lista_item = ItemDao().getItemsById(codigo_item)
        print(lista_item)
        if lista_item:
            for item in lista_item:
                dicc_items.append({
                    'codigo_item': item[0],
                    'descripcion': item[1],
                    'costo': item[2],
                    'codigo_de_barras': item[3],
                    'stock_minimo': item[4],
                    'stock_maximo': item[5],
                    'fecha_vecimiento': item[6],
                    'id_tipo_insumo': item[7],
                    'tipo_insumo': item[8],
                    'id_unidad_medida': item[9],
                    'unidad_medida': item[10],
                    'id_impuesto': item[11],
                    'impuesto': item[12],
                    'impuesto_porcentaje': item[13],
                    'id_categoria': item[14],
                    'categoria': item[15],
                    'id_marca': item[16],
                    'marca': item[17],
                    'id_estado': item[18],
                    'estado': item[19],
                    'observaciones': item[20],
                    'fecha_alta': item[21],
                    'requiere_lote': item[22],
                    'requiere_lote_letra': 'SI' if item[22] is True else 'NO'    

                        })
            item_data_items = dicc_items[0] if dicc_items else None

            item_dao_temp = ItemDao()
            conversiones_db = item_dao_temp.getConversionesPorItem(codigo_item)
            lista_conversiones = []
            for conv in conversiones_db:
                lista_conversiones.append({
                    'id_conversion': conv[0],
                    'id_unidad_origen': conv[1],
                    'unidad_origen': conv[2],
                    'id_unidad_destino': conv[3],
                    'unidad_destino': conv[4],
                    'factor': float(conv[5]),
                    'observacion': conv[6] or ''
                })
        else:
            item_data_items = None
            lista_conversiones = []

        return render_template(
            'editar-items.html',
            segment=segment,
            dicc_categorias=dicc_categorias,
            dicc_tipo_insumos=dicc_tipo_insumos,
            dicc_unidades_medida=dicc_unidades_medida,
            dicc_marcas=dicc_marcas,
            dicc_impuestos=dicc_impuestos,
            dicc_estados=dicc_estados,
            item_data=item_data_items,
            conversiones=lista_conversiones,
            dicc_unidades_destino=dicc_unidades_destino,
            id_kg=id_kg,
            id_unid=id_unid
        )

    except Exception as e:
        flash(f'Error cargando opciones: {e}', 'danger')
        return render_template(
            'editar-items.html',
            segment=segment,
            dicc_categorias=[],
            dicc_tipo_insumos=[],
            dicc_unidades_medida=[],
            dicc_marcas=[],
            dicc_impuestos=[],
            dicc_estados=[],
            item_data={},
            conversiones=[],
            dicc_unidades_destino=[],
            id_kg=None,
            id_unid=None
        )

@items_insu_pro_pt.route('/editar-item',  methods=['POST'])
def editar_item():
    categoriaDao     = CategoriaDao()
    tipoInsumoDao    = TipoInsumoDao()
    unidadMedidaDao  = UnidadMedidaDao()
    marcaDao         = MarcaDao()
    impuestoDao      = ImpuestoDao()
    estadoDao        = EstadoDao()
    segment = get_segment(request)


    dicc_categorias      = []
    dicc_tipo_insumos    = []
    dicc_unidades_medida = []
    unidades_destino_permitidas = ['kg', 'unid']
    dicc_unidades_destino = []
    id_kg = None
    id_unid = None
    dicc_marcas          = []
    dicc_impuestos       = []
    dicc_estados         = []
 

    form = request.form.to_dict()

      # Arma item_data igual que lo necesitas en el template
    item_data = {
        'codigo_item': form.get('codigo_item'),
        'descripcion': form.get('sel_descripcion'),
        'codigo_de_barras': form.get('sel_codigo_de_barras'),
        'requiere_lote': bool(request.form.get('sel_requiere_lote')),        
        'stock_minimo': form.get('sel_stock_minimo', 0),
        'stock_maximo': form.get('sel_stock_maximo', 0),
        'id_tipo_insumo': int(form.get('sel_id_tipo_insumo', 0)) if form.get('sel_id_tipo_insumo') else None,
        'id_unidad_medida': int(form.get('sel_id_unidad_medida', 0)) if form.get('sel_id_unidad_medida') else None,
        'id_impuesto': int(form.get('sel_id_impuesto', 0)) if form.get('sel_id_impuesto') else None,
        'id_categoria': int(form.get('sel_id_categoria', 0)) if form.get('sel_id_categoria') else None,
        'id_marca': int(form.get('sel_id_marca', 0)) if form.get('sel_id_marca') else None,
        'id_estado': int(form.get('sel_id_estado', 0)) if form.get('sel_id_estado') else None,
        'observaciones': form.get('sel_observaciones', '')
    }
    try:
        lista_categorias      = categoriaDao.getCategorias()
        lista_tipo_insumos    = tipoInsumoDao.getTipoInsumos()
        lista_unidades_medida = unidadMedidaDao.getUnidadesMedida()
        lista_marcas          = marcaDao.getMarcas()
        lista_impuestos       = impuestoDao.getImpuestos()
        lista_estados_sin_filtro         = estadoDao.getEstado()
        lista_estados = [ item for item in lista_estados_sin_filtro if item[1].lower() in ['activo', 'inactivo']]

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

        for u in dicc_unidades_medida:
            if u['abreviatura'].lower() in unidades_destino_permitidas:
                dicc_unidades_destino.append(u)

            if u['abreviatura'].lower() == 'kg':
                id_kg = u['id_unidad_medida']
            elif u['abreviatura'].lower() == 'unid':
                id_unid = u['id_unidad_medida']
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

            # Validaciones
        if not all([item_data['descripcion'], item_data['id_categoria'], item_data['id_tipo_insumo'],
                    item_data['id_unidad_medida'], item_data['id_marca'], item_data['id_impuesto'],
                    item_data['id_estado']]):
            flash('Todos los campos son obligatorios.', 'danger')
            return render_template(
                'editar-items.html',
                segment=segment,
                dicc_categorias=dicc_categorias,
                dicc_tipo_insumos=dicc_tipo_insumos,
                dicc_unidades_medida=dicc_unidades_medida,
                dicc_marcas=dicc_marcas,
                dicc_impuestos=dicc_impuestos,
                dicc_estados=dicc_estados,
                item_data=item_data,
                dicc_unidades_destino=dicc_unidades_destino,
                id_kg=id_kg,
                id_unid=id_unid,
            )
        
        if int(item_data['stock_minimo']) >= int(item_data['stock_maximo']):
                flash('El stock mínimo debe ser menor que el stock máximo.', 'danger')
                return render_template(
                    'editar-items.html',
                    segment=segment,
                    dicc_categorias=dicc_categorias,
                    dicc_tipo_insumos=dicc_tipo_insumos,
                    dicc_unidades_medida=dicc_unidades_medida,
                    dicc_marcas=dicc_marcas,
                    dicc_impuestos=dicc_impuestos,
                    dicc_estados=dicc_estados,
                    item_data=item_data,
                    dicc_unidades_destino=dicc_unidades_destino,
                    id_kg=id_kg,
                    id_unid=id_unid
                )

        

        resultado = ItemDao().updateItem(
            item_data['codigo_item'],
            item_data['descripcion'],
            item_data['codigo_de_barras'],
            item_data['requiere_lote'],
            item_data['stock_minimo'],
            item_data['stock_maximo'],
            item_data['id_tipo_insumo'],
            item_data['id_unidad_medida'],
            item_data['id_impuesto'],
            item_data['id_categoria'],
            item_data['id_marca'],
            item_data['id_estado'],
            item_data['observaciones']
        )
        if resultado.get('status') == 'ok':
             # Guardar conversiones
            origenes = request.form.getlist('conversion_origen[]')
            destinos = request.form.getlist('conversion_destino[]')
            factores = request.form.getlist('conversion_factor[]')
            obs = request.form.getlist('conversion_obs[]')
            conversiones = []
            for i in range(len(origenes)):
                if origenes[i] and destinos[i] and factores[i]:
                    conversiones.append({
                        'unidad_origen_id': int(origenes[i]),
                        'unidad_destino_id': int(destinos[i]),
                        'factor': float(factores[i]),
                        'observacion': obs[i] if i < len(obs) else ''
                    })
            item_dao = ItemDao()
            item_dao.guardarConversiones(item_data['codigo_item'], conversiones)
    
            flash("Ítem actualizado correctamente.", 'success')
            return redirect(url_for('items_insu_pro_pt.index_compra_items'))
        else:
            flash(resultado.get('message', 'Error al actualizar el item.'), 'danger')
    except Exception as e:
        flash(f"Error: {e}", 'danger')

    # Si falla la actualización, vuelve con los datos del form
    return render_template(
        'editar-items.html',
        segment=segment,
        dicc_categorias=dicc_categorias,
        dicc_tipo_insumos=dicc_tipo_insumos,
        dicc_unidades_medida=dicc_unidades_medida,
        dicc_marcas=dicc_marcas,
        dicc_impuestos=dicc_impuestos,
        dicc_estados=dicc_estados,
        item_data=item_data,
        dicc_unidades_destino=dicc_unidades_destino,
        id_kg=id_kg,
        id_unid=id_unid
    )


@items_insu_pro_pt.route('/anular-items',  methods=['POST'])
def anular_items():
    codigo = request.form.get('codigo')
    print(f"codigo a anula {codigo}")
    itemDaoDelete = ItemDao()
    estadoDao = EstadoDao()
    id_inactivo = next(
    (row[0]                       # ← devuelve el id
        for row in estadoDao.getEstado()
        if row[1].lower() == 'inactivo'),   # ← filtra descripción = 'inactivo'
        None                               # ← valor por defecto si no existe
    )


    if not codigo:
        flash(f'No se recibio el codigo   del item', 'error')
        return redirect(url_for('items_insu_pro_pt.index_compra_items'))
    
    try:
        resultado = itemDaoDelete.AnularItem(codigo, id_inactivo)

        if resultado.get('status') == 'ok':
            flash(f'Ítem {resultado["codigo_item"]} anulado correctamente.',
                  'success')
        elif resultado.get('status') == 'error':
            flash(f'Error: {resultado["message"]}', 'danger')
        else:  # 'not_found' u otro
            flash(f'No se encontró el ítem {codigo}.', 'warning')

    except Exception as e:
        flash(f"Error: {e}", 'danger')

    return redirect(url_for('items_insu_pro_pt.index_compra_items'))


