from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash
from app.router import get_segment
from app.dao.ref_sistema.FuncionarioDao import FuncionarioDao


funcionariomod = Blueprint('funcionariomod', __name__, template_folder='templates')

@funcionariomod.route('index-funcionario')
def index_funcionarios():
    segment = get_segment(request)
    funcDao = FuncionarioDao()
    dicc_funcionario = []
    try:
        lista_funcionario = funcDao.getFuncionarios()
        if lista_funcionario:
            for item in lista_funcionario:
                dicc_funcionario.append({
                    'funcionario_id': item[0],
                    'id_persona': item[1],
                    'nombres': item[2],
                    'apellidos': item[3],
                    'nro_legajo': item[4],
                    'fecha_ingreso': item[5],
                    'fecha_egreso': item[6],
                    'estado': item[7],
                    'es_jefe': item[8],
                    'es_gerente': item[9],
                    'id_gerencia': item[10],
                    'nombre_gerencia': item[11],
                    'id_departamento': item[12],
                    'nombre_departamento': item[13],
                    'id_cargo': item[14],
                    'nombre_cargo': item[15]
                })
        return render_template(
            'index-funcionario.html',
            segment=segment,
            diccionario_funcionario=dicc_funcionario
        )
    except Exception as e:
        flash(f'Error en la ruta de funcionario index_funcionario: {str(e)}', 'error')
        return render_template(
            'index-funcionario.html',
            segment=segment,
            diccionario_funcionario=[]
        )