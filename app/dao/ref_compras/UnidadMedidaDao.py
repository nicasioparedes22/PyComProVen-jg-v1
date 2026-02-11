from app.conexion.Conexion import Conexion

class UnidadMedidaDao:
    
    @classmethod
    def getUnidadesMedidas(cls):
        """Obtener todas las unidades de medida con estado"""
        sql = '''SELECT id, descripcion, abreviatura, COALESCE(estado, true) as estado
                 FROM public.unidad_medida 
                 ORDER BY descripcion;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql)
            return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener unidades de medida: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
    
    @classmethod
    def getUnidadMedidaById(cls, id_unidad_medida):
        """Obtener unidad de medida por ID"""
        sql = '''SELECT id, descripcion, abreviatura, COALESCE(estado, true) as estado
                 FROM public.unidad_medida 
                 WHERE id = %s;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (id_unidad_medida,))
            return cur.fetchone()
        except Exception as e:
            print(f"Error al obtener unidad de medida: {e}")
            return None
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
    
    @classmethod
    def existeDescripcion(cls, descripcion, id_excluir=None):
        """Verificar si ya existe una descripción (para evitar duplicados)"""
        if id_excluir:
            sql = '''SELECT COUNT(*) FROM public.unidad_medida 
                     WHERE UPPER(descripcion) = UPPER(%s) AND id != %s;'''
            params = (descripcion, id_excluir)
        else:
            sql = '''SELECT COUNT(*) FROM public.unidad_medida 
                     WHERE UPPER(descripcion) = UPPER(%s);'''
            params = (descripcion,)
        
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, params)
            resultado = cur.fetchone()
            return resultado[0] > 0
        except Exception as e:
            print(f"Error al verificar descripción: {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
    
    @classmethod
    def insertUnidadMedida(cls, descripcion, abreviatura):
        """Insertar nueva unidad de medida"""
        sql = '''INSERT INTO public.unidad_medida (descripcion, abreviatura, estado) 
                 VALUES (%s, %s, true) RETURNING id;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (descripcion.strip(), abreviatura.strip().upper()))
            id_insertado = cur.fetchone()[0]
            con.commit()
            return id_insertado
        except Exception as e:
            con.rollback()
            print(f"Error al insertar unidad de medida: {e}")
            return None
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
    
    @classmethod
    def updateUnidadMedida(cls, id_unidad_medida, descripcion, abreviatura):
        """Actualizar unidad de medida existente"""
        sql = '''UPDATE public.unidad_medida 
                 SET descripcion = %s, abreviatura = %s 
                 WHERE id = %s;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (descripcion.strip(), abreviatura.strip().upper(), id_unidad_medida))
            con.commit()
            return cur.rowcount > 0
        except Exception as e:
            con.rollback()
            print(f"Error al actualizar unidad de medida: {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
    
    @classmethod
    def cambiarEstado(cls, id_unidad_medida, nuevo_estado):
        """Cambiar estado (activar/inactivar) de la unidad de medida"""
        sql = '''UPDATE public.unidad_medida 
                 SET estado = %s 
                 WHERE id = %s;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (nuevo_estado, id_unidad_medida))
            con.commit()
            return cur.rowcount > 0
        except Exception as e:
            con.rollback()
            print(f"Error al cambiar estado de unidad de medida: {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()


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
            SELECT id, descripcion, abreviatura, estado FROM public.unidad_medida um where um.id in(1,5) 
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