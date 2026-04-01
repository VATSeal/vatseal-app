"""Autologin Service - Used in global __init__.py for the before request Hook"""
from datetime import date
from flask import request
from app.app_referentials.messages import Messages
from app.services.user_service import UserService, serialize_user
from app.helpers.error_helpers import error_401
from app.helpers.session_helpers import clear_user_session, create_user_session
from app.helpers.string_helpers import is_valid_uuid

def api_session_autologin():
    """
    API Session Autologin

    This function handles the autologin process for API sessions. It checks for the presence of an API key
    in the request headers and validates it. If the API key is valid and corresponds to a user, it clears
    any existing session and creates a new session for the user.

    The function does not apply verification to static files, identified by endpoints starting with "static"
    or "common-static".

    Returns:
        None: The function does not return any value. It either modifies the session or returns an error response.
    """
    if request.endpoint and (request.endpoint.startswith("static") or request.endpoint.startswith("common-static")):
        return  # Ne pas appliquer la vérification aux fichiers statiques

    us = UserService()
    api_key = request.headers.get('X-API-Key')
    if api_key:
        # Make some checks
        if not is_valid_uuid(api_key):
            return error_401(message=Messages.API_KEY_INVALID_FORMAT, force_json_response=True)
        user_by_api_key_object = us.get_user_by_api_key(api_key, serialize=False)
        if not user_by_api_key_object:
            return error_401(message=Messages.API_KEY_INVALID, force_json_response=True)

        # Check api_key expiration date
        expiration_date = user_by_api_key_object.api_key_expiration_date
        if  expiration_date and (expiration_date < date.today()) :
            return error_401(
                message=Messages.API_KEY_EXPIRED.format(
                    expiration_date = expiration_date),
                force_json_response=True
            )
        # Clear the existing session (also to avoid session cookie re-auth)
        clear_user_session()
        create_user_session(serialize_user(user_by_api_key_object))

## For console output
print(" - Loaded module : "+__name__)
