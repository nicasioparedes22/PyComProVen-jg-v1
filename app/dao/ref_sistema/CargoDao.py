from app.conexion.Conexion import Conexion

class CargoDao:
    def getCargos(self):
        sql = """
            SELECT id_cargo, nombre, departamento_id FROM public.cargos ORDER BY id_cargo;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql)
            return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener los cargos: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def getCargosPorDepartamento(self, id_departamento):
        sql = """
            SELECT id_cargo, nombre FROM public.cargos 
            WHERE departamento_id = %s ORDER BY nombre;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (id_departamento,))
            return cur.fetchall()
        except Exception as e:
            print(f"Error al obtener los cargos por departamento: {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()


    def insertCargo(self, nombre, departamento_id):
        sql_check = """
            SELECT id_cargo FROM public.cargos 
            WHERE LOWER(nombre) = LOWER(%s) AND departamento_id = %s;
        """
        sql_insert = """
            INSERT INTO public.cargos (nombre, departamento_id)
            VALUES (%s, %s) RETURNING id_cargo;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql_check, (nombre, departamento_id))
            if cur.fetchone():
                return None
            cur.execute(sql_insert, (nombre, departamento_id))
            id_cargo = cur.fetchone()[0]
            con.commit()
            return id_cargo
        except Exception as e:
            con.rollback()
            print(f"Error al insertar el cargo: {e}")
            return None
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def updateCargo(self, id_cargo, nombre, departamento_id):
        sql_check = """
            SELECT COUNT(*) FROM public.cargos
            WHERE LOWER(nombre) = LOWER(%s) AND departamento_id = %s AND id_cargo <> %s;
        """
        sql_update = """
            UPDATE public.cargos
            SET nombre = %s, departamento_id = %s
            WHERE id_cargo = %s;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql_check, (nombre, departamento_id, id_cargo))
            if cur.fetchone()[0] > 0:
                print(f"Ya existe un cargo con el nombre '{nombre}' en ese departamento.")
                return False
            cur.execute(sql_update, (nombre, departamento_id, id_cargo))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error al actualizar el cargo: {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

    def deleteCargo(self, id_cargo):
        sql = "DELETE FROM public.cargos WHERE id_cargo = %s;"
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sql, (id_cargo,))
            con.commit()
            return True
        except Exception as e:
            con.rollback()
            print(f"Error al eliminar el cargo: {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()