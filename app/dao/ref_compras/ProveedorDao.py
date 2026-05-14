from app.conexion.Conexion import Conexion


class ProveedorDao:

    def _serialize(self, value):
        return value.isoformat() if hasattr(value, "isoformat") else value

    def _row_to_proveedor(self, row):
        return {
            'id_proveedor': row[0],
            'ruc': row[1],
            'ruc_nro_identificador': row[2],
            'razon_social': row[3],
            'direccion': row[4],
            'email': row[5],
            'telefono': row[6],

            'id_pais': row[7],
            'pais': row[8],

            'id_departamento': row[9],
            'departamento': row[10],

            'id_ciudad': row[11],
            'ciudad': row[12],

            'id_barrio': row[13],
            'barrio': row[14],

            'tipo_persona': row[15],
            'observacion_saldo': row[16],

            'creacion_usuario': row[17],
            'creacion_fecha': self._serialize(row[18]),
            'creacion_hora': self._serialize(row[19]),
            'modificacion_usuario': row[20],
            'modificacion_fecha': self._serialize(row[21]),
            'modificacion_hora': self._serialize(row[22]),
        }

    def getProveedor(self):
        sql = """
            SELECT 
                p.id_proveedor,
                p.ruc,
                p.ruc_nro_identificador,
                p.razon_social,
                p.direccion,
                p.email,
                p.telefono,

                p.id_pais,
                pa.paises AS pais,

                p.id_departamento,
                d.nombre_departamento AS departamento,

                p.id_ciudad,
                c.descripcion AS ciudad,

                p.id_barrio,
                b.nombre_barrio AS barrio,

                p.tipo_persona,
                p.observacion_saldo,

                p.creacion_usuario,
                p.creacion_fecha,
                p.creacion_hora,
                p.modificacion_usuario,
                p.modificacion_fecha,
                p.modificacion_hora

            FROM public.proveedores p
            LEFT JOIN public.paises pa 
                ON p.id_pais = pa.id
            LEFT JOIN public.departamento_ubicacion d 
                ON p.id_departamento = d.id
            LEFT JOIN public.ciudades c 
                ON p.id_ciudad = c.id
            LEFT JOIN public.barrios b 
                ON p.id_barrio = b.id_barrio
            ORDER BY p.id_proveedor;
        """

        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            cur.execute(sql)
            rows = cur.fetchall()
            return [self._row_to_proveedor(row) for row in rows]

        except Exception as e:
            print(f"Error al obtener proveedores: {e}")
            return []

        finally:
            cur.close()
            con.close()

    def getProveedor_by_id(self, id_proveedor):
        sql = """
            SELECT 
                p.id_proveedor,
                p.ruc,
                p.ruc_nro_identificador,
                p.razon_social,
                p.direccion,
                p.email,
                p.telefono,

                p.id_pais,
                pa.paises AS pais,

                p.id_departamento,
                d.nombre_departamento AS departamento,

                p.id_ciudad,
                c.descripcion AS ciudad,

                p.id_barrio,
                b.nombre_barrio AS barrio,

                p.tipo_persona,
                p.observacion_saldo,

                p.creacion_usuario,
                p.creacion_fecha,
                p.creacion_hora,
                p.modificacion_usuario,
                p.modificacion_fecha,
                p.modificacion_hora

            FROM public.proveedores p
            LEFT JOIN public.paises pa 
                ON p.id_pais = pa.id
            LEFT JOIN public.departamento_ubicacion d 
                ON p.id_departamento = d.id
            LEFT JOIN public.ciudades c 
                ON p.id_ciudad = c.id
            LEFT JOIN public.barrios b 
                ON p.id_barrio = b.id_barrio
            WHERE p.id_proveedor = %s;
        """

        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            cur.execute(sql, (id_proveedor,))
            row = cur.fetchone()

            if row is None:
                return None

            return self._row_to_proveedor(row)

        except Exception as e:
            print(f"Error al obtener proveedor por ID: {e}")
            return None

        finally:
            cur.close()
            con.close()

    def existe_ruc(self, ruc, id_proveedor=None):
        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            if id_proveedor:
                sql = """
                    SELECT 1
                    FROM public.proveedores
                    WHERE ruc = %s
                    AND id_proveedor <> %s;
                """
                cur.execute(sql, (ruc, id_proveedor))
            else:
                sql = """
                    SELECT 1
                    FROM public.proveedores
                    WHERE ruc = %s;
                """
                cur.execute(sql, (ruc,))

            return cur.fetchone() is not None

        except Exception as e:
            print(f"Error al validar RUC: {e}")
            return False

        finally:
            cur.close()
            con.close()

    def guardarProveedor(self, data):
        sql = """
            INSERT INTO public.proveedores (
                ruc,
                ruc_nro_identificador,
                razon_social,
                direccion,
                email,
                telefono,
                id_ciudad,
                creacion_usuario,
                creacion_fecha,
                creacion_hora,
                id_pais,
                id_departamento,
                id_barrio,
                tipo_persona,
                observacion_saldo
            )
            VALUES (
                %s, %s, %s,
                %s, %s, %s,
                %s, %s, CURRENT_DATE, CURRENT_TIME,
                %s, %s, %s, %s,
                %s
            )
            RETURNING id_proveedor;
        """

        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            cur.execute(sql, (
                data.get('ruc'),
                data.get('ruc_nro_identificador'),
                data.get('razon_social'),
                data.get('direccion'),
                data.get('email'),
                data.get('telefono'),
                data.get('id_ciudad') or None,
                data.get('creacion_usuario'),
                data.get('id_pais') or None,
                data.get('id_departamento') or None,
                data.get('id_barrio') or None,
                data.get('tipo_persona'),
                data.get('observacion_saldo')
            ))

            id_proveedor = cur.fetchone()[0]
            con.commit()
            return id_proveedor

        except Exception as e:
            con.rollback()
            print(f"Error al guardar proveedor: {e}")
            return None

        finally:
            cur.close()
            con.close()

    def actualizarProveedor(self, id_proveedor, data):
        sql = """
            UPDATE public.proveedores
            SET 
                ruc = %s,
                ruc_nro_identificador = %s,
                razon_social = %s,
                direccion = %s,
                email = %s,
                telefono = %s,
                id_ciudad = %s,
                modificacion_usuario = %s,
                modificacion_fecha = CURRENT_DATE,
                modificacion_hora = CURRENT_TIME,
                id_pais = %s,
                id_departamento = %s,
                id_barrio = %s,
                tipo_persona = %s,
                observacion_saldo = %s
            WHERE id_proveedor = %s;
        """

        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            cur.execute(sql, (
                data.get('ruc'),
                data.get('ruc_nro_identificador'),
                data.get('razon_social'),
                data.get('direccion'),
                data.get('email'),
                data.get('telefono'),
                data.get('id_ciudad') or None,
                data.get('modificacion_usuario'),
                data.get('id_pais') or None,
                data.get('id_departamento') or None,
                data.get('id_barrio') or None,
                data.get('tipo_persona'),
                data.get('observacion_saldo'),
                id_proveedor
            ))

            con.commit()
            return cur.rowcount > 0

        except Exception as e:
            con.rollback()
            print(f"Error al actualizar proveedor: {e}")
            return False

        finally:
            cur.close()
            con.close()

    def eliminarProveedor(self, id_proveedor):
        sql = """
            DELETE FROM public.proveedores
            WHERE id_proveedor = %s;
        """

        conexion = Conexion()
        con = conexion.getConexion()
        cur = con.cursor()

        try:
            cur.execute(sql, (id_proveedor,))
            con.commit()
            return cur.rowcount > 0

        except Exception as e:
            con.rollback()
            print(f"Error al eliminar proveedor: {e}")
            return False

        finally:
            cur.close()
            con.close()