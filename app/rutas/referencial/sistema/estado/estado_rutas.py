from flask import Blueprint, render_template, request,redirect , url_for, jsonify, flash
estadomod = Blueprint('estadomod', __name__, template_folder='templates')


@estadomod.route('/agregar-estado')
def agregar_estado():
    return render_template('agregar-estado.html')
