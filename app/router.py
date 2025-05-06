# -*- encoding: utf-8 -*-
"""
Copyright (c) 2019 - present AppSeed.us
"""

# Flask modules
from flask import Blueprint, render_template, request, abort
from jinja2 import TemplateNotFound

# Define the main Blueprint for routes without a prefix
main_bp = Blueprint('main', __name__)

# Define the Blueprint for /ref_sistema routes
ref_sistema_bp = Blueprint('ref_sistema', __name__, url_prefix='/ref_sistema')

# App main route
@main_bp.route('/')
def index():
    try:
        segment = get_segment(request)
        return render_template('home/index.html', segment=segment)
    except TemplateNotFound:
        abort(404)

# Route for the original page
@main_bp.route('/original')
def original():
    try:
        segment = get_segment(request)
        return render_template('home/index_original.html', segment=segment)
    except TemplateNotFound:
        abort(404)

# Route for the "Nuevo Usuario" page using the ref_sistema Blueprint
@ref_sistema_bp.route('/alta')
def alta():
    return render_template('home/index.html', inner_template='ref_sistema/alta.html')

def get_segment(request):
    try:
        segment = request.path.split('/')[-1]
        if segment == '':
            segment = 'index'
        return segment
    except:
        return None