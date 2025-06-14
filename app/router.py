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


def get_segment(request):
    try:
        segment = request.path.split('/')[-1]
        if segment == '':
            segment = 'index'
        return segment
    except:
        return None