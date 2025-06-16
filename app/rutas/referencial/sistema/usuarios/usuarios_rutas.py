from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.dao.ref_sistema.UsuarioDao import UsuarioDao
from app.router import get_segment

usuariosmod = Blueprint('usuariosmod', __name__, template_folder='templates')

# 📄 Index
@usuariosmod.route('/index-usuarios')
def index_usuarios():
    segment = get_segment(request)
    dao = UsuarioDao()
    try:
        usuarios = dao.getUsuarios()
        funcionarios = dao.getFuncionariosParaCombo()
        return render_template(
            'index-usuarios.html',
            segment=segment,
            usuarios=usuarios,
            funcionarios=funcionarios
        )
    except Exception as e:
        flash(f"Error al cargar usuarios: {e}", "error")
        return render_template('index-usuarios.html', usuarios=[], funcionarios=[], segment=segment)

# ➕ Agregar usuario
@usuariosmod.route('/agregar-usuario', methods=['POST'])
def agregar_usuario():
    username = request.form.get('username')
    funcionario_id = request.form.get('funcionario_id')

    if not username or not funcionario_id:
        flash("Todos los campos son obligatorios", "error")
        return redirect(url_for('usuariosmod.index_usuarios'))

    dao = UsuarioDao()
    new_id = dao.insertUsuario(username, funcionario_id)

    if new_id:
        flash("Usuario agregado exitosamente", "success")
    else:
        flash("Error: el nombre de usuario ya existe o no se pudo agregar", "error")

    return redirect(url_for('usuariosmod.index_usuarios'))

# ✏️ Editar usuario
@usuariosmod.route('/editar-usuario', methods=['POST'])
def editar_usuario():
    id_usuario = request.form.get('id_usuario')
    username = request.form.get('username')
    funcionario_id = request.form.get('funcionario_id')

    if not id_usuario or not username or not funcionario_id:
        flash("Todos los campos son obligatorios", "error")
        return redirect(url_for('usuariosmod.index_usuarios'))

    dao = UsuarioDao()
    actualizado = dao.updateUsuario(id_usuario, username, funcionario_id)

    if actualizado:
        flash("Usuario actualizado correctamente", "success")
    else:
        flash("Error: ese nombre ya está en uso o no se pudo actualizar", "error")

    return redirect(url_for('usuariosmod.index_usuarios'))

# ❌ Eliminar usuario
@usuariosmod.route('/eliminar-usuario', methods=['POST'])
def eliminar_usuario():
    id_usuario = request.form.get('id_usuario')
    dao = UsuarioDao()

    if dao.deleteUsuario(id_usuario):
        flash("Usuario eliminado correctamente", "success")
    else:
        flash("Error al eliminar el usuario", "error")

    return redirect(url_for('usuariosmod.index_usuarios'))
