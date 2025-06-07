# -*- encoding: utf-8 -*-
"""
Copyright (c) 2019 - present AppSeed.us
"""
from flask import Flask


app = Flask(__name__)
app.secret_key = b'12345'


#inicio proncipal
from app.rutas.inicio.inicio_rutas import iniciomod

#importar referenciales sistema
from app.rutas.referencial.sistema.estado.estado_rutas import estadomod
from app.rutas.referencial.sistema.establecimiento.establecimiento_ruta import establemod
from app.rutas.referencial.sistema.pais.pais_ruta import paismod
from app.rutas.referencial.sistema.departamento_ubicacion.departamento_ubicacion_ruta import deparubimod
from app.rutas.referencial.sistema.ciudad.ciudad_ruta import ciudadmod
from app.rutas.referencial.sistema.persona.persona_ruta import personamod
from app.rutas.referencial.sistema.funcionario.funcionario_ruta import funcionariomod
from app.rutas.referencial.sistema.roles.roles_rutas import rolesmod
from app.rutas.referencial.sistema.modulo.modulo_rutas import modulosmod
from app.rutas.referencial.sistema.usuario.usuarios_rutas import usuariosmod
from app.rutas.referencial.sistema.usuario_rol.usuario_rol_rutas import usuario_roles_bp
from app.rutas.referencial.sistema.items_modulo.items_modulo_rutas import itemsmod
modulo_sistema = '/referencial/sistema'


#inicio 
app.register_blueprint(iniciomod, url_prefix=f'/')
app.register_blueprint(estadomod, url_prefix=f'{modulo_sistema}')
app.register_blueprint(establemod, url_prefix=f'{modulo_sistema}' )
app.register_blueprint(paismod,url_prefix=f'{modulo_sistema}' )
app.register_blueprint(deparubimod,url_prefix=f'{modulo_sistema}' )
app.register_blueprint(ciudadmod,url_prefix=f'{modulo_sistema}' )
app.register_blueprint(personamod,url_prefix=f'{modulo_sistema}')
app.register_blueprint(funcionariomod,url_prefix=f'{modulo_sistema}')
app.register_blueprint(rolesmod,url_prefix=f'{modulo_sistema}')
app.register_blueprint(modulosmod,url_prefix=f'{modulo_sistema}')
app.register_blueprint(usuariosmod,url_prefix=f'{modulo_sistema}')
app.register_blueprint(usuario_roles_bp, url_prefix=f'{modulo_sistema}')
app.register_blueprint(itemsmod, url_prefix=f'{modulo_sistema}')

# Si realmente NO tienes más vistas en views.py, puedes eliminar esta línea:
# from app import views