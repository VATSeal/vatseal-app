""" Référentiel des clés de valeurs de configuration de l'application """
from enum import Enum
from flask import current_app

class ConfigKey(str, Enum):
    """Enum pour gérer les valeurs de clés dans le ficheir de config de l'application
        Les valeurs sont définies dans le fichier .env ou injectées dans l'environnement ddéxécution
        ces clés sont préfixées par GEOSS_ dans le fichier .env ou dans l'environnement d'éxecution"""

    AWS_ACCESS_KEY_ID = "AWS_ACCESS_KEY_ID"
    AWS_SECRET_ACCESS_KEY = "AWS_SECRET_ACCESS_KEY"
    AWS_REGION = "AWS_REGION"
    AWS_S3_BUCKET_NAME = "AWS_S3_BUCKET_NAME"
    AWS_S3_BUCKET_ENV_PREFIX = "AWS_S3_BUCKET_ENV_PREFIX"
    AWS_S3_FILES_LINK_DOMAIN = "AWS_S3_FILES_LINK_DOMAIN"
    ENV_DISPLAY_VALUE = "ENV_DISPLAY_VALUE"
    SQLALCHEMY_ENGINE_OPTIONS = "SQLALCHEMY_ENGINE_OPTIONS"
    STATIC_PAGES_CACHE_TIMEOUT_SECONDS = "STATIC_PAGES_CACHE_TIMEOUT_SECONDS"
    SESSION_COOKIE_NAME = "SESSION_COOKIE_NAME"

def get_config_val(config_key : str, default: any = None):
    """Renvoit la valeur de configuration de l'application suivant la clé donnée

    Args:
        config_key (str): _description_

    Returns:
        _type_: _description_
    """
    if default:
        current_app.config.get(config_key, default)

    return current_app.config.get(config_key)

## For console output
print(" - Loaded module : "+__name__)
