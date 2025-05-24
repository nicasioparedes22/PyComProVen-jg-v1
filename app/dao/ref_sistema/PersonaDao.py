from app.conexion.Conexion import Conexion

class PersonaDao:

    def getPersonas(self):
        persoSQL = """
            SELECT
                a.id_persona,
                a.nombres AS nombres_persona,
                a.apellidos AS apellidos_persona,
                a.ci AS cedula,
                a.correo_electronico AS email,
                a.nro_contacto AS telefono,
                a.fecha_nacimiento AS fecha_nac,
                a.sexo AS genero,
                du.id as id_depar_ubi,
                du.nombre_departamento ,
                a.id_ciudad AS ciudad_id,
                c.descripcion as nombre_ciudad,
                a.id_barrio AS barrio_id,
                b.nombre_barrio,
                a.direccion AS direccion_persona
            FROM
                public.personas a
                join public.ciudades c  on a.id_ciudad = c.id 
                join departamento_ubicacion du  on du.id = c.id_depar_ubicacion 
                join public.barrios b on b.id_barrio = a.id_barrio;
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(persoSQL)
            lista_persona = cur.fetchall()
            return lista_persona
        except Exception as e:
            print(f" Error en getPersonas : {e}")
            return []
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()