"""Module CLI app"""
import click
from flask import Blueprint

app = Blueprint('app_cli', __name__)

@app.cli.command('foobar')
def foobar():
    """foo"""
    click.echo('bar !')

## For console output
print(" - Loaded module : "+__name__)
