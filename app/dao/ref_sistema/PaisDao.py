from app.conexion.Conexion import Conexion

class PaisDao:
    def getPais(self):
        paisSQL = """
            SELECT id, paises FROM public.paises order by id ;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(paisSQL)
            listar_paises = cur.fetchall()
            return listar_paises
        except Exception as e:
            print(f"Error al obtener los paises: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def insertPais(self, nombre_pais):
        paisSQL_check = """ SELECT id FROM public.paises WHERE LOWER(paises) = LOWER(%s);
        """
        paisSQL = """
    INSERT INTO public.paises (paises)
    VALUES (%s) RETURNING id;
    """
        conexion = Conexion()
        con =conexion.getConexion()
        cur = con.cursor()
        try:
                # Verificar si ya existe el país (ignorando mayúsculas/minúsculas)
            cur.execute(paisSQL_check, (nombre_pais,))
            existing = cur.fetchone()
            if existing:
                # Ya existe, no insertar
                return None
            # Insertar nuevo país
            cur.execute(paisSQL, (nombre_pais,))
            id_pais = cur.fetchone()[0]
            con.commit()
            return id_pais
        except Exception as e:
            con.rollback()
            print(f"Error al insertar el pais: {e}")
            return None
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def updatePais(self, id_pais, nombre_pais):
        # consulta para verificar si ya existe otro paises con es nombre
        checkSQL = """
        SELECT COUNT(*) FROM public.paises
        WHERE paises = %s AND id <> %s;
      """
        paisSQL = """
            UPDATE public.paises
            SET paises = %s
            WHERE id = %s;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            # balidacion ya existe otro paios con el mismo  nombre
            cur.execute(checkSQL, (nombre_pais, id_pais,))
            count = cur.fetchone()[0]
            if count > 0:
                print(f"Ya existe un país con el nombre '{nombre_pais}'.")
                return False
            cur.execute(paisSQL, (nombre_pais, id_pais,))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error al actualizar el pais: {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def deletePais(self, id_pais):
        """ elimina pais """
        paisSQL = """
            DELETE FROM public.paises
            WHERE id = %s;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur =  con.cursor()
        try:
            cur.execute(paisSQL, (id_pais,))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error al eliminar el pais: {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def getCiudadByIdPais(self, id):
            
            querySQL = """
                SELECT id, descripcion
                FROM ciudades WHERE id_pais = %s
            """
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            try:    
                cur.execute(querySQL, (id,))
                lista = cur.fetchall()
                    # Convierte resultados a lista de diccionarios
                return [{'id': item[0], 'descripcion': item[1]} for item in lista] if lista else []  ##
            except con.Error as e:
                print(f"pgcode = {e.pgcode} , mensaje = {e.pgerror}")            
                return []
            finally:
                cur.close()
                con.close()
    


