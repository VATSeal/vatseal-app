""" Fichier de lancement de l'application"""
#pylint: disable=line-too-long
from app import create_app

app = create_app()

## For console output
print(" - Loaded module : "+__name__)

if __name__ == '__main__':
    app.run(debug=True)
