from app.conexion.Conexion import Conexion
from app.dao.ref_sistema.TipoDocumento import TipoDocumentoDAO
import psycopg2


class PedidosInternosDAO:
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

            return {"status": "ok", "msg": f"Pedido interno creado. ID: {id_solicitud}, Nro: {nro_documento}"}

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
        ,p.nombres,e.descripcion as estado
            FROM public.solicitud_pedidos_internos a
            join estados e on a.id_estado = e.id
            join funcionarios f on f.id = a.id_funcionario 
            join personas p on p.id_persona = f.persona_id 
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