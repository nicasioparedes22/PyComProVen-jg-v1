from flask import Blueprint, render_template, request,redirect , url_for, jsonify, flash
estadomod = Blueprint('estadomod', __name__, template_folder='templates')
from app.router import get_segment

@estadomod.route('/agregar-estado')
def agregar_estado():
    segment = get_segment(request)
    return render_template('agregar-estado.html', segment=segment)



