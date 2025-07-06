from app.conexion.Conexion import Conexion

class TipoDocumentoDAO:

    def obtener_nro_documento(self, tipo_documen):
        sql_select = """
            SELECT id_tipo_documento, nro_actual, nro_fin
            FROM tipo_documento
            WHERE tipo_documen = %s AND estado = 'A'
            FOR UPDATE
        """
        sql_update = """
            UPDATE tipo_documento
            SET nro_actual = %s
            WHERE id_tipo_documento = %s
        """

        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            # Iniciar transacción explícitamente
            cur.execute(sql_select, (tipo_documen,))
            doc = cur.fetchone()

            if not doc:
                raise Exception(f"No se encontró configuración para tipo de documento: {tipo_documen}")

            id_tipo_documento, nro_actual, nro_fin = doc
            nro_actual = nro_actual or 0
            nuevo_nro = nro_actual + 1

            # Validar límite si aplica
            if nro_fin and nuevo_nro > nro_fin:
                raise Exception("Se ha alcanzado el número final permitido para este documento.")

            # Actualizar nro_actual
            cur.execute(sql_update, (nuevo_nro, id_tipo_documento))
            con.commit()

            # Armar formato (ej: PED-000001)
            nro_formateado = f"{tipo_documen}-{nuevo_nro:06d}"

            return nro_formateado

        except Exception as e:
            con.rollback()
            print(f"Error al obtener número de documento: {e}")
            return None
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
