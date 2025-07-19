from app.conexion.Conexion import Conexion
import psycopg2

class PedidoProveedorDAO:

    def get_pedidos_proveedor(self):
        sqlPedidoCabecera = """ select * from pedido_compras_proveedores a 
		join  proveedores b on a.proveedor_id = b.id_proveedor 
		join tipo_documento c on a.documento_id = c.id_tipo_documento
		join sucursales d on a.sucursal_id = d.id_sucursal
		join usuarios e on a.creador_usuario_id = e.id_usuario 
		join funcionarios f on e.funcionario_id = f.id 
		join personas g on g.id_persona = f.persona_id 
		join estados h on a.estado_id = h.id 
		left join solicitud_pedidos_internos spi 
		on a.solicitud_pedidos_internos_id = spi.id_solicitud
        """

        