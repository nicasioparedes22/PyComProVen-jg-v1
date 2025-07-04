from app.conexion.Conexion import Conexion

class PedidosInternosDAO:
    def getPedidoInternos(sef):
        sqlPedidoInterno = '''SELECT id_solicitud, nro_solicitud
            FROM public.solicitud_pedidos_internos;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sqlPedidoInterno)
            return cur.fetchall()
        except Exception as e:
            print(f" Error al obtener las Categorias: {e}")
            return[]
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()