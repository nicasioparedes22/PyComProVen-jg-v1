from app.conexion.Conexion import Conexion

class CiudadDao:

    def getCiudades(self):
        ciudadSQL = """
            select c.id as id_ciudad, c.descripcion as ciudad,
            du.id  as id_depar_ubi,du.nombre_departamento,
            p.id  as id_pais,p.paises 
            from ciudades c 
            inner join departamento_ubicacion du 
            on du.id = c.id_depar_ubicacion 
            inner join paises p 
            on p.id = du.id_pais;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(ciudadSQL)
            lista_ciudad = cur.fetchall()
            return lista_ciudad
        except Exception as e:
            print(f"Error al obtener las ciudades : {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if  con is not None:
                con.close()
    
    def insertCiudad(self, nombre_ciudad, id_depar_ubi):
        ciudadSQL_check = """
            SELECT
                id
            FROM
                public.ciudades
            WHERE
                lower(descripcion) = lower(%s) AND id_depar_ubicacion = %s;
        """

        ciudadSQL = """ INSERT INTO public.ciudades
        ( descripcion, id_depar_ubicacion)
        VALUES(%s, %s) RETURNING id;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            # Verificar si ya existe el departamento en el mismo departamento 
            cur.execute(ciudadSQL_check, (nombre_ciudad, id_depar_ubi,))
            existe = cur.fetchone()
            if existe:
                return False
            cur.execute(ciudadSQL, (nombre_ciudad, id_depar_ubi,))
            id_ciudad = cur.fetchone()[0]
            con.commit()
            return id_ciudad
        except Exception as e:
            print(f"Error al insertar la ciudad : {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def eliminarCiudad(self,id_ciudad):
        ciudadSQL = """
                delete from public.ciudades where id = %s
            """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(ciudadSQL, (id_ciudad,))
            con.commit()
            return True
        except Exception as e:
            print(f"Error al eliminar la ciudad : {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
    

    def editarCiudad(self, id_ciudad, nombre_ciudad, id_depar_ubi):
            ciudadSQL_check = """
                SELECT
                    id
                FROM
                    public.ciudades
                WHERE
                    lower(descripcion) = lower(%s) AND id_depar_ubicacion = %s AND id != %s;
            """

            ciudadSQL = """
                UPDATE public.ciudades
                SET descripcion = %s, id_depar_ubicacion = %s
                WHERE id = %s
                RETURNING id;
            """
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            try:
                # Verificar si ya existe la ciudad con el mismo nombre en el mismo departamento (excluyendo la ciudad actual)
                cur.execute(ciudadSQL_check, (nombre_ciudad, id_depar_ubi, id_ciudad,))
                existe = cur.fetchone()
                if existe:
                    return False

                cur.execute(ciudadSQL, (nombre_ciudad, id_depar_ubi, id_ciudad,))
                rows_affected = cur.rowcount
                con.commit()
                if rows_affected > 0:
                    return True
                else:
                    return False
            except Exception as e:
                print(f"Error al editar la ciudad : {e}")
                return False
            finally:
                if cur is not None:
                    cur.close()
                if con is not None:
                    con.close()

    def getCiudadUbicacionByDepar(self,id_depar):
            depCiudadSQL = """  select a.id as id_ciudad, 
                a.descripcion as nombre_ciudad,
                a.id_depar_ubicacion 
                from public.ciudades a
                 join departamento_ubicacion du on du.id = a.id_depar_ubicacion 
                 where a.id_depar_ubicacion = %s
                """
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            try:
                cur.execute(depCiudadSQL, (id_depar,))
                listar_ciu = cur.fetchall()
                return [{'id_ciudad': item[0], 'nombre_ciudad': item[1],'id_depar_ubicacion': item[2], } for item in listar_ciu ] if listar_ciu else []
            except Exception as e:
                print(f"Error al obtener las clidades por id depar y ubicaciones: {e}")
            finally:
                if cur is not None:
                    cur.close()
                if con is not None:
                    con.close()

    def getBarrioUbicacionByCiudad(self,id_ciudad):
            depBarrioSQL = """ select a.id_barrio, 
                a.nombre_barrio 
                from public.barrios  a
                 join ciudades du on du.id = a.id_ciudad 
                 where a.id_ciudad = %s
                """
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            try:
                cur.execute(depBarrioSQL, (id_ciudad,))
                listar_barrio = cur.fetchall()
                return [{'id_barrio': item[0], 'nombre_barrio': item[1] } for item in listar_barrio ] if listar_barrio else []
            except Exception as e:
                print(f"Error al obtener barrio por ciudad: {e}")
            finally:
                if cur is not None:
                    cur.close()
                if con is not None:
                    con.close()


    def getCiudadesCombinaDepartamento(self):
            ''' Obtener las ciudades con su departamento '''
            ciudadSQL = """
                   select c.id as id_ciudad, 
                 concat( ' Depar: ',du.nombre_departamento, ', Ciudad: ',c.descripcion ) as ciudad
                from ciudades c 
                inner join departamento_ubicacion du 
                on du.id = c.id_depar_ubicacion 
                inner join paises p 
                on p.id = du.id_pais;
            """
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            try:
                cur.execute(ciudadSQL)
                lista_ciudad = cur.fetchall()
                return lista_ciudad
            except Exception as e:
                print(f"Error al obtener las ciudades : {e}")
                return []
            finally:
                if cur is not None:
                    cur.close()
                if  con is not None:
                    con.close()