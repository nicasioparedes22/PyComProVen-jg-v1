from app.conexion.Conexion import Conexion

class UnidadMedidaDao:
    def getUnidadesMedida(self):
        sql = """
            SELECT id, descripcion, abreviatura FROM public.unidad_medida;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql)
            return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener las unidades de medida: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def getUnidadesMedidaConversion(self):
        sql = """
            SELECT id, descripcion, abreviatura FROM public.unidad_medida um where um.id in(1,5) 
            """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql)
            return cur.fetchall()
        except Exception as e:
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()