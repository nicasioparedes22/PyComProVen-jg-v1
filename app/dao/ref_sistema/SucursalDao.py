from app.conexion.Conexion import Conexion
class SucursalDao:
    def get_sucursal_by_id(self, sucursal_id):
        query = "SELECT * FROM sucursales  WHERE id_sucursal = %s"
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(query, (sucursal_id,))
            return cur.fetchone()   
        except Exception as e:
            print(f"Error al obtener la sucursales : {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def get_all_sucursales(self):
        query = '''SELECT id_sucursal, 
                su.id_establecimiento, 
                nombre_sucursal, 
                direccion,
                concat('Depto: ',du.nombre_departamento,' Ciudad: ', c.descripcion) as ciudad 
                , su.telefono, 
                correo,
                activo,
                e.nombre_establecimiento,
                su.ciudad_id,
                punto_expedicion
                FROM public.sucursales su
                join ciudades c on c.id = su.ciudad_id
                join departamento_ubicacion du on du.id = c.id_depar_ubicacion
                join establecimiento e on e.id_establecimiento = su.id_establecimiento  '''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(query)
            return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener sucursales: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def insert_sucursal(self,id_establecimiento, nombre_sucursal, direccion, ciudad_id, telefono, correo, punto_expedicion):
        sucurSQL_check = "SELECT id_sucursal FROM sucursales WHERE nombre_sucursal = %s AND direccion = %s  AND punto_expedicion = %s"
        sucurSQL = """INSERT INTO public.sucursales
        (id_establecimiento, nombre_sucursal, direccion, ciudad_id, telefono, correo, activo, punto_expedicion)
        VALUES(%s, %s, %s, %s, %s, %s, true, %s) RETURNING id_sucursal;"""
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            # Verificar si ya existe la sucursal con el mismo nombre y dirección
            cur.execute(sucurSQL_check, (nombre_sucursal, direccion,punto_expedicion,))
            existe = cur.fetchone()
            if existe:
                return False
            
            # Insertar nueva sucursal
            cur.execute(sucurSQL, (id_establecimiento, nombre_sucursal, direccion, ciudad_id, telefono, correo,punto_expedicion,))
            id_sucursal = cur.fetchone()[0]
            con.commit()
            return id_sucursal
        except Exception as e:
            print(f"Error al insertar la sucursal: {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()


    def update_sucursal(self, id_sucursal, id_establecimiento, nombre_sucursal, direccion, ciudad_id, telefono, correo, punto_expedicion):
        # Verificar si la sucursal ya existe con el mismo nombre y dirección
            sucurSQL_check = "SELECT id_sucursal FROM sucursales WHERE nombre_sucursal = %s AND direccion = %s AND punto_expedicion = %s AND id_sucursal != %s"
            
           
            updateSQL = """UPDATE public.sucursales
            SET id_establecimiento = %s, nombre_sucursal = %s, direccion = %s,
                ciudad_id = %s, telefono = %s, correo = %s,  punto_expedicion = %s
            WHERE id_sucursal = %s;"""
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            try:
                # Verificar si ya existe la sucursal con el mismo nombre y dirección
                cur.execute(sucurSQL_check, (nombre_sucursal, direccion, punto_expedicion, id_sucursal,))
                existe = cur.fetchone()
                if existe:
                    return False
                cur.execute(updateSQL, (id_establecimiento, nombre_sucursal, direccion, ciudad_id, telefono, correo, punto_expedicion, id_sucursal,))
                con.commit()
                return True
            except Exception as e:
                print(f"Error al actualizar la sucursal: {e}")
                return False
            finally:
                if cur is not None:
                    cur.close()
                if con is not None:
                    con.close()
                               
    def delete_sucursal(self, id_sucursal):
        deleteSQL = "DELETE FROM public.sucursales WHERE id_sucursal = %s;"
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(deleteSQL, (id_sucursal,))
            con.commit()
            return True
        except Exception as e:
            print(f"Error al eliminar la sucursal: {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()