from app.conexion.Conexion import Conexion
from datetime import datetime
import math  # ✅ AGREGAR ESTA LÍNEA
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date, from_iso_date, to_human_date,to_human_datetime,format_time_field
from app.rutas.referencial.sistema.complementos.complementos import redondear_guaranies, redondear_dos_decimales
class OrdenProduccionDao:
    """
    DAO transaccional para manejar toda la lógica de una Orden de Producción:
    - Cabecera
    - Etapas
    - Asignación de operarios (previa al inicio)
    - Generación de lotes (al iniciar)
    """


    
    def convert_decimal_to_float(selft, obj):
        """Convierte Decimal a float de forma segura"""
        from decimal import Decimal
        if isinstance(obj, Decimal):
            return float(obj)
        return obj if obj is not None else 0

    # ------------------------------------------------------------
    # 1️⃣ CREAR CABECERA (GENERAR NRO_ORDEN AUTOMÁTICO)
    # ------------------------------------------------------------
    def crearCabecera(self, data):
        """
        Crea una nueva cabecera de orden de producción.
        El nro_orden se genera automáticamente basado en el ID retornado.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            # Insertar cabecera sin nro_orden
            cur.execute("""
                INSERT INTO orden_produccion_cabecera (
                    programa_produccion_id, pedido_mp_id,
                    producto_id, formula_id, cantidad_planificada,
                    unidad_medida, fecha_inicio, fecha_fin,
                    estado_id, usuario_creador_id,
                    fecha_creacion, activo
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), TRUE)
                RETURNING id;
            """, (
                data.get('programa_produccion_id'),
                data.get('pedido_mp_id'),
                data.get('producto_id'),
                data.get('formula_id'),
                data.get('cantidad_planificada'),
                data.get('unidad_medida'),
                data.get('fecha_inicio'),
                data.get('fecha_fin'),
                data.get('estado_id'),
                data.get('usuario_creador_id')
            ))
            id_orden = cur.fetchone()[0]

            # Generar nro_orden = OP-00000123
            nro_orden = f"OP-{str(id_orden).zfill(8)}"
            cur.execute("""
                UPDATE orden_produccion_cabecera
                SET nro_orden = %s
                WHERE id = %s;
            """, (nro_orden, id_orden))

            con.commit()
            return {"success": True, "id_orden": id_orden, "nro_orden": nro_orden}
        except Exception as e:
            con.rollback()
            print(f"❌ Error en crearCabecera: {str(e)}")
            return {"success": False, "error": str(e)}
        finally:
            if cur: cur.close()
            if con: con.close()

    # ------------------------------------------------------------
    # 2️⃣ REGISTRAR ETAPAS (ANTES DEL INICIO)
    # ------------------------------------------------------------
    def registrarEtapa(self, data):
        """
        Inserta una etapa planificada para una orden.
        No se produce nada aún (modo planificación).
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                INSERT INTO prod_orden_produccion_etapas (
                    orden_produccion_id, etapa_base_id, maquina_id,
                    fecha_inicio, fecha_fin, estado_id,
                    observaciones, total_producido,
                    total_merma, total_perdida, total_rechazado, activo
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, 0, 0, 0, 0, TRUE)
                RETURNING id;
            """, (
                data.get('orden_produccion_id'),
                data.get('etapa_base_id'),
                data.get('maquina_id'),
                data.get('fecha_inicio'),
                data.get('fecha_fin'),
                data.get('estado_id'),
                data.get('observaciones')
            ))
            id_etapa = cur.fetchone()[0]
            con.commit()
            return {"success": True, "id_etapa": id_etapa}
        except Exception as e:
            con.rollback()
            print(f"❌ Error en registrarEtapa: {str(e)}")
            return {"success": False, "error": str(e)}
        finally:
            if cur: cur.close()
            if con: con.close()

    # ------------------------------------------------------------
    # 3️⃣ ASIGNAR OPERARIOS (ANTES DEL INICIO)
    # ------------------------------------------------------------
    def asignarOperariosPlanificados(self, lista_operarios):
        """
        Asigna varios operarios a etapas planificadas (antes del inicio real).
        lista_operarios = [
            {'etapa_id': 1, 'funcionario_id': 4, 'rol_en_etapa': 'Operario', 'horas_trabajadas': 0},
            {...}
        ]
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            for op in lista_operarios:
                cur.execute("""
                    INSERT INTO prod_etapa_operarios (
                        etapa_id, funcionario_id, rol_en_etapa,
                        horas_trabajadas, fecha_asignacion, activo
                    )
                    VALUES (%s, %s, %s, %s, NOW(), TRUE);
                """, (
                    op.get('etapa_id'),
                    op.get('funcionario_id'),
                    op.get('rol_en_etapa'),
                    op.get('horas_trabajadas', 0)
                ))
            con.commit()
            return {"success": True}
        except Exception as e:
            con.rollback()
            print(f"❌ Error en asignarOperariosPlanificados: {str(e)}")
            return {"success": False, "error": str(e)}
        finally:
            if cur: cur.close()
            if con: con.close()

    # ------------------------------------------------------------
    # 4️⃣ GENERAR LOTES (AL INICIAR PRODUCCIÓN)
    # ------------------------------------------------------------
    def generarLotesInicio(self, id_orden):
        """
        Genera lotes automáticamente para cada etapa de la orden.
        Se ejecuta solo cuando la orden pasa a estado 'En Producción'.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT id FROM prod_orden_produccion_etapas
                WHERE orden_produccion_id = %s AND activo = TRUE;
            """, (id_orden,))
            etapas = cur.fetchall()
            if not etapas:
                return {"success": False, "error": "No hay etapas registradas."}

            for e in etapas:
                etapa_id = e[0]
                nro_lote = f"L-{datetime.now().strftime('%Y%m%d%H%M%S')}-{etapa_id}"
                cur.execute("""
                    INSERT INTO prod_lotes (etapa_id, nro_lote, cantidad_lote, fecha_inicio, fecha_fin, aprobado)
                    VALUES (%s, %s, 0, NOW(), NULL, FALSE);
                """, (etapa_id, nro_lote))
            
            con.commit()
            return {"success": True, "lotes_creados": len(etapas)}
        except Exception as e:
            con.rollback()
            print(f"❌ Error en generarLotesInicio: {str(e)}")
            return {"success": False, "error": str(e)}
        finally:
            if cur: cur.close()
            if con: con.close()

    # ------------------------------------------------------------
    # 5️⃣ CONSULTA COMPLETA
    # ------------------------------------------------------------
    def obtenerOrdenCompleta(self, id_orden):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("SELECT * FROM orden_produccion_cabecera WHERE id = %s;", (id_orden,))
            cabecera = cur.fetchone()

            cur.execute("SELECT * FROM prod_orden_produccion_etapas WHERE orden_produccion_id = %s;", (id_orden,))
            etapas = cur.fetchall()

            cur.execute("""
                SELECT eo.* FROM prod_etapa_operarios eo
                JOIN prod_orden_produccion_etapas e ON eo.etapa_id = e.id
                WHERE e.orden_produccion_id = %s;
            """, (id_orden,))
            operarios = cur.fetchall()

            cur.execute("""
                SELECT l.* FROM prod_lotes l
                JOIN prod_orden_produccion_etapas e ON l.etapa_id = e.id
                WHERE e.orden_produccion_id = %s;
            """, (id_orden,))
            lotes = cur.fetchall()

            return {
                "cabecera": cabecera,
                "etapas": etapas,
                "operarios": operarios,
                "lotes": lotes
            }
        except Exception as e:
            print(f"Error en obtenerOrdenCompleta: {str(e)}")
            return None
        finally:
            cur.close()
            con.close()


    def verificar_stock_disponible_orden(self, pedido_mp_id):
            """
            Método para verificar si hay stock suficiente antes de crear una orden
            ✅ CORREGIDO: SQL arreglado para match con estructura real
            """
            conexion = None
            try:
                conexion = Conexion()
                con = conexion.getConexion()
                cur = con.cursor()
                
                # Obtener depósito destino
                cur.execute("""
                    SELECT deposito_destino_id 
                    FROM pedido_materia_prima_cabecera 
                    WHERE id_pedido_mp = %s
                """, (pedido_mp_id,))
                
                resultado_deposito = cur.fetchone()
                if not resultado_deposito:
                    return {
                        'success': False,
                        'message': f'No se encontró depósito para pedido MP {pedido_mp_id}'
                    }
                
                deposito_id = resultado_deposito[0]
                
                # ✅ SQL CORREGIDO - Verificar stock para cada insumo
                cur.execute("""
                    SELECT 
                        pmdi.item_id,
                        pmdi.total_equivalente,
                        pmdi.unidad_medida,
                        ic.descripcion,
                        COALESCE(SUM(sld.cantidad), 0) as stock_disponible
                    FROM pedido_materia_prima_detalle_insumos pmdi
                    INNER JOIN pedido_materia_prima_detalle_productos pmdp 
                        ON pmdi.id_detalle_producto = pmdp.id_detalle_producto
                    LEFT JOIN item_catalogo ic ON pmdi.item_id = ic.codigo_item
                    LEFT JOIN stock_lote_deposito sld ON pmdi.item_id = sld.items_codigo 
                        AND sld.deposito_id = %s AND sld.cantidad > 0
                    WHERE pmdp.id_pedido_mp = %s
                    AND pmdi.activo = 'V'
                    GROUP BY pmdi.item_id, pmdi.total_equivalente, pmdi.unidad_medida, ic.descripcion
                    ORDER BY pmdi.item_id
                """, (deposito_id, pedido_mp_id))
                
                verificaciones = cur.fetchall()
                
                items_sin_stock = []
                items_con_stock_insuficiente = []
                items_ok = []
                
                for item in verificaciones:
                    item_id = item[0]
                    cantidad_requerida = float(item[1])
                    unidad_medida = item[2]
                    descripcion = item[3] or f"Item {item_id}"
                    stock_disponible = float(item[4])
                    
                    if stock_disponible == 0:
                        items_sin_stock.append({
                            'item_id': item_id,
                            'descripcion': descripcion,
                            'cantidad_requerida': cantidad_requerida,
                            'unidad_medida': unidad_medida,
                            'stock_disponible': stock_disponible
                        })
                    elif stock_disponible < cantidad_requerida:
                        items_con_stock_insuficiente.append({
                            'item_id': item_id,
                            'descripcion': descripcion,
                            'cantidad_requerida': cantidad_requerida,
                            'unidad_medida': unidad_medida,
                            'stock_disponible': stock_disponible,
                            'faltante': cantidad_requerida - stock_disponible
                        })
                    else:
                        items_ok.append({
                            'item_id': item_id,
                            'descripcion': descripcion,
                            'cantidad_requerida': cantidad_requerida,
                            'unidad_medida': unidad_medida,
                            'stock_disponible': stock_disponible
                        })
                
                stock_suficiente = len(items_sin_stock) == 0 and len(items_con_stock_insuficiente) == 0
                
                return {
                    'success': True,
                    'stock_suficiente': stock_suficiente,
                    'deposito_id': deposito_id,
                    'items_ok': items_ok,
                    'items_sin_stock': items_sin_stock,
                    'items_stock_insuficiente': items_con_stock_insuficiente,
                    'resumen': {
                        'total_items': len(verificaciones),
                        'items_ok': len(items_ok),
                        'items_problemas': len(items_sin_stock) + len(items_con_stock_insuficiente)
                    }
                }
                
            except Exception as e:
                return {
                    'success': False, 
                    'message': f'Error al verificar stock: {str(e)}'
                }
            finally:
                if conexion:
                    con.close()

 



    def crear_orden_con_etapas_y_consumo_stock(self, programa_id, producto_id, cantidad_planificada, 
                                               unidad_medida, fecha_inicio_solo, hora_inicio,
                                               fecha_fin_solo, hora_fin, fecha_hora_inicio, fecha_hora_fin,
                                               formula_id, pedido_mp_id, estado_id, observaciones, etapas, 
                                               lotes, usuario_id, necesidades_mp=None):
        """
        Método integrado que crea una orden completa Y consume stock automáticamente
        """
        try:
            print(f"🚀 CREANDO ORDEN CON CONSUMO AUTOMÁTICO DE STOCK")
            
            # ==================== 1. CREAR ORDEN NORMAL ====================
            resultado_orden = self.crear_orden_con_etapas_y_lotes(
                programa_id, producto_id, cantidad_planificada, 
                unidad_medida, fecha_inicio_solo, hora_inicio,
                fecha_fin_solo, hora_fin, fecha_hora_inicio, fecha_hora_fin,
                formula_id, pedido_mp_id, estado_id, observaciones, etapas, 
                lotes, usuario_id, necesidades_mp
            )
            
            if not resultado_orden.get('success'):
                return resultado_orden
            
            orden_id = resultado_orden.get('orden_id')
            nro_orden = resultado_orden.get('nro_orden')
            
            # ==================== 2. CONSUMIR STOCK AUTOMÁTICAMENTE ====================
            print(f"\n🔄 Procediendo a consumir stock para orden {nro_orden}...")
            
            resultado_consumo = self.consumir_stock_al_crear_orden(orden_id, pedido_mp_id, usuario_id)
            
            # ==================== 3. RESULTADO COMBINADO ====================
            return {
                'success': True,
                'orden_id': orden_id,
                'nro_orden': nro_orden,
                'message': f'Orden {nro_orden} creada y stock consumido automáticamente',
                'resumen': {
                    **resultado_orden.get('resumen', {}),
                    'consumo_stock': resultado_consumo
                }
            }
            
        except Exception as e:
            print(f"❌ ERROR CRÍTICO en crear_orden_con_etapas_y_consumo_stock: {str(e)}")
            return {
                'success': False, 
                'message': f'Error al crear orden con consumo de stock: {str(e)}'
            }

    def obtener_resumen_consumos_orden(self, orden_id):
        """
        Método para obtener resumen de consumos de una orden
        """
        conexion = None
        try:
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            
            cur.execute("""
                SELECT 
                    c.items_codigo,
                    c.descripcion_item,
                    SUM(c.cantidad_consumida) as total_consumido,
                    c.unidad_medida,
                    COUNT(DISTINCT c.stock_lote_deposito_id) as lotes_usados,
                    MIN(c.fecha_creacion) as primera_fecha_consumo,
                    MAX(c.fecha_creacion) as ultima_fecha_consumo,
                    SUM(c.precio_compra * c.cantidad_consumida) as costo_total
                FROM prod_consumos_detalle_mp c
                WHERE c.orden_produccion_id = %s 
                  AND c.activo = true
                GROUP BY c.items_codigo, c.descripcion_item, c.unidad_medida
                ORDER BY c.items_codigo
            """, (orden_id,))
            
            consumos = cur.fetchall()
            
            return {
                'success': True,
                'consumos': [
                    {
                        'items_codigo': row[0],
                        'descripcion_item': row[1],
                        'total_consumido': float(row[2]),
                        'unidad_medida': row[3],
                        'lotes_usados': row[4],
                        'primera_fecha_consumo': row[5],
                        'ultima_fecha_consumo': row[6],
                        'costo_total': float(row[7]) if row[7] else 0
                    } for row in consumos
                ]
            }
            
        except Exception as e:
            return {
                'success': False, 
                'message': f'Error al obtener resumen de consumos: {str(e)}'
            }
        finally:
            if conexion:
                con.close()

    def verificar_stock_disponible_orden(self, pedido_mp_id):
        """
        Método para verificar si hay stock suficiente antes de crear una orden
        """
        conexion = None
        try:
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            
            # Obtener depósito destino
            cur.execute("""
                SELECT deposito_destino_id 
                FROM pedido_materia_prima_cabecera 
                WHERE id_pedido_mp = %s
            """, (pedido_mp_id,))
            
            resultado_deposito = cur.fetchone()
            if not resultado_deposito:
                return {
                    'success': False,
                    'message': f'No se encontró depósito para pedido MP {pedido_mp_id}'
                }
            
            deposito_id = resultado_deposito[0]
            
            # Verificar stock para cada insumo
            cur.execute("""
                SELECT 
                    pmdi.item_id,
                    pmdi.cantidad_solicitar,
                    ic.descripcion,
                    COALESCE(SUM(sld.cantidad), 0) as stock_disponible
                FROM pedido_materia_prima_detalle_insumos pmdi
                INNER JOIN pedido_materia_prima_detalle_productos pmdp 
                    ON pmdi.id_detalle_producto = pmdp.id_detalle_producto
                LEFT JOIN item_catalogo ic ON pmdi.item_id = ic.codigo_item
                LEFT JOIN stock_lote_deposito sld ON pmdi.item_id = sld.items_codigo 
                    AND sld.deposito_id = %s AND sld.cantidad > 0
                WHERE pmdp.id_pedido_mp = %s
                  AND pmdi.activo = 'V'
                GROUP BY pmdi.item_id, pmdi.cantidad_solicitar, ic.descripcion
                ORDER BY pmdi.item_id
            """, (deposito_id, pedido_mp_id))
            
            verificaciones = cur.fetchall()
            
            items_sin_stock = []
            items_con_stock_insuficiente = []
            items_ok = []
            
            for item in verificaciones:
                item_id = item[0]
                cantidad_requerida = float(item[1])
                descripcion = item[2] or f"Item {item_id}"
                stock_disponible = float(item[3])
                
                if stock_disponible == 0:
                    items_sin_stock.append({
                        'item_id': item_id,
                        'descripcion': descripcion,
                        'cantidad_requerida': cantidad_requerida,
                        'stock_disponible': stock_disponible
                    })
                elif stock_disponible < cantidad_requerida:
                    items_con_stock_insuficiente.append({
                        'item_id': item_id,
                        'descripcion': descripcion,
                        'cantidad_requerida': cantidad_requerida,
                        'stock_disponible': stock_disponible,
                        'faltante': cantidad_requerida - stock_disponible
                    })
                else:
                    items_ok.append({
                        'item_id': item_id,
                        'descripcion': descripcion,
                        'cantidad_requerida': cantidad_requerida,
                        'stock_disponible': stock_disponible
                    })
            
            stock_suficiente = len(items_sin_stock) == 0 and len(items_con_stock_insuficiente) == 0
            
            return {
                'success': True,
                'stock_suficiente': stock_suficiente,
                'deposito_id': deposito_id,
                'items_ok': items_ok,
                'items_sin_stock': items_sin_stock,
                'items_stock_insuficiente': items_con_stock_insuficiente,
                'resumen': {
                    'total_items': len(verificaciones),
                    'items_ok': len(items_ok),
                    'items_problemas': len(items_sin_stock) + len(items_con_stock_insuficiente)
                }
            }
            
        except Exception as e:
            return {
                'success': False, 
                'message': f'Error al verificar stock: {str(e)}'
            }
        finally:
            if conexion:
                con.close()

    def crear_orden_con_etapas_y_lotes_pk_vieja(self, programa_id, producto_id, cantidad_planificada, 
                                        unidad_medida, fecha_inicio_solo, hora_inicio,
                                        fecha_fin_solo, hora_fin, fecha_hora_inicio, fecha_hora_fin,
                                        formula_id, pedido_mp_id, estado_id, observaciones, etapas, 
                                        lotes, usuario_id, necesidades_mp=None):
            """
            Método integrado que crea una orden completa con etapas y lotes
            ✅ CORREGIDO: Etapas se crean en estado limpio (NULL/0)
            """
            conexion = None
            try:
                print(f"🔍 Creando orden de producción:")
                print(f"   📦 Programa: {programa_id}, Producto: {producto_id}")
                print(f"   🔢 Cantidad: {cantidad_planificada} {unidad_medida}")
                print(f"   🔬 Fórmula recibida: {formula_id}")
                print(f"   📋 Pedido MP recibido: {pedido_mp_id}")
                print(f"   📅 Fecha inicio separada: {fecha_inicio_solo} a las {hora_inicio}")
                print(f"   📅 Fecha fin separada: {fecha_fin_solo} a las {hora_fin}")
                print(f"   🏭 Etapas recibidas: {len(etapas) if etapas else 0}")
                print(f"   📦 Lotes recibidos: {len(lotes) if lotes else 0}")

                # Validaciones básicas
                if not programa_id or not producto_id:
                    return {'success': False, 'message': 'Programa y producto son obligatorios'}
                
                if not etapas:
                    return {'success': False, 'message': 'Debe definir al menos una etapa de producción'}
                
                if not lotes:
                    return {'success': False, 'message': 'Debe definir al menos un lote'}

                conexion = Conexion()
                con = conexion.getConexion()
                cur = con.cursor()
                
                # ==================== 1. CREAR ORDEN CABECERA ====================
                print("\n📝 Insertando orden en orden_produccion_cabecera...")
                
                # ✅ USAR VALORES RECIBIDOS DEL FRONTEND
                detalle_producto_id = None
                
                # Solo buscar detalle_producto_id si no tenemos los datos necesarios
                if not formula_id or not pedido_mp_id:
                    print(f"   🔍 Buscando datos faltantes para programa {programa_id} y producto {producto_id}")
                    cur.execute("""
                        SELECT 
                            pmdp.id_detalle_producto,
                            pmdp.id_pedido_mp,
                            pmdi.id_detalle_formula
                        FROM pedido_materia_prima_detalle_productos pmdp
                        LEFT JOIN pedido_materia_prima_detalle_insumos pmdi ON pmdi.id_detalle_producto = pmdp.id_detalle_producto
                        WHERE pmdp.programa_produccion_id = %s
                        AND pmdp.id_producto_producir = %s
                        AND pmdp.activo = true
                        LIMIT 1
                    """, (programa_id, producto_id))
                    
                    resultado_busqueda = cur.fetchone()
                    if resultado_busqueda:
                        detalle_producto_id = resultado_busqueda[0]
                        if not pedido_mp_id:
                            pedido_mp_id = resultado_busqueda[1]
                        if not formula_id:
                            formula_id = resultado_busqueda[2]
                        print(f"   ✅ Datos completados desde BD:")
                        print(f"      detalle_producto_id: {detalle_producto_id}")
                        print(f"      pedido_mp_id: {pedido_mp_id}")
                        print(f"      formula_id: {formula_id}")

                # Fallbacks
                if not pedido_mp_id:
                    pedido_mp_id = programa_id
                    print(f"   ⚠️ Fallback: pedido_mp_id = programa_id = {pedido_mp_id}")

                # Obtener próximo número de orden
                cur.execute("SELECT COALESCE(MAX(id), 0) + 1 as next_id FROM orden_produccion_cabecera")
                next_id = cur.fetchone()[0]
                nro_orden = f"OP-{str(next_id).zfill(8)}"
                
                print(f"   📝 Valores finales a insertar:")
                print(f"      programa_produccion_id: {programa_id}")
                print(f"      pedido_mp_id: {pedido_mp_id}")
                print(f"      producto_id: {producto_id}")
                print(f"      formula_id: {formula_id}")
                print(f"      cantidad: {cantidad_planificada}")
                print(f"      nro_orden: {nro_orden}")
                
                # SQL de inserción
                sql_cabecera = """
                INSERT INTO orden_produccion_cabecera (
                    nro_orden, programa_produccion_id, pedido_mp_id, producto_id, 
                    formula_id, cantidad_planificada, unidad_medida,
                    fecha_inicio_solo, hora_inicio,
                    fecha_fin_solo, hora_fin,
                    fecha_inicio, fecha_fin,
                    observaciones, estado_id, usuario_creador_id, 
                    fecha_creacion, activo
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), TRUE
                )
                """
                
                cur.execute(sql_cabecera, (
                    nro_orden, programa_id, pedido_mp_id, producto_id, 
                    formula_id, cantidad_planificada, unidad_medida,
                    fecha_inicio_solo, hora_inicio,
                    fecha_fin_solo, hora_fin,
                    fecha_hora_inicio, fecha_hora_fin,
                    observaciones, estado_id, usuario_id
                ))
                
                # Obtener ID de la orden
                cur.execute("""
                    SELECT id FROM orden_produccion_cabecera 
                    WHERE nro_orden = %s AND activo = TRUE
                    ORDER BY fecha_creacion DESC 
                    LIMIT 1
                """, (nro_orden,))
                
                resultado = cur.fetchone()
                if resultado:
                    orden_id = resultado[0]
                    print(f"✅ Orden creada exitosamente: ID={orden_id}, Nro={nro_orden}")
                else:
                    raise Exception(f"No se pudo encontrar la orden recién creada con número {nro_orden}")

                # ==================== 1.5. PROCESAR INSUMOS ====================
                if detalle_producto_id:
                    print(f"\n🧪 Procesando necesidades de materia prima...")
                    print(f"   🔍 Detalle producto: {detalle_producto_id}, Fórmula: {formula_id}")
                    
                    cur.execute("""
                        SELECT 
                            pmdi.id_detalle_insumo,
                            pmdi.id_item,
                            pmdi.cantidad_solicitar,
                            pmdi.id_unidad_conversion,
                            pmdi.total_equivalente,
                            pmdi.id_detalle_formula
                        FROM pedido_materia_prima_detalle_insumos pmdi
                        WHERE pmdi.id_detalle_producto = %s
                        AND pmdi.activo = 'V'
                        ORDER BY pmdi.id_detalle_insumo
                    """, (detalle_producto_id,))
                    
                    insumos_formula = cur.fetchall()
                    print(f"   📋 Insumos encontrados: {len(insumos_formula)}")
                    
                    for insumo in insumos_formula:
                        detalle_insumo_id = insumo[0]
                        item_id = insumo[1]
                        cantidad_base = float(insumo[2]) if insumo[2] else 0
                        unidad_conversion = insumo[3]
                        total_equivalente = float(insumo[4]) if insumo[4] else 0
                        detalle_formula = insumo[5]
                        
                        cantidad_necesaria = cantidad_base * cantidad_planificada
                        total_equiv_orden = total_equivalente * cantidad_planificada
                        
                        print(f"      🧪 Item {item_id} (Fórmula: {detalle_formula})")
                        print(f"         Cantidad base: {cantidad_base} x {cantidad_planificada} = {cantidad_necesaria}")
                        print(f"         Total equivalente: {total_equiv_orden}")
                    
                    print(f"   ✅ Procesados {len(insumos_formula)} insumos para la orden")
                else:
                    print(f"   ⚠️ Sin detalle_producto_id - saltando procesamiento de insumos")

                # ==================== 2. CREAR ETAPAS CON MAPEO ✅ CORREGIDO ====================
                print(f"\n📋 Procesando {len(etapas)} etapas...")
                
                etapas_creadas = 0
                funcionarios_total = 0
                # ✅ DICCIONARIO PARA MAPEAR etapa_base_id -> etapa_db_id
                mapeo_etapas = {}
                
                for i, etapa in enumerate(etapas, 1):
                    # ✅ OBTENER etapa_base_id del frontend
                    etapa_base_id = etapa.get('etapa_base_id')
                    
                    print(f"   🔸 Etapa {i} (base_id={etapa_base_id}) - Creando en estado PENDIENTE")
                    
                    # ✅ SQL CORREGIDO - INSERTAR ETAPA CON TODOS LOS CAMPOS EN NULL/0
                    sql_etapa = """
                    INSERT INTO prod_orden_produccion_etapas (
                        orden_produccion_id, 
                        etapa_base_id, 
                        maquina_id,
                        estado_id,                  -- ✅ Siempre 1 (Pendiente) al crear
                        fecha_inicio,               -- ✅ NULL
                        fecha_inicio_solo,          -- ✅ NULL
                        hora_inicio,                -- ✅ NULL
                        fecha_fin,                  -- ✅ NULL
                        fecha_fin_solo,             -- ✅ NULL
                        hora_fin,                   -- ✅ NULL
                        total_producido,            -- ✅ 0
                        total_merma,                -- ✅ 0
                        total_perdida,              -- ✅ 0
                        total_rechazado,            -- ✅ 0
                        observaciones,              -- ✅ NULL
                        usuario_modificador_id,     -- ✅ NULL
                        activo
                    ) VALUES (
                        %s,      -- orden_produccion_id
                        %s,      -- etapa_base_id
                        %s,      -- maquina_id
                        5,       -- estado_id = 5 (Pendiente)
                        NULL,    -- fecha_inicio
                        NULL,    -- fecha_inicio_solo
                        NULL,    -- hora_inicio
                        NULL,    -- fecha_fin
                        NULL,    -- fecha_fin_solo
                        NULL,    -- hora_fin
                        0,       -- total_producido
                        0,       -- total_merma
                        0,       -- total_perdida
                        0,       -- total_rechazado
                        NULL,    -- observaciones
                        NULL,    -- usuario_modificador_id
                        TRUE     -- activo
                    )
                    """
                    
                    # ✅ EJECUTAR CON SOLO 3 PARÁMETROS
                    cur.execute(sql_etapa, (
                        orden_id,
                        etapa_base_id,
                        etapa.get('maquina_id')
                    ))
                    
                    # ✅ OBTENER EL ID REAL DE BD
                    cur.execute("""
                        SELECT id FROM prod_orden_produccion_etapas 
                        WHERE orden_produccion_id = %s AND activo = TRUE
                        ORDER BY id DESC 
                        LIMIT 1
                    """, (orden_id,))
                    
                    resultado_etapa = cur.fetchone()
                    if resultado_etapa:
                        etapa_db_id = resultado_etapa[0]
                        # ✅ CREAR MAPEO: etapa_base_id -> etapa_db_id
                        mapeo_etapas[etapa_base_id] = etapa_db_id
                        print(f"   ✅ Etapa {i} creada: base_id={etapa_base_id} -> DB_ID={etapa_db_id}")
                    else:
                        raise Exception(f"No se pudo obtener el ID de la etapa {i}")
                    
                    # Asignar funcionarios
                    funcionarios_ids = etapa.get('funcionarios_ids', [])
                    if funcionarios_ids:
                        print(f"      👥 Asignando {len(funcionarios_ids)} funcionarios...")
                        
                        for funcionario_id in funcionarios_ids:
                            sql_funcionario = """
                            INSERT INTO prod_etapa_operarios (
                                etapa_id, funcionario_id, rol_en_etapa,
                                horas_trabajadas, fecha_asignacion, activo
                            ) VALUES (%s, %s, %s, %s, NOW(), TRUE)
                            """
                            cur.execute(sql_funcionario, (
                                etapa_db_id,  # ✅ Usar ID real de BD
                                funcionario_id, 
                                'Operario',
                                0
                            ))
                        
                        funcionarios_total += len(funcionarios_ids)
                        print(f"      ✅ {len(funcionarios_ids)} funcionarios asignados")
                    
                    etapas_creadas += 1

                # ✅ DEBUG: Mostrar mapeo completo
                print(f"\n🗺️ Mapeo de etapas:")
                for etapa_base, etapa_db in mapeo_etapas.items():
                    print(f"   Etapa base {etapa_base} -> DB ID {etapa_db}")

                # ==================== 3. CREAR LOTES CON MAPEO CORRECTO ✅ ====================
                print(f"\n📦 Procesando {len(lotes)} lotes...")
                
                lotes_creados = 0
                from datetime import datetime
                
                for i, lote in enumerate(lotes, 1):
                    # ✅ OBTENER etapa_id del frontend (es etapa_base_id)
                    etapa_base_id_lote = lote.get('etapa_id')
                    
                    # ✅ MAPEAR A ID REAL DE BD
                    if etapa_base_id_lote in mapeo_etapas:
                        etapa_db_id_real = mapeo_etapas[etapa_base_id_lote]
                        print(f"   📦 Lote {i} para etapa_base_id={etapa_base_id_lote} -> etapa_db_id={etapa_db_id_real}")
                    else:
                        print(f"   ❌ ERROR: No se encontró mapeo para etapa_id={etapa_base_id_lote}")
                        print(f"   📋 Etapas disponibles en mapeo: {list(mapeo_etapas.keys())}")
                        continue  # Saltar este lote
                    
                    print(f"      ⏰ {lote.get('fecha_inicio_solo')} {lote.get('hora_inicio')} -> {lote.get('fecha_fin_solo')} {lote.get('hora_fin')}")
                    
                    # Generar número de lote único
                    nro_lote = f"L-{datetime.now().strftime('%Y%m%d%H%M%S')}-{i}"
                    
                    # ✅ SQL para insertar lote con etapa_id correcto
                    sql_lote = """
                    INSERT INTO prod_lotes (
                        etapa_id, nro_lote, cantidad_lote,
                        fecha_inicio_solo, hora_inicio, fecha_fin_solo, hora_fin,
                        fecha_inicio, fecha_fin, aprobado
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, FALSE)
                    """
                    
                    cur.execute(sql_lote, (
                        etapa_db_id_real,  # ✅ USAR ID REAL DE BD
                        nro_lote,
                        lote.get('cantidad_planificada', 0),
                        lote.get('fecha_inicio_solo'),
                        lote.get('hora_inicio'),
                        lote.get('fecha_fin_solo'),
                        lote.get('hora_fin'),
                        lote.get('fecha_inicio'),
                        lote.get('fecha_fin')
                    ))
                    
                    print(f"   ✅ Lote {i} creado con etapa_db_id={etapa_db_id_real}")
                    lotes_creados += 1

                # ==================== 4. PROCESAR NECESIDADES MP ADICIONALES ====================
                if necesidades_mp:
                    print(f"\n🧪 Procesando {len(necesidades_mp)} necesidades adicionales de materia prima...")

                # Confirmar transacción
                con.commit()
                
                print(f"\n🎉 ORDEN {nro_orden} CREADA EXITOSAMENTE:")
                print(f"   📋 ID: {orden_id}")
                print(f"   📅 Inicio: {fecha_inicio_solo} a las {hora_inicio}")
                print(f"   🏭 Etapas: {etapas_creadas}")
                print(f"   📦 Lotes: {lotes_creados}")
                print(f"   👥 Funcionarios: {funcionarios_total}")
                if formula_id:
                    print(f"   🧪 Fórmula: {formula_id}")
                if pedido_mp_id:
                    print(f"   📋 Pedido MP: {pedido_mp_id}")
                
                return {
                    'success': True,
                    'orden_id': orden_id,
                    'nro_orden': nro_orden,
                    'message': f'Orden {nro_orden} creada exitosamente con {etapas_creadas} etapas y {lotes_creados} lotes',
                    'resumen': {
                        'etapas_creadas': etapas_creadas,
                        'lotes_programados': lotes_creados,
                        'funcionarios_asignados': funcionarios_total
                    }
                }
                
            except Exception as e:
                if conexion:
                    con.rollback()
                print(f"❌ ERROR CRÍTICO al crear orden completa: {str(e)}")
                return {
                    'success': False, 
                    'message': f'Error al crear orden: {str(e)}'
                }
            finally:
                if conexion:
                    con.close()
                    print("🔌 Conexión cerrada")

    def crear_orden_con_etapas_y_consumo_stock_robusto(self, programa_id, producto_id, cantidad_planificada, 
                                                       unidad_medida, fecha_inicio_solo, hora_inicio,
                                                       fecha_fin_solo, hora_fin, fecha_hora_inicio, fecha_hora_fin,
                                                       formula_id, pedido_mp_id, estado_id, observaciones, etapas, 
                                                       lotes, usuario_id, necesidades_mp=None):
        """
        Método integrado ROBUSTO que crea una orden Y TRATA de consumir stock
        ✅ SI FALLA EL CONSUMO, LA ORDEN SE CREA IGUAL
        """
        try:
            print(f"🚀 CREANDO ORDEN CON INTENTO DE CONSUMO AUTOMÁTICO DE STOCK")
            
            # ==================== 1. CREAR ORDEN NORMAL (SIEMPRE) ====================
            resultado_orden = self.crear_orden_con_etapas_y_lotes(
                programa_id, producto_id, cantidad_planificada, 
                unidad_medida, fecha_inicio_solo, hora_inicio,
                fecha_fin_solo, hora_fin, fecha_hora_inicio, fecha_hora_fin,
                formula_id, pedido_mp_id, estado_id, observaciones, etapas, 
                lotes, usuario_id, necesidades_mp
            )
            
            if not resultado_orden.get('success'):
                return resultado_orden
            
            orden_id = resultado_orden.get('orden_id')
            nro_orden = resultado_orden.get('nro_orden')
            
            print(f"✅ Orden {nro_orden} creada exitosamente. Procediendo con consumo de stock...")
            
            # ==================== 2. INTENTAR CONSUMIR STOCK (NO CRÍTICO) ====================
            try:
                resultado_consumo = self.consumir_stock_al_crear_orden(orden_id, pedido_mp_id, usuario_id)
                
                if resultado_consumo.get('success'):
                    print(f"✅ Stock consumido exitosamente para orden {nro_orden}")
                    mensaje_final = f'Orden {nro_orden} creada y stock consumido automáticamente'
                    estado_consumo = 'exitoso'
                else:
                    print(f"⚠️ Error en consumo de stock pero orden {nro_orden} ya está creada")
                    mensaje_final = f'Orden {nro_orden} creada. ADVERTENCIA: {resultado_consumo.get("message", "Error en consumo de stock")}'
                    estado_consumo = 'fallido'
                    
            except Exception as e_consumo:
                print(f"❌ Error crítico en consumo de stock: {str(e_consumo)}")
                resultado_consumo = {
                    'success': False,
                    'consumos_exitosos': 0,
                    'consumos_fallidos': 0,
                    'message': f'Error crítico: {str(e_consumo)}',
                    'tipo_error': 'excepcion'
                }
                mensaje_final = f'Orden {nro_orden} creada. ERROR: No se pudo consumir stock automáticamente'
                estado_consumo = 'error_critico'
            
            # ==================== 3. RESULTADO COMBINADO ====================
            return {
                'success': True,
                'orden_id': orden_id,
                'nro_orden': nro_orden,
                'message': mensaje_final,
                'resumen': {
                    **resultado_orden.get('resumen', {}),
                    'consumo_stock': resultado_consumo,
                    'estado_consumo': estado_consumo
                }
            }
            
        except Exception as e:
            print(f"❌ ERROR CRÍTICO en crear_orden_con_etapas_y_consumo_stock_robusto: {str(e)}")
            return {
                'success': False, 
                'message': f'Error al crear orden: {str(e)}'
            }

    def consumir_stock_al_crear_orden(self, orden_id, pedido_mp_id, usuario_id):
        """
        Consume automáticamente el stock de materias primas al crear la orden.
        ✅ Actualizado: etapa_id ahora es opcional (NULL permitido).
        ✅ Incluye control de errores robusto.
        """
        conexion = None
        try:
            print(f"\n🔄 INICIANDO CONSUMO AUTOMÁTICO DE STOCK...")
            print(f"   📋 Orden ID: {orden_id}")
            print(f"   📦 Pedido MP ID: {pedido_mp_id}")

            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()

            # ==================== 1️⃣ OBTENER DEPÓSITO DESTINO ====================
            cur.execute("""
                SELECT deposito_destino_id 
                FROM pedido_materia_prima_cabecera 
                WHERE id_pedido_mp = %s
            """, (pedido_mp_id,))
            
            resultado_deposito = cur.fetchone()
            if not resultado_deposito:
                return {
                    'success': False,
                    'message': f'No se encontró depósito destino para pedido MP {pedido_mp_id}',
                    'tipo_error': 'configuracion'
                }

            deposito_id = resultado_deposito[0]
            print(f"   🏪 Depósito destino: {deposito_id}")

            # ==================== 2️⃣ OBTENER INSUMOS DEL PEDIDO ====================
            cur.execute("""
                SELECT 
                    pmdi.id_detalle_insumo,
                    pmdi.item_id,
                    pmdi.cantidad_solicitar,
                    COALESCE(um.abreviatura, 'UND') AS unidad_medida,
                    i.descripcion
                FROM pedido_materia_prima_detalle_insumos pmdi
                INNER JOIN pedido_materia_prima_detalle_productos pmdp 
                    ON pmdi.id_detalle_producto = pmdp.id_detalle_producto
                LEFT JOIN items i ON pmdi.item_id = i.codigo_item
                LEFT JOIN unidad_medida um ON um.id = pmdi.id_unidad_conversion 
                WHERE pmdp.id_pedido_mp = %s
                AND pmdi.activo = TRUE
            """, (pedido_mp_id,))
            
            insumos_pedido = cur.fetchall()
            print(f"   📋 Insumos encontrados: {len(insumos_pedido)}")

            if not insumos_pedido:
                return {
                    'success': False,
                    'message': f'No se encontraron insumos para el pedido MP {pedido_mp_id}',
                    'tipo_error': 'sin_insumos'
                }

            consumos_exitosos = 0
            consumos_fallidos = 0
            total_items_consumidos = 0
            detalles_consumo = []
            errores_criticos = []

            # ==================== 3️⃣ PROCESAR CADA INSUMO ====================
            for insumo in insumos_pedido:
                id_detalle_insumo = insumo[0]
                item_id = insumo[1]
                cantidad_solicitar = float(insumo[2])
                unidad_medida = insumo[3]
                descripcion = insumo[4] or f"Item {item_id}"

                print(f"\n      🧪 Procesando item {item_id}: {descripcion}")
                print(f"         Cantidad a consumir: {cantidad_solicitar} {unidad_medida}")

                try:
                    # ==================== 3.1 OBTENER LOTES DISPONIBLES FIFO ====================
                    cur.execute("""
                        SELECT id, lote, cantidad, fecha_vencimiento, precio_compra, fecha_compra
                        FROM stock_lote_deposito 
                        WHERE items_codigo = %s 
                        AND deposito_id = %s 
                        AND cantidad > 0
                        ORDER BY fecha_compra ASC, fecha_vencimiento ASC
                    """, (item_id, deposito_id))

                    lotes_disponibles = cur.fetchall()

                    if not lotes_disponibles:
                        print(f"         ❌ Sin stock disponible para item {item_id}")
                        consumos_fallidos += 1
                        detalles_consumo.append({
                            'item_id': item_id,
                            'descripcion': descripcion,
                            'cantidad_solicitada': cantidad_solicitar,
                            'cantidad_consumida': 0,
                            'estado': 'Sin stock'
                        })
                        continue

                    print(f"         📦 Lotes disponibles: {len(lotes_disponibles)}")

                    cantidad_restante = cantidad_solicitar
                    cantidad_total_consumida = 0

                    # ==================== 3.2 CONSUMIR LOTES FIFO ====================
                    for lote in lotes_disponibles:
                        if cantidad_restante <= 0:
                            break

                        stock_lote_id = lote[0]
                        lote_numero = lote[1]
                        cantidad_disponible = float(lote[2])
                        fecha_vencimiento = lote[3]
                        precio_compra = float(lote[4]) if lote[4] else 0

                        cantidad_a_consumir = min(cantidad_restante, cantidad_disponible)
                        stock_antes = cantidad_disponible
                        stock_despues = stock_antes - cantidad_a_consumir

                        print(f"            📦 Lote {lote_numero}: {cantidad_a_consumir} de {cantidad_disponible}")

                        # ==================== 3.3 REGISTRAR CONSUMO (sin etapa_id obligatorio) ====================
                        cur.execute("""
                            INSERT INTO prod_consumos_detalle_mp (
                                 orden_produccion_id,
                                id_detalle_insumo, stock_lote_deposito_id,
                                items_codigo, deposito_id,
                                cantidad_planificada, cantidad_consumida, unidad_medida,
                                lote_consumido, fecha_vencimiento, precio_compra,
                                stock_antes_consumo, stock_despues_consumo, movimiento_realizado,
                                observaciones, usuario_registro_id, activo
                            ) VALUES (
                                 %s, %s, %s, %s, %s,
                                %s, %s, %s, %s, %s, %s, %s, %s, TRUE,
                                'Consumo automático al crear orden', %s, TRUE
                            )
                        """, (
                            orden_id, id_detalle_insumo, stock_lote_id,
                            item_id, deposito_id,
                            cantidad_solicitar, cantidad_a_consumir, unidad_medida,
                            lote_numero, fecha_vencimiento, precio_compra,
                            stock_antes, stock_despues, usuario_id
                        ))


                        # ==================== 3.4 ACTUALIZAR STOCK ====================
                        cur.execute("""
                            UPDATE stock_lote_deposito 
                            SET cantidad = %s
                            WHERE id = %s
                        """, (stock_despues, stock_lote_id))

                        cantidad_restante -= cantidad_a_consumir
                        cantidad_total_consumida += cantidad_a_consumir
                        total_items_consumidos += cantidad_a_consumir

                        print(f"            ✅ Consumido: {cantidad_a_consumir} | Stock: {stock_antes} → {stock_despues}")

                    # ==================== 3.5 VERIFICAR CONSUMO COMPLETO ====================
                    if cantidad_restante > 0:
                        print(f"         ⚠️ Stock insuficiente. Faltaron {cantidad_restante} {unidad_medida}")
                        consumos_fallidos += 1
                    else:
                        print(f"         ✅ Consumo completo: {cantidad_solicitar} {unidad_medida}")
                        consumos_exitosos += 1

                    detalles_consumo.append({
                        'item_id': item_id,
                        'descripcion': descripcion,
                        'cantidad_solicitada': cantidad_solicitar,
                        'cantidad_consumida': cantidad_total_consumida,
                        'estado': 'Completo' if cantidad_restante <= 0 else 'Parcial'
                    })

                except Exception as error_item:
                    print(f"         ❌ Error procesando item {item_id}: {str(error_item)}")
                    consumos_fallidos += 1
                    errores_criticos.append({
                        'item_id': item_id,
                        'descripcion': descripcion,
                        'error': str(error_item)
                    })

            # ==================== 4️⃣ CONFIRMAR TRANSACCIÓN ====================
            con.commit()

            print(f"\n🎉 CONSUMO DE STOCK COMPLETADO:")
            print(f"   ✅ Consumos exitosos: {consumos_exitosos}")
            print(f"   ❌ Consumos fallidos: {consumos_fallidos}")
            print(f"   📊 Total items consumidos: {total_items_consumidos}")

            return {
                'success': True,
                'consumos_exitosos': consumos_exitosos,
                'consumos_fallidos': consumos_fallidos,
                'total_items_consumidos': total_items_consumidos,
                'detalles_consumo': detalles_consumo,
                'errores_criticos': errores_criticos,
                'message': f'Stock consumido automáticamente para orden {orden_id}'
            }

        except Exception as e:
            if conexion:
                con.rollback()
            print(f"❌ ERROR al consumir stock: {str(e)}")
            return {
                'success': False,
                'message': f'Error crítico al consumir stock: {str(e)}',
                'tipo_error': 'critico'
            }
        finally:
            if conexion:
                con.close()


##3
             
    def crear_orden_con_etapas_y_consumo_stock_atomico_con_pk(self, programa_id, producto_id, cantidad_planificada, 
                                                        unidad_medida, fecha_inicio_solo, hora_inicio,
                                                        fecha_fin_solo, hora_fin, fecha_hora_inicio, fecha_hora_fin,
                                                        formula_id, pedido_mp_id, estado_id, observaciones, etapas, 
                                                        lotes, usuario_id, necesidades_mp=None):
            conexion = None
            try:
                print(f"🚀 CREANDO ORDEN CON CONSUMO AUTOMÁTICO DE STOCK (ATÓMICO)")
                
                conexion = Conexion()
                con = conexion.getConexion()
                cur = con.cursor()
                
                # ==================== 1. VALIDACIONES TEMPRANAS ====================
                if not programa_id or not producto_id:
                    return {'success': False, 'message': 'Programa y producto son obligatorios'}
                
                if not etapas:
                    return {'success': False, 'message': 'Debe definir al menos una etapa de producción'}
                
                if not lotes:
                    return {'success': False, 'message': 'Debe definir al menos un lote'}

                # ==================== 2. CREAR ORDEN (SIN COMMIT) ====================
                print("\n📝 Paso 1: Creando orden de producción...")
                
                # Obtener/validar datos
                detalle_producto_id = None
                if not formula_id or not pedido_mp_id:
                    cur.execute("""
                        SELECT 
                            pmdp.id_detalle_producto,
                            pmdp.id_pedido_mp,
                            pmdi.id_detalle_formula
                        FROM pedido_materia_prima_detalle_productos pmdp
                        LEFT JOIN pedido_materia_prima_detalle_insumos pmdi ON pmdi.id_detalle_producto = pmdp.id_detalle_producto
                        WHERE pmdp.programa_produccion_id = %s
                        AND pmdp.id_producto_producir = %s
                        AND pmdp.activo = true
                        LIMIT 1
                    """, (programa_id, producto_id))
                    
                    resultado_busqueda = cur.fetchone()
                    if resultado_busqueda:
                        detalle_producto_id = resultado_busqueda[0]
                        if not pedido_mp_id:
                            pedido_mp_id = resultado_busqueda[1]
                        if not formula_id:
                            formula_id = resultado_busqueda[2]

                if not pedido_mp_id:
                    pedido_mp_id = programa_id

                # Generar número de orden
                cur.execute("SELECT COALESCE(MAX(id), 0) + 1 as next_id FROM orden_produccion_cabecera")
                next_id = cur.fetchone()[0]
                nro_orden = f"OP-{str(next_id).zfill(8)}"
                
                # INSERT orden cabecera
                sql_cabecera = """
                INSERT INTO orden_produccion_cabecera (
                    nro_orden, programa_produccion_id, pedido_mp_id, producto_id, 
                    formula_id, cantidad_planificada, unidad_medida,
                    fecha_inicio_solo, hora_inicio, fecha_fin_solo, hora_fin,
                    fecha_inicio, fecha_fin, observaciones, estado_id, usuario_creador_id, 
                    fecha_creacion, activo
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), TRUE
                )
                """
                
                cur.execute(sql_cabecera, (
                    nro_orden, programa_id, pedido_mp_id, producto_id, 
                    formula_id, cantidad_planificada, unidad_medida,
                    fecha_inicio_solo, hora_inicio, fecha_fin_solo, hora_fin,
                    fecha_hora_inicio, fecha_hora_fin, observaciones, estado_id, usuario_id
                ))
                # 2. Ahora actualizamos el detalle del programa vinculado

                sql_actualizar_detalle_programa = """
                    UPDATE programa_produccion_detalle 
                    SET estado_op = 'VINCULADO' 
                    WHERE id_programa = %s AND codigo_item = %s
                """
                # Ejecutamos con los datos que ya tenés en el método
                cur.execute(sql_actualizar_detalle_programa, (programa_id, producto_id))

                # 3. También actualizamos la cabecera del programa 
                # para que pase de 'PENDIENTE' a 'UTILIZADO' o 'EN PROCESO'
                sql_actualizar_cabecera_programa = """
                    UPDATE programa_produccion 
                    SET id_estado = 18  -- ID 6 suele ser 'UTILIZADO' o 'EN PROCESO' en tu tabla de estados
                    WHERE id_programa = %s
                """
                cur.execute(sql_actualizar_cabecera_programa, (programa_id,))
                
                # Obtener ID de la orden
                cur.execute("""
                    SELECT id FROM orden_produccion_cabecera 
                    WHERE nro_orden = %s AND activo = TRUE
                    ORDER BY fecha_creacion DESC LIMIT 1
                """, (nro_orden,))
                
                resultado = cur.fetchone()
                if not resultado:
                    raise Exception(f"No se pudo encontrar la orden recién creada: {nro_orden}")
                
                orden_id = resultado[0]
                print(f"✅ Orden creada: ID={orden_id}, Nro={nro_orden}")

                # ==================== 3. CREAR ETAPAS (SIN COMMIT) ====================
                print("\n📋 Paso 2: Creando etapas...")
                
                etapas_creadas = 0
                funcionarios_total = 0
                mapeo_etapas = {}
                
                for i, etapa in enumerate(etapas, 1):
                    etapa_base_id = etapa.get('etapa_base_id')
                    
                    # INSERT etapa
                    sql_etapa = """
                    INSERT INTO prod_orden_produccion_etapas (
                        orden_produccion_id, etapa_base_id, maquina_id,
                        fecha_inicio_solo, hora_inicio, fecha_fin_solo, hora_fin,
                        fecha_inicio, fecha_fin, estado_id, observaciones,
                        tiempo_estimado_min,
                        total_producido, total_merma, total_perdida, total_rechazado, activo
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 0, 0, 0, 0, TRUE)
                    """

                    cur.execute(sql_etapa, (
                        orden_id, etapa_base_id, etapa.get('maquina_id'),
                        etapa.get('fecha_inicio_solo'), etapa.get('hora_inicio'),
                        etapa.get('fecha_fin_solo'), etapa.get('hora_fin'),
                        etapa.get('fecha_inicio'), etapa.get('fecha_fin'),
                        etapa.get('estado_id', 1), etapa.get('observaciones', f'Etapa {i}'),
                        etapa.get('tiempo_estimado_min')  # ✅ NUEVO PARÁMETRO
                    ))
                    
                    # Obtener ID real de BD
                    cur.execute("""
                        SELECT id FROM prod_orden_produccion_etapas 
                        WHERE orden_produccion_id = %s AND activo = TRUE
                        ORDER BY id DESC LIMIT 1
                    """, (orden_id,))
                    
                    resultado_etapa = cur.fetchone()
                    if not resultado_etapa:
                        raise Exception(f"No se pudo obtener el ID de la etapa {i}")
                    
                    etapa_db_id = resultado_etapa[0]
                    mapeo_etapas[etapa_base_id] = etapa_db_id
                    
                    # Asignar funcionarios
                    funcionarios_ids = etapa.get('funcionarios_ids', [])
                    for funcionario_id in funcionarios_ids:
                        sql_funcionario = """
                        INSERT INTO prod_etapa_operarios (
                            etapa_id, funcionario_id, rol_en_etapa,
                            horas_trabajadas, fecha_asignacion, activo
                        ) VALUES (%s, %s, %s, %s, NOW(), TRUE)
                        """
                        cur.execute(sql_funcionario, (etapa_db_id, funcionario_id, 'Operario', 0))
                    
                    funcionarios_total += len(funcionarios_ids)
                    etapas_creadas += 1

                # ==================== 4. CREAR LOTES (SIN COMMIT) ====================
                print("\n📦 Paso 3: Creando lotes...")
                
                lotes_creados = 0
                from datetime import datetime
                
                for i, lote in enumerate(lotes, 1):
                    etapa_base_id_lote = lote.get('etapa_id')
                    
                    if etapa_base_id_lote not in mapeo_etapas:
                        raise Exception(f"No se encontró mapeo para etapa_id={etapa_base_id_lote}")
                    
                    etapa_db_id_real = mapeo_etapas[etapa_base_id_lote]
                    nro_lote = f"L-{datetime.now().strftime('%Y%m%d%H%M%S')}-{i}"
                    
                    # INSERT lote
                    sql_lote = """
                    INSERT INTO prod_lotes (
                        etapa_id, nro_lote, cantidad_lote,
                        fecha_inicio_solo, hora_inicio, fecha_fin_solo, hora_fin,
                        fecha_inicio, fecha_fin, aprobado
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, FALSE)
                    """
                    
                    cur.execute(sql_lote, (
                        etapa_db_id_real, nro_lote, lote.get('cantidad_planificada', 0),
                        lote.get('fecha_inicio_solo'), lote.get('hora_inicio'),
                        lote.get('fecha_fin_solo'), lote.get('hora_fin'),
                        lote.get('fecha_inicio'), lote.get('fecha_fin')
                    ))
                    
                    lotes_creados += 1

                # ==================== 5. CONSUMIR STOCK (SIN COMMIT) ====================
                print("\n🔄 Paso 4: Consumiendo stock automáticamente...")
                
                # Obtener depósito destino
                cur.execute("""
                    SELECT deposito_destino_id 
                    FROM pedido_materia_prima_cabecera 
                    WHERE id_pedido_mp = %s
                """, (pedido_mp_id,))
                
                resultado_deposito = cur.fetchone()
                if not resultado_deposito:
                    raise Exception(f'No se encontró depósito destino para pedido MP {pedido_mp_id}')

                deposito_id = resultado_deposito[0]
                
                # ✅ QUERY CORREGIDO - Obtener insumos del pedido
                cur.execute("""
                     SELECT 
                        pmdi.id_detalle_insumo,
                        pmdi.item_id,
                        pmdi.total_equivalente,
                        COALESCE(um_con.abreviatura, 'UND') AS unidad_medida,
                        i.descripcion,
                        um_ori.abreviatura as unidad_original
                    FROM pedido_materia_prima_detalle_insumos pmdi
                    INNER JOIN pedido_materia_prima_detalle_productos pmdp 
                        ON pmdi.id_detalle_producto = pmdp.id_detalle_producto
                    LEFT JOIN items i ON pmdi.item_id = i.codigo_item
                     LEFT JOIN unidad_medida um_ori ON um_ori.id = i.id_unidad_medida 
                    left join unidad_medida um_con on um_con.id =pmdi.id_unidad_conversion 
                    WHERE pmdp.id_pedido_mp = %s
                    AND pmdi.activo = TRUE
                """, (pedido_mp_id,))
                
                insumos_pedido = cur.fetchall()
                if not insumos_pedido:
                    raise Exception(f'No se encontraron insumos para el pedido MP {pedido_mp_id}')

                consumos_exitosos = 0
                consumos_fallidos = 0
                total_items_consumidos = 0
                EPSILON = 0.0001  # tolerancia de redondeo industrial

                # ✅ BUCLE CORREGIDO - Procesar cada insumo
                for insumo in insumos_pedido:
                    id_detalle_insumo = insumo[0]
                    item_id = insumo[1]
                    total_equivalente = float(insumo[2])        # 👈 CAMBIO: usar total_equivalente
                    unidad_medida = insumo[3]                   # Unidad convertida (NO usar)
                    descripcion = insumo[4] or f"Item {item_id}"
                    unidad_original = insumo[5]                 # 👈 NUEVO: unidad original
                    
                    # ✅ USAR total_equivalente como cantidad a solicitar
                    cantidad_solicitar = total_equivalente

                    print(f"🧪 Item {item_id}: {total_equivalente} {unidad_original}")

                    # Obtener lotes disponibles FIFO
                    cur.execute("""
                        SELECT id, lote, cantidad, fecha_vencimiento, precio_compra, fecha_compra
                        FROM stock_lote_deposito 
                        WHERE items_codigo = %s AND deposito_id = %s AND cantidad > 0
                        ORDER BY fecha_compra ASC, fecha_vencimiento ASC
                    """, (item_id, deposito_id))

                    lotes_disponibles = cur.fetchall()
                    if not lotes_disponibles:
                        raise Exception(f'Sin stock disponible para item {item_id} - {descripcion}')

                    cantidad_restante = cantidad_solicitar
                    cantidad_total_consumida = 0

                    # Consumir lotes FIFO
                    for lote in lotes_disponibles:
                        if cantidad_restante <= 0:
                            break

                        stock_lote_id = lote[0]
                        lote_numero = lote[1]
                        cantidad_disponible = float(lote[2])
                        fecha_vencimiento = lote[3]
                        precio_compra = float(lote[4]) if lote[4] else 0

                        cantidad_a_consumir = min(cantidad_restante, cantidad_disponible)
                        stock_antes = cantidad_disponible
                        stock_despues = stock_antes - cantidad_a_consumir

                        # ✅ INSERT CORREGIDO - Usar datos originales
                        cur.execute("""
                            INSERT INTO prod_consumos_detalle_mp (
                                orden_produccion_id, id_detalle_insumo, stock_lote_deposito_id,
                                items_codigo, deposito_id, cantidad_planificada, cantidad_consumida, 
                                unidad_medida, lote_consumido, fecha_vencimiento, precio_compra,
                                stock_antes_consumo, stock_despues_consumo, movimiento_realizado,
                                observaciones, usuario_registro_id, activo
                            ) VALUES (
                                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, TRUE,
                                %s, %s, TRUE
                            )
                        """, (
                            orden_id, id_detalle_insumo, stock_lote_id, item_id, deposito_id,
                            total_equivalente,          # 👈 CAMBIO: cantidad_planificada con total_equivalente
                            cantidad_a_consumir,        # cantidad_consumida (igual)
                            unidad_original,            # 👈 CAMBIO: unidad_medida con unidad_original
                            lote_numero, fecha_vencimiento, precio_compra,
                            stock_antes, stock_despues,
                            f'Consumo: {total_equivalente} {unidad_original}',  # 👈 MEJORADO
                            usuario_id
                        ))

                        # UPDATE stock
                        cur.execute("""
                            UPDATE stock_lote_deposito 
                            SET cantidad = %s
                            WHERE id = %s
                        """, (stock_despues, stock_lote_id))

                        cantidad_restante -= cantidad_a_consumir
                        cantidad_total_consumida += cantidad_a_consumir
                        total_items_consumidos += cantidad_a_consumir

                        costo_lote = cantidad_a_consumir * precio_compra
                        print(f"   ✅ {cantidad_a_consumir} {unidad_original} × ₲{precio_compra:.2f} = ₲{costo_lote:.2f}")

                    # Verificar consumo completo
                    if 0 < cantidad_restante <= EPSILON:
                        print(f"⚠️ Diferencia menor a EPSILON ignorada ({cantidad_restante} {unidad_original})")
                        cantidad_restante = 0

                    # --- Si realmente falta stock ---
                    if cantidad_restante > EPSILON:
                        raise Exception(
                            f'Stock insuficiente para item {item_id}. '
                            f'Faltaron {round(cantidad_restante, 4)} {unidad_original}'
                        )
                    
                    consumos_exitosos += 1

                # ==================== 6. COMMIT ÚNICO AL FINAL ✅ ====================
                con.commit()
                
                print(f"\n🔄 Paso 5: Generando ciclos físicos automáticamente...")
                resultado_ciclos = self.generar_ciclos_fisicos_automaticos(orden_id)

                if not resultado_ciclos.get('success'):
                    print(f"⚠️ Advertencia: {resultado_ciclos.get('message')}")
                
                print(f"\n🎉 ORDEN {nro_orden} CREADA Y STOCK CONSUMIDO EXITOSAMENTE:")
                print(f"   📋 ID: {orden_id}")
                print(f"   🏭 Etapas: {etapas_creadas}")
                print(f"   📦 Lotes: {lotes_creados}")
                print(f"   👥 Funcionarios: {funcionarios_total}")
                print(f"   🧪 Insumos consumidos: {consumos_exitosos}")
                print(f"   📊 Total items: {total_items_consumidos}")
                
                return {
                    'success': True,
                    'orden_id': orden_id,
                    'nro_orden': nro_orden,
                    'message': f'Orden {nro_orden} creada exitosamente con consumo automático de stock',
                    'resumen': {
                        'etapas_creadas': etapas_creadas,
                        'lotes_programados': lotes_creados,
                        'funcionarios_asignados': funcionarios_total,
                        'consumos_exitosos': consumos_exitosos,
                        'total_items_consumidos': total_items_consumidos,
                        'estado_consumo': 'exitoso',
                        'ciclos_fisicos_generados': resultado_ciclos.get('ciclos_generados', 0)
                    }
                }
                
            except Exception as e:
                if conexion:
                    con.rollback()
                    print(f"🔄 ROLLBACK ejecutado - Todas las operaciones canceladas")
                
                print(f"❌ ERROR CRÍTICO (OPERACIÓN CANCELADA): {str(e)}")
                return {
                    'success': False, 
                    'message': f'Error al crear orden (operación cancelada): {str(e)}'
                }
            finally:
                if conexion:
                    con.close()
                    print("🔌 Conexión cerrada")




    def obtener_etapas_orden(self, orden_id):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            # ✅ CONSULTA CORREGIDA - SUMA DE CICLOS DE ETAPA ANTERIOR
            cur.execute("""
                SELECT 
                    lc.id as ciclo_id,
                    lc.etapa_id,
                    eb.orden as orden,
                    eb.nombre as nombre,
                    lc.ciclo_numero,
                    lc.cantidad_planificada,
                    
                    -- ✅ CALCULAR DISPONIBLE REAL BASADO EN SUMA DE CICLOS DE ETAPA ANTERIOR
                    CASE 
                        WHEN eb.orden = 1 THEN lc.cantidad_planificada
                        ELSE COALESCE((
                            SELECT SUM(lc_anterior.cantidad_real_producida)
                            FROM prod_lotes_ciclos_fisicos lc_anterior
                            INNER JOIN prod_orden_produccion_etapas e_anterior ON lc_anterior.etapa_id = e_anterior.id
                            INNER JOIN prod_etapas_base eb_anterior ON eb_anterior.id = e_anterior.etapa_base_id
                            WHERE e_anterior.orden_produccion_id = e.orden_produccion_id
                            AND eb_anterior.orden = eb.orden - 1
                            AND e_anterior.activo = TRUE
                        ), lc.cantidad_planificada)
                    END as cantidad_disponible_real,
                    
                    COALESCE(lc.cantidad_real_producida, 0) as cantidad_real_producida,
                    lc.capacidad_fisica,
                    eb.tiempo_estimado_min,
                    lc.estado_id,
                    CASE 
                        WHEN lc.estado_id = 5 THEN 'pendiente'
                        WHEN lc.estado_id = 18 THEN 'en_proceso'
                        WHEN lc.estado_id = 17 THEN 'completado'
                        ELSE 'pausado'
                    END as ciclo_estado,
                    CONCAT(eb.nombre, ' - Ciclo ', lc.ciclo_numero) as titulo_ciclo,
                    m.nombre as maquina_nombre,
                    
                    -- ✅ DESPERDICIOS DEL CICLO ESPECÍFICO (NO DE LA ETAPA)
                    COALESCE((
                        SELECT SUM(re.cantidad_merma)
                        FROM prod_registros_etapa re
                        WHERE re.ciclo_fisico_id = lc.id
                        AND re.activo = TRUE
                    ), 0) as total_merma,
                    
                    COALESCE((
                        SELECT SUM(re.cantidad_rechazada)
                        FROM prod_registros_etapa re
                        WHERE re.ciclo_fisico_id = lc.id
                        AND re.activo = TRUE
                    ), 0) as total_rechazado,
                    
                    COALESCE((
                        SELECT SUM(re.cantidad_perdida)
                        FROM prod_registros_etapa re
                        WHERE re.ciclo_fisico_id = lc.id
                        AND re.activo = TRUE
                    ), 0) as total_perdida
                    
                FROM prod_lotes_ciclos_fisicos lc
                INNER JOIN prod_orden_produccion_etapas e ON lc.etapa_id = e.id
                INNER JOIN prod_etapas_base eb ON e.etapa_base_id = eb.id
                LEFT JOIN prod_maquinas m ON e.maquina_id = m.id
                WHERE e.orden_produccion_id = %s
                AND e.activo = TRUE
                ORDER BY eb.orden, lc.ciclo_numero
            """, (orden_id,))

            columnas = [col[0] for col in cur.description]
            filas = cur.fetchall()
            
            return [dict(zip(columnas, fila)) for fila in filas]

        except Exception as e:
            print(f"❌ Error obtener_etapas_orden: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            cur.close()
            con.close()


    def generar_ciclos_fisicos_automaticos(self, orden_id):
        """
        Genera ciclos físicos automáticamente basado en capacidades reales de máquinas
        ✅ CORREGIDO: Procesos manuales también respetan capacidad configurada
        """
        conexion = None
        try:
            print(f"🔄 Generando ciclos físicos para orden {orden_id}...")
            
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            
            # Obtener etapas y lotes de la orden
            cur.execute("""
                SELECT 
                    l.id as lote_id,
                    l.etapa_id,
                    opc.cantidad_planificada as cantidad_lote,  
                    e.orden_produccion_id,
                    e.maquina_id,
                    eb.nombre as etapa_nombre,
                    COALESCE(m.capacidad_lote, 12500) as capacidad_fisica,
                    COALESCE(m.tiempo_por_lote_min, 60) as tiempo_estimado
                FROM prod_lotes l
                INNER JOIN prod_orden_produccion_etapas e ON l.etapa_id = e.id
                INNER JOIN prod_etapas_base eb ON e.etapa_base_id = eb.id
                INNER JOIN orden_produccion_cabecera opc ON e.orden_produccion_id = opc.id  
                LEFT JOIN prod_maquinas m ON e.maquina_id = m.id
                WHERE e.orden_produccion_id = %s
                ORDER BY eb.orden ASC
            """, (orden_id,))
            
            etapas_lotes = cur.fetchall()
            print(f"🔍 DEBUG - Consulta devolvió {len(etapas_lotes)} filas")
            total_ciclos_generados = 0
            
            for i, etapa_lote in enumerate(etapas_lotes):
                try:
                    print(f"\n🔍 DEBUG - Procesando fila {i+1}: {etapa_lote}")
                    
                    lote_id = etapa_lote[0]
                    etapa_id = etapa_lote[1] 
                    cantidad_total = float(etapa_lote[2])
                    maquina_id = etapa_lote[4]
                    etapa_nombre = etapa_lote[5]
                    capacidad_fisica = float(etapa_lote[6])
                    tiempo_estimado = int(etapa_lote[7])
                    
                    print(f"   Variables extraídas: lote_id={lote_id}, cantidad={cantidad_total}, maquina_id={maquina_id}")
                    print(f"   Etapa: {etapa_nombre}, Capacidad: {capacidad_fisica}, Tiempo: {tiempo_estimado}")
                    
                    # ✅ CORRECCIÓN PRINCIPAL - LÓGICA UNIFICADA
                    # Tanto manuales como automáticas usan la misma lógica
                    num_ciclos = max(1, math.ceil(cantidad_total / capacidad_fisica))
                    capacidad_por_ciclo = capacidad_fisica
                    
                    if maquina_id is None:
                        print(f"   🔧 {etapa_nombre}: MANUAL - {num_ciclos} ciclos de {capacidad_fisica} cada uno")
                    else:
                        print(f"   🤖 {etapa_nombre}: AUTOMÁTICO - {num_ciclos} ciclos de {capacidad_fisica} cada uno")
                    
                    print(f"   📊 Cálculo: {cantidad_total} ÷ {capacidad_fisica} = {num_ciclos} ciclos")
                    print(f"   Generando {num_ciclos} ciclos...")
                    
                    # Generar ciclos individuales
                    for ciclo_num in range(1, num_ciclos + 1):
                        print(f"   📦 Insertando ciclo {ciclo_num}/{num_ciclos}...")
                        
                        # Calcular cantidad para este ciclo específico
                        if ciclo_num == num_ciclos:
                            # Último ciclo puede ser parcial
                            cantidad_ciclo = cantidad_total - (capacidad_por_ciclo * (ciclo_num - 1))
                        else:
                            cantidad_ciclo = capacidad_por_ciclo
                        
                        # Asegurar que la cantidad no sea negativa
                        cantidad_ciclo = max(cantidad_ciclo, 0)
                        
                        print(f"      Valores a insertar: lote_id={lote_id}, etapa_id={etapa_id}, orden_id={orden_id}")
                        print(f"      ciclo_numero={ciclo_num}, capacidad_fisica={capacidad_fisica}, cantidad_planificada={cantidad_ciclo}")
                        
                        # INSERT ciclo físico
                        cur.execute("""
                            INSERT INTO prod_lotes_ciclos_fisicos (
                                lote_id, etapa_id, orden_produccion_id, ciclo_numero,
                                capacidad_fisica, cantidad_planificada, tiempo_estimado_min,
                                estado, observaciones
                            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """, (
                            lote_id, etapa_id, orden_id, ciclo_num,
                            capacidad_fisica, cantidad_ciclo, tiempo_estimado,
                            'pendiente', f'Ciclo {ciclo_num} de {num_ciclos} - Auto generado'
                        ))
                        
                        total_ciclos_generados += 1
                        print(f"   ✅ Ciclo {ciclo_num} insertado correctamente")
                        
                    print(f"   ✅ Etapa {etapa_nombre} completada - {num_ciclos} ciclos generados")
                
                except Exception as error_etapa:
                    print(f"❌ ERROR en fila {i+1}: {str(error_etapa)}")
                    import traceback
                    traceback.print_exc()
                    continue
            
            con.commit()
            
            print(f"✅ Generados {total_ciclos_generados} ciclos físicos para orden {orden_id}")
            return {
                'success': True,
                'ciclos_generados': total_ciclos_generados,
                'message': f'Se generaron {total_ciclos_generados} ciclos físicos automáticamente'
            }
            
        except Exception as e:
            if conexion:
                con.rollback()
            print(f"❌ Error generando ciclos físicos: {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'message': f'Error al generar ciclos: {str(e)}'
            }
        finally:
            if conexion:
                con.close()
                    

    def obtener_orden_completa_para_pdf(self, orden_id):
        """
        Obtiene todos los datos necesarios para generar el PDF de la orden de producción
        ✅ CORREGIDO: Tiempos calculados desde ciclos físicos reales
        ✅ NUEVO: Cálculo de costo de mano de obra
        """
        conexion = None
        try:
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            
            # ==================== CONSTANTES SALARIO MÍNIMO PARAGUAY ====================
            # Vigente desde 01/07/2025 - Decreto N° 4.122
            SALARIO_MINIMO_MENSUAL = 2899048  # Gs.
            HORAS_LABORALES_MES = 240  # 30 días * 8 horas
            COSTO_HORA_MINIMO = SALARIO_MINIMO_MENSUAL / HORAS_LABORALES_MES  # ≈ 12.079 Gs/hora
            COSTO_MINUTO_MINIMO = COSTO_HORA_MINIMO / 60  # ≈ 201.32 Gs/min
            
            # ==================== 1. CABECERA ====================
            cur.execute("""
                SELECT
                    opc.id, opc.nro_orden, opc.cantidad_planificada, 0 as cantidad_producida,
                    opc.unidad_medida, opc.fecha_inicio, opc.hora_inicio, opc.fecha_fin, opc.hora_fin,
                    opc.fecha_inicio_solo, opc.fecha_fin_solo,
                    opc.observaciones, opc.fecha_creacion, u.username, opc.estado_id,
                    pp.nombre_produccion as programa_nombre,
                    concat(' ( ',i.codigo_item ,' ) ', i.descripcion) as producto_descripcion,
                    e.descripcion as estado_nombre,
                    u.username as usuario_creador,
                    f.nombre_formula as formula_nombre
                FROM orden_produccion_cabecera opc
                LEFT JOIN programa_produccion pp ON pp.id_programa = opc.programa_produccion_id
                LEFT JOIN items i ON i.codigo_item = opc.producto_id
                LEFT JOIN estados e ON e.id = opc.estado_id
                LEFT JOIN usuarios u ON u.id_usuario = opc.usuario_creador_id
                LEFT JOIN cab_formula f ON f.id_formula = opc.formula_id
                WHERE opc.id = %s AND opc.activo = TRUE
            """, (orden_id,))
            
            cabecera_raw = cur.fetchone()
            if not cabecera_raw:
                return {'success': False, 'message': 'Orden no encontrada'}
            
            cabecera = {
                'id': cabecera_raw[0], 
                'nro_orden': cabecera_raw[1],
                'cantidad_planificada': float(cabecera_raw[2]) if cabecera_raw[2] else 0,
                'cantidad_producida': float(cabecera_raw[3]) if cabecera_raw[3] else 0,
                'unidad_medida': cabecera_raw[4] or 'Unidades', 
                'fecha_inicio': cabecera_raw[5].isoformat() if cabecera_raw[5] else None,
                'hora_inicio': format_time_field(cabecera_raw[6]),
                'fecha_fin': cabecera_raw[7].strftime('%d/%m/%Y %H:%M') if cabecera_raw[7] else None,
                'hora_fin': format_time_field(cabecera_raw[8]),
                'fecha_inicio_solo': cabecera_raw[9].strftime('%Y-%m-%d') if cabecera_raw[9] else None,
                'fecha_fin_solo': cabecera_raw[10].strftime('%Y-%m-%d') if cabecera_raw[10] else None,
                'observaciones': cabecera_raw[11], 
                'fecha_creacion': to_human_datetime(cabecera_raw[12]) if cabecera_raw[12] else None,
                'usuario_alta': cabecera_raw[13], 
                'estado_id': cabecera_raw[14],
                'programa_nombre': cabecera_raw[15], 
                'producto_descripcion': cabecera_raw[16],
                'estado_nombre': cabecera_raw[17], 
                'usuario_creador': cabecera_raw[18],
                'formula_nombre': cabecera_raw[19]
            }
            
            # ==================== 2. ETAPAS ====================
            cur.execute("""
                SELECT 
                    ope.id, 
                    eb.orden as numero,
                    eb.nombre, 
                    eb.descripcion, 
                    ope.estado_id,
                    e.descripcion as estado_nombre,
                    COALESCE(m.nombre, 'PROCESO MANUAL') as maquina_nombre,
                    ope.total_producido,
                    COALESCE(ope.tiempo_estimado_min, m.tiempo_por_lote_min, 60) as tiempo_estimado_min,
                    COALESCE(ope.total_merma, 0) as total_merma,
                    COALESCE(ope.total_rechazado, 0) as total_rechazado,
                    COALESCE(ope.total_perdida, 0) as total_perdida
                FROM prod_orden_produccion_etapas ope
                LEFT JOIN prod_etapas_base eb ON eb.id = ope.etapa_base_id
                LEFT JOIN estados e ON e.id = ope.estado_id
                LEFT JOIN prod_maquinas m ON m.id = ope.maquina_id
                WHERE ope.orden_produccion_id = %s AND ope.activo = TRUE
                ORDER BY eb.orden
            """, (orden_id,))
            
            etapas = []
            for row in cur.fetchall():
                etapas.append({
                    'id': row[0], 
                    'numero': row[1], 
                    'nombre': row[2], 
                    'descripcion': row[3],
                    'estado_id': row[4], 
                    'estado_nombre': row[5], 
                    'maquina_nombre': row[6],
                    'es_manual': row[6] == 'PROCESO MANUAL',
                    'total_producido': self.convert_decimal_to_float(row[7]),
                    'tiempo_estimado': f"{self.convert_decimal_to_float(row[8])} min" if row[8] else 'N/A',
                    'tiempo_estimado_min': self.convert_decimal_to_float(row[8]) if row[8] else None,
                    'total_merma': self.convert_decimal_to_float(row[9]),
                    'total_rechazado': self.convert_decimal_to_float(row[10]),
                    'total_perdida': self.convert_decimal_to_float(row[11]),
                    'num_operarios': 0,
                })
            
            # ==================== 3. CICLOS FÍSICOS ====================
            cur.execute("""
                SELECT 
                    cf.id, cf.etapa_id, cf.ciclo_numero, cf.capacidad_fisica,
                    cf.cantidad_planificada, cf.cantidad_real_producida, cf.estado,
                    cf.fecha_inicio, cf.fecha_fin, cf.observaciones, eb.nombre as etapa_nombre
                FROM prod_lotes_ciclos_fisicos cf
                LEFT JOIN prod_orden_produccion_etapas ope ON ope.id = cf.etapa_id
                LEFT JOIN prod_etapas_base eb ON eb.id = ope.etapa_base_id
                WHERE cf.orden_produccion_id = %s
                ORDER BY cf.etapa_id, cf.ciclo_numero
            """, (orden_id,))
            
            ciclos_fisicos = []
            for row in cur.fetchall():
                ciclos_fisicos.append({
                    'id': row[0], 
                    'etapa_id': row[1], 
                    'ciclo_numero': row[2], 
                    'capacidad_fisica': float(row[3]) if row[3] else 0,
                    'cantidad_planificada': float(row[4]) if row[4] else 0,
                    'cantidad_real_producida': float(row[5]) if row[5] else 0,
                    'estado': row[6], 
                    'fecha_inicio': to_human_datetime(row[7]),
                    'fecha_fin': to_human_datetime(row[8]),
                    'observaciones': row[9], 
                    'etapa_nombre': row[10]
                })
            
            # ==================== 4. OPERARIOS CON TIEMPO REAL Y COSTO MO ✅ ====================
            cur.execute("""
                SELECT
                    CONCAT(p.nombres, ' ', p.apellidos) as funcionario_nombre,
                    c.nombre as cargo,
                    eb.nombre as etapa_nombre,
                    peo.rol_en_etapa,
                    peo.fecha_asignacion,
                    -- ✅ TIEMPO REAL: Calculado desde ciclos físicos completados
                    COALESCE(ciclos_tiempo.total_minutos, 0) as minutos_trabajadas,
                    COALESCE(ciclos_tiempo.total_minutos / 60, 0) as horas_trabajadas,
                    COALESCE(ciclos_tiempo.total_ciclos, 0) as total_ciclos,
                    -- ✅ SALARIO: Obtener de funcionario o usar mínimo
                    COALESCE(f.salario, %s) as salario_base
                FROM prod_etapa_operarios peo
                INNER JOIN prod_orden_produccion_etapas ope ON peo.etapa_id = ope.id
                INNER JOIN prod_etapas_base eb ON eb.id = ope.etapa_base_id
                LEFT JOIN funcionarios f ON f.id = peo.funcionario_id
                LEFT JOIN personas p ON p.id_persona = f.persona_id
                LEFT JOIN cargos c ON c.id_cargo = f.cargo_id
                -- ✅ SUBCONSULTA: Obtener tiempo real de ciclos físicos por etapa
                LEFT JOIN LATERAL (
                    SELECT 
                        COUNT(cf.id) as total_ciclos,
                        SUM(EXTRACT(EPOCH FROM (cf.fecha_fin - cf.fecha_inicio)) / 60) as total_minutos
                    FROM prod_lotes_ciclos_fisicos cf
                    WHERE cf.etapa_id = ope.id
                    AND cf.estado = 'completado'
                    AND cf.fecha_fin IS NOT NULL
                ) ciclos_tiempo ON TRUE
                WHERE ope.orden_produccion_id = %s 
                AND peo.activo = TRUE
                ORDER BY eb.orden, p.apellidos, p.nombres
            """, (SALARIO_MINIMO_MENSUAL, orden_id,))
            
            operarios = []
            total_costo_mo = 0
            
            for row in cur.fetchall():
                minutos_trabajadas = round(float(row[5]), 2) if row[5] else 0
                salario_base = float(row[8]) if row[8] else SALARIO_MINIMO_MENSUAL
                
                # ✅ Calcular costo por hora proporcional al salario
                costo_hora = salario_base / HORAS_LABORALES_MES
                costo_minuto = costo_hora / 60
                
                # ✅ Costo MO = minutos trabajados * costo por minuto
                costo_mo = minutos_trabajadas * costo_minuto
                total_costo_mo += costo_mo
                
                operarios.append({
                    'funcionario_nombre': row[0] or 'N/A', 
                    'cargo': row[1], 
                    'etapa_nombre': row[2],
                    'rol_en_etapa': row[3], 
                    'fecha_asignacion': to_human_datetime(row[4]),
                    'minutos_trabajadas': minutos_trabajadas,
                    'horas_trabajadas': round(float(row[6]), 2) if row[6] else 0,
                    'total_ciclos': int(row[7]) if row[7] else 0,
                    'salario_base': redondear_guaranies(salario_base),
                    'costo_hora': redondear_guaranies(costo_hora),
                    'costo_mo': redondear_guaranies(costo_mo)
                })
            
            # ==================== 4.1 RESUMEN TIEMPO POR ETAPA (DESDE CICLOS FÍSICOS) ✅ ====================
            cur.execute("""
                SELECT
                    eb.nombre as etapa_nombre,
                    COUNT(DISTINCT peo.funcionario_id) as total_operarios,
                    COUNT(DISTINCT cf.id) as total_ciclos,
                    COALESCE(SUM(EXTRACT(EPOCH FROM (cf.fecha_fin - cf.fecha_inicio)) / 60), 0) as total_minutos,
                    COALESCE(SUM(EXTRACT(EPOCH FROM (cf.fecha_fin - cf.fecha_inicio)) / 3600), 0) as total_horas
                FROM prod_orden_produccion_etapas ope
                INNER JOIN prod_etapas_base eb ON eb.id = ope.etapa_base_id
                LEFT JOIN prod_lotes_ciclos_fisicos cf ON cf.etapa_id = ope.id 
                    AND cf.estado = 'completado'
                    AND cf.fecha_fin IS NOT NULL
                LEFT JOIN prod_etapa_operarios peo ON peo.etapa_id = ope.id AND peo.activo = TRUE
                WHERE ope.orden_produccion_id = %s 
                AND ope.activo = TRUE
                GROUP BY eb.id, eb.nombre, eb.orden
                ORDER BY eb.orden
            """, (orden_id,))
            
            resumen_horas_etapa = []
            for row in cur.fetchall():
                resumen_horas_etapa.append({
                    'etapa_nombre': row[0],
                    'total_operarios': row[1] or 0,
                    'total_ciclos': row[2] or 0,
                    'total_minutos': round(float(row[3]), 2) if row[3] else 0,
                    'total_horas': round(float(row[4]), 2) if row[4] else 0
                })
            
            # ==================== 5. CONSUMOS MP ====================
            cur.execute("""
                SELECT 
                    cmd.items_codigo, i.descripcion as descripcion_item, 
                    um.abreviatura as unidad_medida, cmd.cantidad_planificada,
                    COALESCE(cmd.cantidad_consumida, 0) as cantidad_consumida, 
                    cmd.lote_consumido,
                    COALESCE(sld.precio_compra, 0) as precio_compra
                FROM prod_consumos_detalle_mp cmd
                LEFT JOIN items i ON i.codigo_item = cmd.items_codigo
                LEFT JOIN stock_lote_deposito sld ON sld.id = cmd.stock_lote_deposito_id
                LEFT JOIN unidad_medida um ON um.id = i.id_unidad_medida 
                WHERE cmd.orden_produccion_id = %s AND cmd.activo = TRUE
                ORDER BY cmd.items_codigo
            """, (orden_id,))
            
            consumos_mp = []
            for row in cur.fetchall():
                consumos_mp.append({
                    'items_codigo': row[0], 
                    'descripcion_item': row[1], 
                    'unidad_medida': row[2],
                    'cantidad_planificada': float(row[3]) if row[3] else 0,
                    'cantidad_consumida': float(row[4]) if row[4] else 0,
                    'lote_consumido': row[5], 
                    'precio_compra': redondear_guaranies(row[6]) or 0
                })
            
            # ==================== 6. ESTADÍSTICAS ====================
            etapas_con_produccion = [e for e in etapas if e['total_producido'] > 0]
            if etapas_con_produccion:
                cantidad_total_producida = etapas_con_produccion[-1]['total_producido']
            else:
                cantidad_total_producida = 0

            cabecera['cantidad_producida'] = cantidad_total_producida
            
            for etapa in etapas:
                etapa['num_operarios'] = len([op for op in operarios if op['etapa_nombre'] == etapa['nombre']])
            
            total_etapas = len(etapas)
            etapas_completadas = len([e for e in etapas if e['estado_id'] in (17,)])
            porcentaje_completado = round((etapas_completadas / total_etapas * 100), 1) if total_etapas > 0 else 0
            total_operarios = len(set([op['funcionario_nombre'] for op in operarios if op['funcionario_nombre'] != 'N/A']))
            
            # ✅ Total horas desde resumen (tiempo real de ciclos)
            total_horas = sum([r['total_horas'] for r in resumen_horas_etapa])
            total_minutos = sum([r['total_minutos'] for r in resumen_horas_etapa])
            
            # ✅ Costo total de materia prima
            total_costo_mp = sum([mp['precio_compra'] * mp['cantidad_consumida'] for mp in consumos_mp])
            
            estadisticas = {
                'total_etapas': total_etapas, 
                'etapas_completadas': etapas_completadas,
                'porcentaje_completado': round(porcentaje_completado, 1),
                'total_operarios': total_operarios, 
                'total_horas_trabajadas': round(total_horas, 2),
                'total_minutos_trabajados': round(total_minutos, 2),
                'eficiencia': round(porcentaje_completado, 1),
                # ✅ NUEVO: Costos
                'total_costo_mo': redondear_guaranies(total_costo_mo),
                'total_costo_mp': redondear_guaranies(total_costo_mp),
                'costo_total_produccion': redondear_guaranies(total_costo_mo + total_costo_mp),
                'salario_minimo_vigente': SALARIO_MINIMO_MENSUAL
            }
            
            # ==================== RESULTADO FINAL ====================
            resultado = {
                'success': True,
                'cabecera': cabecera, 
                'etapas': etapas, 
                'ciclos_fisicos': ciclos_fisicos,
                'operarios': operarios,
                'resumen_horas_etapa': resumen_horas_etapa,
                'consumos_mp': consumos_mp, 
                'estadisticas': estadisticas
            }
            
            print(f"✅ Datos PDF obtenidos para orden {cabecera['nro_orden']}")
            print(f"   📋 Etapas: {len(etapas)}")
            print(f"   🔄 Ciclos: {len(ciclos_fisicos)}")  
            print(f"   👥 Operarios: {len(operarios)}")
            print(f"   ⏱️ Resumen horas: {len(resumen_horas_etapa)}")
            print(f"   🧪 Consumos MP: {len(consumos_mp)}")
            print(f"   📊 Cantidad producida total: {cantidad_total_producida}")
            print(f"   ⏱️ Tiempo total real: {total_minutos:.2f} min ({total_horas:.2f} hs)")
            print(f"   💰 Costo MO: Gs. {total_costo_mo:,.0f}")
            print(f"   💰 Costo MP: Gs. {total_costo_mp:,.0f}")
            print(f"   💰 Costo Total: Gs. {total_costo_mo + total_costo_mp:,.0f}")
            
            return resultado
            
        except Exception as e:
            print(f"❌ ERROR PDF: {str(e)}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'message': f'Error: {str(e)}'}
        finally:
            if conexion:
                con.close()


    def obtener_estadisticas_ordenes(self):
        """
        Obtiene estadísticas de órdenes para mostrar en las cards del dashboard
        """
        conexion = None
        try:
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            
            # Contar órdenes por estado
            cur.execute("""
                SELECT 
                COUNT(*) as total,
                COUNT(CASE WHEN estado_id = 5 THEN 1 END) as pendientes,
                COUNT(CASE WHEN estado_id = 18 THEN 1 END) as en_proceso,  -- ✅ CORREGIDO
                COUNT(CASE WHEN estado_id = 17 THEN 1 END) as completadas,
                COUNT(CASE WHEN estado_id = 7 THEN 1 END) as anuladas
            FROM orden_produccion_cabecera 
            WHERE activo = TRUE
            """)
            
            stats = cur.fetchone()
            
            estadisticas = {
                'total': stats[0] or 0,
                'pendientes': stats[1] or 0,
                'en_proceso': stats[2] or 0,
                'completadas': stats[3] or 0,
                'anuladas': stats[4] or 0
            }
            
            print(f"📊 Estadísticas calculadas: {estadisticas}")
            return estadisticas
            
        except Exception as e:
            print(f"❌ Error en estadísticas: {str(e)}")
            return {
                'total': 0,
                'pendientes': 0,
                'en_proceso': 0,
                'completadas': 0,
                'anuladas': 0
            }
        finally:
            if conexion:
                con.close()


    def listar_ordenes(self):
        """
        Lista todas las órdenes de producción desde orden_produccion_cabecera
        """
        conexion = None
        try:
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            
            # Query principal para obtener órdenes
            cur.execute("""
                SELECT 
                    opc.id,
                    opc.nro_orden,
                    opc.programa_produccion_id,
                    opc.pedido_mp_id,
                    opc.producto_id,
                    opc.formula_id,
                    opc.cantidad_planificada,
                    opc.unidad_medida,
                    opc.fecha_inicio_solo,
                    opc.hora_inicio,
                    opc.fecha_fin_solo,
                    opc.hora_fin,
                    opc.fecha_inicio,
                    opc.fecha_fin,
                    opc.observaciones,
                    opc.estado_id,
                    opc.usuario_creador_id,
                    opc.fecha_creacion,
                    
                    -- Información del programa
                    pp.nombre_produccion as programa_nombre,
                    
                    -- Información del producto
                    CONCAT('(', i.codigo_item, ') ', i.descripcion) as producto_descripcion,
                    
                    -- Estado
                    e.descripcion as estado_nombre,
                    
                    -- Usuario creador
                    u.username as usuario_creador,
                    
                    -- Fórmula
                    f.nombre_formula as formula_nombre,
                    
                    -- Contadores de etapas
                    COALESCE((
                        SELECT COUNT(*) 
                        FROM prod_orden_produccion_etapas ope 
                        WHERE ope.orden_produccion_id = opc.id AND ope.activo = TRUE
                    ), 0) as total_etapas,
                  COALESCE((
                    SELECT COUNT(*) 
                    FROM prod_orden_produccion_etapas ope 
                    WHERE ope.orden_produccion_id = opc.id 
                    AND ope.estado_id = 17  -- Estado Completado
                    AND ope.activo = TRUE
                ), 0) as etapas_completadas,
                  COALESCE((
                        SELECT ope.total_producido 
                        FROM prod_orden_produccion_etapas ope 
                        INNER JOIN prod_etapas_base eb ON ope.etapa_base_id = eb.id
                        WHERE ope.orden_produccion_id = opc.id AND ope.activo = TRUE
                        ORDER BY eb.orden DESC 
                        LIMIT 1
                    ), 0) as cantidad_producida
                FROM orden_produccion_cabecera opc
                LEFT JOIN programa_produccion pp ON pp.id_programa = opc.programa_produccion_id
                LEFT JOIN items i ON i.codigo_item = opc.producto_id
                LEFT JOIN estados e ON e.id = opc.estado_id
                LEFT JOIN usuarios u ON u.id_usuario = opc.usuario_creador_id
                LEFT JOIN cab_formula f ON f.id_formula = opc.formula_id
                
                WHERE opc.activo = TRUE
                ORDER BY opc.fecha_creacion DESC, opc.id DESC
            """)
            
            ordenes_raw = cur.fetchall()
            
            # Convertir a lista de diccionarios
            ordenes = []
            for row in ordenes_raw:
                orden = {
                    'id': row[0],
                    'nro_orden': row[1],
                    'programa_produccion_id': row[2],
                    'pedido_mp_id': row[3], 
                    'producto_id': row[4],
                    'formula_id': row[5],
                    'cantidad_planificada': row[6] or 0,
                    'unidad_medida': row[7] or 'Unidades',
                    'fecha_inicio_solo': row[8],
                    'hora_inicio': row[9],
                    'fecha_fin_solo': row[10],
                    'hora_fin': row[11],
                    'fecha_inicio': row[12],
                    'fecha_fin': row[13],
                    'observaciones': row[14],
                    'estado_id': row[15],
                    'usuario_creador_id': row[16],
                    'fecha_creacion': row[17],
                    'programa_nombre': row[18] or 'N/A',
                    'producto_descripcion': row[19] or 'Producto sin descripción',
                    'estado_nombre': row[20] or 'Sin estado',
                    'usuario_creador': row[21] or 'Sistema',
                    'formula_nombre': row[22] or 'Sin fórmula',
                    'total_etapas': row[23] or 0,
                    'etapas_completadas': row[24] or 0,
                    'cantidad_producida': row[25] or 0
                }
                ordenes.append(orden)
            
            print(f"✅ Órdenes obtenidas: {len(ordenes)}")
            return ordenes
            
        except Exception as e:
            print(f"❌ Error en listar_ordenes: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            if conexion:
                con.close()


    def obtener_litros_a_mezclar(self, pedido_mp_id):
        """Obtiene total de litros a mezclar (kg + lt) desde pedido MP"""
        if not pedido_mp_id:
            return None
        
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT SUM(pmpdi.total_equivalente)
                FROM pedido_materia_prima_detalle_insumos pmpdi
                JOIN items i ON pmpdi.item_id = i.codigo_item
                JOIN unidad_medida um ON um.id = i.id_unidad_medida
                WHERE pmpdi.id_pedido_mp = %s
                AND um.abreviatura IN ('kg', 'lt')
            """, (pedido_mp_id,))
            
            result = cur.fetchone()
            return float(result[0]) if result and result[0] else None
            
        except Exception as e:
            print(f"❌ Error obteniendo litros: {str(e)}")
            return None
        finally:
            if cur: cur.close()
            if con: con.close()








    def anular_orden(self, orden_id, motivo_anulacion, usuario_id):
        """
        Anula una Orden de Producción en estado Pendiente (5).
        ✅ Revierte stock automáticamente
        ✅ Todo en una sola transacción atómica
        """
        conexion = None
        try:
            print(f"🚫 Iniciando anulación de orden {orden_id}...")

            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()

            # ══════════════════════════════════════════════
            # 1. VERIFICAR QUE LA ORDEN EXISTE Y ESTÁ PENDIENTE
            # ══════════════════════════════════════════════
            cur.execute("""
                SELECT id, nro_orden, estado_id, pedido_mp_id
                FROM orden_produccion_cabecera
                WHERE id = %s AND activo = TRUE
            """, (orden_id,))

            orden = cur.fetchone()

            if not orden:
                return {
                    'success': False,
                    'message': f'No se encontró la orden con ID {orden_id}'
                }

            nro_orden  = orden[1]
            estado_id  = orden[2]
            pedido_mp_id = orden[3]

            if estado_id != 5:
                return {
                    'success': False,
                    'message': f'La orden {nro_orden} no está en estado Pendiente. No se puede anular.'
                }

            # ══════════════════════════════════════════════
            # 2. VERIFICAR QUE NO HAY CICLOS INICIADOS
            # ══════════════════════════════════════════════
            cur.execute("""
                SELECT COUNT(*)
                FROM prod_lotes_ciclos_fisicos cf
                WHERE cf.orden_produccion_id = %s
                AND cf.estado IN ('en_proceso', 'completado')
            """, (orden_id,))

            ciclos_activos = cur.fetchone()[0]

            if ciclos_activos > 0:
                return {
                    'success': False,
                    'message': f'La orden {nro_orden} tiene {ciclos_activos} ciclo(s) en proceso o completados. No se puede anular.'
                }

            # ══════════════════════════════════════════════
            # 3. REVERTIR STOCK (FIFO INVERSO)
            # ══════════════════════════════════════════════
            print(f"🔄 Revirtiendo stock para orden {nro_orden}...")

            cur.execute("""
                SELECT 
                    cmd.stock_lote_deposito_id,
                    cmd.cantidad_consumida,
                    cmd.items_codigo,
                    cmd.stock_antes_consumo
                FROM prod_consumos_detalle_mp cmd
                WHERE cmd.orden_produccion_id = %s
                AND cmd.activo = TRUE
            """, (orden_id,))

            consumos = cur.fetchall()
            stock_revertido = 0

            for consumo in consumos:
                stock_lote_id      = consumo[0]
                cantidad_consumida = float(consumo[1])
                items_codigo       = consumo[2]
                stock_antes        = float(consumo[3]) if consumo[3] else 0

                # Revertir stock sumando lo que se había descontado
                cur.execute("""
                    UPDATE stock_lote_deposito
                    SET cantidad = cantidad + %s
                    WHERE id = %s
                """, (cantidad_consumida, stock_lote_id))

                stock_revertido += cantidad_consumida
                print(f"   ✅ Item {items_codigo}: +{cantidad_consumida} devuelto al stock")

            print(f"   📊 Total stock revertido: {stock_revertido}")

            # ══════════════════════════════════════════════
            # 4. ANULAR CONSUMOS DE MP
            # ══════════════════════════════════════════════
            cur.execute("""
                UPDATE prod_consumos_detalle_mp
                SET activo = FALSE,
                    observaciones = CONCAT(
                        COALESCE(observaciones, ''), 
                        ' | ANULADO: ', %s
                    )
                WHERE orden_produccion_id = %s
                AND activo = TRUE
            """, (motivo_anulacion, orden_id))

            consumos_anulados = cur.rowcount
            print(f"   ✅ Consumos anulados: {consumos_anulados}")

            # ══════════════════════════════════════════════
            # 5. ANULAR CICLOS FÍSICOS
            # ══════════════════════════════════════════════
            cur.execute("""
                UPDATE prod_lotes_ciclos_fisicos
                SET estado = 'anulado',
                    observaciones = CONCAT(
                        COALESCE(observaciones, ''), 
                        ' | ANULADO: ', %s
                    )
                WHERE orden_produccion_id = %s
            """, (motivo_anulacion, orden_id))

            ciclos_anulados = cur.rowcount
            print(f"   ✅ Ciclos físicos anulados: {ciclos_anulados}")

            # ══════════════════════════════════════════════
            # 6. ANULAR LOTES
            # ══════════════════════════════════════════════
            cur.execute("""
                UPDATE prod_lotes
                SET aprobado = FALSE
                WHERE etapa_id IN (
                    SELECT id FROM prod_orden_produccion_etapas
                    WHERE orden_produccion_id = %s
                    AND activo = TRUE
                )
            """, (orden_id,))

            lotes_anulados = cur.rowcount
            print(f"   ✅ Lotes anulados: {lotes_anulados}")

            # ══════════════════════════════════════════════
            # 7. ANULAR OPERARIOS DE ETAPAS
            # ══════════════════════════════════════════════
            cur.execute("""
                UPDATE prod_etapa_operarios
                SET activo = FALSE
                WHERE etapa_id IN (
                    SELECT id FROM prod_orden_produccion_etapas
                    WHERE orden_produccion_id = %s
                    AND activo = TRUE
                )
            """, (orden_id,))

            operarios_anulados = cur.rowcount
            print(f"   ✅ Operarios desasignados: {operarios_anulados}")

            # ══════════════════════════════════════════════
            # 8. ANULAR ETAPAS
            # ══════════════════════════════════════════════
            cur.execute("""
                UPDATE prod_orden_produccion_etapas
                SET estado_id = 14,
                    activo    = FALSE
                WHERE orden_produccion_id = %s
                AND activo = TRUE
            """, (orden_id,))

            etapas_anuladas = cur.rowcount
            print(f"   ✅ Etapas anuladas: {etapas_anuladas}")

            # ══════════════════════════════════════════════
            # 9. ANULAR CABECERA
            # ══════════════════════════════════════════════
            cur.execute("""
                UPDATE orden_produccion_cabecera
                SET estado_id    = 14,
                    observaciones = CONCAT(
                        COALESCE(observaciones, ''), 
                        ' | ANULADO por usuario ', %s,
                        ': ', %s
                    )
                WHERE id = %s
            """, (str(usuario_id), motivo_anulacion, orden_id))

            print(f"   ✅ Cabecera anulada: {nro_orden}")

            # ══════════════════════════════════════════════
            # 10. COMMIT ÚNICO
            # ══════════════════════════════════════════════
            con.commit()

            print(f"\n🎉 ORDEN {nro_orden} ANULADA EXITOSAMENTE")
            print(f"   🔄 Stock revertido:      {stock_revertido}")
            print(f"   🧪 Consumos anulados:    {consumos_anulados}")
            print(f"   🔄 Ciclos anulados:      {ciclos_anulados}")
            print(f"   📦 Lotes anulados:       {lotes_anulados}")
            print(f"   👥 Operarios removidos:  {operarios_anulados}")
            print(f"   🏭 Etapas anuladas:      {etapas_anuladas}")

            return {
                'success': True,
                'message': f'Orden {nro_orden} anulada correctamente',
                'nro_orden': nro_orden,
                'resumen': {
                    'stock_revertido'    : stock_revertido,
                    'consumos_anulados'  : consumos_anulados,
                    'ciclos_anulados'    : ciclos_anulados,
                    'lotes_anulados'     : lotes_anulados,
                    'operarios_removidos': operarios_anulados,
                    'etapas_anuladas'    : etapas_anuladas
                }
            }

        except Exception as e:
            if conexion:
                con.rollback()
                print(f"🔄 ROLLBACK ejecutado")
            print(f"❌ ERROR al anular orden {orden_id}: {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'message': f'Error al anular orden: {str(e)}'
            }
        finally:
            if conexion:
                con.close()
                print("🔌 Conexión cerrada")
                
    def get_all_ordenes(self):
        """
        Obtiene todas las órdenes de producción con información completa
        para reportes genéricos
        """
        conexion = None
        try:
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            
            query = """
                SELECT 
                    opc.id,
                    opc.nro_orden,
                    opc.fecha_inicio_solo as fecha_emision,
                    opc.cantidad_planificada,
                    -- Cantidad producida de última etapa
                    COALESCE((
                        SELECT ope.total_producido 
                        FROM prod_orden_produccion_etapas ope 
                        INNER JOIN prod_etapas_base eb ON ope.etapa_base_id = eb.id
                        WHERE ope.orden_produccion_id = opc.id AND ope.activo = TRUE
                        ORDER BY eb.orden DESC 
                        LIMIT 1
                    ), 0) as cantidad_producida,
                    opc.estado_id,
                    e.descripcion as descripcion_estado,
                    i.codigo_item as codigo_producto,
                    i.descripcion as descripcion_producto,
                    -- Máquina de primera etapa (puede ser NULL si es manual)
                    COALESCE(
                        (SELECT m.nombre 
                        FROM prod_orden_produccion_etapas ope2
                        LEFT JOIN prod_maquinas m ON m.id = ope2.maquina_id
                        WHERE ope2.orden_produccion_id = opc.id AND ope2.activo = TRUE
                        ORDER BY ope2.id ASC LIMIT 1
                        ), 
                        'PROCESO MANUAL'
                    ) as descripcion_maquina,
                    opc.producto_id,
                    pp.nombre_produccion as programa_nombre
                FROM orden_produccion_cabecera opc
                LEFT JOIN estados e ON e.id = opc.estado_id
                LEFT JOIN items i ON i.codigo_item = opc.producto_id
                LEFT JOIN programa_produccion pp ON pp.id_programa = opc.programa_produccion_id
                WHERE opc.activo = TRUE
                ORDER BY opc.fecha_creacion DESC
            """
            
            cur.execute(query)
            rows = cur.fetchall()
            
            ordenes = []
            for row in rows:
                ordenes.append({
                    'id_orden_produccion': row[0],
                    'nro_orden_produccion': row[1],
                    'fecha_emision': str(row[2]) if row[2] else '',
                    'cantidad_planificada': float(row[3]) if row[3] else 0,
                    'cantidad_producida': float(row[4]) if row[4] else 0,
                    'id_estado': row[5],
                    'descripcion_estado': row[6] if row[6] else '',
                    'codigo_producto': row[7] if row[7] else '',
                    'descripcion_producto': row[8] if row[8] else '',
                    'descripcion_maquina': row[9] if row[9] else '',
                    'id_producto': row[10],
                    'programa_nombre': row[11] if row[11] else ''
                })
            
            return ordenes
            
        except Exception as e:
            print(f"Error en get_all_ordenes: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            if conexion:
                con.close()
from app.conexion.Conexion import Conexion
from datetime import datetime
import math  # ✅ AGREGAR ESTA LÍNEA
from app.rutas.referencial.sistema.complementos.fechas import to_iso_date, from_iso_date, to_human_date,to_human_datetime,format_time_field
from app.rutas.referencial.sistema.complementos.complementos import redondear_guaranies, redondear_dos_decimales
class OrdenProduccionDao:
    """
    DAO transaccional para manejar toda la lógica de una Orden de Producción:
    - Cabecera
    - Etapas
    - Asignación de operarios (previa al inicio)
    - Generación de lotes (al iniciar)
    """


    
    def convert_decimal_to_float(selft, obj):
        """Convierte Decimal a float de forma segura"""
        from decimal import Decimal
        if isinstance(obj, Decimal):
            return float(obj)
        return obj if obj is not None else 0

    # ------------------------------------------------------------
    # 1️⃣ CREAR CABECERA (GENERAR NRO_ORDEN AUTOMÁTICO)
    # ------------------------------------------------------------
    def crearCabecera(self, data):
        """
        Crea una nueva cabecera de orden de producción.
        El nro_orden se genera automáticamente basado en el ID retornado.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            # Insertar cabecera sin nro_orden
            cur.execute("""
                INSERT INTO orden_produccion_cabecera (
                    programa_produccion_id, pedido_mp_id,
                    producto_id, formula_id, cantidad_planificada,
                    unidad_medida, fecha_inicio, fecha_fin,
                    estado_id, usuario_creador_id,
                    fecha_creacion, activo
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), TRUE)
                RETURNING id;
            """, (
                data.get('programa_produccion_id'),
                data.get('pedido_mp_id'),
                data.get('producto_id'),
                data.get('formula_id'),
                data.get('cantidad_planificada'),
                data.get('unidad_medida'),
                data.get('fecha_inicio'),
                data.get('fecha_fin'),
                data.get('estado_id'),
                data.get('usuario_creador_id')
            ))
            id_orden = cur.fetchone()[0]

            # Generar nro_orden = OP-00000123
            nro_orden = f"OP-{str(id_orden).zfill(8)}"
            cur.execute("""
                UPDATE orden_produccion_cabecera
                SET nro_orden = %s
                WHERE id = %s;
            """, (nro_orden, id_orden))

            con.commit()
            return {"success": True, "id_orden": id_orden, "nro_orden": nro_orden}
        except Exception as e:
            con.rollback()
            print(f"❌ Error en crearCabecera: {str(e)}")
            return {"success": False, "error": str(e)}
        finally:
            if cur: cur.close()
            if con: con.close()

    # ------------------------------------------------------------
    # 2️⃣ REGISTRAR ETAPAS (ANTES DEL INICIO)
    # ------------------------------------------------------------
    def registrarEtapa(self, data):
        """
        Inserta una etapa planificada para una orden.
        No se produce nada aún (modo planificación).
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                INSERT INTO prod_orden_produccion_etapas (
                    orden_produccion_id, etapa_base_id, maquina_id,
                    fecha_inicio, fecha_fin, estado_id,
                    observaciones, total_producido,
                    total_merma, total_perdida, total_rechazado, activo
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, 0, 0, 0, 0, TRUE)
                RETURNING id;
            """, (
                data.get('orden_produccion_id'),
                data.get('etapa_base_id'),
                data.get('maquina_id'),
                data.get('fecha_inicio'),
                data.get('fecha_fin'),
                data.get('estado_id'),
                data.get('observaciones')
            ))
            id_etapa = cur.fetchone()[0]
            con.commit()
            return {"success": True, "id_etapa": id_etapa}
        except Exception as e:
            con.rollback()
            print(f"❌ Error en registrarEtapa: {str(e)}")
            return {"success": False, "error": str(e)}
        finally:
            if cur: cur.close()
            if con: con.close()

    # ------------------------------------------------------------
    # 3️⃣ ASIGNAR OPERARIOS (ANTES DEL INICIO)
    # ------------------------------------------------------------
    def asignarOperariosPlanificados(self, lista_operarios):
        """
        Asigna varios operarios a etapas planificadas (antes del inicio real).
        lista_operarios = [
            {'etapa_id': 1, 'funcionario_id': 4, 'rol_en_etapa': 'Operario', 'horas_trabajadas': 0},
            {...}
        ]
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            for op in lista_operarios:
                cur.execute("""
                    INSERT INTO prod_etapa_operarios (
                        etapa_id, funcionario_id, rol_en_etapa,
                        horas_trabajadas, fecha_asignacion, activo
                    )
                    VALUES (%s, %s, %s, %s, NOW(), TRUE);
                """, (
                    op.get('etapa_id'),
                    op.get('funcionario_id'),
                    op.get('rol_en_etapa'),
                    op.get('horas_trabajadas', 0)
                ))
            con.commit()
            return {"success": True}
        except Exception as e:
            con.rollback()
            print(f"❌ Error en asignarOperariosPlanificados: {str(e)}")
            return {"success": False, "error": str(e)}
        finally:
            if cur: cur.close()
            if con: con.close()

    # ------------------------------------------------------------
    # 4️⃣ GENERAR LOTES (AL INICIAR PRODUCCIÓN)
    # ------------------------------------------------------------
    def generarLotesInicio(self, id_orden):
        """
        Genera lotes automáticamente para cada etapa de la orden.
        Se ejecuta solo cuando la orden pasa a estado 'En Producción'.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT id FROM prod_orden_produccion_etapas
                WHERE orden_produccion_id = %s AND activo = TRUE;
            """, (id_orden,))
            etapas = cur.fetchall()
            if not etapas:
                return {"success": False, "error": "No hay etapas registradas."}

            for e in etapas:
                etapa_id = e[0]
                nro_lote = f"L-{datetime.now().strftime('%Y%m%d%H%M%S')}-{etapa_id}"
                cur.execute("""
                    INSERT INTO prod_lotes (etapa_id, nro_lote, cantidad_lote, fecha_inicio, fecha_fin, aprobado)
                    VALUES (%s, %s, 0, NOW(), NULL, FALSE);
                """, (etapa_id, nro_lote))
            
            con.commit()
            return {"success": True, "lotes_creados": len(etapas)}
        except Exception as e:
            con.rollback()
            print(f"❌ Error en generarLotesInicio: {str(e)}")
            return {"success": False, "error": str(e)}
        finally:
            if cur: cur.close()
            if con: con.close()

    # ------------------------------------------------------------
    # 5️⃣ CONSULTA COMPLETA
    # ------------------------------------------------------------
    def obtenerOrdenCompleta(self, id_orden):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("SELECT * FROM orden_produccion_cabecera WHERE id = %s;", (id_orden,))
            cabecera = cur.fetchone()

            cur.execute("SELECT * FROM prod_orden_produccion_etapas WHERE orden_produccion_id = %s;", (id_orden,))
            etapas = cur.fetchall()

            cur.execute("""
                SELECT eo.* FROM prod_etapa_operarios eo
                JOIN prod_orden_produccion_etapas e ON eo.etapa_id = e.id
                WHERE e.orden_produccion_id = %s;
            """, (id_orden,))
            operarios = cur.fetchall()

            cur.execute("""
                SELECT l.* FROM prod_lotes l
                JOIN prod_orden_produccion_etapas e ON l.etapa_id = e.id
                WHERE e.orden_produccion_id = %s;
            """, (id_orden,))
            lotes = cur.fetchall()

            return {
                "cabecera": cabecera,
                "etapas": etapas,
                "operarios": operarios,
                "lotes": lotes
            }
        except Exception as e:
            print(f"Error en obtenerOrdenCompleta: {str(e)}")
            return None
        finally:
            cur.close()
            con.close()


    def verificar_stock_disponible_orden(self, pedido_mp_id):
            """
            Método para verificar si hay stock suficiente antes de crear una orden
            ✅ CORREGIDO: SQL arreglado para match con estructura real
            """
            conexion = None
            try:
                conexion = Conexion()
                con = conexion.getConexion()
                cur = con.cursor()
                
                # Obtener depósito destino
                cur.execute("""
                    SELECT deposito_destino_id 
                    FROM pedido_materia_prima_cabecera 
                    WHERE id_pedido_mp = %s
                """, (pedido_mp_id,))
                
                resultado_deposito = cur.fetchone()
                if not resultado_deposito:
                    return {
                        'success': False,
                        'message': f'No se encontró depósito para pedido MP {pedido_mp_id}'
                    }
                
                deposito_id = resultado_deposito[0]
                
                # ✅ SQL CORREGIDO - Verificar stock para cada insumo
                cur.execute("""
                    SELECT 
                        pmdi.item_id,
                        pmdi.total_equivalente,
                        pmdi.unidad_medida,
                        ic.descripcion,
                        COALESCE(SUM(sld.cantidad), 0) as stock_disponible
                    FROM pedido_materia_prima_detalle_insumos pmdi
                    INNER JOIN pedido_materia_prima_detalle_productos pmdp 
                        ON pmdi.id_detalle_producto = pmdp.id_detalle_producto
                    LEFT JOIN item_catalogo ic ON pmdi.item_id = ic.codigo_item
                    LEFT JOIN stock_lote_deposito sld ON pmdi.item_id = sld.items_codigo 
                        AND sld.deposito_id = %s AND sld.cantidad > 0
                    WHERE pmdp.id_pedido_mp = %s
                    AND pmdi.activo = 'V'
                    GROUP BY pmdi.item_id, pmdi.total_equivalente, pmdi.unidad_medida, ic.descripcion
                    ORDER BY pmdi.item_id
                """, (deposito_id, pedido_mp_id))
                
                verificaciones = cur.fetchall()
                
                items_sin_stock = []
                items_con_stock_insuficiente = []
                items_ok = []
                
                for item in verificaciones:
                    item_id = item[0]
                    cantidad_requerida = float(item[1])
                    unidad_medida = item[2]
                    descripcion = item[3] or f"Item {item_id}"
                    stock_disponible = float(item[4])
                    
                    if stock_disponible == 0:
                        items_sin_stock.append({
                            'item_id': item_id,
                            'descripcion': descripcion,
                            'cantidad_requerida': cantidad_requerida,
                            'unidad_medida': unidad_medida,
                            'stock_disponible': stock_disponible
                        })
                    elif stock_disponible < cantidad_requerida:
                        items_con_stock_insuficiente.append({
                            'item_id': item_id,
                            'descripcion': descripcion,
                            'cantidad_requerida': cantidad_requerida,
                            'unidad_medida': unidad_medida,
                            'stock_disponible': stock_disponible,
                            'faltante': cantidad_requerida - stock_disponible
                        })
                    else:
                        items_ok.append({
                            'item_id': item_id,
                            'descripcion': descripcion,
                            'cantidad_requerida': cantidad_requerida,
                            'unidad_medida': unidad_medida,
                            'stock_disponible': stock_disponible
                        })
                
                stock_suficiente = len(items_sin_stock) == 0 and len(items_con_stock_insuficiente) == 0
                
                return {
                    'success': True,
                    'stock_suficiente': stock_suficiente,
                    'deposito_id': deposito_id,
                    'items_ok': items_ok,
                    'items_sin_stock': items_sin_stock,
                    'items_stock_insuficiente': items_con_stock_insuficiente,
                    'resumen': {
                        'total_items': len(verificaciones),
                        'items_ok': len(items_ok),
                        'items_problemas': len(items_sin_stock) + len(items_con_stock_insuficiente)
                    }
                }
                
            except Exception as e:
                return {
                    'success': False, 
                    'message': f'Error al verificar stock: {str(e)}'
                }
            finally:
                if conexion:
                    con.close()

 



    def crear_orden_con_etapas_y_consumo_stock(self, programa_id, producto_id, cantidad_planificada, 
                                               unidad_medida, fecha_inicio_solo, hora_inicio,
                                               fecha_fin_solo, hora_fin, fecha_hora_inicio, fecha_hora_fin,
                                               formula_id, pedido_mp_id, estado_id, observaciones, etapas, 
                                               lotes, usuario_id, necesidades_mp=None):
        """
        Método integrado que crea una orden completa Y consume stock automáticamente
        """
        try:
            print(f"🚀 CREANDO ORDEN CON CONSUMO AUTOMÁTICO DE STOCK")
            
            # ==================== 1. CREAR ORDEN NORMAL ====================
            resultado_orden = self.crear_orden_con_etapas_y_lotes(
                programa_id, producto_id, cantidad_planificada, 
                unidad_medida, fecha_inicio_solo, hora_inicio,
                fecha_fin_solo, hora_fin, fecha_hora_inicio, fecha_hora_fin,
                formula_id, pedido_mp_id, estado_id, observaciones, etapas, 
                lotes, usuario_id, necesidades_mp
            )
            
            if not resultado_orden.get('success'):
                return resultado_orden
            
            orden_id = resultado_orden.get('orden_id')
            nro_orden = resultado_orden.get('nro_orden')
            
            # ==================== 2. CONSUMIR STOCK AUTOMÁTICAMENTE ====================
            print(f"\n🔄 Procediendo a consumir stock para orden {nro_orden}...")
            
            resultado_consumo = self.consumir_stock_al_crear_orden(orden_id, pedido_mp_id, usuario_id)
            
            # ==================== 3. RESULTADO COMBINADO ====================
            return {
                'success': True,
                'orden_id': orden_id,
                'nro_orden': nro_orden,
                'message': f'Orden {nro_orden} creada y stock consumido automáticamente',
                'resumen': {
                    **resultado_orden.get('resumen', {}),
                    'consumo_stock': resultado_consumo
                }
            }
            
        except Exception as e:
            print(f"❌ ERROR CRÍTICO en crear_orden_con_etapas_y_consumo_stock: {str(e)}")
            return {
                'success': False, 
                'message': f'Error al crear orden con consumo de stock: {str(e)}'
            }

    def obtener_resumen_consumos_orden(self, orden_id):
        """
        Método para obtener resumen de consumos de una orden
        """
        conexion = None
        try:
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            
            cur.execute("""
                SELECT 
                    c.items_codigo,
                    c.descripcion_item,
                    SUM(c.cantidad_consumida) as total_consumido,
                    c.unidad_medida,
                    COUNT(DISTINCT c.stock_lote_deposito_id) as lotes_usados,
                    MIN(c.fecha_creacion) as primera_fecha_consumo,
                    MAX(c.fecha_creacion) as ultima_fecha_consumo,
                    SUM(c.precio_compra * c.cantidad_consumida) as costo_total
                FROM prod_consumos_detalle_mp c
                WHERE c.orden_produccion_id = %s 
                  AND c.activo = true
                GROUP BY c.items_codigo, c.descripcion_item, c.unidad_medida
                ORDER BY c.items_codigo
            """, (orden_id,))
            
            consumos = cur.fetchall()
            
            return {
                'success': True,
                'consumos': [
                    {
                        'items_codigo': row[0],
                        'descripcion_item': row[1],
                        'total_consumido': float(row[2]),
                        'unidad_medida': row[3],
                        'lotes_usados': row[4],
                        'primera_fecha_consumo': row[5],
                        'ultima_fecha_consumo': row[6],
                        'costo_total': float(row[7]) if row[7] else 0
                    } for row in consumos
                ]
            }
            
        except Exception as e:
            return {
                'success': False, 
                'message': f'Error al obtener resumen de consumos: {str(e)}'
            }
        finally:
            if conexion:
                con.close()

    def verificar_stock_disponible_orden(self, pedido_mp_id):
        """
        Método para verificar si hay stock suficiente antes de crear una orden
        """
        conexion = None
        try:
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            
            # Obtener depósito destino
            cur.execute("""
                SELECT deposito_destino_id 
                FROM pedido_materia_prima_cabecera 
                WHERE id_pedido_mp = %s
            """, (pedido_mp_id,))
            
            resultado_deposito = cur.fetchone()
            if not resultado_deposito:
                return {
                    'success': False,
                    'message': f'No se encontró depósito para pedido MP {pedido_mp_id}'
                }
            
            deposito_id = resultado_deposito[0]
            
            # Verificar stock para cada insumo
            cur.execute("""
                SELECT 
                    pmdi.item_id,
                    pmdi.cantidad_solicitar,
                    ic.descripcion,
                    COALESCE(SUM(sld.cantidad), 0) as stock_disponible
                FROM pedido_materia_prima_detalle_insumos pmdi
                INNER JOIN pedido_materia_prima_detalle_productos pmdp 
                    ON pmdi.id_detalle_producto = pmdp.id_detalle_producto
                LEFT JOIN item_catalogo ic ON pmdi.item_id = ic.codigo_item
                LEFT JOIN stock_lote_deposito sld ON pmdi.item_id = sld.items_codigo 
                    AND sld.deposito_id = %s AND sld.cantidad > 0
                WHERE pmdp.id_pedido_mp = %s
                  AND pmdi.activo = 'V'
                GROUP BY pmdi.item_id, pmdi.cantidad_solicitar, ic.descripcion
                ORDER BY pmdi.item_id
            """, (deposito_id, pedido_mp_id))
            
            verificaciones = cur.fetchall()
            
            items_sin_stock = []
            items_con_stock_insuficiente = []
            items_ok = []
            
            for item in verificaciones:
                item_id = item[0]
                cantidad_requerida = float(item[1])
                descripcion = item[2] or f"Item {item_id}"
                stock_disponible = float(item[3])
                
                if stock_disponible == 0:
                    items_sin_stock.append({
                        'item_id': item_id,
                        'descripcion': descripcion,
                        'cantidad_requerida': cantidad_requerida,
                        'stock_disponible': stock_disponible
                    })
                elif stock_disponible < cantidad_requerida:
                    items_con_stock_insuficiente.append({
                        'item_id': item_id,
                        'descripcion': descripcion,
                        'cantidad_requerida': cantidad_requerida,
                        'stock_disponible': stock_disponible,
                        'faltante': cantidad_requerida - stock_disponible
                    })
                else:
                    items_ok.append({
                        'item_id': item_id,
                        'descripcion': descripcion,
                        'cantidad_requerida': cantidad_requerida,
                        'stock_disponible': stock_disponible
                    })
            
            stock_suficiente = len(items_sin_stock) == 0 and len(items_con_stock_insuficiente) == 0
            
            return {
                'success': True,
                'stock_suficiente': stock_suficiente,
                'deposito_id': deposito_id,
                'items_ok': items_ok,
                'items_sin_stock': items_sin_stock,
                'items_stock_insuficiente': items_con_stock_insuficiente,
                'resumen': {
                    'total_items': len(verificaciones),
                    'items_ok': len(items_ok),
                    'items_problemas': len(items_sin_stock) + len(items_con_stock_insuficiente)
                }
            }
            
        except Exception as e:
            return {
                'success': False, 
                'message': f'Error al verificar stock: {str(e)}'
            }
        finally:
            if conexion:
                con.close()

    def crear_orden_con_etapas_y_lotes_pk_vieja(self, programa_id, producto_id, cantidad_planificada, 
                                        unidad_medida, fecha_inicio_solo, hora_inicio,
                                        fecha_fin_solo, hora_fin, fecha_hora_inicio, fecha_hora_fin,
                                        formula_id, pedido_mp_id, estado_id, observaciones, etapas, 
                                        lotes, usuario_id, necesidades_mp=None):
            """
            Método integrado que crea una orden completa con etapas y lotes
            ✅ CORREGIDO: Etapas se crean en estado limpio (NULL/0)
            """
            conexion = None
            try:
                print(f"🔍 Creando orden de producción:")
                print(f"   📦 Programa: {programa_id}, Producto: {producto_id}")
                print(f"   🔢 Cantidad: {cantidad_planificada} {unidad_medida}")
                print(f"   🔬 Fórmula recibida: {formula_id}")
                print(f"   📋 Pedido MP recibido: {pedido_mp_id}")
                print(f"   📅 Fecha inicio separada: {fecha_inicio_solo} a las {hora_inicio}")
                print(f"   📅 Fecha fin separada: {fecha_fin_solo} a las {hora_fin}")
                print(f"   🏭 Etapas recibidas: {len(etapas) if etapas else 0}")
                print(f"   📦 Lotes recibidos: {len(lotes) if lotes else 0}")

                # Validaciones básicas
                if not programa_id or not producto_id:
                    return {'success': False, 'message': 'Programa y producto son obligatorios'}
                
                if not etapas:
                    return {'success': False, 'message': 'Debe definir al menos una etapa de producción'}
                
                if not lotes:
                    return {'success': False, 'message': 'Debe definir al menos un lote'}

                conexion = Conexion()
                con = conexion.getConexion()
                cur = con.cursor()
                
                # ==================== 1. CREAR ORDEN CABECERA ====================
                print("\n📝 Insertando orden en orden_produccion_cabecera...")
                
                # ✅ USAR VALORES RECIBIDOS DEL FRONTEND
                detalle_producto_id = None
                
                # Solo buscar detalle_producto_id si no tenemos los datos necesarios
                if not formula_id or not pedido_mp_id:
                    print(f"   🔍 Buscando datos faltantes para programa {programa_id} y producto {producto_id}")
                    cur.execute("""
                        SELECT 
                            pmdp.id_detalle_producto,
                            pmdp.id_pedido_mp,
                            pmdi.id_detalle_formula
                        FROM pedido_materia_prima_detalle_productos pmdp
                        LEFT JOIN pedido_materia_prima_detalle_insumos pmdi ON pmdi.id_detalle_producto = pmdp.id_detalle_producto
                        WHERE pmdp.programa_produccion_id = %s
                        AND pmdp.id_producto_producir = %s
                        AND pmdp.activo = true
                        LIMIT 1
                    """, (programa_id, producto_id))
                    
                    resultado_busqueda = cur.fetchone()
                    if resultado_busqueda:
                        detalle_producto_id = resultado_busqueda[0]
                        if not pedido_mp_id:
                            pedido_mp_id = resultado_busqueda[1]
                        if not formula_id:
                            formula_id = resultado_busqueda[2]
                        print(f"   ✅ Datos completados desde BD:")
                        print(f"      detalle_producto_id: {detalle_producto_id}")
                        print(f"      pedido_mp_id: {pedido_mp_id}")
                        print(f"      formula_id: {formula_id}")

                # Fallbacks
                if not pedido_mp_id:
                    pedido_mp_id = programa_id
                    print(f"   ⚠️ Fallback: pedido_mp_id = programa_id = {pedido_mp_id}")

                # Obtener próximo número de orden
                cur.execute("SELECT COALESCE(MAX(id), 0) + 1 as next_id FROM orden_produccion_cabecera")
                next_id = cur.fetchone()[0]
                nro_orden = f"OP-{str(next_id).zfill(8)}"
                
                print(f"   📝 Valores finales a insertar:")
                print(f"      programa_produccion_id: {programa_id}")
                print(f"      pedido_mp_id: {pedido_mp_id}")
                print(f"      producto_id: {producto_id}")
                print(f"      formula_id: {formula_id}")
                print(f"      cantidad: {cantidad_planificada}")
                print(f"      nro_orden: {nro_orden}")
                
                # SQL de inserción
                sql_cabecera = """
                INSERT INTO orden_produccion_cabecera (
                    nro_orden, programa_produccion_id, pedido_mp_id, producto_id, 
                    formula_id, cantidad_planificada, unidad_medida,
                    fecha_inicio_solo, hora_inicio,
                    fecha_fin_solo, hora_fin,
                    fecha_inicio, fecha_fin,
                    observaciones, estado_id, usuario_creador_id, 
                    fecha_creacion, activo
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), TRUE
                )
                """
                
                cur.execute(sql_cabecera, (
                    nro_orden, programa_id, pedido_mp_id, producto_id, 
                    formula_id, cantidad_planificada, unidad_medida,
                    fecha_inicio_solo, hora_inicio,
                    fecha_fin_solo, hora_fin,
                    fecha_hora_inicio, fecha_hora_fin,
                    observaciones, estado_id, usuario_id
                ))
                
                # Obtener ID de la orden
                cur.execute("""
                    SELECT id FROM orden_produccion_cabecera 
                    WHERE nro_orden = %s AND activo = TRUE
                    ORDER BY fecha_creacion DESC 
                    LIMIT 1
                """, (nro_orden,))
                
                resultado = cur.fetchone()
                if resultado:
                    orden_id = resultado[0]
                    print(f"✅ Orden creada exitosamente: ID={orden_id}, Nro={nro_orden}")
                else:
                    raise Exception(f"No se pudo encontrar la orden recién creada con número {nro_orden}")

                # ==================== 1.5. PROCESAR INSUMOS ====================
                if detalle_producto_id:
                    print(f"\n🧪 Procesando necesidades de materia prima...")
                    print(f"   🔍 Detalle producto: {detalle_producto_id}, Fórmula: {formula_id}")
                    
                    cur.execute("""
                        SELECT 
                            pmdi.id_detalle_insumo,
                            pmdi.id_item,
                            pmdi.cantidad_solicitar,
                            pmdi.id_unidad_conversion,
                            pmdi.total_equivalente,
                            pmdi.id_detalle_formula
                        FROM pedido_materia_prima_detalle_insumos pmdi
                        WHERE pmdi.id_detalle_producto = %s
                        AND pmdi.activo = 'V'
                        ORDER BY pmdi.id_detalle_insumo
                    """, (detalle_producto_id,))
                    
                    insumos_formula = cur.fetchall()
                    print(f"   📋 Insumos encontrados: {len(insumos_formula)}")
                    
                    for insumo in insumos_formula:
                        detalle_insumo_id = insumo[0]
                        item_id = insumo[1]
                        cantidad_base = float(insumo[2]) if insumo[2] else 0
                        unidad_conversion = insumo[3]
                        total_equivalente = float(insumo[4]) if insumo[4] else 0
                        detalle_formula = insumo[5]
                        
                        cantidad_necesaria = cantidad_base * cantidad_planificada
                        total_equiv_orden = total_equivalente * cantidad_planificada
                        
                        print(f"      🧪 Item {item_id} (Fórmula: {detalle_formula})")
                        print(f"         Cantidad base: {cantidad_base} x {cantidad_planificada} = {cantidad_necesaria}")
                        print(f"         Total equivalente: {total_equiv_orden}")
                    
                    print(f"   ✅ Procesados {len(insumos_formula)} insumos para la orden")
                else:
                    print(f"   ⚠️ Sin detalle_producto_id - saltando procesamiento de insumos")

                # ==================== 2. CREAR ETAPAS CON MAPEO ✅ CORREGIDO ====================
                print(f"\n📋 Procesando {len(etapas)} etapas...")
                
                etapas_creadas = 0
                funcionarios_total = 0
                # ✅ DICCIONARIO PARA MAPEAR etapa_base_id -> etapa_db_id
                mapeo_etapas = {}
                
                for i, etapa in enumerate(etapas, 1):
                    # ✅ OBTENER etapa_base_id del frontend
                    etapa_base_id = etapa.get('etapa_base_id')
                    
                    print(f"   🔸 Etapa {i} (base_id={etapa_base_id}) - Creando en estado PENDIENTE")
                    
                    # ✅ SQL CORREGIDO - INSERTAR ETAPA CON TODOS LOS CAMPOS EN NULL/0
                    sql_etapa = """
                    INSERT INTO prod_orden_produccion_etapas (
                        orden_produccion_id, 
                        etapa_base_id, 
                        maquina_id,
                        estado_id,                  -- ✅ Siempre 1 (Pendiente) al crear
                        fecha_inicio,               -- ✅ NULL
                        fecha_inicio_solo,          -- ✅ NULL
                        hora_inicio,                -- ✅ NULL
                        fecha_fin,                  -- ✅ NULL
                        fecha_fin_solo,             -- ✅ NULL
                        hora_fin,                   -- ✅ NULL
                        total_producido,            -- ✅ 0
                        total_merma,                -- ✅ 0
                        total_perdida,              -- ✅ 0
                        total_rechazado,            -- ✅ 0
                        observaciones,              -- ✅ NULL
                        usuario_modificador_id,     -- ✅ NULL
                        activo
                    ) VALUES (
                        %s,      -- orden_produccion_id
                        %s,      -- etapa_base_id
                        %s,      -- maquina_id
                        5,       -- estado_id = 5 (Pendiente)
                        NULL,    -- fecha_inicio
                        NULL,    -- fecha_inicio_solo
                        NULL,    -- hora_inicio
                        NULL,    -- fecha_fin
                        NULL,    -- fecha_fin_solo
                        NULL,    -- hora_fin
                        0,       -- total_producido
                        0,       -- total_merma
                        0,       -- total_perdida
                        0,       -- total_rechazado
                        NULL,    -- observaciones
                        NULL,    -- usuario_modificador_id
                        TRUE     -- activo
                    )
                    """
                    
                    # ✅ EJECUTAR CON SOLO 3 PARÁMETROS
                    cur.execute(sql_etapa, (
                        orden_id,
                        etapa_base_id,
                        etapa.get('maquina_id')
                    ))
                    
                    # ✅ OBTENER EL ID REAL DE BD
                    cur.execute("""
                        SELECT id FROM prod_orden_produccion_etapas 
                        WHERE orden_produccion_id = %s AND activo = TRUE
                        ORDER BY id DESC 
                        LIMIT 1
                    """, (orden_id,))
                    
                    resultado_etapa = cur.fetchone()
                    if resultado_etapa:
                        etapa_db_id = resultado_etapa[0]
                        # ✅ CREAR MAPEO: etapa_base_id -> etapa_db_id
                        mapeo_etapas[etapa_base_id] = etapa_db_id
                        print(f"   ✅ Etapa {i} creada: base_id={etapa_base_id} -> DB_ID={etapa_db_id}")
                    else:
                        raise Exception(f"No se pudo obtener el ID de la etapa {i}")
                    
                    # Asignar funcionarios
                    funcionarios_ids = etapa.get('funcionarios_ids', [])
                    if funcionarios_ids:
                        print(f"      👥 Asignando {len(funcionarios_ids)} funcionarios...")
                        
                        for funcionario_id in funcionarios_ids:
                            sql_funcionario = """
                            INSERT INTO prod_etapa_operarios (
                                etapa_id, funcionario_id, rol_en_etapa,
                                horas_trabajadas, fecha_asignacion, activo
                            ) VALUES (%s, %s, %s, %s, NOW(), TRUE)
                            """
                            cur.execute(sql_funcionario, (
                                etapa_db_id,  # ✅ Usar ID real de BD
                                funcionario_id, 
                                'Operario',
                                0
                            ))
                        
                        funcionarios_total += len(funcionarios_ids)
                        print(f"      ✅ {len(funcionarios_ids)} funcionarios asignados")
                    
                    etapas_creadas += 1

                # ✅ DEBUG: Mostrar mapeo completo
                print(f"\n🗺️ Mapeo de etapas:")
                for etapa_base, etapa_db in mapeo_etapas.items():
                    print(f"   Etapa base {etapa_base} -> DB ID {etapa_db}")

                # ==================== 3. CREAR LOTES CON MAPEO CORRECTO ✅ ====================
                print(f"\n📦 Procesando {len(lotes)} lotes...")
                
                lotes_creados = 0
                from datetime import datetime
                
                for i, lote in enumerate(lotes, 1):
                    # ✅ OBTENER etapa_id del frontend (es etapa_base_id)
                    etapa_base_id_lote = lote.get('etapa_id')
                    
                    # ✅ MAPEAR A ID REAL DE BD
                    if etapa_base_id_lote in mapeo_etapas:
                        etapa_db_id_real = mapeo_etapas[etapa_base_id_lote]
                        print(f"   📦 Lote {i} para etapa_base_id={etapa_base_id_lote} -> etapa_db_id={etapa_db_id_real}")
                    else:
                        print(f"   ❌ ERROR: No se encontró mapeo para etapa_id={etapa_base_id_lote}")
                        print(f"   📋 Etapas disponibles en mapeo: {list(mapeo_etapas.keys())}")
                        continue  # Saltar este lote
                    
                    print(f"      ⏰ {lote.get('fecha_inicio_solo')} {lote.get('hora_inicio')} -> {lote.get('fecha_fin_solo')} {lote.get('hora_fin')}")
                    
                    # Generar número de lote único
                    nro_lote = f"L-{datetime.now().strftime('%Y%m%d%H%M%S')}-{i}"
                    
                    # ✅ SQL para insertar lote con etapa_id correcto
                    sql_lote = """
                    INSERT INTO prod_lotes (
                        etapa_id, nro_lote, cantidad_lote,
                        fecha_inicio_solo, hora_inicio, fecha_fin_solo, hora_fin,
                        fecha_inicio, fecha_fin, aprobado
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, FALSE)
                    """
                    
                    cur.execute(sql_lote, (
                        etapa_db_id_real,  # ✅ USAR ID REAL DE BD
                        nro_lote,
                        lote.get('cantidad_planificada', 0),
                        lote.get('fecha_inicio_solo'),
                        lote.get('hora_inicio'),
                        lote.get('fecha_fin_solo'),
                        lote.get('hora_fin'),
                        lote.get('fecha_inicio'),
                        lote.get('fecha_fin')
                    ))
                    
                    print(f"   ✅ Lote {i} creado con etapa_db_id={etapa_db_id_real}")
                    lotes_creados += 1

                # ==================== 4. PROCESAR NECESIDADES MP ADICIONALES ====================
                if necesidades_mp:
                    print(f"\n🧪 Procesando {len(necesidades_mp)} necesidades adicionales de materia prima...")

                # Confirmar transacción
                con.commit()
                
                print(f"\n🎉 ORDEN {nro_orden} CREADA EXITOSAMENTE:")
                print(f"   📋 ID: {orden_id}")
                print(f"   📅 Inicio: {fecha_inicio_solo} a las {hora_inicio}")
                print(f"   🏭 Etapas: {etapas_creadas}")
                print(f"   📦 Lotes: {lotes_creados}")
                print(f"   👥 Funcionarios: {funcionarios_total}")
                if formula_id:
                    print(f"   🧪 Fórmula: {formula_id}")
                if pedido_mp_id:
                    print(f"   📋 Pedido MP: {pedido_mp_id}")
                
                return {
                    'success': True,
                    'orden_id': orden_id,
                    'nro_orden': nro_orden,
                    'message': f'Orden {nro_orden} creada exitosamente con {etapas_creadas} etapas y {lotes_creados} lotes',
                    'resumen': {
                        'etapas_creadas': etapas_creadas,
                        'lotes_programados': lotes_creados,
                        'funcionarios_asignados': funcionarios_total
                    }
                }
                
            except Exception as e:
                if conexion:
                    con.rollback()
                print(f"❌ ERROR CRÍTICO al crear orden completa: {str(e)}")
                return {
                    'success': False, 
                    'message': f'Error al crear orden: {str(e)}'
                }
            finally:
                if conexion:
                    con.close()
                    print("🔌 Conexión cerrada")

    def crear_orden_con_etapas_y_consumo_stock_robusto(self, programa_id, producto_id, cantidad_planificada, 
                                                       unidad_medida, fecha_inicio_solo, hora_inicio,
                                                       fecha_fin_solo, hora_fin, fecha_hora_inicio, fecha_hora_fin,
                                                       formula_id, pedido_mp_id, estado_id, observaciones, etapas, 
                                                       lotes, usuario_id, necesidades_mp=None):
        """
        Método integrado ROBUSTO que crea una orden Y TRATA de consumir stock
        ✅ SI FALLA EL CONSUMO, LA ORDEN SE CREA IGUAL
        """
        try:
            print(f"🚀 CREANDO ORDEN CON INTENTO DE CONSUMO AUTOMÁTICO DE STOCK")
            
            # ==================== 1. CREAR ORDEN NORMAL (SIEMPRE) ====================
            resultado_orden = self.crear_orden_con_etapas_y_lotes(
                programa_id, producto_id, cantidad_planificada, 
                unidad_medida, fecha_inicio_solo, hora_inicio,
                fecha_fin_solo, hora_fin, fecha_hora_inicio, fecha_hora_fin,
                formula_id, pedido_mp_id, estado_id, observaciones, etapas, 
                lotes, usuario_id, necesidades_mp
            )
            
            if not resultado_orden.get('success'):
                return resultado_orden
            
            orden_id = resultado_orden.get('orden_id')
            nro_orden = resultado_orden.get('nro_orden')
            
            print(f"✅ Orden {nro_orden} creada exitosamente. Procediendo con consumo de stock...")
            
            # ==================== 2. INTENTAR CONSUMIR STOCK (NO CRÍTICO) ====================
            try:
                resultado_consumo = self.consumir_stock_al_crear_orden(orden_id, pedido_mp_id, usuario_id)
                
                if resultado_consumo.get('success'):
                    print(f"✅ Stock consumido exitosamente para orden {nro_orden}")
                    mensaje_final = f'Orden {nro_orden} creada y stock consumido automáticamente'
                    estado_consumo = 'exitoso'
                else:
                    print(f"⚠️ Error en consumo de stock pero orden {nro_orden} ya está creada")
                    mensaje_final = f'Orden {nro_orden} creada. ADVERTENCIA: {resultado_consumo.get("message", "Error en consumo de stock")}'
                    estado_consumo = 'fallido'
                    
            except Exception as e_consumo:
                print(f"❌ Error crítico en consumo de stock: {str(e_consumo)}")
                resultado_consumo = {
                    'success': False,
                    'consumos_exitosos': 0,
                    'consumos_fallidos': 0,
                    'message': f'Error crítico: {str(e_consumo)}',
                    'tipo_error': 'excepcion'
                }
                mensaje_final = f'Orden {nro_orden} creada. ERROR: No se pudo consumir stock automáticamente'
                estado_consumo = 'error_critico'
            
            # ==================== 3. RESULTADO COMBINADO ====================
            return {
                'success': True,
                'orden_id': orden_id,
                'nro_orden': nro_orden,
                'message': mensaje_final,
                'resumen': {
                    **resultado_orden.get('resumen', {}),
                    'consumo_stock': resultado_consumo,
                    'estado_consumo': estado_consumo
                }
            }
            
        except Exception as e:
            print(f"❌ ERROR CRÍTICO en crear_orden_con_etapas_y_consumo_stock_robusto: {str(e)}")
            return {
                'success': False, 
                'message': f'Error al crear orden: {str(e)}'
            }

    def consumir_stock_al_crear_orden(self, orden_id, pedido_mp_id, usuario_id):
        """
        Consume automáticamente el stock de materias primas al crear la orden.
        ✅ Actualizado: etapa_id ahora es opcional (NULL permitido).
        ✅ Incluye control de errores robusto.
        """
        conexion = None
        try:
            print(f"\n🔄 INICIANDO CONSUMO AUTOMÁTICO DE STOCK...")
            print(f"   📋 Orden ID: {orden_id}")
            print(f"   📦 Pedido MP ID: {pedido_mp_id}")

            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()

            # ==================== 1️⃣ OBTENER DEPÓSITO DESTINO ====================
            cur.execute("""
                SELECT deposito_destino_id 
                FROM pedido_materia_prima_cabecera 
                WHERE id_pedido_mp = %s
            """, (pedido_mp_id,))
            
            resultado_deposito = cur.fetchone()
            if not resultado_deposito:
                return {
                    'success': False,
                    'message': f'No se encontró depósito destino para pedido MP {pedido_mp_id}',
                    'tipo_error': 'configuracion'
                }

            deposito_id = resultado_deposito[0]
            print(f"   🏪 Depósito destino: {deposito_id}")

            # ==================== 2️⃣ OBTENER INSUMOS DEL PEDIDO ====================
            cur.execute("""
                SELECT 
                    pmdi.id_detalle_insumo,
                    pmdi.item_id,
                    pmdi.cantidad_solicitar,
                    COALESCE(um.abreviatura, 'UND') AS unidad_medida,
                    i.descripcion
                FROM pedido_materia_prima_detalle_insumos pmdi
                INNER JOIN pedido_materia_prima_detalle_productos pmdp 
                    ON pmdi.id_detalle_producto = pmdp.id_detalle_producto
                LEFT JOIN items i ON pmdi.item_id = i.codigo_item
                LEFT JOIN unidad_medida um ON um.id = pmdi.id_unidad_conversion 
                WHERE pmdp.id_pedido_mp = %s
                AND pmdi.activo = TRUE
            """, (pedido_mp_id,))
            
            insumos_pedido = cur.fetchall()
            print(f"   📋 Insumos encontrados: {len(insumos_pedido)}")

            if not insumos_pedido:
                return {
                    'success': False,
                    'message': f'No se encontraron insumos para el pedido MP {pedido_mp_id}',
                    'tipo_error': 'sin_insumos'
                }

            consumos_exitosos = 0
            consumos_fallidos = 0
            total_items_consumidos = 0
            detalles_consumo = []
            errores_criticos = []

            # ==================== 3️⃣ PROCESAR CADA INSUMO ====================
            for insumo in insumos_pedido:
                id_detalle_insumo = insumo[0]
                item_id = insumo[1]
                cantidad_solicitar = float(insumo[2])
                unidad_medida = insumo[3]
                descripcion = insumo[4] or f"Item {item_id}"

                print(f"\n      🧪 Procesando item {item_id}: {descripcion}")
                print(f"         Cantidad a consumir: {cantidad_solicitar} {unidad_medida}")

                try:
                    # ==================== 3.1 OBTENER LOTES DISPONIBLES FIFO ====================
                    cur.execute("""
                        SELECT id, lote, cantidad, fecha_vencimiento, precio_compra, fecha_compra
                        FROM stock_lote_deposito 
                        WHERE items_codigo = %s 
                        AND deposito_id = %s 
                        AND cantidad > 0
                        ORDER BY fecha_compra ASC, fecha_vencimiento ASC
                    """, (item_id, deposito_id))

                    lotes_disponibles = cur.fetchall()

                    if not lotes_disponibles:
                        print(f"         ❌ Sin stock disponible para item {item_id}")
                        consumos_fallidos += 1
                        detalles_consumo.append({
                            'item_id': item_id,
                            'descripcion': descripcion,
                            'cantidad_solicitada': cantidad_solicitar,
                            'cantidad_consumida': 0,
                            'estado': 'Sin stock'
                        })
                        continue

                    print(f"         📦 Lotes disponibles: {len(lotes_disponibles)}")

                    cantidad_restante = cantidad_solicitar
                    cantidad_total_consumida = 0

                    # ==================== 3.2 CONSUMIR LOTES FIFO ====================
                    for lote in lotes_disponibles:
                        if cantidad_restante <= 0:
                            break

                        stock_lote_id = lote[0]
                        lote_numero = lote[1]
                        cantidad_disponible = float(lote[2])
                        fecha_vencimiento = lote[3]
                        precio_compra = float(lote[4]) if lote[4] else 0

                        cantidad_a_consumir = min(cantidad_restante, cantidad_disponible)
                        stock_antes = cantidad_disponible
                        stock_despues = stock_antes - cantidad_a_consumir

                        print(f"            📦 Lote {lote_numero}: {cantidad_a_consumir} de {cantidad_disponible}")

                        # ==================== 3.3 REGISTRAR CONSUMO (sin etapa_id obligatorio) ====================
                        cur.execute("""
                            INSERT INTO prod_consumos_detalle_mp (
                                 orden_produccion_id,
                                id_detalle_insumo, stock_lote_deposito_id,
                                items_codigo, deposito_id,
                                cantidad_planificada, cantidad_consumida, unidad_medida,
                                lote_consumido, fecha_vencimiento, precio_compra,
                                stock_antes_consumo, stock_despues_consumo, movimiento_realizado,
                                observaciones, usuario_registro_id, activo
                            ) VALUES (
                                 %s, %s, %s, %s, %s,
                                %s, %s, %s, %s, %s, %s, %s, %s, TRUE,
                                'Consumo automático al crear orden', %s, TRUE
                            )
                        """, (
                            orden_id, id_detalle_insumo, stock_lote_id,
                            item_id, deposito_id,
                            cantidad_solicitar, cantidad_a_consumir, unidad_medida,
                            lote_numero, fecha_vencimiento, precio_compra,
                            stock_antes, stock_despues, usuario_id
                        ))


                        # ==================== 3.4 ACTUALIZAR STOCK ====================
                        cur.execute("""
                            UPDATE stock_lote_deposito 
                            SET cantidad = %s
                            WHERE id = %s
                        """, (stock_despues, stock_lote_id))

                        cantidad_restante -= cantidad_a_consumir
                        cantidad_total_consumida += cantidad_a_consumir
                        total_items_consumidos += cantidad_a_consumir

                        print(f"            ✅ Consumido: {cantidad_a_consumir} | Stock: {stock_antes} → {stock_despues}")

                    # ==================== 3.5 VERIFICAR CONSUMO COMPLETO ====================
                    if cantidad_restante > 0:
                        print(f"         ⚠️ Stock insuficiente. Faltaron {cantidad_restante} {unidad_medida}")
                        consumos_fallidos += 1
                    else:
                        print(f"         ✅ Consumo completo: {cantidad_solicitar} {unidad_medida}")
                        consumos_exitosos += 1

                    detalles_consumo.append({
                        'item_id': item_id,
                        'descripcion': descripcion,
                        'cantidad_solicitada': cantidad_solicitar,
                        'cantidad_consumida': cantidad_total_consumida,
                        'estado': 'Completo' if cantidad_restante <= 0 else 'Parcial'
                    })

                except Exception as error_item:
                    print(f"         ❌ Error procesando item {item_id}: {str(error_item)}")
                    consumos_fallidos += 1
                    errores_criticos.append({
                        'item_id': item_id,
                        'descripcion': descripcion,
                        'error': str(error_item)
                    })

            # ==================== 4️⃣ CONFIRMAR TRANSACCIÓN ====================
            con.commit()

            print(f"\n🎉 CONSUMO DE STOCK COMPLETADO:")
            print(f"   ✅ Consumos exitosos: {consumos_exitosos}")
            print(f"   ❌ Consumos fallidos: {consumos_fallidos}")
            print(f"   📊 Total items consumidos: {total_items_consumidos}")

            return {
                'success': True,
                'consumos_exitosos': consumos_exitosos,
                'consumos_fallidos': consumos_fallidos,
                'total_items_consumidos': total_items_consumidos,
                'detalles_consumo': detalles_consumo,
                'errores_criticos': errores_criticos,
                'message': f'Stock consumido automáticamente para orden {orden_id}'
            }

        except Exception as e:
            if conexion:
                con.rollback()
            print(f"❌ ERROR al consumir stock: {str(e)}")
            return {
                'success': False,
                'message': f'Error crítico al consumir stock: {str(e)}',
                'tipo_error': 'critico'
            }
        finally:
            if conexion:
                con.close()


##3
             
    def crear_orden_con_etapas_y_consumo_stock_atomico_con_pk(self, programa_id, producto_id, cantidad_planificada, 
                                                        unidad_medida, fecha_inicio_solo, hora_inicio,
                                                        fecha_fin_solo, hora_fin, fecha_hora_inicio, fecha_hora_fin,
                                                        formula_id, pedido_mp_id, estado_id, observaciones, etapas, 
                                                        lotes, usuario_id, necesidades_mp=None):
            conexion = None
            try:
                print(f"🚀 CREANDO ORDEN CON CONSUMO AUTOMÁTICO DE STOCK (ATÓMICO)")
                
                conexion = Conexion()
                con = conexion.getConexion()
                cur = con.cursor()
                
                # ==================== 1. VALIDACIONES TEMPRANAS ====================
                if not programa_id or not producto_id:
                    return {'success': False, 'message': 'Programa y producto son obligatorios'}
                
                if not etapas:
                    return {'success': False, 'message': 'Debe definir al menos una etapa de producción'}
                
                if not lotes:
                    return {'success': False, 'message': 'Debe definir al menos un lote'}

                # ==================== 2. CREAR ORDEN (SIN COMMIT) ====================
                print("\n📝 Paso 1: Creando orden de producción...")
                
                # Obtener/validar datos
                detalle_producto_id = None
                if not formula_id or not pedido_mp_id:
                    cur.execute("""
                        SELECT 
                            pmdp.id_detalle_producto,
                            pmdp.id_pedido_mp,
                            pmdi.id_detalle_formula
                        FROM pedido_materia_prima_detalle_productos pmdp
                        LEFT JOIN pedido_materia_prima_detalle_insumos pmdi ON pmdi.id_detalle_producto = pmdp.id_detalle_producto
                        WHERE pmdp.programa_produccion_id = %s
                        AND pmdp.id_producto_producir = %s
                        AND pmdp.activo = true
                        LIMIT 1
                    """, (programa_id, producto_id))
                    
                    resultado_busqueda = cur.fetchone()
                    if resultado_busqueda:
                        detalle_producto_id = resultado_busqueda[0]
                        if not pedido_mp_id:
                            pedido_mp_id = resultado_busqueda[1]
                        if not formula_id:
                            formula_id = resultado_busqueda[2]

                if not pedido_mp_id:
                    pedido_mp_id = programa_id

                # Generar número de orden
                cur.execute("SELECT COALESCE(MAX(id), 0) + 1 as next_id FROM orden_produccion_cabecera")
                next_id = cur.fetchone()[0]
                nro_orden = f"OP-{str(next_id).zfill(8)}"
                
                # INSERT orden cabecera
                sql_cabecera = """
                INSERT INTO orden_produccion_cabecera (
                    nro_orden, programa_produccion_id, pedido_mp_id, producto_id, 
                    formula_id, cantidad_planificada, unidad_medida,
                    fecha_inicio_solo, hora_inicio, fecha_fin_solo, hora_fin,
                    fecha_inicio, fecha_fin, observaciones, estado_id, usuario_creador_id, 
                    fecha_creacion, activo
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), TRUE
                )
                """
                
                cur.execute(sql_cabecera, (
                    nro_orden, programa_id, pedido_mp_id, producto_id, 
                    formula_id, cantidad_planificada, unidad_medida,
                    fecha_inicio_solo, hora_inicio, fecha_fin_solo, hora_fin,
                    fecha_hora_inicio, fecha_hora_fin, observaciones, estado_id, usuario_id
                ))
                # 2. Ahora actualizamos el detalle del programa vinculado

                sql_actualizar_detalle_programa = """
                    UPDATE programa_produccion_detalle 
                    SET estado_op = 'VINCULADO' 
                    WHERE id_programa = %s AND codigo_item = %s
                """
                # Ejecutamos con los datos que ya tenés en el método
                cur.execute(sql_actualizar_detalle_programa, (programa_id, producto_id))

                # 3. También actualizamos la cabecera del programa 
                # para que pase de 'PENDIENTE' a 'UTILIZADO' o 'EN PROCESO'
                sql_actualizar_cabecera_programa = """
                    UPDATE programa_produccion 
                    SET id_estado = 18  -- ID 6 suele ser 'UTILIZADO' o 'EN PROCESO' en tu tabla de estados
                    WHERE id_programa = %s
                """
                cur.execute(sql_actualizar_cabecera_programa, (programa_id,))
                
                # Obtener ID de la orden
                cur.execute("""
                    SELECT id FROM orden_produccion_cabecera 
                    WHERE nro_orden = %s AND activo = TRUE
                    ORDER BY fecha_creacion DESC LIMIT 1
                """, (nro_orden,))
                
                resultado = cur.fetchone()
                if not resultado:
                    raise Exception(f"No se pudo encontrar la orden recién creada: {nro_orden}")
                
                orden_id = resultado[0]
                print(f"✅ Orden creada: ID={orden_id}, Nro={nro_orden}")

                # ==================== 3. CREAR ETAPAS (SIN COMMIT) ====================
                print("\n📋 Paso 2: Creando etapas...")
                
                etapas_creadas = 0
                funcionarios_total = 0
                mapeo_etapas = {}
                
                for i, etapa in enumerate(etapas, 1):
                    etapa_base_id = etapa.get('etapa_base_id')
                    
                    # INSERT etapa
                    sql_etapa = """
                    INSERT INTO prod_orden_produccion_etapas (
                        orden_produccion_id, etapa_base_id, maquina_id,
                        fecha_inicio_solo, hora_inicio, fecha_fin_solo, hora_fin,
                        fecha_inicio, fecha_fin, estado_id, observaciones,
                        tiempo_estimado_min,
                        total_producido, total_merma, total_perdida, total_rechazado, activo
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 0, 0, 0, 0, TRUE)
                    """

                    cur.execute(sql_etapa, (
                        orden_id, etapa_base_id, etapa.get('maquina_id'),
                        etapa.get('fecha_inicio_solo'), etapa.get('hora_inicio'),
                        etapa.get('fecha_fin_solo'), etapa.get('hora_fin'),
                        etapa.get('fecha_inicio'), etapa.get('fecha_fin'),
                        etapa.get('estado_id', 1), etapa.get('observaciones', f'Etapa {i}'),
                        etapa.get('tiempo_estimado_min')  # ✅ NUEVO PARÁMETRO
                    ))
                    
                    # Obtener ID real de BD
                    cur.execute("""
                        SELECT id FROM prod_orden_produccion_etapas 
                        WHERE orden_produccion_id = %s AND activo = TRUE
                        ORDER BY id DESC LIMIT 1
                    """, (orden_id,))
                    
                    resultado_etapa = cur.fetchone()
                    if not resultado_etapa:
                        raise Exception(f"No se pudo obtener el ID de la etapa {i}")
                    
                    etapa_db_id = resultado_etapa[0]
                    mapeo_etapas[etapa_base_id] = etapa_db_id
                    
                    # Asignar funcionarios
                    funcionarios_ids = etapa.get('funcionarios_ids', [])
                    for funcionario_id in funcionarios_ids:
                        sql_funcionario = """
                        INSERT INTO prod_etapa_operarios (
                            etapa_id, funcionario_id, rol_en_etapa,
                            horas_trabajadas, fecha_asignacion, activo
                        ) VALUES (%s, %s, %s, %s, NOW(), TRUE)
                        """
                        cur.execute(sql_funcionario, (etapa_db_id, funcionario_id, 'Operario', 0))
                    
                    funcionarios_total += len(funcionarios_ids)
                    etapas_creadas += 1

                # ==================== 4. CREAR LOTES (SIN COMMIT) ====================
                print("\n📦 Paso 3: Creando lotes...")
                
                lotes_creados = 0
                from datetime import datetime
                
                for i, lote in enumerate(lotes, 1):
                    etapa_base_id_lote = lote.get('etapa_id')
                    
                    if etapa_base_id_lote not in mapeo_etapas:
                        raise Exception(f"No se encontró mapeo para etapa_id={etapa_base_id_lote}")
                    
                    etapa_db_id_real = mapeo_etapas[etapa_base_id_lote]
                    nro_lote = f"L-{datetime.now().strftime('%Y%m%d%H%M%S')}-{i}"
                    
                    # INSERT lote
                    sql_lote = """
                    INSERT INTO prod_lotes (
                        etapa_id, nro_lote, cantidad_lote,
                        fecha_inicio_solo, hora_inicio, fecha_fin_solo, hora_fin,
                        fecha_inicio, fecha_fin, aprobado
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, FALSE)
                    """
                    
                    cur.execute(sql_lote, (
                        etapa_db_id_real, nro_lote, lote.get('cantidad_planificada', 0),
                        lote.get('fecha_inicio_solo'), lote.get('hora_inicio'),
                        lote.get('fecha_fin_solo'), lote.get('hora_fin'),
                        lote.get('fecha_inicio'), lote.get('fecha_fin')
                    ))
                    
                    lotes_creados += 1

                # ==================== 5. CONSUMIR STOCK (SIN COMMIT) ====================
                print("\n🔄 Paso 4: Consumiendo stock automáticamente...")
                
                # Obtener depósito destino
                cur.execute("""
                    SELECT deposito_destino_id 
                    FROM pedido_materia_prima_cabecera 
                    WHERE id_pedido_mp = %s
                """, (pedido_mp_id,))
                
                resultado_deposito = cur.fetchone()
                if not resultado_deposito:
                    raise Exception(f'No se encontró depósito destino para pedido MP {pedido_mp_id}')

                deposito_id = resultado_deposito[0]
                
                # ✅ QUERY CORREGIDO - Obtener insumos del pedido
                cur.execute("""
                     SELECT 
                        pmdi.id_detalle_insumo,
                        pmdi.item_id,
                        pmdi.total_equivalente,
                        COALESCE(um_con.abreviatura, 'UND') AS unidad_medida,
                        i.descripcion,
                        um_ori.abreviatura as unidad_original
                    FROM pedido_materia_prima_detalle_insumos pmdi
                    INNER JOIN pedido_materia_prima_detalle_productos pmdp 
                        ON pmdi.id_detalle_producto = pmdp.id_detalle_producto
                    LEFT JOIN items i ON pmdi.item_id = i.codigo_item
                     LEFT JOIN unidad_medida um_ori ON um_ori.id = i.id_unidad_medida 
                    left join unidad_medida um_con on um_con.id =pmdi.id_unidad_conversion 
                    WHERE pmdp.id_pedido_mp = %s
                    AND pmdi.activo = TRUE
                """, (pedido_mp_id,))
                
                insumos_pedido = cur.fetchall()
                if not insumos_pedido:
                    raise Exception(f'No se encontraron insumos para el pedido MP {pedido_mp_id}')

                consumos_exitosos = 0
                consumos_fallidos = 0
                total_items_consumidos = 0
                EPSILON = 0.0001  # tolerancia de redondeo industrial

                # ✅ BUCLE CORREGIDO - Procesar cada insumo
                for insumo in insumos_pedido:
                    id_detalle_insumo = insumo[0]
                    item_id = insumo[1]
                    total_equivalente = float(insumo[2])        # 👈 CAMBIO: usar total_equivalente
                    unidad_medida = insumo[3]                   # Unidad convertida (NO usar)
                    descripcion = insumo[4] or f"Item {item_id}"
                    unidad_original = insumo[5]                 # 👈 NUEVO: unidad original
                    
                    # ✅ USAR total_equivalente como cantidad a solicitar
                    cantidad_solicitar = total_equivalente

                    print(f"🧪 Item {item_id}: {total_equivalente} {unidad_original}")

                    # Obtener lotes disponibles FIFO
                    cur.execute("""
                        SELECT id, lote, cantidad, fecha_vencimiento, precio_compra, fecha_compra
                        FROM stock_lote_deposito 
                        WHERE items_codigo = %s AND deposito_id = %s AND cantidad > 0
                        ORDER BY fecha_compra ASC, fecha_vencimiento ASC
                    """, (item_id, deposito_id))

                    lotes_disponibles = cur.fetchall()
                    if not lotes_disponibles:
                        raise Exception(f'Sin stock disponible para item {item_id} - {descripcion}')

                    cantidad_restante = cantidad_solicitar
                    cantidad_total_consumida = 0

                    # Consumir lotes FIFO
                    for lote in lotes_disponibles:
                        if cantidad_restante <= 0:
                            break

                        stock_lote_id = lote[0]
                        lote_numero = lote[1]
                        cantidad_disponible = float(lote[2])
                        fecha_vencimiento = lote[3]
                        precio_compra = float(lote[4]) if lote[4] else 0

                        cantidad_a_consumir = min(cantidad_restante, cantidad_disponible)
                        stock_antes = cantidad_disponible
                        stock_despues = stock_antes - cantidad_a_consumir

                        # ✅ INSERT CORREGIDO - Usar datos originales
                        cur.execute("""
                            INSERT INTO prod_consumos_detalle_mp (
                                orden_produccion_id, id_detalle_insumo, stock_lote_deposito_id,
                                items_codigo, deposito_id, cantidad_planificada, cantidad_consumida, 
                                unidad_medida, lote_consumido, fecha_vencimiento, precio_compra,
                                stock_antes_consumo, stock_despues_consumo, movimiento_realizado,
                                observaciones, usuario_registro_id, activo
                            ) VALUES (
                                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, TRUE,
                                %s, %s, TRUE
                            )
                        """, (
                            orden_id, id_detalle_insumo, stock_lote_id, item_id, deposito_id,
                            total_equivalente,          # 👈 CAMBIO: cantidad_planificada con total_equivalente
                            cantidad_a_consumir,        # cantidad_consumida (igual)
                            unidad_original,            # 👈 CAMBIO: unidad_medida con unidad_original
                            lote_numero, fecha_vencimiento, precio_compra,
                            stock_antes, stock_despues,
                            f'Consumo: {total_equivalente} {unidad_original}',  # 👈 MEJORADO
                            usuario_id
                        ))

                        # UPDATE stock
                        cur.execute("""
                            UPDATE stock_lote_deposito 
                            SET cantidad = %s
                            WHERE id = %s
                        """, (stock_despues, stock_lote_id))

                        cantidad_restante -= cantidad_a_consumir
                        cantidad_total_consumida += cantidad_a_consumir
                        total_items_consumidos += cantidad_a_consumir

                        costo_lote = cantidad_a_consumir * precio_compra
                        print(f"   ✅ {cantidad_a_consumir} {unidad_original} × ₲{precio_compra:.2f} = ₲{costo_lote:.2f}")

                    # Verificar consumo completo
                    if 0 < cantidad_restante <= EPSILON:
                        print(f"⚠️ Diferencia menor a EPSILON ignorada ({cantidad_restante} {unidad_original})")
                        cantidad_restante = 0

                    # --- Si realmente falta stock ---
                    if cantidad_restante > EPSILON:
                        raise Exception(
                            f'Stock insuficiente para item {item_id}. '
                            f'Faltaron {round(cantidad_restante, 4)} {unidad_original}'
                        )
                    
                    consumos_exitosos += 1

                # ==================== 6. COMMIT ÚNICO AL FINAL ✅ ====================
                con.commit()
                
                print(f"\n🔄 Paso 5: Generando ciclos físicos automáticamente...")
                resultado_ciclos = self.generar_ciclos_fisicos_automaticos(orden_id)

                if not resultado_ciclos.get('success'):
                    print(f"⚠️ Advertencia: {resultado_ciclos.get('message')}")
                
                print(f"\n🎉 ORDEN {nro_orden} CREADA Y STOCK CONSUMIDO EXITOSAMENTE:")
                print(f"   📋 ID: {orden_id}")
                print(f"   🏭 Etapas: {etapas_creadas}")
                print(f"   📦 Lotes: {lotes_creados}")
                print(f"   👥 Funcionarios: {funcionarios_total}")
                print(f"   🧪 Insumos consumidos: {consumos_exitosos}")
                print(f"   📊 Total items: {total_items_consumidos}")
                
                return {
                    'success': True,
                    'orden_id': orden_id,
                    'nro_orden': nro_orden,
                    'message': f'Orden {nro_orden} creada exitosamente con consumo automático de stock',
                    'resumen': {
                        'etapas_creadas': etapas_creadas,
                        'lotes_programados': lotes_creados,
                        'funcionarios_asignados': funcionarios_total,
                        'consumos_exitosos': consumos_exitosos,
                        'total_items_consumidos': total_items_consumidos,
                        'estado_consumo': 'exitoso',
                        'ciclos_fisicos_generados': resultado_ciclos.get('ciclos_generados', 0)
                    }
                }
                
            except Exception as e:
                if conexion:
                    con.rollback()
                    print(f"🔄 ROLLBACK ejecutado - Todas las operaciones canceladas")
                
                print(f"❌ ERROR CRÍTICO (OPERACIÓN CANCELADA): {str(e)}")
                return {
                    'success': False, 
                    'message': f'Error al crear orden (operación cancelada): {str(e)}'
                }
            finally:
                if conexion:
                    con.close()
                    print("🔌 Conexión cerrada")




    def obtener_etapas_orden(self, orden_id):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            # ✅ CONSULTA CORREGIDA - SUMA DE CICLOS DE ETAPA ANTERIOR
            cur.execute("""
                SELECT 
                    lc.id as ciclo_id,
                    lc.etapa_id,
                    eb.orden as orden,
                    eb.nombre as nombre,
                    lc.ciclo_numero,
                    lc.cantidad_planificada,
                    
                    -- ✅ CALCULAR DISPONIBLE REAL BASADO EN SUMA DE CICLOS DE ETAPA ANTERIOR
                    CASE 
                        WHEN eb.orden = 1 THEN lc.cantidad_planificada
                        ELSE COALESCE((
                            SELECT SUM(lc_anterior.cantidad_real_producida)
                            FROM prod_lotes_ciclos_fisicos lc_anterior
                            INNER JOIN prod_orden_produccion_etapas e_anterior ON lc_anterior.etapa_id = e_anterior.id
                            INNER JOIN prod_etapas_base eb_anterior ON eb_anterior.id = e_anterior.etapa_base_id
                            WHERE e_anterior.orden_produccion_id = e.orden_produccion_id
                            AND eb_anterior.orden = eb.orden - 1
                            AND e_anterior.activo = TRUE
                        ), lc.cantidad_planificada)
                    END as cantidad_disponible_real,
                    
                    COALESCE(lc.cantidad_real_producida, 0) as cantidad_real_producida,
                    lc.capacidad_fisica,
                    eb.tiempo_estimado_min,
                    lc.estado_id,
                    CASE 
                        WHEN lc.estado_id = 5 THEN 'pendiente'
                        WHEN lc.estado_id = 18 THEN 'en_proceso'
                        WHEN lc.estado_id = 17 THEN 'completado'
                        ELSE 'pausado'
                    END as ciclo_estado,
                    CONCAT(eb.nombre, ' - Ciclo ', lc.ciclo_numero) as titulo_ciclo,
                    m.nombre as maquina_nombre,
                    
                    -- ✅ DESPERDICIOS DEL CICLO ESPECÍFICO (NO DE LA ETAPA)
                    COALESCE((
                        SELECT SUM(re.cantidad_merma)
                        FROM prod_registros_etapa re
                        WHERE re.ciclo_fisico_id = lc.id
                        AND re.activo = TRUE
                    ), 0) as total_merma,
                    
                    COALESCE((
                        SELECT SUM(re.cantidad_rechazada)
                        FROM prod_registros_etapa re
                        WHERE re.ciclo_fisico_id = lc.id
                        AND re.activo = TRUE
                    ), 0) as total_rechazado,
                    
                    COALESCE((
                        SELECT SUM(re.cantidad_perdida)
                        FROM prod_registros_etapa re
                        WHERE re.ciclo_fisico_id = lc.id
                        AND re.activo = TRUE
                    ), 0) as total_perdida
                    
                FROM prod_lotes_ciclos_fisicos lc
                INNER JOIN prod_orden_produccion_etapas e ON lc.etapa_id = e.id
                INNER JOIN prod_etapas_base eb ON e.etapa_base_id = eb.id
                LEFT JOIN prod_maquinas m ON e.maquina_id = m.id
                WHERE e.orden_produccion_id = %s
                AND e.activo = TRUE
                ORDER BY eb.orden, lc.ciclo_numero
            """, (orden_id,))

            columnas = [col[0] for col in cur.description]
            filas = cur.fetchall()
            
            return [dict(zip(columnas, fila)) for fila in filas]

        except Exception as e:
            print(f"❌ Error obtener_etapas_orden: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            cur.close()
            con.close()


    def generar_ciclos_fisicos_automaticos(self, orden_id):
        """
        Genera ciclos físicos automáticamente basado en capacidades reales de máquinas
        ✅ CORREGIDO: Procesos manuales también respetan capacidad configurada
        """
        conexion = None
        try:
            print(f"🔄 Generando ciclos físicos para orden {orden_id}...")
            
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            
            # Obtener etapas y lotes de la orden
            cur.execute("""
                SELECT 
                    l.id as lote_id,
                    l.etapa_id,
                    opc.cantidad_planificada as cantidad_lote,  
                    e.orden_produccion_id,
                    e.maquina_id,
                    eb.nombre as etapa_nombre,
                    COALESCE(m.capacidad_lote, 12500) as capacidad_fisica,
                    COALESCE(m.tiempo_por_lote_min, 60) as tiempo_estimado
                FROM prod_lotes l
                INNER JOIN prod_orden_produccion_etapas e ON l.etapa_id = e.id
                INNER JOIN prod_etapas_base eb ON e.etapa_base_id = eb.id
                INNER JOIN orden_produccion_cabecera opc ON e.orden_produccion_id = opc.id  
                LEFT JOIN prod_maquinas m ON e.maquina_id = m.id
                WHERE e.orden_produccion_id = %s
                ORDER BY eb.orden ASC
            """, (orden_id,))
            
            etapas_lotes = cur.fetchall()
            print(f"🔍 DEBUG - Consulta devolvió {len(etapas_lotes)} filas")
            total_ciclos_generados = 0
            
            for i, etapa_lote in enumerate(etapas_lotes):
                try:
                    print(f"\n🔍 DEBUG - Procesando fila {i+1}: {etapa_lote}")
                    
                    lote_id = etapa_lote[0]
                    etapa_id = etapa_lote[1] 
                    cantidad_total = float(etapa_lote[2])
                    maquina_id = etapa_lote[4]
                    etapa_nombre = etapa_lote[5]
                    capacidad_fisica = float(etapa_lote[6])
                    tiempo_estimado = int(etapa_lote[7])
                    
                    print(f"   Variables extraídas: lote_id={lote_id}, cantidad={cantidad_total}, maquina_id={maquina_id}")
                    print(f"   Etapa: {etapa_nombre}, Capacidad: {capacidad_fisica}, Tiempo: {tiempo_estimado}")
                    
                    # ✅ CORRECCIÓN PRINCIPAL - LÓGICA UNIFICADA
                    # Tanto manuales como automáticas usan la misma lógica
                    num_ciclos = max(1, math.ceil(cantidad_total / capacidad_fisica))
                    capacidad_por_ciclo = capacidad_fisica
                    
                    if maquina_id is None:
                        print(f"   🔧 {etapa_nombre}: MANUAL - {num_ciclos} ciclos de {capacidad_fisica} cada uno")
                    else:
                        print(f"   🤖 {etapa_nombre}: AUTOMÁTICO - {num_ciclos} ciclos de {capacidad_fisica} cada uno")
                    
                    print(f"   📊 Cálculo: {cantidad_total} ÷ {capacidad_fisica} = {num_ciclos} ciclos")
                    print(f"   Generando {num_ciclos} ciclos...")
                    
                    # Generar ciclos individuales
                    for ciclo_num in range(1, num_ciclos + 1):
                        print(f"   📦 Insertando ciclo {ciclo_num}/{num_ciclos}...")
                        
                        # Calcular cantidad para este ciclo específico
                        if ciclo_num == num_ciclos:
                            # Último ciclo puede ser parcial
                            cantidad_ciclo = cantidad_total - (capacidad_por_ciclo * (ciclo_num - 1))
                        else:
                            cantidad_ciclo = capacidad_por_ciclo
                        
                        # Asegurar que la cantidad no sea negativa
                        cantidad_ciclo = max(cantidad_ciclo, 0)
                        
                        print(f"      Valores a insertar: lote_id={lote_id}, etapa_id={etapa_id}, orden_id={orden_id}")
                        print(f"      ciclo_numero={ciclo_num}, capacidad_fisica={capacidad_fisica}, cantidad_planificada={cantidad_ciclo}")
                        
                        # INSERT ciclo físico
                        cur.execute("""
                            INSERT INTO prod_lotes_ciclos_fisicos (
                                lote_id, etapa_id, orden_produccion_id, ciclo_numero,
                                capacidad_fisica, cantidad_planificada, tiempo_estimado_min,
                                estado, observaciones
                            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """, (
                            lote_id, etapa_id, orden_id, ciclo_num,
                            capacidad_fisica, cantidad_ciclo, tiempo_estimado,
                            'pendiente', f'Ciclo {ciclo_num} de {num_ciclos} - Auto generado'
                        ))
                        
                        total_ciclos_generados += 1
                        print(f"   ✅ Ciclo {ciclo_num} insertado correctamente")
                        
                    print(f"   ✅ Etapa {etapa_nombre} completada - {num_ciclos} ciclos generados")
                
                except Exception as error_etapa:
                    print(f"❌ ERROR en fila {i+1}: {str(error_etapa)}")
                    import traceback
                    traceback.print_exc()
                    continue
            
            con.commit()
            
            print(f"✅ Generados {total_ciclos_generados} ciclos físicos para orden {orden_id}")
            return {
                'success': True,
                'ciclos_generados': total_ciclos_generados,
                'message': f'Se generaron {total_ciclos_generados} ciclos físicos automáticamente'
            }
            
        except Exception as e:
            if conexion:
                con.rollback()
            print(f"❌ Error generando ciclos físicos: {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'message': f'Error al generar ciclos: {str(e)}'
            }
        finally:
            if conexion:
                con.close()
                    

    def obtener_orden_completa_para_pdf(self, orden_id):
        """
        Obtiene todos los datos necesarios para generar el PDF de la orden de producción
        ✅ CORREGIDO: Tiempos calculados desde ciclos físicos reales
        ✅ NUEVO: Cálculo de costo de mano de obra
        """
        conexion = None
        try:
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            
            # ==================== CONSTANTES SALARIO MÍNIMO PARAGUAY ====================
            # Vigente desde 01/07/2025 - Decreto N° 4.122
            SALARIO_MINIMO_MENSUAL = 2899048  # Gs.
            HORAS_LABORALES_MES = 240  # 30 días * 8 horas
            COSTO_HORA_MINIMO = SALARIO_MINIMO_MENSUAL / HORAS_LABORALES_MES  # ≈ 12.079 Gs/hora
            COSTO_MINUTO_MINIMO = COSTO_HORA_MINIMO / 60  # ≈ 201.32 Gs/min
            
            # ==================== 1. CABECERA ====================
            cur.execute("""
                SELECT
                    opc.id, opc.nro_orden, opc.cantidad_planificada, 0 as cantidad_producida,
                    opc.unidad_medida, opc.fecha_inicio, opc.hora_inicio, opc.fecha_fin, opc.hora_fin,
                    opc.fecha_inicio_solo, opc.fecha_fin_solo,
                    opc.observaciones, opc.fecha_creacion, u.username, opc.estado_id,
                    pp.nombre_produccion as programa_nombre,
                    concat(' ( ',i.codigo_item ,' ) ', i.descripcion) as producto_descripcion,
                    e.descripcion as estado_nombre,
                    u.username as usuario_creador,
                    f.nombre_formula as formula_nombre
                FROM orden_produccion_cabecera opc
                LEFT JOIN programa_produccion pp ON pp.id_programa = opc.programa_produccion_id
                LEFT JOIN items i ON i.codigo_item = opc.producto_id
                LEFT JOIN estados e ON e.id = opc.estado_id
                LEFT JOIN usuarios u ON u.id_usuario = opc.usuario_creador_id
                LEFT JOIN cab_formula f ON f.id_formula = opc.formula_id
                WHERE opc.id = %s AND opc.activo = TRUE
            """, (orden_id,))
            
            cabecera_raw = cur.fetchone()
            if not cabecera_raw:
                return {'success': False, 'message': 'Orden no encontrada'}
            
            cabecera = {
                'id': cabecera_raw[0], 
                'nro_orden': cabecera_raw[1],
                'cantidad_planificada': float(cabecera_raw[2]) if cabecera_raw[2] else 0,
                'cantidad_producida': float(cabecera_raw[3]) if cabecera_raw[3] else 0,
                'unidad_medida': cabecera_raw[4] or 'Unidades', 
                'fecha_inicio': cabecera_raw[5].isoformat() if cabecera_raw[5] else None,
                'hora_inicio': format_time_field(cabecera_raw[6]),
                'fecha_fin': cabecera_raw[7].strftime('%d/%m/%Y %H:%M') if cabecera_raw[7] else None,
                'hora_fin': format_time_field(cabecera_raw[8]),
                'fecha_inicio_solo': cabecera_raw[9].strftime('%Y-%m-%d') if cabecera_raw[9] else None,
                'fecha_fin_solo': cabecera_raw[10].strftime('%Y-%m-%d') if cabecera_raw[10] else None,
                'observaciones': cabecera_raw[11], 
                'fecha_creacion': to_human_datetime(cabecera_raw[12]) if cabecera_raw[12] else None,
                'usuario_alta': cabecera_raw[13], 
                'estado_id': cabecera_raw[14],
                'programa_nombre': cabecera_raw[15], 
                'producto_descripcion': cabecera_raw[16],
                'estado_nombre': cabecera_raw[17], 
                'usuario_creador': cabecera_raw[18],
                'formula_nombre': cabecera_raw[19]
            }
            
            # ==================== 2. ETAPAS ====================
            cur.execute("""
                SELECT 
                    ope.id, 
                    eb.orden as numero,
                    eb.nombre, 
                    eb.descripcion, 
                    ope.estado_id,
                    e.descripcion as estado_nombre,
                    COALESCE(m.nombre, 'PROCESO MANUAL') as maquina_nombre,
                    ope.total_producido,
                    COALESCE(ope.tiempo_estimado_min, m.tiempo_por_lote_min, 60) as tiempo_estimado_min,
                    COALESCE(ope.total_merma, 0) as total_merma,
                    COALESCE(ope.total_rechazado, 0) as total_rechazado,
                    COALESCE(ope.total_perdida, 0) as total_perdida
                FROM prod_orden_produccion_etapas ope
                LEFT JOIN prod_etapas_base eb ON eb.id = ope.etapa_base_id
                LEFT JOIN estados e ON e.id = ope.estado_id
                LEFT JOIN prod_maquinas m ON m.id = ope.maquina_id
                WHERE ope.orden_produccion_id = %s AND ope.activo = TRUE
                ORDER BY eb.orden
            """, (orden_id,))
            
            etapas = []
            for row in cur.fetchall():
                etapas.append({
                    'id': row[0], 
                    'numero': row[1], 
                    'nombre': row[2], 
                    'descripcion': row[3],
                    'estado_id': row[4], 
                    'estado_nombre': row[5], 
                    'maquina_nombre': row[6],
                    'es_manual': row[6] == 'PROCESO MANUAL',
                    'total_producido': self.convert_decimal_to_float(row[7]),
                    'tiempo_estimado': f"{self.convert_decimal_to_float(row[8])} min" if row[8] else 'N/A',
                    'tiempo_estimado_min': self.convert_decimal_to_float(row[8]) if row[8] else None,
                    'total_merma': self.convert_decimal_to_float(row[9]),
                    'total_rechazado': self.convert_decimal_to_float(row[10]),
                    'total_perdida': self.convert_decimal_to_float(row[11]),
                    'num_operarios': 0,
                })
            
            # ==================== 3. CICLOS FÍSICOS ====================
            cur.execute("""
                SELECT 
                    cf.id, cf.etapa_id, cf.ciclo_numero, cf.capacidad_fisica,
                    cf.cantidad_planificada, cf.cantidad_real_producida, cf.estado,
                    cf.fecha_inicio, cf.fecha_fin, cf.observaciones, eb.nombre as etapa_nombre
                FROM prod_lotes_ciclos_fisicos cf
                LEFT JOIN prod_orden_produccion_etapas ope ON ope.id = cf.etapa_id
                LEFT JOIN prod_etapas_base eb ON eb.id = ope.etapa_base_id
                WHERE cf.orden_produccion_id = %s
                ORDER BY cf.etapa_id, cf.ciclo_numero
            """, (orden_id,))
            
            ciclos_fisicos = []
            for row in cur.fetchall():
                ciclos_fisicos.append({
                    'id': row[0], 
                    'etapa_id': row[1], 
                    'ciclo_numero': row[2], 
                    'capacidad_fisica': float(row[3]) if row[3] else 0,
                    'cantidad_planificada': float(row[4]) if row[4] else 0,
                    'cantidad_real_producida': float(row[5]) if row[5] else 0,
                    'estado': row[6], 
                    'fecha_inicio': to_human_datetime(row[7]),
                    'fecha_fin': to_human_datetime(row[8]),
                    'observaciones': row[9], 
                    'etapa_nombre': row[10]
                })
            
            # ==================== 4. OPERARIOS CON TIEMPO REAL Y COSTO MO ✅ ====================
            cur.execute("""
                SELECT
                    CONCAT(p.nombres, ' ', p.apellidos) as funcionario_nombre,
                    c.nombre as cargo,
                    eb.nombre as etapa_nombre,
                    peo.rol_en_etapa,
                    peo.fecha_asignacion,
                    -- ✅ TIEMPO REAL: Calculado desde ciclos físicos completados
                    COALESCE(ciclos_tiempo.total_minutos, 0) as minutos_trabajadas,
                    COALESCE(ciclos_tiempo.total_minutos / 60, 0) as horas_trabajadas,
                    COALESCE(ciclos_tiempo.total_ciclos, 0) as total_ciclos,
                    -- ✅ SALARIO: Obtener de funcionario o usar mínimo
                    COALESCE(f.salario, %s) as salario_base
                FROM prod_etapa_operarios peo
                INNER JOIN prod_orden_produccion_etapas ope ON peo.etapa_id = ope.id
                INNER JOIN prod_etapas_base eb ON eb.id = ope.etapa_base_id
                LEFT JOIN funcionarios f ON f.id = peo.funcionario_id
                LEFT JOIN personas p ON p.id_persona = f.persona_id
                LEFT JOIN cargos c ON c.id_cargo = f.cargo_id
                -- ✅ SUBCONSULTA: Obtener tiempo real de ciclos físicos por etapa
                LEFT JOIN LATERAL (
                    SELECT 
                        COUNT(cf.id) as total_ciclos,
                        SUM(EXTRACT(EPOCH FROM (cf.fecha_fin - cf.fecha_inicio)) / 60) as total_minutos
                    FROM prod_lotes_ciclos_fisicos cf
                    WHERE cf.etapa_id = ope.id
                    AND cf.estado = 'completado'
                    AND cf.fecha_fin IS NOT NULL
                ) ciclos_tiempo ON TRUE
                WHERE ope.orden_produccion_id = %s 
                AND peo.activo = TRUE
                ORDER BY eb.orden, p.apellidos, p.nombres
            """, (SALARIO_MINIMO_MENSUAL, orden_id,))
            
            operarios = []
            total_costo_mo = 0
            
            for row in cur.fetchall():
                minutos_trabajadas = round(float(row[5]), 2) if row[5] else 0
                salario_base = float(row[8]) if row[8] else SALARIO_MINIMO_MENSUAL
                
                # ✅ Calcular costo por hora proporcional al salario
                costo_hora = salario_base / HORAS_LABORALES_MES
                costo_minuto = costo_hora / 60
                
                # ✅ Costo MO = minutos trabajados * costo por minuto
                costo_mo = minutos_trabajadas * costo_minuto
                total_costo_mo += costo_mo
                
                operarios.append({
                    'funcionario_nombre': row[0] or 'N/A', 
                    'cargo': row[1], 
                    'etapa_nombre': row[2],
                    'rol_en_etapa': row[3], 
                    'fecha_asignacion': to_human_datetime(row[4]),
                    'minutos_trabajadas': minutos_trabajadas,
                    'horas_trabajadas': round(float(row[6]), 2) if row[6] else 0,
                    'total_ciclos': int(row[7]) if row[7] else 0,
                    'salario_base': redondear_guaranies(salario_base),
                    'costo_hora': redondear_guaranies(costo_hora),
                    'costo_mo': redondear_guaranies(costo_mo)
                })
            
            # ==================== 4.1 RESUMEN TIEMPO POR ETAPA (DESDE CICLOS FÍSICOS) ✅ ====================
            cur.execute("""
                SELECT
                    eb.nombre as etapa_nombre,
                    COUNT(DISTINCT peo.funcionario_id) as total_operarios,
                    COUNT(DISTINCT cf.id) as total_ciclos,
                    COALESCE(SUM(EXTRACT(EPOCH FROM (cf.fecha_fin - cf.fecha_inicio)) / 60), 0) as total_minutos,
                    COALESCE(SUM(EXTRACT(EPOCH FROM (cf.fecha_fin - cf.fecha_inicio)) / 3600), 0) as total_horas
                FROM prod_orden_produccion_etapas ope
                INNER JOIN prod_etapas_base eb ON eb.id = ope.etapa_base_id
                LEFT JOIN prod_lotes_ciclos_fisicos cf ON cf.etapa_id = ope.id 
                    AND cf.estado = 'completado'
                    AND cf.fecha_fin IS NOT NULL
                LEFT JOIN prod_etapa_operarios peo ON peo.etapa_id = ope.id AND peo.activo = TRUE
                WHERE ope.orden_produccion_id = %s 
                AND ope.activo = TRUE
                GROUP BY eb.id, eb.nombre, eb.orden
                ORDER BY eb.orden
            """, (orden_id,))
            
            resumen_horas_etapa = []
            for row in cur.fetchall():
                resumen_horas_etapa.append({
                    'etapa_nombre': row[0],
                    'total_operarios': row[1] or 0,
                    'total_ciclos': row[2] or 0,
                    'total_minutos': round(float(row[3]), 2) if row[3] else 0,
                    'total_horas': round(float(row[4]), 2) if row[4] else 0
                })
            
            # ==================== 5. CONSUMOS MP ====================
            cur.execute("""
                SELECT 
                    cmd.items_codigo, i.descripcion as descripcion_item, 
                    um.abreviatura as unidad_medida, cmd.cantidad_planificada,
                    COALESCE(cmd.cantidad_consumida, 0) as cantidad_consumida, 
                    cmd.lote_consumido,
                    COALESCE(sld.precio_compra, 0) as precio_compra
                FROM prod_consumos_detalle_mp cmd
                LEFT JOIN items i ON i.codigo_item = cmd.items_codigo
                LEFT JOIN stock_lote_deposito sld ON sld.id = cmd.stock_lote_deposito_id
                LEFT JOIN unidad_medida um ON um.id = i.id_unidad_medida 
                WHERE cmd.orden_produccion_id = %s AND cmd.activo = TRUE
                ORDER BY cmd.items_codigo
            """, (orden_id,))
            
            consumos_mp = []
            for row in cur.fetchall():
                consumos_mp.append({
                    'items_codigo': row[0], 
                    'descripcion_item': row[1], 
                    'unidad_medida': row[2],
                    'cantidad_planificada': float(row[3]) if row[3] else 0,
                    'cantidad_consumida': float(row[4]) if row[4] else 0,
                    'lote_consumido': row[5], 
                    'precio_compra': redondear_guaranies(row[6]) or 0
                })
            
            # ==================== 6. ESTADÍSTICAS ====================
            etapas_con_produccion = [e for e in etapas if e['total_producido'] > 0]
            if etapas_con_produccion:
                cantidad_total_producida = etapas_con_produccion[-1]['total_producido']
            else:
                cantidad_total_producida = 0

            cabecera['cantidad_producida'] = cantidad_total_producida
            
            for etapa in etapas:
                etapa['num_operarios'] = len([op for op in operarios if op['etapa_nombre'] == etapa['nombre']])
            
            total_etapas = len(etapas)
            etapas_completadas = len([e for e in etapas if e['estado_id'] in (17,)])
            porcentaje_completado = round((etapas_completadas / total_etapas * 100), 1) if total_etapas > 0 else 0
            total_operarios = len(set([op['funcionario_nombre'] for op in operarios if op['funcionario_nombre'] != 'N/A']))
            
            # ✅ Total horas desde resumen (tiempo real de ciclos)
            total_horas = sum([r['total_horas'] for r in resumen_horas_etapa])
            total_minutos = sum([r['total_minutos'] for r in resumen_horas_etapa])
            
            # ✅ Costo total de materia prima
            total_costo_mp = sum([mp['precio_compra'] * mp['cantidad_consumida'] for mp in consumos_mp])
            
            estadisticas = {
                'total_etapas': total_etapas, 
                'etapas_completadas': etapas_completadas,
                'porcentaje_completado': round(porcentaje_completado, 1),
                'total_operarios': total_operarios, 
                'total_horas_trabajadas': round(total_horas, 2),
                'total_minutos_trabajados': round(total_minutos, 2),
                'eficiencia': round(porcentaje_completado, 1),
                # ✅ NUEVO: Costos
                'total_costo_mo': redondear_guaranies(total_costo_mo),
                'total_costo_mp': redondear_guaranies(total_costo_mp),
                'costo_total_produccion': redondear_guaranies(total_costo_mo + total_costo_mp),
                'salario_minimo_vigente': SALARIO_MINIMO_MENSUAL
            }
            
            # ==================== RESULTADO FINAL ====================
            resultado = {
                'success': True,
                'cabecera': cabecera, 
                'etapas': etapas, 
                'ciclos_fisicos': ciclos_fisicos,
                'operarios': operarios,
                'resumen_horas_etapa': resumen_horas_etapa,
                'consumos_mp': consumos_mp, 
                'estadisticas': estadisticas
            }
            
            print(f"✅ Datos PDF obtenidos para orden {cabecera['nro_orden']}")
            print(f"   📋 Etapas: {len(etapas)}")
            print(f"   🔄 Ciclos: {len(ciclos_fisicos)}")  
            print(f"   👥 Operarios: {len(operarios)}")
            print(f"   ⏱️ Resumen horas: {len(resumen_horas_etapa)}")
            print(f"   🧪 Consumos MP: {len(consumos_mp)}")
            print(f"   📊 Cantidad producida total: {cantidad_total_producida}")
            print(f"   ⏱️ Tiempo total real: {total_minutos:.2f} min ({total_horas:.2f} hs)")
            print(f"   💰 Costo MO: Gs. {total_costo_mo:,.0f}")
            print(f"   💰 Costo MP: Gs. {total_costo_mp:,.0f}")
            print(f"   💰 Costo Total: Gs. {total_costo_mo + total_costo_mp:,.0f}")
            
            return resultado
            
        except Exception as e:
            print(f"❌ ERROR PDF: {str(e)}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'message': f'Error: {str(e)}'}
        finally:
            if conexion:
                con.close()


    def obtener_estadisticas_ordenes(self):
        """
        Obtiene estadísticas de órdenes para mostrar en las cards del dashboard
        """
        conexion = None
        try:
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            
            # Contar órdenes por estado
            cur.execute("""
                SELECT 
                COUNT(*) as total,
                COUNT(CASE WHEN estado_id = 5 THEN 1 END) as pendientes,
                COUNT(CASE WHEN estado_id = 18 THEN 1 END) as en_proceso,  -- ✅ CORREGIDO
                COUNT(CASE WHEN estado_id = 17 THEN 1 END) as completadas,
                COUNT(CASE WHEN estado_id = 7 THEN 1 END) as anuladas
            FROM orden_produccion_cabecera 
            WHERE activo = TRUE
            """)
            
            stats = cur.fetchone()
            
            estadisticas = {
                'total': stats[0] or 0,
                'pendientes': stats[1] or 0,
                'en_proceso': stats[2] or 0,
                'completadas': stats[3] or 0,
                'anuladas': stats[4] or 0
            }
            
            print(f"📊 Estadísticas calculadas: {estadisticas}")
            return estadisticas
            
        except Exception as e:
            print(f"❌ Error en estadísticas: {str(e)}")
            return {
                'total': 0,
                'pendientes': 0,
                'en_proceso': 0,
                'completadas': 0,
                'anuladas': 0
            }
        finally:
            if conexion:
                con.close()


    def listar_ordenes(self):
        """
        Lista todas las órdenes de producción desde orden_produccion_cabecera
        """
        conexion = None
        try:
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            
            # Query principal para obtener órdenes
            cur.execute("""
                SELECT 
                    opc.id,
                    opc.nro_orden,
                    opc.programa_produccion_id,
                    opc.pedido_mp_id,
                    opc.producto_id,
                    opc.formula_id,
                    opc.cantidad_planificada,
                    opc.unidad_medida,
                    opc.fecha_inicio_solo,
                    opc.hora_inicio,
                    opc.fecha_fin_solo,
                    opc.hora_fin,
                    opc.fecha_inicio,
                    opc.fecha_fin,
                    opc.observaciones,
                    opc.estado_id,
                    opc.usuario_creador_id,
                    opc.fecha_creacion,
                    
                    -- Información del programa
                    pp.nombre_produccion as programa_nombre,
                    
                    -- Información del producto
                    CONCAT('(', i.codigo_item, ') ', i.descripcion) as producto_descripcion,
                    
                    -- Estado
                    e.descripcion as estado_nombre,
                    
                    -- Usuario creador
                    u.username as usuario_creador,
                    
                    -- Fórmula
                    f.nombre_formula as formula_nombre,
                    
                    -- Contadores de etapas
                    COALESCE((
                        SELECT COUNT(*) 
                        FROM prod_orden_produccion_etapas ope 
                        WHERE ope.orden_produccion_id = opc.id AND ope.activo = TRUE
                    ), 0) as total_etapas,
                  COALESCE((
                    SELECT COUNT(*) 
                    FROM prod_orden_produccion_etapas ope 
                    WHERE ope.orden_produccion_id = opc.id 
                    AND ope.estado_id = 17  -- Estado Completado
                    AND ope.activo = TRUE
                ), 0) as etapas_completadas,
                  COALESCE((
                        SELECT ope.total_producido 
                        FROM prod_orden_produccion_etapas ope 
                        INNER JOIN prod_etapas_base eb ON ope.etapa_base_id = eb.id
                        WHERE ope.orden_produccion_id = opc.id AND ope.activo = TRUE
                        ORDER BY eb.orden DESC 
                        LIMIT 1
                    ), 0) as cantidad_producida
                FROM orden_produccion_cabecera opc
                LEFT JOIN programa_produccion pp ON pp.id_programa = opc.programa_produccion_id
                LEFT JOIN items i ON i.codigo_item = opc.producto_id
                LEFT JOIN estados e ON e.id = opc.estado_id
                LEFT JOIN usuarios u ON u.id_usuario = opc.usuario_creador_id
                LEFT JOIN cab_formula f ON f.id_formula = opc.formula_id
                
                WHERE opc.activo = TRUE
                ORDER BY opc.fecha_creacion DESC, opc.id DESC
            """)
            
            ordenes_raw = cur.fetchall()
            
            # Convertir a lista de diccionarios
            ordenes = []
            for row in ordenes_raw:
                orden = {
                    'id': row[0],
                    'nro_orden': row[1],
                    'programa_produccion_id': row[2],
                    'pedido_mp_id': row[3], 
                    'producto_id': row[4],
                    'formula_id': row[5],
                    'cantidad_planificada': row[6] or 0,
                    'unidad_medida': row[7] or 'Unidades',
                    'fecha_inicio_solo': row[8],
                    'hora_inicio': row[9],
                    'fecha_fin_solo': row[10],
                    'hora_fin': row[11],
                    'fecha_inicio': row[12],
                    'fecha_fin': row[13],
                    'observaciones': row[14],
                    'estado_id': row[15],
                    'usuario_creador_id': row[16],
                    'fecha_creacion': row[17],
                    'programa_nombre': row[18] or 'N/A',
                    'producto_descripcion': row[19] or 'Producto sin descripción',
                    'estado_nombre': row[20] or 'Sin estado',
                    'usuario_creador': row[21] or 'Sistema',
                    'formula_nombre': row[22] or 'Sin fórmula',
                    'total_etapas': row[23] or 0,
                    'etapas_completadas': row[24] or 0,
                    'cantidad_producida': row[25] or 0
                }
                ordenes.append(orden)
            
            print(f"✅ Órdenes obtenidas: {len(ordenes)}")
            return ordenes
            
        except Exception as e:
            print(f"❌ Error en listar_ordenes: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            if conexion:
                con.close()


    def obtener_litros_a_mezclar(self, pedido_mp_id):
        """Obtiene total de litros a mezclar (kg + lt) desde pedido MP"""
        if not pedido_mp_id:
            return None
        
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute("""
                SELECT SUM(pmpdi.total_equivalente)
                FROM pedido_materia_prima_detalle_insumos pmpdi
                JOIN items i ON pmpdi.item_id = i.codigo_item
                JOIN unidad_medida um ON um.id = i.id_unidad_medida
                WHERE pmpdi.id_pedido_mp = %s
                AND um.abreviatura IN ('kg', 'lt')
            """, (pedido_mp_id,))
            
            result = cur.fetchone()
            return float(result[0]) if result and result[0] else None
            
        except Exception as e:
            print(f"❌ Error obteniendo litros: {str(e)}")
            return None
        finally:
            if cur: cur.close()
            if con: con.close()








    def anular_orden(self, orden_id, motivo_anulacion, usuario_id):
        """
        Anula una Orden de Producción en estado Pendiente (5).
        ✅ Revierte stock automáticamente
        ✅ Todo en una sola transacción atómica
        """
        conexion = None
        try:
            print(f"🚫 Iniciando anulación de orden {orden_id}...")

            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()

            # ══════════════════════════════════════════════
            # 1. VERIFICAR QUE LA ORDEN EXISTE Y ESTÁ PENDIENTE
            # ══════════════════════════════════════════════
            cur.execute("""
                SELECT id, nro_orden, estado_id, pedido_mp_id
                FROM orden_produccion_cabecera
                WHERE id = %s AND activo = TRUE
            """, (orden_id,))

            orden = cur.fetchone()

            if not orden:
                return {
                    'success': False,
                    'message': f'No se encontró la orden con ID {orden_id}'
                }

            nro_orden  = orden[1]
            estado_id  = orden[2]
            pedido_mp_id = orden[3]

            if estado_id != 5:
                return {
                    'success': False,
                    'message': f'La orden {nro_orden} no está en estado Pendiente. No se puede anular.'
                }

            # ══════════════════════════════════════════════
            # 2. VERIFICAR QUE NO HAY CICLOS INICIADOS
            # ══════════════════════════════════════════════
            cur.execute("""
                SELECT COUNT(*)
                FROM prod_lotes_ciclos_fisicos cf
                WHERE cf.orden_produccion_id = %s
                AND cf.estado IN ('en_proceso', 'completado')
            """, (orden_id,))

            ciclos_activos = cur.fetchone()[0]

            if ciclos_activos > 0:
                return {
                    'success': False,
                    'message': f'La orden {nro_orden} tiene {ciclos_activos} ciclo(s) en proceso o completados. No se puede anular.'
                }

            # ══════════════════════════════════════════════
            # 3. REVERTIR STOCK (FIFO INVERSO)
            # ══════════════════════════════════════════════
            print(f"🔄 Revirtiendo stock para orden {nro_orden}...")

            cur.execute("""
                SELECT 
                    cmd.stock_lote_deposito_id,
                    cmd.cantidad_consumida,
                    cmd.items_codigo,
                    cmd.stock_antes_consumo
                FROM prod_consumos_detalle_mp cmd
                WHERE cmd.orden_produccion_id = %s
                AND cmd.activo = TRUE
            """, (orden_id,))

            consumos = cur.fetchall()
            stock_revertido = 0

            for consumo in consumos:
                stock_lote_id      = consumo[0]
                cantidad_consumida = float(consumo[1])
                items_codigo       = consumo[2]
                stock_antes        = float(consumo[3]) if consumo[3] else 0

                # Revertir stock sumando lo que se había descontado
                cur.execute("""
                    UPDATE stock_lote_deposito
                    SET cantidad = cantidad + %s
                    WHERE id = %s
                """, (cantidad_consumida, stock_lote_id))

                stock_revertido += cantidad_consumida
                print(f"   ✅ Item {items_codigo}: +{cantidad_consumida} devuelto al stock")

            print(f"   📊 Total stock revertido: {stock_revertido}")

            # ══════════════════════════════════════════════
            # 4. ANULAR CONSUMOS DE MP
            # ══════════════════════════════════════════════
            cur.execute("""
                UPDATE prod_consumos_detalle_mp
                SET activo = FALSE,
                    observaciones = CONCAT(
                        COALESCE(observaciones, ''), 
                        ' | ANULADO: ', %s
                    )
                WHERE orden_produccion_id = %s
                AND activo = TRUE
            """, (motivo_anulacion, orden_id))

            consumos_anulados = cur.rowcount
            print(f"   ✅ Consumos anulados: {consumos_anulados}")

            # ══════════════════════════════════════════════
            # 5. ANULAR CICLOS FÍSICOS
            # ══════════════════════════════════════════════
            cur.execute("""
                UPDATE prod_lotes_ciclos_fisicos
                SET estado = 'anulado',
                    observaciones = CONCAT(
                        COALESCE(observaciones, ''), 
                        ' | ANULADO: ', %s
                    )
                WHERE orden_produccion_id = %s
            """, (motivo_anulacion, orden_id))

            ciclos_anulados = cur.rowcount
            print(f"   ✅ Ciclos físicos anulados: {ciclos_anulados}")

            # ══════════════════════════════════════════════
            # 6. ANULAR LOTES
            # ══════════════════════════════════════════════
            cur.execute("""
                UPDATE prod_lotes
                SET aprobado = FALSE
                WHERE etapa_id IN (
                    SELECT id FROM prod_orden_produccion_etapas
                    WHERE orden_produccion_id = %s
                    AND activo = TRUE
                )
            """, (orden_id,))

            lotes_anulados = cur.rowcount
            print(f"   ✅ Lotes anulados: {lotes_anulados}")

            # ══════════════════════════════════════════════
            # 7. ANULAR OPERARIOS DE ETAPAS
            # ══════════════════════════════════════════════
            cur.execute("""
                UPDATE prod_etapa_operarios
                SET activo = FALSE
                WHERE etapa_id IN (
                    SELECT id FROM prod_orden_produccion_etapas
                    WHERE orden_produccion_id = %s
                    AND activo = TRUE
                )
            """, (orden_id,))

            operarios_anulados = cur.rowcount
            print(f"   ✅ Operarios desasignados: {operarios_anulados}")

            # ══════════════════════════════════════════════
            # 8. ANULAR ETAPAS
            # ══════════════════════════════════════════════
            cur.execute("""
                UPDATE prod_orden_produccion_etapas
                SET estado_id = 14,
                    activo    = FALSE
                WHERE orden_produccion_id = %s
                AND activo = TRUE
            """, (orden_id,))

            etapas_anuladas = cur.rowcount
            print(f"   ✅ Etapas anuladas: {etapas_anuladas}")

            # ══════════════════════════════════════════════
            # 9. ANULAR CABECERA
            # ══════════════════════════════════════════════
            cur.execute("""
                UPDATE orden_produccion_cabecera
                SET estado_id    = 14,
                    observaciones = CONCAT(
                        COALESCE(observaciones, ''), 
                        ' | ANULADO por usuario ', %s,
                        ': ', %s
                    )
                WHERE id = %s
            """, (str(usuario_id), motivo_anulacion, orden_id))

            print(f"   ✅ Cabecera anulada: {nro_orden}")

            # ══════════════════════════════════════════════
            # 10. COMMIT ÚNICO
            # ══════════════════════════════════════════════
            con.commit()

            print(f"\n🎉 ORDEN {nro_orden} ANULADA EXITOSAMENTE")
            print(f"   🔄 Stock revertido:      {stock_revertido}")
            print(f"   🧪 Consumos anulados:    {consumos_anulados}")
            print(f"   🔄 Ciclos anulados:      {ciclos_anulados}")
            print(f"   📦 Lotes anulados:       {lotes_anulados}")
            print(f"   👥 Operarios removidos:  {operarios_anulados}")
            print(f"   🏭 Etapas anuladas:      {etapas_anuladas}")

            return {
                'success': True,
                'message': f'Orden {nro_orden} anulada correctamente',
                'nro_orden': nro_orden,
                'resumen': {
                    'stock_revertido'    : stock_revertido,
                    'consumos_anulados'  : consumos_anulados,
                    'ciclos_anulados'    : ciclos_anulados,
                    'lotes_anulados'     : lotes_anulados,
                    'operarios_removidos': operarios_anulados,
                    'etapas_anuladas'    : etapas_anuladas
                }
            }

        except Exception as e:
            if conexion:
                con.rollback()
                print(f"🔄 ROLLBACK ejecutado")
            print(f"❌ ERROR al anular orden {orden_id}: {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'message': f'Error al anular orden: {str(e)}'
            }
        finally:
            if conexion:
                con.close()
                print("🔌 Conexión cerrada")
                
    def get_all_ordenes(self):
        """
        Obtiene todas las órdenes de producción con información completa
        para reportes genéricos
        """
        conexion = None
        try:
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            
            query = """
                SELECT 
                    opc.id,
                    opc.nro_orden,
                    opc.fecha_inicio_solo as fecha_emision,
                    opc.cantidad_planificada,
                    -- Cantidad producida de última etapa
                    COALESCE((
                        SELECT ope.total_producido 
                        FROM prod_orden_produccion_etapas ope 
                        INNER JOIN prod_etapas_base eb ON ope.etapa_base_id = eb.id
                        WHERE ope.orden_produccion_id = opc.id AND ope.activo = TRUE
                        ORDER BY eb.orden DESC 
                        LIMIT 1
                    ), 0) as cantidad_producida,
                    opc.estado_id,
                    e.descripcion as descripcion_estado,
                    i.codigo_item as codigo_producto,
                    i.descripcion as descripcion_producto,
                    -- Máquina de primera etapa (puede ser NULL si es manual)
                    COALESCE(
                        (SELECT m.nombre 
                        FROM prod_orden_produccion_etapas ope2
                        LEFT JOIN prod_maquinas m ON m.id = ope2.maquina_id
                        WHERE ope2.orden_produccion_id = opc.id AND ope2.activo = TRUE
                        ORDER BY ope2.id ASC LIMIT 1
                        ), 
                        'PROCESO MANUAL'
                    ) as descripcion_maquina,
                    opc.producto_id,
                    pp.nombre_produccion as programa_nombre
                FROM orden_produccion_cabecera opc
                LEFT JOIN estados e ON e.id = opc.estado_id
                LEFT JOIN items i ON i.codigo_item = opc.producto_id
                LEFT JOIN programa_produccion pp ON pp.id_programa = opc.programa_produccion_id
                WHERE opc.activo = TRUE
                ORDER BY opc.fecha_creacion DESC
            """
            
            cur.execute(query)
            rows = cur.fetchall()
            
            ordenes = []
            for row in rows:
                ordenes.append({
                    'id_orden_produccion': row[0],
                    'nro_orden_produccion': row[1],
                    'fecha_emision': str(row[2]) if row[2] else '',
                    'cantidad_planificada': float(row[3]) if row[3] else 0,
                    'cantidad_producida': float(row[4]) if row[4] else 0,
                    'id_estado': row[5],
                    'descripcion_estado': row[6] if row[6] else '',
                    'codigo_producto': row[7] if row[7] else '',
                    'descripcion_producto': row[8] if row[8] else '',
                    'descripcion_maquina': row[9] if row[9] else '',
                    'id_producto': row[10],
                    'programa_nombre': row[11] if row[11] else ''
                })
            
            return ordenes
            
        except Exception as e:
            print(f"Error en get_all_ordenes: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            if conexion:
                con.close()


    def crear_orden_con_etapas_y_lotes(self, programa_id, producto_id, cantidad_planificada, 
                                        unidad_medida, fecha_inicio_solo, hora_inicio,
                                        fecha_fin_solo, hora_fin, fecha_hora_inicio, fecha_hora_fin,
                                        formula_id, pedido_mp_id, estado_id, observaciones, etapas, 
                                        lotes, usuario_id, necesidades_mp=None):
        conexion = None
        try:
            print(f"🔍 Creando orden de producción:")
            print(f"   📦 Programa: {programa_id}, Producto: {producto_id}")
            print(f"   🔢 Cantidad: {cantidad_planificada} {unidad_medida}")
            print(f"   🔬 Fórmula recibida: {formula_id}")
            print(f"   📋 Pedido MP recibido: {pedido_mp_id}")
            print(f"   🏭 Etapas recibidas: {len(etapas) if etapas else 0}")
            print(f"   📦 Lotes recibidos: {len(lotes) if lotes else 0}")

            if not programa_id or not producto_id:
                return {'success': False, 'message': 'Programa y producto son obligatorios'}
            if not etapas:
                return {'success': False, 'message': 'Debe definir al menos una etapa de producción'}
            if not lotes:
                return {'success': False, 'message': 'Debe definir al menos un lote'}

            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()

            # ==================== 1. COMPLETAR DATOS FALTANTES ====================
            detalle_producto_id = None
            if not formula_id or not pedido_mp_id:
                cur.execute("""
                    SELECT 
                        pmdp.id_detalle_producto,
                        pmdp.id_pedido_mp,
                        pmdi.id_detalle_formula
                    FROM pedido_materia_prima_detalle_productos pmdp
                    LEFT JOIN pedido_materia_prima_detalle_insumos pmdi 
                        ON pmdi.id_detalle_producto = pmdp.id_detalle_producto
                    WHERE pmdp.programa_produccion_id = %s
                    AND pmdp.id_producto_producir = %s
                    AND pmdp.activo = true
                    LIMIT 1
                """, (programa_id, producto_id))
                resultado_busqueda = cur.fetchone()
                if resultado_busqueda:
                    detalle_producto_id = resultado_busqueda[0]
                    if not pedido_mp_id:
                        pedido_mp_id = resultado_busqueda[1]
                    if not formula_id:
                        formula_id = resultado_busqueda[2]

            if not pedido_mp_id:
                pedido_mp_id = programa_id

            # ==================== 2. CREAR CABECERA CON RETURNING ✅ ====================
            print("\n📝 Insertando orden en orden_produccion_cabecera...")

            sql_cabecera = """
            INSERT INTO orden_produccion_cabecera (
                nro_orden, programa_produccion_id, pedido_mp_id, producto_id, 
                formula_id, cantidad_planificada, unidad_medida,
                fecha_inicio_solo, hora_inicio, fecha_fin_solo, hora_fin,
                fecha_inicio, fecha_fin, observaciones, estado_id, usuario_creador_id, 
                fecha_creacion, activo
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), TRUE
            ) RETURNING id
            """

            # ✅ Insertar con nro_orden temporal, luego actualizar con el ID real
            cur.execute(sql_cabecera, (
                'OP-TEMP', programa_id, pedido_mp_id, producto_id,
                formula_id, cantidad_planificada, unidad_medida,
                fecha_inicio_solo, hora_inicio, fecha_fin_solo, hora_fin,
                fecha_hora_inicio, fecha_hora_fin, observaciones, estado_id, usuario_id
            ))
            orden_id = cur.fetchone()[0]

            # ✅ Generar nro_orden con el ID real (sin race condition)
            nro_orden = f"OP-{str(orden_id).zfill(8)}"
            cur.execute("""
                UPDATE orden_produccion_cabecera SET nro_orden = %s WHERE id = %s
            """, (nro_orden, orden_id))

            print(f"✅ Orden creada: ID={orden_id}, Nro={nro_orden}")

            # ==================== 3. CREAR ETAPAS CON RETURNING ✅ ====================
            print(f"\n📋 Procesando {len(etapas)} etapas...")

            etapas_creadas = 0
            funcionarios_total = 0
            mapeo_etapas = {}

            for i, etapa in enumerate(etapas, 1):
                etapa_base_id = etapa.get('etapa_base_id')
                print(f"   🔸 Etapa {i} (base_id={etapa_base_id})")

                sql_etapa = """
                INSERT INTO prod_orden_produccion_etapas (
                    orden_produccion_id, etapa_base_id, maquina_id,
                    estado_id, fecha_inicio, fecha_inicio_solo, hora_inicio,
                    fecha_fin, fecha_fin_solo, hora_fin,
                    total_producido, total_merma, total_perdida, total_rechazado,
                    observaciones, usuario_modificador_id, activo
                ) VALUES (
                    %s, %s, %s,
                    5, NULL, NULL, NULL,
                    NULL, NULL, NULL,
                    0, 0, 0, 0,
                    NULL, NULL, TRUE
                ) RETURNING id
                """

                # ✅ RETURNING id — sin SELECT post-INSERT
                cur.execute(sql_etapa, (orden_id, etapa_base_id, etapa.get('maquina_id')))
                etapa_db_id = cur.fetchone()[0]
                mapeo_etapas[etapa_base_id] = etapa_db_id
                print(f"   ✅ Etapa {i} creada: base_id={etapa_base_id} -> DB_ID={etapa_db_id}")

                # Asignar funcionarios
                funcionarios_ids = etapa.get('funcionarios_ids', [])
                for funcionario_id in funcionarios_ids:
                    cur.execute("""
                        INSERT INTO prod_etapa_operarios (
                            etapa_id, funcionario_id, rol_en_etapa,
                            horas_trabajadas, fecha_asignacion, activo
                        ) VALUES (%s, %s, %s, %s, NOW(), TRUE)
                    """, (etapa_db_id, funcionario_id, 'Operario', 0))

                funcionarios_total += len(funcionarios_ids)
                etapas_creadas += 1

            print(f"\n🗺️ Mapeo de etapas: {mapeo_etapas}")

            # ==================== 4. CREAR LOTES ✅ ====================
            print(f"\n📦 Procesando {len(lotes)} lotes...")

            lotes_creados = 0
            for i, lote in enumerate(lotes, 1):
                etapa_base_id_lote = lote.get('etapa_id')

                if etapa_base_id_lote not in mapeo_etapas:
                    print(f"   ❌ No se encontró mapeo para etapa_id={etapa_base_id_lote}")
                    continue

                etapa_db_id_real = mapeo_etapas[etapa_base_id_lote]
                nro_lote = f"L-{datetime.now().strftime('%Y%m%d%H%M%S')}-{i}"

                cur.execute("""
                    INSERT INTO prod_lotes (
                        etapa_id, nro_lote, cantidad_lote,
                        fecha_inicio_solo, hora_inicio, fecha_fin_solo, hora_fin,
                        fecha_inicio, fecha_fin, aprobado
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, FALSE)
                """, (
                    etapa_db_id_real, nro_lote, lote.get('cantidad_planificada', 0),
                    lote.get('fecha_inicio_solo'), lote.get('hora_inicio'),
                    lote.get('fecha_fin_solo'), lote.get('hora_fin'),
                    lote.get('fecha_inicio'), lote.get('fecha_fin')
                ))
                lotes_creados += 1
                print(f"   ✅ Lote {i} creado con etapa_db_id={etapa_db_id_real}")

            con.commit()

            print(f"\n🎉 ORDEN {nro_orden} CREADA EXITOSAMENTE:")
            print(f"   📋 ID: {orden_id} | 🏭 Etapas: {etapas_creadas} | 📦 Lotes: {lotes_creados} | 👥 Funcionarios: {funcionarios_total}")

            return {
                'success': True,
                'orden_id': orden_id,
                'nro_orden': nro_orden,
                'message': f'Orden {nro_orden} creada con {etapas_creadas} etapas y {lotes_creados} lotes',
                'resumen': {
                    'etapas_creadas': etapas_creadas,
                    'lotes_programados': lotes_creados,
                    'funcionarios_asignados': funcionarios_total
                }
            }

        except Exception as e:
            if conexion:
                con.rollback()
            print(f"❌ ERROR CRÍTICO al crear orden: {str(e)}")
            return {'success': False, 'message': f'Error al crear orden: {str(e)}'}
        finally:
            if conexion:
                con.close()
                print("🔌 Conexión cerrada")


    def crear_orden_con_etapas_y_consumo_stock_atomico(self, programa_id, producto_id, cantidad_planificada,
                                                        unidad_medida, fecha_inicio_solo, hora_inicio,
                                                        fecha_fin_solo, hora_fin, fecha_hora_inicio, fecha_hora_fin,
                                                        formula_id, pedido_mp_id, estado_id, observaciones, etapas,
                                                        lotes, usuario_id, necesidades_mp=None):
        conexion = None
        try:
            print(f"🚀 CREANDO ORDEN CON CONSUMO AUTOMÁTICO DE STOCK (ATÓMICO)")

            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()

            # ==================== 1. VALIDACIONES ====================
            if not programa_id or not producto_id:
                return {'success': False, 'message': 'Programa y producto son obligatorios'}
            if not etapas:
                return {'success': False, 'message': 'Debe definir al menos una etapa de producción'}
            if not lotes:
                return {'success': False, 'message': 'Debe definir al menos un lote'}

            # ==================== 2. COMPLETAR DATOS FALTANTES ====================
            detalle_producto_id = None
            if not formula_id or not pedido_mp_id:
                cur.execute("""
                    SELECT 
                        pmdp.id_detalle_producto,
                        pmdp.id_pedido_mp,
                        pmdi.id_detalle_formula
                    FROM pedido_materia_prima_detalle_productos pmdp
                    LEFT JOIN pedido_materia_prima_detalle_insumos pmdi 
                        ON pmdi.id_detalle_producto = pmdp.id_detalle_producto
                    WHERE pmdp.programa_produccion_id = %s
                    AND pmdp.id_producto_producir = %s
                    AND pmdp.activo = true
                    LIMIT 1
                """, (programa_id, producto_id))
                resultado_busqueda = cur.fetchone()
                if resultado_busqueda:
                    detalle_producto_id = resultado_busqueda[0]
                    if not pedido_mp_id:
                        pedido_mp_id = resultado_busqueda[1]
                    if not formula_id:
                        formula_id = resultado_busqueda[2]

            if not pedido_mp_id:
                pedido_mp_id = programa_id

            # ==================== 3. CREAR CABECERA CON RETURNING ✅ ====================
            print("\n📝 Paso 1: Creando orden de producción...")

            sql_cabecera = """
            INSERT INTO orden_produccion_cabecera (
                nro_orden, programa_produccion_id, pedido_mp_id, producto_id,
                formula_id, cantidad_planificada, unidad_medida,
                fecha_inicio_solo, hora_inicio, fecha_fin_solo, hora_fin,
                fecha_inicio, fecha_fin, observaciones, estado_id, usuario_creador_id,
                fecha_creacion, activo
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), TRUE
            ) RETURNING id
            """

            # ✅ Insertar con nro_orden temporal, actualizar con ID real
            cur.execute(sql_cabecera, (
                'OP-TEMP', programa_id, pedido_mp_id, producto_id,
                formula_id, cantidad_planificada, unidad_medida,
                fecha_inicio_solo, hora_inicio, fecha_fin_solo, hora_fin,
                fecha_hora_inicio, fecha_hora_fin, observaciones, estado_id, usuario_id
            ))
            orden_id = cur.fetchone()[0]

            # ✅ nro_orden generado con ID real — sin race condition
            nro_orden = f"OP-{str(orden_id).zfill(8)}"
            cur.execute("""
                UPDATE orden_produccion_cabecera SET nro_orden = %s WHERE id = %s
            """, (nro_orden, orden_id))

            print(f"✅ Orden creada: ID={orden_id}, Nro={nro_orden}")

            # Actualizar programa
            cur.execute("""
                UPDATE programa_produccion_detalle 
                SET estado_op = 'VINCULADO' 
                WHERE id_programa = %s AND codigo_item = %s
            """, (programa_id, producto_id))

            cur.execute("""
                UPDATE programa_produccion 
                SET id_estado = 18
                WHERE id_programa = %s
            """, (programa_id,))

            # ==================== 4. CREAR ETAPAS CON RETURNING ✅ ====================
            print("\n📋 Paso 2: Creando etapas...")

            etapas_creadas = 0
            funcionarios_total = 0
            mapeo_etapas = {}

            for i, etapa in enumerate(etapas, 1):
                etapa_base_id = etapa.get('etapa_base_id')

                sql_etapa = """
                INSERT INTO prod_orden_produccion_etapas (
                    orden_produccion_id, etapa_base_id, maquina_id,
                    fecha_inicio_solo, hora_inicio, fecha_fin_solo, hora_fin,
                    fecha_inicio, fecha_fin, estado_id, observaciones,
                    tiempo_estimado_min,
                    total_producido, total_merma, total_perdida, total_rechazado, activo
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 0, 0, 0, 0, TRUE)
                RETURNING id
                """

                # ✅ RETURNING id — sin SELECT post-INSERT
                cur.execute(sql_etapa, (
                    orden_id, etapa_base_id, etapa.get('maquina_id'),
                    etapa.get('fecha_inicio_solo'), etapa.get('hora_inicio'),
                    etapa.get('fecha_fin_solo'), etapa.get('hora_fin'),
                    etapa.get('fecha_inicio'), etapa.get('fecha_fin'),
                    etapa.get('estado_id', 5), etapa.get('observaciones', f'Etapa {i}'),
                    etapa.get('tiempo_estimado_min')
                ))
                etapa_db_id = cur.fetchone()[0]
                mapeo_etapas[etapa_base_id] = etapa_db_id
                print(f"   ✅ Etapa {i}: base_id={etapa_base_id} -> DB_ID={etapa_db_id}")

                # Asignar funcionarios
                funcionarios_ids = etapa.get('funcionarios_ids', [])
                for funcionario_id in funcionarios_ids:
                    cur.execute("""
                        INSERT INTO prod_etapa_operarios (
                            etapa_id, funcionario_id, rol_en_etapa,
                            horas_trabajadas, fecha_asignacion, activo
                        ) VALUES (%s, %s, %s, %s, NOW(), TRUE)
                    """, (etapa_db_id, funcionario_id, 'Operario', 0))

                funcionarios_total += len(funcionarios_ids)
                etapas_creadas += 1

            # ==================== 5. CREAR LOTES ✅ ====================
            print("\n📦 Paso 3: Creando lotes...")

            lotes_creados = 0
            for i, lote in enumerate(lotes, 1):
                etapa_base_id_lote = lote.get('etapa_id')

                if etapa_base_id_lote not in mapeo_etapas:
                    raise Exception(f"No se encontró mapeo para etapa_id={etapa_base_id_lote}")

                etapa_db_id_real = mapeo_etapas[etapa_base_id_lote]
                nro_lote = f"L-{datetime.now().strftime('%Y%m%d%H%M%S')}-{i}"

                cur.execute("""
                    INSERT INTO prod_lotes (
                        etapa_id, nro_lote, cantidad_lote,
                        fecha_inicio_solo, hora_inicio, fecha_fin_solo, hora_fin,
                        fecha_inicio, fecha_fin, aprobado
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, FALSE)
                """, (
                    etapa_db_id_real, nro_lote, lote.get('cantidad_planificada', 0),
                    lote.get('fecha_inicio_solo'), lote.get('hora_inicio'),
                    lote.get('fecha_fin_solo'), lote.get('hora_fin'),
                    lote.get('fecha_inicio'), lote.get('fecha_fin')
                ))
                lotes_creados += 1

            # ==================== 6. CONSUMIR STOCK ====================
            print("\n🔄 Paso 4: Consumiendo stock automáticamente...")

            cur.execute("""
                SELECT deposito_destino_id 
                FROM pedido_materia_prima_cabecera 
                WHERE id_pedido_mp = %s
            """, (pedido_mp_id,))

            resultado_deposito = cur.fetchone()
            if not resultado_deposito:
                raise Exception(f'No se encontró depósito destino para pedido MP {pedido_mp_id}')

            deposito_id = resultado_deposito[0]

            cur.execute("""
                SELECT 
                    pmdi.id_detalle_insumo,
                    pmdi.item_id,
                    pmdi.total_equivalente,
                    COALESCE(um_con.abreviatura, 'UND') AS unidad_medida,
                    i.descripcion,
                    um_ori.abreviatura as unidad_original
                FROM pedido_materia_prima_detalle_insumos pmdi
                INNER JOIN pedido_materia_prima_detalle_productos pmdp 
                    ON pmdi.id_detalle_producto = pmdp.id_detalle_producto
                LEFT JOIN items i ON pmdi.item_id = i.codigo_item
                LEFT JOIN unidad_medida um_ori ON um_ori.id = i.id_unidad_medida 
                LEFT JOIN unidad_medida um_con ON um_con.id = pmdi.id_unidad_conversion 
                WHERE pmdp.id_pedido_mp = %s
                AND pmdi.activo = TRUE
            """, (pedido_mp_id,))

            insumos_pedido = cur.fetchall()
            if not insumos_pedido:
                raise Exception(f'No se encontraron insumos para el pedido MP {pedido_mp_id}')

            consumos_exitosos = 0
            total_items_consumidos = 0
            EPSILON = 0.0001

            for insumo in insumos_pedido:
                id_detalle_insumo = insumo[0]
                item_id           = insumo[1]
                total_equivalente = float(insumo[2])
                descripcion       = insumo[4] or f"Item {item_id}"
                unidad_original   = insumo[5]
                cantidad_solicitar = total_equivalente

                print(f"🧪 Item {item_id}: {total_equivalente} {unidad_original}")

                cur.execute("""
                    SELECT id, lote, cantidad, fecha_vencimiento, precio_compra, fecha_compra
                    FROM stock_lote_deposito 
                    WHERE items_codigo = %s AND deposito_id = %s AND cantidad > 0
                    ORDER BY fecha_compra ASC, fecha_vencimiento ASC
                """, (item_id, deposito_id))

                lotes_disponibles = cur.fetchall()
                if not lotes_disponibles:
                    raise Exception(f'Sin stock disponible para item {item_id} - {descripcion}')

                cantidad_restante = cantidad_solicitar

                for lote_stock in lotes_disponibles:
                    if cantidad_restante <= 0:
                        break

                    stock_lote_id      = lote_stock[0]
                    lote_numero        = lote_stock[1]
                    cantidad_disponible = float(lote_stock[2])
                    fecha_vencimiento  = lote_stock[3]
                    precio_compra      = float(lote_stock[4]) if lote_stock[4] else 0

                    cantidad_a_consumir = min(cantidad_restante, cantidad_disponible)
                    stock_antes   = cantidad_disponible
                    stock_despues = stock_antes - cantidad_a_consumir

                    cur.execute("""
                        INSERT INTO prod_consumos_detalle_mp (
                            orden_produccion_id, id_detalle_insumo, stock_lote_deposito_id,
                            items_codigo, deposito_id, cantidad_planificada, cantidad_consumida,
                            unidad_medida, lote_consumido, fecha_vencimiento, precio_compra,
                            stock_antes_consumo, stock_despues_consumo, movimiento_realizado,
                            observaciones, usuario_registro_id, activo
                        ) VALUES (
                            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, TRUE,
                            %s, %s, TRUE
                        )
                    """, (
                        orden_id, id_detalle_insumo, stock_lote_id, item_id, deposito_id,
                        total_equivalente, cantidad_a_consumir, unidad_original,
                        lote_numero, fecha_vencimiento, precio_compra,
                        stock_antes, stock_despues,
                        f'Consumo: {total_equivalente} {unidad_original}',
                        usuario_id
                    ))

                    cur.execute("""
                        UPDATE stock_lote_deposito SET cantidad = %s WHERE id = %s
                    """, (stock_despues, stock_lote_id))

                    cantidad_restante       -= cantidad_a_consumir
                    total_items_consumidos  += cantidad_a_consumir

                    costo_lote = cantidad_a_consumir * precio_compra
                    print(f"   ✅ {cantidad_a_consumir} {unidad_original} × ₲{precio_compra:.2f} = ₲{costo_lote:.2f}")

                if 0 < cantidad_restante <= EPSILON:
                    cantidad_restante = 0

                if cantidad_restante > EPSILON:
                    raise Exception(
                        f'Stock insuficiente para item {item_id}. '
                        f'Faltaron {round(cantidad_restante, 4)} {unidad_original}'
                    )

                consumos_exitosos += 1

            # ==================== 7. COMMIT ÚNICO ✅ ====================
            con.commit()

            print(f"\n🔄 Paso 5: Generando ciclos físicos automáticamente...")
            resultado_ciclos = self.generar_ciclos_fisicos_automaticos(orden_id)
            if not resultado_ciclos.get('success'):
                print(f"⚠️ Advertencia ciclos: {resultado_ciclos.get('message')}")

            print(f"\n🎉 ORDEN {nro_orden} CREADA Y STOCK CONSUMIDO:")
            print(f"   📋 ID: {orden_id} | 🏭 Etapas: {etapas_creadas} | 📦 Lotes: {lotes_creados}")
            print(f"   👥 Funcionarios: {funcionarios_total} | 🧪 Insumos: {consumos_exitosos}")

            return {
                'success': True,
                'orden_id': orden_id,
                'nro_orden': nro_orden,
                'message': f'Orden {nro_orden} creada con consumo automático de stock',
                'resumen': {
                    'etapas_creadas': etapas_creadas,
                    'lotes_programados': lotes_creados,
                    'funcionarios_asignados': funcionarios_total,
                    'consumos_exitosos': consumos_exitosos,
                    'total_items_consumidos': total_items_consumidos,
                    'estado_consumo': 'exitoso',
                    'ciclos_fisicos_generados': resultado_ciclos.get('ciclos_generados', 0)
                }
            }

        except Exception as e:
            if conexion:
                con.rollback()
                print(f"🔄 ROLLBACK ejecutado")
            print(f"❌ ERROR CRÍTICO: {str(e)}")
            return {'success': False, 'message': f'Error al crear orden: {str(e)}'}
        finally:
            if conexion:
                con.close()
                print("🔌 Conexión cerrada")






















    

























    


