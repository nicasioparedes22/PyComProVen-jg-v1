from flask import Blueprint, render_template, request, redirect, url_for, session
from app.dao.ref_sistema.UsuarioDao import UsuarioDao
from werkzeug.security import check_password_hash

auth = Blueprint('auth', __name__, url_prefix='/auth')


@auth.route('/login', methods=['GET', 'POST'])
def login():
    # Ya tiene sesión → redirige al home
    if 'id_usuario' in session:
        return redirect(url_for('iniciomod.index'))

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        
        usuario = UsuarioDao.obtener_por_username(username)
        print(usuario)
        print(password) 
        
        if usuario:
                
                if check_password_hash(usuario['password'], password):
                    session['id_usuario'] = usuario['id_usuario']
                    session['username'] = usuario['username']
                    session['funcionario_id'] = usuario['funcionario_id']
                    session['nombre_usuario'] = usuario['nombre_funcionario']
                    session['sucursal_id'] = usuario['sucursal_id']
                    return redirect(url_for('iniciomod.index'))
                else:
                    return render_template('auth/login.html',
                                        error='Contraseña incorrecta')

        return render_template('auth/login.html', error='Usuario no encontrado')

    return render_template('auth/login.html')

@auth.route('/logout')
def logout():
    session.clear()  # Elimina toda la sesión
    return redirect(url_for('auth.login'))