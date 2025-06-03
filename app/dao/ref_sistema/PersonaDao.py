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
                a.id_depar_ubi as id_depar_ubi,
                du.nombre_departamento ,
                a.id_ciudad AS ciudad_id,
                c.descripcion as nombre_ciudad,
                a.id_barrio AS barrio_id,
                b.nombre_barrio,
                a.direccion AS direccion_persona,
                a.id_pais
            FROM
                public.personas a
                join public.ciudades c  on a.id_ciudad = c.id 
                join departamento_ubicacion du  on du.id = a.id_depar_ubi 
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

    def getPersonasSinFuncionarios(self):
            persoSQL = """
               SELECT
                    a.id_persona,
                    concat(' ( ', a.ci ,' ) ',a.nombres, ' - ',a.apellidos) as nombre_apellido
                FROM public.personas a
                JOIN public.ciudades c ON a.id_ciudad = c.id
                JOIN public.departamento_ubicacion du ON du.id = a.id_depar_ubi
                JOIN public.barrios b ON b.id_barrio = a.id_barrio
                LEFT JOIN public.funcionarios f ON f.persona_id = a.id_persona
                WHERE f.id IS NULL;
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
    
    def getPersonasFuncionarios(self):
                persoSQL = """
                SELECT
                        a.id_persona,
                        concat(' ( ', a.ci ,' ) ',a.nombres, ' - ',a.apellidos) as nombre_apellido
                    FROM public.personas a
                    JOIN public.ciudades c ON a.id_ciudad = c.id
                    JOIN public.departamento_ubicacion du ON du.id = a.id_depar_ubi
                    JOIN public.barrios b ON b.id_barrio = a.id_barrio;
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

                

    def insertarPersona(self,cedula, nombres, apellidos, fecha_nacimiento,selsexo,selpais,seldepartamento,selciudad,selbarrio,direccion,correo_electronico,nro_contacto):
        
        personaSQL = """
        INSERT INTO public.personas
        (ci, nombres, apellidos, fecha_nacimiento, sexo, id_ciudad, id_barrio, direccion, correo_electronico, nro_contacto, id_depar_ubi, id_pais)
        VALUES( %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id_persona ;   
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(personaSQL, (cedula,nombres,apellidos, fecha_nacimiento, selsexo, selciudad,selbarrio, direccion, correo_electronico, nro_contacto,seldepartamento,selpais, ))
            id_persona = cur.fetchone()[0]
            con.commit()
            return id_persona
        except Exception as e:
            print(f" Error en insertarPersona : {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()


        
    def editarPersona(self,id_pers,cedula, nombres, apellidos, fecha_nacimiento,selsexo,selpais,
                        seldepartamento,selciudad,selbarrio,direccion,correo_electronico,nro_contacto):
        
        personaSQL = """
                UPDATE public.personas
                SET
                    ci = %s,
                    nombres = %s,
                    apellidos = %s,
                    fecha_nacimiento = %s,
                    sexo = %s,
                    id_ciudad = %s,
                    id_barrio = %s,
                    direccion = %s,
                    correo_electronico = %s,
                    nro_contacto = %s,
                    id_depar_ubi = %s,
                    id_pais = %s
                WHERE id_persona = %s
                RETURNING id_persona;         
        """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(personaSQL, (cedula,nombres,apellidos, fecha_nacimiento, selsexo, selciudad,
                                     selbarrio, direccion, correo_electronico, nro_contacto,
                                     seldepartamento,selpais,id_pers, ))
            id_persona = cur.fetchone()[0]
            con.commit()
            return id_persona
        except Exception as e:
            print(f" Error en editarPersona : {e}")
            return False
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
    


