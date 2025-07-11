from app.conexion.Conexion import Conexion

class MatrizAprobadoresDAO:
    """
    DAO para acceder a la tabla matriz_aprobadores.
    Provee métodos para verificar permisos y gestionar registros.
    """
    def get_approvers(self, id_solicitante, tipo_proceso):
        """
        Devuelve la lista de aprobadores válidos para un solicitante y proceso dado.
        Cada elemento es el id del funcionario aprobador.
        """
        sql = """
            SELECT id_funcionario_aprobador
              FROM public.matriz_aprobadores
             WHERE activo = TRUE
               AND id_funcionario_solicitante = %s
               AND tipo_proceso               = %s
             ORDER BY monto_min ASC;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (id_solicitante, tipo_proceso))
            rows = cur.fetchall()
            # Extrae solo el primer campo de cada tupla
            return [row[0] for row in rows]
        except Exception as e:
            print(f"Error en get_approvers: {e}")
            return []
        finally:
            if cur:
                cur.close()
            if con:
                con.close()