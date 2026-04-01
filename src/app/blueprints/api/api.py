""" Module d'api interne"""
from flask import Blueprint

api = Blueprint('api', __name__, url_prefix='/api')

## For console output
print(" - Loaded module : "+__name__)
