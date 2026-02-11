from app.conexion.Conexion import Conexion

class CategoriaDao:
    
    @classmethod
    def getCategorias(cls):
        """Obtener todas las categorías con estado"""
        sqlCategoria = '''SELECT id, descripcion, abreviatura, COALESCE(estado, true) as estado
                         FROM public.categorias 
                         ORDER BY descripcion;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sqlCategoria)
            return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener las categorias: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
    
    @classmethod
    def getCategoriaById(cls, id_categoria):
        """Obtener categoría por ID"""
        sql = '''SELECT id, descripcion, abreviatura, COALESCE(estado, true) as estado
                 FROM public.categorias 
                 WHERE id = %s;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (id_categoria,))
            return cur.fetchone()
        except Exception as e:
            print(f"Error al obtener categoría: {e}")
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
            sql = '''SELECT COUNT(*) FROM public.categorias 
                     WHERE UPPER(descripcion) = UPPER(%s) AND id != %s;'''
            params = (descripcion, id_excluir)
        else:
            sql = '''SELECT COUNT(*) FROM public.categorias 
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
    def insertCategoria(cls, descripcion, abreviatura):
        """Insertar nueva categoría"""
        sql = '''INSERT INTO public.categorias (descripcion, abreviatura, estado) 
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
            print(f"Error al insertar categoría: {e}")
            return None
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
    
    @classmethod
    def updateCategoria(cls, id_categoria, descripcion, abreviatura):
        """Actualizar categoría existente"""
        sql = '''UPDATE public.categorias 
                 SET descripcion = %s, abreviatura = %s 
                 WHERE id = %s;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (descripcion.strip(), abreviatura.strip().upper(), id_categoria))
            con.commit()
            return cur.rowcount > 0
        except Exception as e:
            con.rollback()
            print(f"Error al actualizar categoría: {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
    
    @classmethod
    def cambiarEstado(cls, id_categoria, nuevo_estado):
        """Cambiar estado (activar/inactivar) de la categoría"""
        sql = '''UPDATE public.categorias 
                 SET estado = %s 
                 WHERE id = %s;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (nuevo_estado, id_categoria))
            con.commit()
            return cur.rowcount > 0
        except Exception as e:
            con.rollback()
            print(f"Error al cambiar estado de categoría: {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()