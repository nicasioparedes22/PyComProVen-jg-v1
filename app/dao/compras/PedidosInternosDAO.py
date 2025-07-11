from app.conexion.Conexion import Conexion
from app.dao.ref_sistema.TipoDocumento import TipoDocumentoDAO
import psycopg2


class PedidosInternosDAO:
    
    def get_by_id(self, id_solicitud):
        sqlPedidoInterno = """
            SELECT
            a.id_solicitud,
            a.nro_solicitud,
            a.creacion_fecha    AS fecha_entrega,
            a.id_funcionario as id_funcionario_sol,
            a.creacion_usuario as id_usuario_creador,
            e.id                AS id_estado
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
                                fecha_entrega, id_usuario, documento_codigo, detalle):
        sqlPedidoInterno = """
                INSERT INTO public.solicitud_pedidos_internos (
                nro_solicitud,
                id_estado,
                id_funcionario,
                creacion_fecha,
                creacion_usuario,
                creacion_hora,
                fecha_entrega,
                documento_id
            ) VALUES (%s, %s, %s, CURRENT_DATE, %s, CURRENT_TIME, %s, %s)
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
                datos_doc["id_tipo_documento"]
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


    def getPedidoInternos(sef):
        sqlPedidoInterno = '''SELECT a.id_solicitud, a.nro_solicitud,a.creacion_fecha as fecha
        ,concat(p.nombres,' ',p.apellidos) as funcionario,e.descripcion as estado
            FROM public.solicitud_pedidos_internos a
            join estados e on a.id_estado = e.id
            join funcionarios f on f.id = a.id_funcionario 
            join personas p on p.id_persona = f.persona_id 
            order by a.id_solicitud desc
           ;'''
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

