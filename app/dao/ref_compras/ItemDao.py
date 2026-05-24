from app.conexion.Conexion import Conexion

class ItemDao:

    def getItemsSinPT(self):
        sqlItems = '''
            SELECT
            i.codigo_item,
            i.descripcion AS item_descripcion,
            i.costo,
            i.codigo_de_barra,
            i.stock_minimo,
            i.stock_maximo,
            i.fecha_vecimiento,
            ti.descripcion  AS tipo_insumo,
            um.descripcion AS unidad_medida,
            imp.descripcion AS impuesto_descripcion,
            imp.porcentaje  AS impuesto_porcentaje,
            c.descripcion  AS categoria,
            m.descripcion  AS marca,
            e.descripcion  AS estado,
            i.observaciones,
            i.fecha_alta,
            um.abreviatura as uni_abre,
            i.requiere_lote,
            i.id_impuesto,
            imp.divisor_incluido,
            imp.factor_aplicacion
            FROM public.items AS i
            INNER JOIN public.tipo_insumo ti ON i.id_tipo_insumo = ti.id
            INNER JOIN public.unidad_medida um ON i.id_unidad_medida = um.id
            INNER JOIN public.impuestos imp ON i.id_impuesto = imp.id
            INNER JOIN public.categorias c ON i.id_categoria = c.id
            INNER JOIN public.marcas m ON i.id_marca = m.id
            INNER JOIN public.estados e ON i.id_estado = e.id where ti.descrip_corta <> 'PT';
        '''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sqlItems)
            return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener los items: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def getItems(self):
        sqlItems = '''
            SELECT
            i.codigo_item,
            i.descripcion AS item_descripcion,
            i.costo,
            i.codigo_de_barra,
            i.stock_minimo,
            i.stock_maximo,
            i.fecha_vecimiento,
            ti.descripcion  AS tipo_insumo,
            um.descripcion AS unidad_medida,
            imp.descripcion AS impuesto_descripcion,
            imp.porcentaje  AS impuesto_porcentaje,
            c.descripcion  AS categoria,
            m.descripcion  AS marca,
            e.descripcion  AS estado,
            i.observaciones,
            i.fecha_alta,
            um.abreviatura as uni_abre,
            i.requiere_lote,
            i.id_impuesto,
            imp.divisor_incluido,
            imp.factor_aplicacion
            FROM public.items AS i
            INNER JOIN public.tipo_insumo ti ON i.id_tipo_insumo = ti.id
            INNER JOIN public.unidad_medida um ON i.id_unidad_medida = um.id
            INNER JOIN public.impuestos imp ON i.id_impuesto = imp.id
            INNER JOIN public.categorias c ON i.id_categoria = c.id
            INNER JOIN public.marcas m ON i.id_marca = m.id
            INNER JOIN public.estados e ON i.id_estado = e.id;
        '''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sqlItems)
            return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener los items: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def getItemsById(self,codigo_item):
            '''obtener isnumo'''
            sqlItems = '''
            SELECT
                    i.codigo_item,
                    i.descripcion,
                    i.costo,
                    i.codigo_de_barra  as codigo_de_barras,
                    i.stock_minimo,
                    i.stock_maximo,
                    i.fecha_vecimiento,
                    i.id_tipo_insumo,
                    ti.descripcion as tipo_insumo,
                    i.id_unidad_medida,
                    um.descripcion as unidad_medida,
                    i.id_impuesto,
                    im.descripcion as impuesto,
                    im.porcentaje,
                    i.id_categoria,
                    ca.descripcion as categoria,
                    i.id_marca,
                    ma.descripcion  as marca,
                    i.id_estado,
                    es.descripcion as estado ,
                    i.observaciones,
                    i.fecha_alta,
                    i.requiere_lote
                FROM
                    items i
                LEFT JOIN tipo_insumo ti ON ti.id = i.id_tipo_insumo
                LEFT JOIN unidad_medida um ON um.id = i.id_unidad_medida
                LEFT JOIN impuestos  im ON im.id = i.id_impuesto
                LEFT JOIN categorias  ca ON ca.id = i.id_categoria
                LEFT JOIN marcas ma ON ma.id = i.id_marca
                LEFT JOIN estados es ON es.id = i.id_estado
                where codigo_item = %s;
            '''
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            try:
                cur.execute(sqlItems, (codigo_item,))
                return cur.fetchall()
            except Exception as e:
                print(f"Error al obtener los items: {e}")
                return []
            finally:
                if cur is not None:
                    cur.close()
                if con is not None:
                    con.close()
    
    def agregarItem(self, codigo_de_barra, descripcion, costo, stock_minimo, stock_maximo, fecha_vecimiento, tipo_insumo_id, unidad_medida_id, imp_id, categoria_id,  marca_id,  estado_id, sel_observaciones):
        # SQL para insertar un nuevo item

        sqlInsert = '''INSERT INTO public.items (descripcion, costo, codigo_de_barra, stock_minimo, stock_maximo,
        fecha_vecimiento, id_tipo_insumo, id_unidad_medida, id_impuesto, id_categoria, id_marca, id_estado, observaciones) 
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING codigo_item;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            sqlCheck = """
                SELECT 
                  EXISTS (
                    SELECT 1 FROM public.items 
                    WHERE upper(descripcion) = upper(%s)
                    ) as desc_dup,
                   EXISTS (
                    SELECT 1 FROM public.items
                    where upper(codigo_de_barra) = upper(%s)
                   ) as bar_dup;
                """
            cur.execute(sqlCheck, (descripcion, codigo_de_barra))
            desc_dup, bar_dup = cur.fetchone()
            if desc_dup:
                return {"status": "error", "message": "La descripción ya está registrada."}
            if bar_dup:
                return {"status": "error", "message": "El código de barras ya existe."}
            # Ejecutar la inserción
            cur.execute(sqlInsert, (descripcion, costo, codigo_de_barra, stock_minimo, stock_maximo, fecha_vecimiento, tipo_insumo_id, unidad_medida_id,
                                    imp_id, categoria_id, marca_id, estado_id,sel_observaciones,))
            #obtener el ID del nuevo item
            nuevo_id = cur.fetchone()[0]
            con.commit()
            return {"status": "ok", "codigo_item": nuevo_id}
        except Exception as e:
            print(f"Error al agregar el item: {e}")
            con.rollback()
            return None
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def AnularItem(self,codigo,id_inactivo):

        sqlUpdate = '''
                UPDATE public.items set id_estado = %s where codigo_item = %s  RETURNING codigo_item;
                '''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sqlUpdate, (id_inactivo, codigo,))
            updated_id = cur.fetchone()[0]
            con.commit()


            return {"status": "ok", "codigo_item": updated_id}
        except Exception as e:
            con.rollback()
            return {"status": "error", "message": str(e)}
        finally:
            cur.close()
            con.close()

       
        
        

    def updateItem(self, codigo_item, descripcion, codigo_de_barras, requiere_lote,
                    stock_minimo, stock_maximo, id_tipo_insumo, id_unidad_medida,
                    id_impuesto, id_categoria, id_marca, id_estado, observaciones):
           sqlUpdate = '''
            UPDATE public.items
            SET descripcion = %s,
                codigo_de_barra = %s,
                stock_minimo = %s,
                stock_maximo = %s,
                requiere_lote = %s,
                id_tipo_insumo = %s,
                id_unidad_medida = %s,
                id_impuesto = %s,
                id_categoria = %s,
                id_marca = %s,
                id_estado = %s,
                observaciones = %s
            WHERE codigo_item = %s
            RETURNING codigo_item;
        '''
           conexion = Conexion()
           con = conexion.getConexion()
           cur = con.cursor()
           try:
                # Chequeo de duplicados para descripción y código de barra, excluyendo el propio registro
                sqlCheck = """
                    SELECT 
                    EXISTS (
                        SELECT 1 FROM public.items 
                        WHERE upper(descripcion) = upper(%s) AND codigo_item <> %s
                    ) as desc_dup,
                    EXISTS (
                        SELECT 1 FROM public.items
                        WHERE upper(codigo_de_barra) = upper(%s) AND codigo_item <> %s
                    ) as bar_dup;
                """
                cur.execute(sqlCheck, (descripcion, codigo_item, codigo_de_barras, codigo_item))
                desc_dup, bar_dup = cur.fetchone()
                if desc_dup:
                    return {"status": "error", "message": "La descripción ya está registrada en otro ítem."}
                if bar_dup:
                    return {"status": "error", "message": "El código de barras ya existe en otro ítem."}
                # Ejecutar el update
                cur.execute(sqlUpdate, (
                    descripcion,codigo_de_barras, stock_minimo, stock_maximo,
                    requiere_lote, id_tipo_insumo, id_unidad_medida,
                    id_impuesto, id_categoria, id_marca, id_estado, observaciones, codigo_item
                ))
                updated_id = cur.fetchone()[0] if cur.rowcount else None
                con.commit()
                return {"status": "ok", "codigo_item": updated_id}
           except Exception as e:
            con.rollback()
            return {"status": "error", "message": str(e)}
           finally:
            cur.close()
            con.close()

    # getItemsMateriaPrimaPt
    # trae solo los items para materia prima e insumos
    def getItemsMateriaPrimaPt(self):
        sqlItems = '''
              SELECT
                    i.codigo_item,
                    i.descripcion,
                    i.costo,
                    i.codigo_de_barra  as codigo_de_barras,
                    i.stock_minimo,
                    i.stock_maximo,
                    i.fecha_vecimiento,
                    i.id_tipo_insumo,
                    ti.descripcion as tipo_insumo,
                    i.id_unidad_medida,
                    um.descripcion as unidad_medida,
                    i.id_impuesto,
                    im.descripcion as impuesto,
                    im.porcentaje,
                    i.id_categoria,
                    ca.descripcion as categoria,
                    i.id_marca,
                    ma.descripcion  as marca,
                    i.id_estado,
                    es.descripcion as estado ,
                    i.observaciones,
                    i.fecha_alta
                FROM
                    items i
                LEFT JOIN tipo_insumo ti ON ti.id = i.id_tipo_insumo
                LEFT JOIN unidad_medida um ON um.id = i.id_unidad_medida
                LEFT JOIN impuestos  im ON im.id = i.id_impuesto
                LEFT JOIN categorias  ca ON ca.id = i.id_categoria
                LEFT JOIN marcas ma ON ma.id = i.id_marca
                LEFT JOIN estados es ON es.id = i.id_estado
                where ti.id <> 9 
                '''
        #obtener conexion 
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        dicc_items = []
        try:
            cur.execute(sqlItems)
            row = cur.fetchall()
            if row:
                for item in row:
                    dicc_items.append({
                        'codigo_item': item[0],
                        'descripcion': item[1],
                        'costo': item,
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
                return dicc_items
        except Exception as e:
                print(f"Error al obtener los items: {e}")
                return dicc_items
        finally:
                if cur is not None:
                    cur.close()
                if con is not None:
                    con.close()

    

    # trae solo los items para producir 
    def getItemsPtProduccion(self):
        sqlItems = '''
              SELECT
                    i.codigo_item,
                    i.descripcion,
                    i.costo,
                    i.codigo_de_barra  as codigo_de_barras,
                    i.stock_minimo,
                    i.stock_maximo,
                    i.fecha_vecimiento,
                    i.id_tipo_insumo,
                    ti.descripcion as tipo_insumo,
                    i.id_unidad_medida,
                    um.descripcion as unidad_medida,
                    i.id_impuesto,
                    im.descripcion as impuesto,
                    im.porcentaje,
                    i.id_categoria,
                    ca.descripcion as categoria,
                    i.id_marca,
                    ma.descripcion  as marca,
                    i.id_estado,
                    es.descripcion as estado ,
                    i.observaciones,
                    i.fecha_alta
                FROM
                    items i
                LEFT JOIN tipo_insumo ti ON ti.id = i.id_tipo_insumo
                LEFT JOIN unidad_medida um ON um.id = i.id_unidad_medida
                LEFT JOIN impuestos  im ON im.id = i.id_impuesto
                LEFT JOIN categorias  ca ON ca.id = i.id_categoria
                LEFT JOIN marcas ma ON ma.id = i.id_marca
                LEFT JOIN estados es ON es.id = i.id_estado
                where ti.id = 9 
                '''
        #obtener conexion 
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        dicc_items = []
        try:
            cur.execute(sqlItems)
            row = cur.fetchall()
            if row:
                for item in row:
                    dicc_items.append({
                        'codigo_item': item[0],
                        'descripcion': item[1],
                        'costo': item,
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
                return dicc_items
        except Exception as e:
                print(f"Error al obtener los items: {e}")
                return dicc_items
        finally:
                if cur is not None:
                    cur.close()
                if con is not None:
                    con.close()
    def getConversionesPorItem(self, codigo_item):
        sql = """
            SELECT c.id_conversion, 
                c.id_unidad_origen, 
                uo.abreviatura as unidad_origen,
                c.id_unidad_destino, 
                ud.abreviatura as unidad_destino,
                c.factor, 
                c.observacion,
                c.fecha_registro
            FROM ref_conversion_unidad_producto c
            JOIN unidad_medida uo ON uo.id = c.id_unidad_origen
            JOIN unidad_medida ud ON ud.id = c.id_unidad_destino
            WHERE c.codigo_item = %s
            ORDER BY uo.abreviatura
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (codigo_item,))
            rows = cur.fetchall()
            return rows  # lista de tuplas
        except Exception as e:
            print(f"Error getConversionesPorItem: {e}")
            return []
        finally:
            cur.close()
            con.close()
    def guardarConversiones(self, codigo_item, conversiones):
        """
        Reemplaza todas las conversiones del item por las enviadas.
        conversiones: lista de dicts con claves: id_unidad_origen, id_unidad_destino, factor, observacion
        Si el dict tiene 'id_conversion' (para actualizar/eliminar) se podría usar un enfoque más fino,
        pero por simplicidad eliminamos todas y volvemos a insertar.
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            # 1. Eliminar conversiones existentes
            cur.execute("DELETE FROM ref_conversion_unidad_producto WHERE codigo_item = %s", (codigo_item,))
            # 2. Insertar nuevas
            for conv in conversiones:
                # Validar datos
                if not conv.get('unidad_origen_id') or not conv.get('unidad_destino_id') or not conv.get('factor'):
                    continue
                # Convertir factor a Decimal si es necesario
                factor = float(conv['factor'])
                observacion = conv.get('observacion', '')
                cur.execute("""
                    INSERT INTO ref_conversion_unidad_producto 
                    (codigo_item, id_unidad_origen, id_unidad_destino, factor, observacion)
                    VALUES (%s, %s, %s, %s, %s)
                """, (codigo_item, conv['unidad_origen_id'], conv['unidad_destino_id'], factor, observacion))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error guardarConversiones: {e}")
            return False
        finally:
            cur.close()
            con.close()