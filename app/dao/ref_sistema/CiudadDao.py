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