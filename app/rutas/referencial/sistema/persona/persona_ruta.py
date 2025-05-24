from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_sistema.PersonaDao import PersonaDao

personamod = Blueprint('personamod',__name__, template_folder='templates')

@personamod.route('index-persona')
def index_personas():
    segment = get_segment(request)
    persoDao = PersonaDao()
    diccionario_persona = []
    try:
        lista_persona = persoDao.getPersonas()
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
                    'direccion_persona': item[14]
                })
            return render_template(
                'index-persona.html',
                segment=segment,
                dicc_perso = diccionario_persona
                )
    except Exception as e:
        flash(f'Error en la ruta de persona inde_persona: {str(e)}', 'error')
        return render_template(
                'index-persona.html',
                segment=segment,
                dicc_perso = diccionario_persona
                )

