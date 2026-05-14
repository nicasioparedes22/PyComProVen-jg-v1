# -*- encoding: utf-8 -*-
"""
Copyright (c) 2019 - present AppSeed.us
"""
from flask import Flask, session, request, redirect, url_for


app = Flask(__name__)
app.secret_key = b'12345'
from app.dao.ref_sistema.PermisosItemDao import PermisosItemDao
from collections import defaultdict

#inicio proncipal
from app.rutas.inicio.inicio_rutas import iniciomod

#importar referenciales sistema
from app.rutas.referencial.sistema.estados.estado_rutas import estadomod
from app.rutas.referencial.sistema.establecimientos.establecimiento_ruta import establemod
from app.rutas.referencial.sistema.paises.pais_ruta import paismod
from app.rutas.referencial.sistema.departamentos_ubicacion.departamento_ubicacion_ruta import deparubimod
from app.rutas.referencial.sistema.ciudades.ciudad_ruta import ciudadmod
from app.rutas.referencial.sistema.personas.persona_ruta import personamod
from app.rutas.referencial.sistema.funcionarios.funcionario_ruta import funcionariomod
from app.rutas.referencial.sistema.roles.roles_rutas import rolesmod
from app.rutas.referencial.sistema.modulos.modulo_rutas import modulosmod
from app.rutas.referencial.sistema.usuarios.usuarios_rutas import usuariosmod
from app.rutas.referencial.sistema.usuario_roles.usuario_rol_rutas import usuario_roles_bp
from app.rutas.referencial.sistema.items_modulo.items_modulo_rutas import itemsmod
from app.rutas.referencial.sistema.permisos_roles.permiso_roles_rutas import permisos_roles_bp
from app.rutas.referencial.sistema.auth.auth_rutas import  auth
from app.rutas.referencial.sistema.sucursales.sucursal_ruta import sucursalmod
from app.rutas.referencial.ref_compras.unidad_medida.unidad_medida_ruta import unidadmod
from app.rutas.referencial.ref_compras.tipo_insumos.tipo_insumos_ruta import tipo_insumo_mod
from app.rutas.referencial.ref_compras.categorias.categoria_rutas import categoria_mod
from app.rutas.referencial.ref_compras.marcas.marcas_ruta import marca_mod
from app.rutas.referencial.ref_compras.impuestos.impuestos_rutas import impuesto_mod
from app.rutas.referencial.ref_compras.items.items_rutas import items_insu_pro_pt
from app.rutas.referencial.sistema.depositos.deposito_ruta import deposito_mod
from app.rutas.referencial.sistema.cargos.cargo_ruta import cargomod
from app.rutas.referencial.sistema.aprobador.matriz_aprobadores_ruta import matriz_aprobadores_mod
from app.rutas.referencial.ref_compras.proveedor.proveedor_ruta import proveedor_mod
#movimiento compras
from app.rutas.compras.pedido_interno.pedidos_interno_rutas import pedidointmod
from app.rutas.compras.pedido_proveedor.pedidos_proveedor_ruta import pedidoprovemod
from app.rutas.compras.presupuesto_proveedor.presupuesto_proveedor_rutas import presupuesto_proveedor_blueprint
from app.rutas.compras.pdf.pdf_compra_rutas import pdfcomprasmod  # Importa la función de generación de PDF
from app.rutas.compras.orden_compra.orden_compra_rutas import orden_compra_blueprint
from app.rutas.compras.fact_compra.factura_compra_rutas import factura_compra_blueprint
from app.rutas.compras.nota_remision.nota_remision_rutas import nota_remision_compra_rutas
from app.rutas.compras.ajuste_stock.ajuste_stock_rutas import ajuste_stock_rutas
from app.rutas.compras.compra_nc.compra_nc_rutas import compra_nc_rutas
from app.rutas.compras.compra_nd.compra_nd_rutas import compra_nd_rutas
from app.rutas.compras.compra_nc_nd.compra_nc_nd_rutas import compra_nc_nd_rutas
from app.rutas.compras.reportes.reportes_rutas import reportes_compras_bp

#referenciales de produccion 
from app.rutas.referencial.ref_produccion.formula_version.versiones_ruta import versiones_mod
from app.rutas.referencial.ref_produccion.maquinas.maquinas_ruta import maquinas_mod
from app.rutas.referencial.ref_produccion.etapas.etapas_ruta import etapasmod
from app.rutas.referencial.ref_produccion.causas_parada.causas_parada_ruta import causas_parada_mod


#movimiento programa produccion 
from app.rutas.produccion.programa_produccion.programa_produccion_rutas import programa_rutas
from app.rutas.produccion.formula_productiva.formula_productiva_rutas import formula_productiva_rutas
from app.rutas.produccion.materia_prima.materia_prima_rutas import materia_prima_rutas
from app.rutas.produccion.orden_produccion.orden_produccion_rutas import orden_produccion_rutas
from app.rutas.produccion.orden_produccion.prod_operaciones_rutas import prod_operaciones_rutas
from app.rutas.produccion.cc_calidad.cc_calidad_rutas import cc_calidad_rutas
from app.rutas.produccion.costo_produccion.costos_produccion_rutas import costos_produccion_rutas
from app.rutas.produccion.reportes.reporte_prod_rutas import reportes_produccion_bp
#referenciales
ref_modulo_sistema = '/referencial/sistema'
ref_compras = '/referencial/ref_compras'
ref_produccion = '/referencial/ref_produccion'

#movimientos
modulo_compras = '/compras' 
modulo_produccion = '/produccion'



#inicio 
app.register_blueprint(iniciomod, url_prefix=f'/')
app.register_blueprint(estadomod, url_prefix=f'{ref_modulo_sistema}')
app.register_blueprint(establemod, url_prefix=f'{ref_modulo_sistema}' )
app.register_blueprint(paismod,url_prefix=f'{ref_modulo_sistema}' )
app.register_blueprint(deparubimod,url_prefix=f'{ref_modulo_sistema}' )
app.register_blueprint(ciudadmod,url_prefix=f'{ref_modulo_sistema}' )
app.register_blueprint(personamod,url_prefix=f'{ref_modulo_sistema}')
app.register_blueprint(funcionariomod,url_prefix=f'{ref_modulo_sistema}')
app.register_blueprint(rolesmod,url_prefix=f'{ref_modulo_sistema}')
app.register_blueprint(modulosmod,url_prefix=f'{ref_modulo_sistema}')
app.register_blueprint(usuariosmod,url_prefix=f'{ref_modulo_sistema}')
app.register_blueprint(usuario_roles_bp, url_prefix=f'{ref_modulo_sistema}')
app.register_blueprint(itemsmod, url_prefix=f'{ref_modulo_sistema}')
app.register_blueprint(permisos_roles_bp, url_prefix=f'{ref_modulo_sistema}')
app.register_blueprint(sucursalmod, url_prefix=f'{ref_modulo_sistema}')
app.register_blueprint(deposito_mod, url_prefix=f'{ref_modulo_sistema}')
app.register_blueprint(cargomod, url_prefix=f'{ref_modulo_sistema}')
app.register_blueprint(matriz_aprobadores_mod, url_prefix=f'{ref_modulo_sistema}')

app.register_blueprint(auth)  # NO le pongas url_prefix aquí de nuevo

#registrar referenciales de compras
app.register_blueprint(unidadmod, url_prefix=f'{ref_compras}')
app.register_blueprint(tipo_insumo_mod, url_prefix=f'{ref_compras}' )
app.register_blueprint(categoria_mod, url_prefix=f'{ref_compras}')
app.register_blueprint(marca_mod, url_prefix=f'{ref_compras}')
app.register_blueprint(impuesto_mod, url_prefix=f'{ref_compras}')
app.register_blueprint(items_insu_pro_pt, url_prefix=f'{ref_compras}')
app.register_blueprint(proveedor_mod, url_prefix=f'{ref_compras}')

#refrerenciales de produccion 
app.register_blueprint(versiones_mod, url_prefix=f'{ref_produccion}')
app.register_blueprint(maquinas_mod, url_prefix=f'{ref_produccion}' )
app.register_blueprint(etapasmod, url_prefix=f'{ref_produccion}')
app.register_blueprint(causas_parada_mod, url_prefix=f'{ref_produccion}')

#movimiento de compras
app.register_blueprint(pedidointmod, url_prefix=f'{modulo_compras}')
app.register_blueprint(pedidoprovemod, url_prefix=f'{modulo_compras}')
app.register_blueprint(pdfcomprasmod, url_prefix=f'{modulo_compras}')
app.register_blueprint(presupuesto_proveedor_blueprint, url_prefix=f'{modulo_compras}')
app.register_blueprint(orden_compra_blueprint, url_prefix=f'{modulo_compras}')
app.register_blueprint(factura_compra_blueprint, url_prefix=f'{modulo_compras}')
app.register_blueprint(nota_remision_compra_rutas, url_prefix=f'{modulo_compras}')
app.register_blueprint(ajuste_stock_rutas, url_prefix=f'{modulo_compras}')
app.register_blueprint(compra_nc_rutas, url_prefix=f'{modulo_compras}')
app.register_blueprint(compra_nd_rutas, url_prefix=f'{modulo_compras}')
app.register_blueprint(compra_nc_nd_rutas, url_prefix=f'{modulo_compras}')
app.register_blueprint(reportes_compras_bp, url_prefix=f'{modulo_compras}')

#movimiento de produccion
app.register_blueprint(programa_rutas, url_prefix=f'{modulo_produccion}')
app.register_blueprint(formula_productiva_rutas, url_prefix=f'{modulo_produccion}')
app.register_blueprint(materia_prima_rutas, url_prefix=f'{modulo_produccion}')
app.register_blueprint(orden_produccion_rutas, url_prefix=f'{modulo_produccion}')
app.register_blueprint(prod_operaciones_rutas, url_prefix=f'{modulo_produccion}')
app.register_blueprint(cc_calidad_rutas, url_prefix=f'{modulo_produccion}' )
app.register_blueprint(costos_produccion_rutas, url_prefix = f'{modulo_produccion}')
app.register_blueprint(reportes_produccion_bp, url_prefix=f'{modulo_produccion}')



@app.before_request
def verificar_login_global():
    rutas_libres = [
        '/auth/login',
        '/static/',
    ]

    if any(request.path.startswith(r) for r in rutas_libres):
        return

    if 'id_usuario' not in session:
        return redirect(url_for('auth.login'))
    
@app.after_request
def add_no_cache_headers(response):
    if request.path.startswith('/static/') or 'id_usuario' in session:
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response
    
@app.context_processor
def inject_menu_permisos():
    # Si NO está logueado → no cargar menú
    if 'id_usuario' not in session:
        return dict(menu_permisos=[])

    try:
        user_id = session['id_usuario']
        PermisosItm = PermisosItemDao()
        rwa_item = PermisosItm.obtener_menu_usuario(user_id)
    except Exception as e:
        print("ERROR EN inject_menu_permisos (BD caída):", e)
        return dict(menu_permisos=[])

    modulos = defaultdict(list)
    datos_modulos = {}
    items_vistos = set()  # ← NUEVO: Para evitar duplicados

    for id_modulo, nombre_modulo, descripcion_modulo, id_item, nombre_item, url_item, icono_modulo in rwa_item:
        
        # ← NUEVO: Validar que no se agregue el mismo item dos veces
        if id_item in items_vistos:
            continue
        items_vistos.add(id_item)

        modulos[id_modulo].append({
            'id_item': id_item,
            'nombre_item': nombre_item,
            'url_item': '/' + url_item.lstrip('/'),
            "icono": "far fa-circle"
        })

        datos_modulos[id_modulo] = {
            "nombre_modulo": nombre_modulo,
            "icono": icono_modulo
        }

    menu = []
    for id_modulo, items in modulos.items():
        menu.append({
            "nombre_modulo": datos_modulos[id_modulo]["nombre_modulo"],
            "icono": datos_modulos[id_modulo]["icono"],
            "items": items
        })

    return dict(menu_permisos=menu)



@app.route('/')
def raiz():
    if 'id_usuario' in session:
        return redirect(url_for('iniciomod.index'))
    return redirect(url_for('auth.login'))

# Si realmente NO tienes más vistas en views.py, puedes eliminar esta línea:
# from app import views