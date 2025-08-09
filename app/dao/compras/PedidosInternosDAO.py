from app.conexion.Conexion import Conexion
from app.dao.ref_sistema.TipoDocumento import TipoDocumentoDAO
import psycopg2


class PedidosInternosDAO:
    
    def get_by_id(self, id_solicitud):
        sqlPedidoInterno = """
            SELECT
            a.id_solicitud,
            a.nro_solicitud,
            a.fecha_entrega    AS fecha_entrega,
            a.id_funcionario as id_funcionario_sol,
            a.creacion_usuario as id_usuario_creador,
            e.id                AS id_estado,
            id_funcionario_creador_pedido
        FROM public.solicitud_pedidos_internos a
        JOIN estados e          ON a.id_estado      = e.id
        JOIN funcionarios f     ON f.id             = a.id_funcionario
        JOIN personas p         ON p.id_persona     = f.persona_id
        WHERE a.id_solicitud = %s
    """
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sqlPedidoInterno, (id_solicitud,))
            row = cur.fetchone()
            if not row:
                return None
            return {
                'id_solicitud'    : row[0],
                'nro_solicitud'   : row[1],
                'fecha_entrega'   : row[2],
                'id_funcionario_sol'  : row[3],
                'id_usuario_creador'       : row[4],
                'id_estado'       : row[5],
                'id_funcionario_creador_pedido' : row[6]

            }
        except Exception as e:
            # Opcional: registrar el error en un log
            print(f"Error al obtener pedido {id_solicitud}: {e}")
            return None
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
        
    def get_detalle(self, id_solicitud: int):
            sql = """
                SELECT id_insumo, cantidad
                FROM detalle_solicitud
                WHERE id_solicitud = %s
            """
            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()
            try:
                cur.execute(sql, (id_solicitud,))
                rows = cur.fetchall()
                # Devolver lista de dicts
                return [
                    {'id_insumo': r[0], 'cantidad': float(r[1])}
                    for r in rows
                ]
            except Exception as e:
                print(f"Error al obtener detalle de {id_solicitud}: {e}")
                return []
            finally:
                cur.close()
                con.close()

                    

    def insertarPedidoInterno(self,id_funcionario, id_estado, 
                                fecha_entrega, id_usuario, documento_codigo, detalle, funcionario_id):
        sqlPedidoInterno = """
                INSERT INTO public.solicitud_pedidos_internos (
                nro_solicitud,
                id_estado,
                id_funcionario,
                creacion_fecha,
                creacion_usuario,
                creacion_hora,
                fecha_entrega,
                documento_id,
                id_funcionario_creador_pedido
            ) VALUES (%s, %s, %s, CURRENT_DATE, %s, CURRENT_TIME, %s, %s, %s)
            RETURNING id_solicitud;   
                """
        sqlInsertDetalle = """
                INSERT INTO public.detalle_solicitud (
                        id_solicitud,
                        id_insumo,
                        cantidad
                    ) VALUES (%s, %s, %s);
        """

        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        dao_doc = TipoDocumentoDAO()

        try:
            datos_doc = dao_doc.obtener_datos_documento(documento_codigo,cur)
            nuevo_nro = datos_doc["nro_actual"] + 1

            if datos_doc["nro_fin"] and nuevo_nro > datos_doc["nro_fin"]:
                    return {"status": "error", "type": "negocio", "msg": "Se alcanzó el número final permitido."}

            nro_documento = f"{documento_codigo}-{nuevo_nro:06d}"

            cur.execute(sqlPedidoInterno, (
                nro_documento,
                id_estado,
                id_funcionario,
                id_usuario,
                fecha_entrega,
                datos_doc["id_tipo_documento"],
                funcionario_id
            ))
            id_solicitud = cur.fetchone()[0]

            # inserar detalle
            for item in detalle:
                cur.execute(sqlInsertDetalle, (id_solicitud,item["id_insumo"], item["cantidad"]))
            
            dao_doc.actualizar_numero_documento(datos_doc["id_tipo_documento"], nuevo_nro, cur)
            con.commit()

            return {"status": "ok", "msg": f"Pedido interno creado. Nro: {nro_documento}"}

        except psycopg2.IntegrityError as e:
                con.rollback()
                if 'detalle_solicitud_pk' in str(e):
                    return {
                        "status": "error",
                        "type": "negocio",
                        "msg": "No puede agregar el mismo insumo más de una vez en la misma solicitud."
                    }
                else:
                    return {
                        "status": "error",
                        "type": "tecnico",
                        "msg": "Error de integridad: " + str(e)
                    }
        except Exception as e:
                con.rollback()
                print(f"Error al insertar pedido interno: {e}")
                return {"status": "error", "type": "tecnico", "msg": str(e)}
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()

                   

    def updatePedidoInterno(self,
                            id_solicitud,
                            nroSolcitud,
                            id_funcionario,
                            id_estado,
                            fecha_entrega,            # datetime.date o string 'YYYY-MM-DD'
                            id_usuario,
                            detalle
                        ):
        sqlUpdateCabecera = """
            UPDATE public.solicitud_pedidos_internos
            SET id_estado      = %s,
                id_funcionario = %s,
                fecha_entrega  = %s,
                creacion_usuario = %s,
                creacion_hora    = CURRENT_TIME
            WHERE id_solicitud = %s
        """
        sqlDeleteDetalle = """
            DELETE FROM public.detalle_solicitud
            WHERE id_solicitud = %s
        """
        sqlInsertDetalle = """
            INSERT INTO public.detalle_solicitud (
                id_solicitud,
                id_insumo,
                cantidad
            ) VALUES (%s, %s, %s)
        """

        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            # 1) Cabecera
            cur.execute(sqlUpdateCabecera, (
                id_estado,
                id_funcionario,
                fecha_entrega,
                id_usuario,
                id_solicitud
            ))
            if cur.rowcount == 0:
                con.rollback()
                return {
                    "status": "error",
                    "type": "negocio",
                    "msg": f"No existe la solicitud {nroSolcitud} para actualizar."
                }

            # 2) Borrar detalle antiguo
            cur.execute(sqlDeleteDetalle, (id_solicitud,))

            # 3) Insertar nuevo detalle
            for item in detalle:
                cur.execute(sqlInsertDetalle, (
                    id_solicitud,
                    item["id_insumo"],
                    item["cantidad"]
                ))

            con.commit()
            return {"status": "ok", "msg": f"Pedido {nroSolcitud} actualizado correctamente."}

        except psycopg2.IntegrityError as e:
            con.rollback()
            # Manejo de caso de duplicados de PK en detalle_solicitud
            if 'detalle_solicitud_pk' in str(e):
                return {
                    "status": "error",
                    "type": "negocio",
                    "msg": "No puede agregar el mismo insumo más de una vez en la misma solicitud."
                }
            else:
                return {
                    "status": "error",
                    "type": "tecnico",
                    "msg": "Error de integridad: " + str(e)
                }

        except Exception as e:
            con.rollback()
            print(f"Error al actualizar pedido interno {nroSolcitud}: {e}")
            return {
                "status": "error",
                "type": "tecnico",
                "msg": str(e)
            }

        finally:
            if cur:
                cur.close()
            if con:
                con.close()



    def getPedidoInternos(sef):
        sqlPedidoInterno = '''SELECT a.id_solicitud, a.nro_solicitud,a.creacion_fecha as fecha
        ,concat(p.nombres,' ',p.apellidos) as funcionario,e.descripcion as estado,
        concat(pers_regi.nombres,' ',pers_regi.apellidos) as funcionario_registro,observacion_saldo
            FROM public.solicitud_pedidos_internos a
            join estados e on a.id_estado = e.id
            join funcionarios f on f.id = a.id_funcionario 
            join personas p on p.id_persona = f.persona_id 
            join funcionarios func_regis on func_regis.id = a.id_funcionario_creador_pedido 
            join personas pers_regi on pers_regi.id_persona = func_regis.persona_id
            order by a.id_solicitud desc;'''
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()
        try:
            cur.execute(sqlPedidoInterno)
            return cur.fetchall()
        except Exception as e:
            print(f" Error al obtener las Categorias: {e}")
            return[]
        finally:
            if cur is not None:
                cur.close()
            if con is not None:
                con.close()
    
    def anularPedidoInterno(self, id_solicitud, id_usuario,user_id):
            """
            Cambia el estado del pedido a 'anular' si estaba 'pendiente'.
            Devuelve {'status':'ok','msg':...} o un dict de error con 'type'.
            """
            sql = """
                UPDATE public.solicitud_pedidos_internos
                SET id_estado       = %s,
                    modificacion_usuario = %s,
                    modificacion_hora    = CURRENT_TIME,
                    modificacion_fecha    = CURRENT_DATE,
                    id_funcionario_apro_anu = %s
                WHERE id_solicitud = %s
                AND id_estado    = %s
                RETURNING nro_solicitud
            """

            conexion = Conexion()
            con = conexion.getConexion()
            cur = con.cursor()

            try:
                cur.execute(sql, (
                    4,           # nuevo estado anuladp
                    id_usuario,  # quien aprueba
                    user_id,
                   id_solicitud,
                    5            # sólo si estaba pendiente
                ))

                # 1) fetchone() devuelve tupla o None
                fila = cur.fetchone()

                # 2) si no hay fila afectada, házmelo saber
                if fila is None or cur.rowcount == 0:
                    con.rollback()
                    return {
                        "status": "error",
                        "type":   "negocio",
                        "msg":    f"El pedido {id_solicitud} no está en estado pendiente o no existe."
                    }

                # 3) desempaqueta la tupla
                nro_solicitud = fila[0]

                # 4) commit y éxito
                con.commit()
                return {
                    "status": "ok",
                    "msg":    f"Pedido {nro_solicitud} Anulado correctamente."
                }

            except psycopg2.IntegrityError as e:
                con.rollback()
                return {
                    "status": "error",
                    "type":   "tecnico",
                    "msg":    "Error de integridad al anular: " + str(e)
                }

            except Exception as e:
                con.rollback()
                return {
                    "status": "error",
                    "type":   "tecnico",
                    "msg":    "Error al anular pedido: " + str(e)
                }

            finally:
                cur.close()
                con.close()


    def aprobarPedidoInterno(self, id_solicitud, id_usuario, user_id):
        """
        Cambia el estado del pedido a 'aprobado' si estaba 'pendiente'.
        Devuelve {'status':'ok','msg':...} o un dict de error con 'type'.
        """
        sql = """
            UPDATE public.solicitud_pedidos_internos
            SET id_estado       = %s,
                modificacion_usuario = %s,
                modificacion_hora    = CURRENT_TIME,
                modificacion_fecha    = CURRENT_DATE,
                id_funcionario_apro_anu = %s
            WHERE id_solicitud = %s
            AND id_estado = %s
            RETURNING nro_solicitud
        """

        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            cur.execute(sql, (
                3,           # nuevo estado aprobado
                id_usuario,  # quien aprueba
                user_id,
                id_solicitud,
                5            # sólo si estaba pendiente
            ))

            # 1) fetchone() devuelve tupla o None
            fila = cur.fetchone()

            # 2) si no hay fila afectada, házmelo saber
            if fila is None or cur.rowcount == 0:
                con.rollback()
                return {
                    "status": "error",
                    "type":   "negocio",
                    "msg":    f"El pedido {id_solicitud} no está en estado pendiente o no existe."
                }

            # 3) desempaqueta la tupla
            nro_solicitud = fila[0]

            # 4) commit y éxito
            con.commit()
            return {
                "status": "ok",
                "msg":    f"Pedido {nro_solicitud} aprobado correctamente."
            }

        except psycopg2.IntegrityError as e:
            con.rollback()
            return {
                "status": "error",
                "type":   "tecnico",
                "msg":    "Error de integridad al aprobar: " + str(e)
            }

        except Exception as e:
            con.rollback()
            return {
                "status": "error",
                "type":   "tecnico",
                "msg":    "Error al aprobar pedido: " + str(e)
            }

        finally:
            cur.close()
            con.close()
