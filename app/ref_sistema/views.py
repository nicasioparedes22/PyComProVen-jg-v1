# -*- encoding: utf-8 -*-
from flask import render_template, Blueprint, request

ref_sistema = Blueprint('ref_sistema', __name__)

@ref_sistema.route('/')
def index():
    return render_template('home/index.html')

@ref_sistema.route('/alta')
def alta():
    # Render alta.html which extends home/index.html and overrides main_content
    return render_template('ref_sistema/alta.html', segment='ref_sistema/alta')
