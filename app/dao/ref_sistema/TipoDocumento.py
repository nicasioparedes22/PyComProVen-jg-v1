from app.conexion.Conexion import Conexion

class TipoDocumentoDAO:
    def obtener_datos_documento(self,tipo_documen, cur):
        """
        Obtiene datos del documento: id, nro_actual, nro_fin.
        Deja al llamador decidir cuándo actualizar.
        """
        sql_select = """
            SELECT id_tipo_documento, nro_actual, nro_fin
            FROM tipo_documento
            WHERE tipo_documen = %s AND estado = true 
            FOR UPDATE
        """

        cur.execute(sql_select, (tipo_documen,))
        doc = cur.fetchone()

        if not doc:
            raise Exception(f"No se encontró configuración para tipo de documento: {tipo_documen}")

        id_tipo_documento, nro_actual, nro_fin = doc
        nro_actual = nro_actual or 0

        return {
            "id_tipo_documento": id_tipo_documento,
            "nro_actual": nro_actual,
            "nro_fin": nro_fin
        }
    

    def obtener_datos_documento_by_sucursal_por_tipo_docu(self,sucursal_id,tipo_docum):
        """
        Obtiene datos del documento: id, nro_actual, nro_fin.
        Deja al llamador decidir cuándo actualizar.
        """
        sql_select = """
            SELECT id_tipo_documento, nro_actual, nro_fin, tipo_documen
            FROM tipo_documento
            WHERE tipo_documen = %s AND estado = true  and id_sucursal = %s
            FOR UPDATE
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
          cur.execute(sql_select, (tipo_docum, sucursal_id,))
          return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener los tipo documento: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def obtener_datos_documento_by_sucursal(self,sucursal_id,tipo_docum):
        """
        Obtiene datos del documento: id, nro_actual, nro_fin.
        Deja al llamador decidir cuándo actualizar.
        """
        sql_select = """
            SELECT id_tipo_documento, nro_actual, nro_fin, tipo_documen
            FROM tipo_documento
            WHERE id_tipo_documento = %s AND estado = true  and id_sucursal = %s
            FOR UPDATE
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
          cur.execute(sql_select, (tipo_docum, sucursal_id,))
          return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener los tipo documento: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def obtener_datos_documento_by_sucursal_val_timbrado_fecha(self,sucursal_id,tipo_docum):
        """
        Obtiene datos del documento: id, nro_actual, nro_fin.
        Deja al llamador decidir cuándo actualizar.
        """
        sql_select = """
            SELECT id_tipo_documento, nro_inicial,nro_actual, nro_fin,timbrado_doc 
            FROM tipo_documento
            WHERE id_sucursal = %s AND estado = true  and tipo_documen = %s
            and (NOW()::date >= validez_ini_timbrado AND NOW()::date <= validez_timbrado_doc)
            FOR UPDATE
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
          cur.execute(sql_select, (sucursal_id,tipo_docum,))
          return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener los tipo documento: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
    
    def actualizar_numero_documento(self,id_tipo_documento, nuevo_nro, cur):
        """
        Actualiza nro_actual del documento.
        """
        sql_update = """
            UPDATE tipo_documento
            SET nro_actual = %s
            WHERE id_tipo_documento = %s
        """
        cur.execute(sql_update, (nuevo_nro, id_tipo_documento))
        return cur.rowcount > 0




    def obtener_datos_documento_by_por_id_tipo_docu(self,id_tipo_documento, cur):
            """
            Obtiene datos del documento: id, nro_actual, nro_fin.
            Deja al llamador decidir cuándo actualizar.
            """
            sql_select = """
                SELECT id_tipo_documento, nro_actual, nro_fin, tipo_documen
                FROM tipo_documento
                WHERE id_tipo_documento = %s AND estado = true 
                FOR UPDATE
            """
         
            try:
                cur.execute(sql_select, (id_tipo_documento,))
                return cur.fetchall()
            except Exception as e:
                print(f"Error al obtener los tipo documento: {e}")
                return []
               

