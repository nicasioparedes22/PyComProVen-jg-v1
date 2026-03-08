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

    def get_presupuesto_aprobador(self, tipo_proceso):
            """
            Devuelve la lista de IDs de funcionarios aprobadores para un proceso específico,
            sin importar quién sea el solicitante.
            """
            sql = """
                SELECT DISTINCT id_funcionario_aprobador
                FROM public.matriz_aprobadores
                WHERE activo = TRUE
                AND tipo_proceso = %s;
            """
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            try:
                cur.execute(sql, (tipo_proceso,))
                rows = cur.fetchall()
                # Retorna una lista de IDs [10, ...]
                return [row[0] for row in rows]
            except Exception as e:
                print(f"Error en get_approvers_por_proceso: {e}")
                return []
            finally:
                if cur:
                    cur.close()
                if con:
                    con.close()