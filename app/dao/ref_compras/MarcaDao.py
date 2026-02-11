from app.conexion.Conexion import Conexion

class MarcaDao:
    
    @classmethod
    def getMarcas(cls):
        """Obtener todas las marcas con estado"""
        sqlMarca = '''SELECT id, descripcion, COALESCE(estado, true) as estado
                     FROM public.marcas 
                     ORDER BY descripcion;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sqlMarca)
            return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener las marcas: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
    
    @classmethod
    def getMarcaById(cls, id_marca):
        """Obtener marca por ID"""
        sql = '''SELECT id, descripcion, COALESCE(estado, true) as estado
                 FROM public.marcas 
                 WHERE id = %s;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (id_marca,))
            return cur.fetchone()
        except Exception as e:
            print(f"Error al obtener marca: {e}")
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
            sql = '''SELECT COUNT(*) FROM public.marcas 
                     WHERE UPPER(descripcion) = UPPER(%s) AND id != %s;'''
            params = (descripcion, id_excluir)
        else:
            sql = '''SELECT COUNT(*) FROM public.marcas 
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
    def insertMarca(cls, descripcion):
        """Insertar nueva marca"""
        sql = '''INSERT INTO public.marcas (descripcion, estado) 
                 VALUES (%s, true) RETURNING id;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (descripcion.strip(),))
            id_insertado = cur.fetchone()[0]
            con.commit()
            return id_insertado
        except Exception as e:
            con.rollback()
            print(f"Error al insertar marca: {e}")
            return None
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
    
    @classmethod
    def updateMarca(cls, id_marca, descripcion):
        """Actualizar marca existente"""
        sql = '''UPDATE public.marcas 
                 SET descripcion = %s 
                 WHERE id = %s;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (descripcion.strip(), id_marca))
            con.commit()
            return cur.rowcount > 0
        except Exception as e:
            con.rollback()
            print(f"Error al actualizar marca: {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
    
    @classmethod
    def cambiarEstado(cls, id_marca, nuevo_estado):
        """Cambiar estado (activar/inactivar) de la marca"""
        sql = '''UPDATE public.marcas 
                 SET estado = %s 
                 WHERE id = %s;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (nuevo_estado, id_marca))
            con.commit()
            return cur.rowcount > 0
        except Exception as e:
            con.rollback()
            print(f"Error al cambiar estado de marca: {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()