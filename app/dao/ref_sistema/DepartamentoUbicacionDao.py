from app.conexion.Conexion import Conexion

class DepartamentoUbicacionDao:

    def getDepartamentoUbicacion(self):
        depUbiSQL = """
            select 
                d.id,
                d.nombre_departamento,
                d.id_pais,
                p.paises as nombre_pais
            from
                public.departamento_ubicacion d
            join
                public.paises p on d.id_pais =  p.id;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(depUbiSQL)
            listar_dep_ubi = cur.fetchall()
            return listar_dep_ubi
        except Exception as e:
            print(f"Error al obtener los departamentos y ubicaciones: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def getDepartamentoUbicacionByPais(self,id_pais):
        depUbiSQL = """  select 
                d.id,
                d.nombre_departamento
            from
                public.departamento_ubicacion d
            join
                public.paises p on d.id_pais =  p.id
            where d.id_pais = %s
            """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(depUbiSQL, (id_pais,))
            listar_dep_ubi = cur.fetchall()
            return [{'id': item[0], 'nombre_depar': item[1]} for item in listar_dep_ubi ] if listar_dep_ubi else []
        except Exception as e:
            print(f"Error al obtener los departamentos y ubicaciones: {e}")
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()



    def insertDepartamento(self, nombre_departamento, id_pais):
        deparSQL_check = """
            select
                id
            from
                public.departamento_ubicacion
            where 
	            lower(nombre_departamento) = lower(%s) and id_pais = %s; 
        """
        deparSQL_insert = """
            INSERT INTO public.departamento_ubicacion 
                (nombre_departamento, id_pais)
            VALUES (%s, %s) RETURNING id;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            #Verificar si ya existe el departamento en el mimso pais
            cur.execute(deparSQL_check, (nombre_departamento, id_pais,))
            existe = cur.fetchone()
            if existe:
                # ya existe, no insertar
                return False
            # Insertar nuevo departamento 
            cur.execute(deparSQL_insert, (nombre_departamento, id_pais,))
            id_departamento = cur.fetchone()[0]
            con.commit()
            return id_departamento
        except Exception as e:
            con.rollback()
            print(f"Error al insertar el departamento: {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def updateDepartamento(self, id_departamento, nombre_departamento, id_pais):
        deparSQL_check = """
            SELECT id FROM public.departamento_ubicacion
            WHERE lower(nombre_departamento) = lower(%s) AND id_pais = %s AND id <> %s;
        """
        deparSQL_update = """
            UPDATE public.departamento_ubicacion
            SET nombre_departamento = %s, id_pais = %s
            WHERE id = %s;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            # Verificar si ya existe otro departamento con el mismo nombre en el mismo país
            cur.execute(deparSQL_check, (nombre_departamento, id_pais, id_departamento,))
            existe = cur.fetchone()
            if existe:
                # Ya existe, no actualizar
                return False
            # Actualizar el departamento
            cur.execute(deparSQL_update, (nombre_departamento, id_pais, id_departamento,))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error al actualizar el departamento: {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
                
    def deleteDepartamento(self, id_departamento):
        """
        Elimina un departamento por su id.
        Retorna True si se eliminó correctamente, False si hubo un error.
        """
        deparSQL_delete = """
            DELETE FROM public.departamento_ubicacion
            WHERE id = %s;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(deparSQL_delete, (id_departamento,))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error al eliminar el departamento: {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()