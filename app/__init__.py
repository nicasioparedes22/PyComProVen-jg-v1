# -*- encoding: utf-8 -*-
"""
Copyright (c) 2019 - present AppSeed.us
"""

# Flask modules
from flask import Flask

app = Flask(__name__)

from app.router import main_bp, ref_sistema_bp # Import your Blueprints
app.register_blueprint(main_bp)
app.register_blueprint(ref_sistema_bp)

# Si realmente NO tienes más vistas en views.py, puedes eliminar esta línea:
# from app import views