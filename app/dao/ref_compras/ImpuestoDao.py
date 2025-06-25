from app.conexion.Conexion import Conexion

class ImpuestoDao:
    def getImpuestos(self):
        sqlImpuesto = '''SELECT id, descripcion, porcentaje, factor_aplicacion, divisor_incluido FROM public.impuestos;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sqlImpuesto)
            return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener los impuestos: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
