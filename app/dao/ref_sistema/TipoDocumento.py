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

