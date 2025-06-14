from flask import Blueprint, render_template, request,redirect , url_for, jsonify, flash, session
from jinja2 import TemplateNotFound
from app.router import get_segment
from app.dao.ref_sistema.PermisosItemDao import PermisosItemDao
from collections import defaultdict


# Define the Blueprint for /ref_sistema routes
iniciomod = Blueprint('iniciomod', __name__, url_prefix='/home')

# App main route
@iniciomod.route('/')
@iniciomod.route('/inicio')
def index():
    try:
        segment = get_segment(request)
        return render_template('home/index.html',segment=segment)
    except TemplateNotFound:
        abort(404)



