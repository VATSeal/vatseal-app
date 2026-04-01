"""Méthodes utilitaires poru la gestion des erreurs"""
# pylint: disable=line-too-long
import traceback
from flask import request, current_app
from app.app_referentials.messages import Messages
from app.core.http_codes import HttpStatusCode
from app.helpers.template_helpers import render_template_minified
from app.core.flask_thread import FlaskThread

def log_exception(error: Exception,  traceback_str : str = None):
    """Log the exption to app log file

    Args:
        error (Exception): Exception raised
    """

    # Use FlaskThread to log so it is non blocking action
    def __inner_log_exception(error: Exception, traceback_str : str = None):
        # Log will try to acquire log file lock
        if not traceback_str:
            tb_full_details = traceback.format_exception(type(error), error, error.__traceback__)
            traceback_str = ''.join(tb_full_details)
        current_app.logger.error(str(error) +'\n'+traceback_str)

    FlaskThread(target=__inner_log_exception, args=(error, traceback_str)).start()

def format_exception_error_response(error: Exception, response=None, exception_override_display_message: str = None, force_json_response : bool = False):
    """Renvoit une réponse adaptée en cas d'erreur qui est serialisable pour les appels JSON

    Args:
        error (_type_): L'erreur (Exception)
        response (_type_): réponse de type erreur 400 avec 
            Dictionnaire comportant les clés 'errorMessage' et 'errorDetails'

    Returns:
        _type_: _description_
    """
    if response is None:
        response = {}
    tb_full_details = traceback.format_exception(type(error), error, error.__traceback__)
    traceback_str = ''.join(tb_full_details)

    log_exception(error, traceback_str)

    if exception_override_display_message:
        response['errorDisplayMessage'] = exception_override_display_message
    else:
        response['errorDisplayMessage'] = Messages.API_ERROR_GENERIC_EXCEPTION_MESSAGE

    response['exceptionMessage'] = str(error)
    response['exceptionDetails'] = tb_full_details
    response['errorType'] = "exception"

    status = HttpStatusCode.BAD_REQUEST
    if ('Accept' in request.headers and "json" in request.headers['Accept']) or force_json_response:
        return response, status
    return render_template_minified("shared/exception.html", title = "Erreur", pageVars = response), status

def format_business_error_response(errors: (list[str]| str), additional_data_dict : dict = None, response_dict : dict = None, as_full_page_view : bool = False, http_status_code : int = 400) -> tuple[dict, int]:
    """Format the API response in case of business 

    Args:
        errors (list[str] | str): Error string or list
        additional_data (dict, optional): Asdditionnal data. Defaults to None.
        response (dict, optional): Existing response dict. Defaults to None.

    Returns:
        tuple[dict, int]: dict avec la reponse, http status code
    """
    response_dict = response_dict or {}

    response_dict['errorType'] = "business_error"
    if isinstance(errors, Exception) or issubclass(type(errors), Exception):
        errors = str(errors)
    key = 'errors' if isinstance(errors, list) else 'errorMessage'
    response_dict[key] = errors
    if additional_data_dict and isinstance(additional_data_dict , dict):
        response_dict = response_dict | additional_data_dict

    if as_full_page_view:
        return render_template_minified("shared/exception.html", title = "Erreur", pageVars = response_dict), http_status_code
    return response_dict, http_status_code

def error_401(message="",force_json_response=False):
    """Handler pour les erreurs 401

    Returns:
        Text : renvoit la page dédiée aux erreurs 401
    """
    error_code = 401
    if request.is_json or force_json_response:
        display_message = "Authentification requise."
        if message:
            display_message = display_message + " " + message
        response = {"errorMessage" : display_message}

        return response, error_code
    return render_template_minified('shared/401.html',
                           title = "ERREUR 401  - Authentification requise"), error_code

def error_403():
    """Handler pour les erreurs 403

    Returns:
        Text : renvoit la page dédiée aux erreurs 403
    """
    error_code = 403
    if request.is_json:
        return {"errorMessage" : "Accès Interdit"}, error_code
    return render_template_minified('shared/403.html', title = "ERREUR 403  - Accès Interdit"), error_code

def error_404(error: str = ""):
    """Handler pour les erreurs 404

    Returns:
        Text : renvoit la page dédiée aux erreurs 404
    """
    error_code = 404
    if request.is_json or request.headers.get('X-API-Key'):
        if error != "":
            return {"errorMessage" : f"Ressource non trouvée [{request.url}]<br>{error}", 'errorType' : "business_error"}, error_code
        return {"errorMessage" : f"Ressource non trouvée [{request.url}]"}, error_code
    return render_template_minified('shared/404.html',
                           title = "ERREUR 404  - Non trouvé",
                           error = error), error_code

def error_405(error):
    """Handler pour les erreurs 405

    Returns:
        Text : renvoit la page dédiée aux erreurs 405
    """
    error_code = 405

    if request.is_json:
        data = {"errorMessage" :
            f"Méthode [{request.method}] non autorisée sur la route [{request.url}]"}

        return data, error_code

    return render_template_minified('shared/405.html',
                           title = "ERREUR 405  - Méthode non autoriséee",
                           error = error), error_code

def method_not_allowed(error):
    """Handler pour method_not_allowed

    Returns:
        Text : renvoit la page dédiée aux erreurs 405
    """
    return error_405(error)

def page_not_found(error=''):
    """Handler pour page_not_found

    Returns:
        Text : renvoit la page dédiée aux erreurs 404
    """
    return error_404(error)

## For console output
print(" - Loaded module : "+__name__)
