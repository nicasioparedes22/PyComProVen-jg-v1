from app.conexion.Conexion import Conexion

class ItemDao:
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
            i.fecha_alta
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