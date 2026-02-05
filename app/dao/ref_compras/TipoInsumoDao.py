from app.conexion.Conexion import Conexion
class TipoInsumoDao:
    
    @classmethod
    def getTipoInsumos(cls):
        """Obtener todos los tipos de insumo con estado"""
        sql = '''SELECT id, descripcion, descrip_corta, COALESCE(estado, true) as estado
                 FROM public.tipo_insumo 
                 ORDER BY descripcion;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql)
            return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener los tipos de insumo: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
    
    @classmethod
    def getTipoInsumoById(cls, id_tipo_insumo):
        """Obtener tipo de insumo por ID"""
        sql = '''SELECT id, descripcion, descrip_corta, COALESCE(estado, true) as estado
                 FROM public.tipo_insumo 
                 WHERE id = %s;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (id_tipo_insumo,))
            return cur.fetchone()
        except Exception as e:
            print(f"Error al obtener tipo de insumo: {e}")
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
            sql = '''SELECT COUNT(*) FROM public.tipo_insumo 
                     WHERE UPPER(descripcion) = UPPER(%s) AND id != %s;'''
            params = (descripcion, id_excluir)
        else:
            sql = '''SELECT COUNT(*) FROM public.tipo_insumo 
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
    def insertTipoInsumo(cls, descripcion, abreviatura):
        """Insertar nuevo tipo de insumo"""
        sql = '''INSERT INTO public.tipo_insumo (descripcion, descrip_corta, estado) 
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
            print(f"Error al insertar tipo de insumo: {e}")
            return None
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
    
    @classmethod
    def updateTipoInsumo(cls, id_tipo_insumo, descripcion, abreviatura):
        """Actualizar tipo de insumo existente"""
        sql = '''UPDATE public.tipo_insumo 
                 SET descripcion = %s, descrip_corta = %s 
                 WHERE id = %s;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (descripcion.strip(), abreviatura.strip().upper(), id_tipo_insumo))
            con.commit()
            return cur.rowcount > 0
        except Exception as e:
            con.rollback()
            print(f"Error al actualizar tipo de insumo: {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
    
    @classmethod
    def cambiarEstado(cls, id_tipo_insumo, nuevo_estado):
        """Cambiar estado (activar/inactivar) del tipo de insumo"""
        sql = '''UPDATE public.tipo_insumo 
                 SET estado = %s 
                 WHERE id = %s;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (nuevo_estado, id_tipo_insumo))
            con.commit()
            return cur.rowcount > 0
        except Exception as e:
            con.rollback()
            print(f"Error al cambiar estado del tipo de insumo: {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()