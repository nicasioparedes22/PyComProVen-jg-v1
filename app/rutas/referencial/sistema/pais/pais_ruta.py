from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash
paismod = Blueprint('paismod',__name__, template_folder='templates')
from app.router import get_segment
from app.dao.ref_sistema.PaisDao import PaisDao

@paismod.route('/index-paises')
def index_paises():
    segment = get_segment(request)
    paisDao = PaisDao()
    paises = paisDao.getPais()
    diccionario = []
    try:
        if len(paises) > 0:
            for item in paises:
                diccionario.append({
                    'id_pais': item[0],
                    'nombre_pais': item[1]
                })
            return render_template(
                'index-pais.html',
                segment=segment,paises=diccionario
            )
        else:
            return render_template('index-pais.html', segment=segment, paises=[])
    except Exception as e:
        flash(f'Error al cargar establecimientos: {str(e)}', 'error')
        return render_template('index-pais.html', paises=[],segment=segment)
    
# Nueva  ruta para agregar pais
@paismod.route('/agregar-pais', methods=['POST'])
def agregar_pais():
    try:
        nombre_pais = request.form['nombre_pais']
        if not nombre_pais:
            raise ValueError("El nombre del país no puede estar vacío")
            
        paisDao = PaisDao()
        id_pais = paisDao.insertPais(nombre_pais)
        
        if id_pais:
            flash('País agregado exitosamente', 'success')
        else:
            flash('Error al agregar el país', 'error')
            
    except ValueError as ve:
        flash(str(ve), 'error')
    except Exception as e:
        flash(f'Error al agregar país: {str(e)}', 'error')
        
    return redirect(url_for('paismod.index_paises'))




@paismod.route('/editar-pais', methods=['POST'])
def editar_pais():
    try:
        id_pais = request.form['id_pais']
        nombre_pais = request.form['nombre_pais']
        
        if not nombre_pais:
            raise ValueError("El nombre del país no puede estar vacío")
            
        paisDao = PaisDao()
        actualizado = paisDao.updatePais(id_pais, nombre_pais)
        
        if actualizado:
            flash('País actualizado exitosamente', 'success')
        else:
            flash('Error al actualizar el país', 'error')
            
    except ValueError as ve:
        flash(str(ve), 'error')
    except Exception as e:
        flash(f'Error al actualizar país: {str(e)}', 'error')
    return redirect(url_for('paismod.index_paises'))

#Definicmos rutas url#
@paismod.route('/eliminar-pais', methods = ['POST'])
def eliminar_pais():
    try:
        id_pais = request.form['id_pais']
        #crear una instancia (un objeto)#
        paisDao = PaisDao()
        #llamamos al método eliminarPais de la clase PaisDao
        eliminar_pais = paisDao.deletePais(id_pais)
        #si se elimina el país con éxito
        if eliminar_pais:
            flash('País eliminado exitosamente', 'success')
        else:
            flash('Error al eliminar el país', 'error')
    except ValueError as ve:
        flash(str(ve), 'error')
    except Exception as e:
        flash(f'Error al eliminar país: {str(e)}', 'error')
    
    return redirect(url_for('paismod.index_paises'))






    

