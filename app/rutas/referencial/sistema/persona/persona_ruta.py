from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_sistema.PersonaDao import PersonaDao
from app.dao.ref_sistema.PaisDao import PaisDao
from app.dao.ref_sistema.DepartamentoUbicacionDao import DepartamentoUbicacionDao
from app.dao.ref_sistema.CiudadDao import CiudadDao

personamod = Blueprint('personamod',__name__, template_folder='templates')

@personamod.route('index-persona')
def index_personas():
    segment = get_segment(request)
    persoDao = PersonaDao()
    diccionario_persona = []
    diccionario_pais = []
    pdao = PaisDao()
    try:
        lista_persona = persoDao.getPersonas()
        lista_pais = pdao.getPais()
        if lista_pais:
            for pais in lista_pais:
                diccionario_pais.append({'id_pais': pais[0], 'paises': pais[1]})
        if lista_persona:
            for item in lista_persona:
                diccionario_persona.append({
                    'id_persona': item[0],
                    'nombres_personas': item[1],
                    'apellidos_personas': item[2],
                    'cedula': item[3],
                    'email': item[4],
                    'telefono': item[5],
                    'fecha_nac': item[6],
                    'genero': item[7],
                    'id_depar_ubi': item[8],
                    'nombre_departamento' : item[9],
                    'ciudad_id': item[10],
                    'nombre_ciudad': item[11],
                    'barrio_id': item[12],
                    'nombre_barrio': item[13],
                    'direccion_persona': item[14],
                    'id_pais': item[15],
                })
        return render_template(
                'index-persona.html',
                segment=segment,
                dicc_perso = diccionario_persona,
                dicc_pais = diccionario_pais
                )
    except Exception as e:
        flash(f'Error en la ruta de persona inde_persona: {str(e)}', 'error')
        return render_template(
                'index-persona.html',
                segment=segment,
                dicc_perso = [],
                dicc_pais = diccionario_pais
                )

# Agregar persona
@personamod.route('/agregar-persona', methods=['POST'])
def agregar_persona():
    try:
        cedula = request.form['ci']
        nombres = request.form['nombres']
        apellidos = request.form['apellidos']
        fecha_nacimiento = request.form['fecha_nacimiento']
        selsexo = request.form['selsexo']
        selpais = request.form['selpais']
        seldepartamento = request.form['seldepartamento']
        selciudad = request.form['selciudad']
        selbarrio = request.form['selbarrio']
        direccion = quitar_caracteres_especiales(request.form['direccion'])
        correo_electronico = request.form['correo_electronico']
        nro_contacto = request.form['nro_contacto']
        
        persoDao = PersonaDao()
        id_perso = persoDao.insertarPersona(cedula, nombres, apellidos, fecha_nacimiento,selsexo,selpais,seldepartamento,selciudad,selbarrio,direccion,correo_electronico,nro_contacto)
        if id_perso:
            flash('Persona agregada correctamente', 'success')
        else:
            flash('Error al agregar persona', 'error')
    except ValueError as e:
        flash(f'Error en la ruta de agregar persona: {str(e)}', 'error')
    except Exception as e:
        flash(f'Error en la ruta de agregar persona: {str(e)}', 'error')
    return redirect( url_for('personamod.index_personas') )


# Modificar persona
@personamod.route('/modificar-persona', methods = ['POST'])
def modificar_persona():
       # print("Contenido completo del formulario:")
        #for key, values in request.form.items():
        #    print(f"{key}: {values}")
        try:

            id_persona = request.form['edi_id_persona']
            cedula = request.form['ed_ci']
            nombres = request.form['edi_nombres']
            apellidos = request.form['edi_apellidos']
            fecha_nacimiento = request.form['edi_fecha_nacimiento']
            selsexo = request.form['edi_selsexo']
            selpais = request.form['edi_selpais']
            seldepartamento = request.form['edi_seldepartamento']
            selciudad = request.form['edi_selciudad']
            selbarrio = request.form['edi_selbarrio']
            direccion = quitar_caracteres_especiales(request.form['edi_direccion'])
            correo_electronico = request.form['correo_electronico']
            nro_contacto = request.form['edi_nro_contacto']
            
            persoDao = PersonaDao()
            id_perso = persoDao.editarPersona(id_persona,cedula, nombres, apellidos, fecha_nacimiento,selsexo,selpais,
                        seldepartamento,selciudad,selbarrio,direccion,correo_electronico,nro_contacto)
            if id_perso:
                flash('Persona modificada correctamente', 'success')
            else:
                flash('Error al modificar persona', 'error')
        except ValueError as e:
            flash(f'Error en la ruta de modificar persona: {str(e)}', 'error')
        except Exception as e:
            flash(f'Error en la ruta de modificar persona: {str(e)}', 'error')
        return redirect(url_for('personamod.index_personas'))



#rest get-ciudad-by-depar-ubi
@personamod.route('/get-ciudad-by-depar-ubi/<id_dep>')
def get_ciudad_by_depar_ubi(id_dep):
    ciudDao = CiudadDao()
    listar_ciudad = ciudDao.getCiudadUbicacionByDepar(id_dep)
    return jsonify([{ 'id_ciudad':item['id_ciudad'], 'text': item['nombre_ciudad'], 'id_depar_ubicacion': item['id_depar_ubicacion']} for item in listar_ciudad]), 200 if listar_ciudad else 400

# rest referencial/sistema/get-barrio-by-ciudad
@personamod.route('/get-barrio-by-ciudad/<id_ciudad>')
def get_barrio_by_ciudad(id_ciudad):
    barrioDao = CiudadDao()
    listar_barrio = barrioDao.getBarrioUbicacionByCiudad(id_ciudad)
    return jsonify([{ 'id_barrio':item['id_barrio'], 'text': item['nombre_barrio']} for item in listar_barrio]), 200 if listar_barrio else 400






def quitar_caracteres_especiales(texto):
        """
        Quita caracteres especiales (no alfanuméricos ni espacios) de un string.
        Args:
        texto: El string del cual se quieren quitar los caracteres especiales.
        Returns:
        Un nuevo string con los caracteres especiales removidos.
    """
        import re
        return re.sub(r'[^a-zA-Z0-9\s]', ' ', texto)