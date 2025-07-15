from flask import Blueprint, render_template, request, redirect, url_for, session
from app.dao.ref_sistema.UsuarioDao import UsuarioDao

auth = Blueprint('auth', __name__, url_prefix='/auth')


@auth.route('/login', methods=['GET', 'POST'])
def login():
    # Ya tiene sesión → redirige al home
    if 'id_usuario' in session:
        return redirect(url_for('iniciomod.index'))

    if request.method == 'POST':
        username = request.form.get('username')
        
        usuario = UsuarioDao.obtener_por_username(username)
        
        if usuario:
            session['id_usuario'] = usuario['id_usuario']
            session['username'] = usuario['username']  # Asegúrate que tu consulta lo devuelve
            session['funcionario_id'] = usuario['funcionario_id']  # Asegúrate que tu consulta lo devuelve
            session['nombre_usuario'] = usuario['nombre_funcionario']  # Asegúrate que tu consulta lo devuelve
            session['sucursal_id'] = usuario['sucursal_id']  # Asegúrate que tu consulta lo devuelve
            return redirect(url_for('iniciomod.index'))

        return render_template('auth/login.html', error='Usuario no encontrado')

    return render_template('auth/login.html')

@auth.route('/logout')
def logout():
    session.clear()  # Elimina toda la sesión
    return redirect(url_for('auth.login'))