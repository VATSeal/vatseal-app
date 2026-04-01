"""Module for interacting with Zvalue Users"""
#pylint: disable=too-many-branches, broad-exception-caught
from flask import request,url_for
from app.app_referentials.messages import Messages
from app.app_referentials.misc import ProcessingMode
from app.app_referentials.roles import RoleRefs
from app.core.exceptions import BusinessError
from app.helpers.error_helpers import format_business_error_response, format_exception_error_response
from app.helpers.role_helpers import require_role
from app.helpers.session_helpers import get_current_user_id
from app.services.user_service import UserService
from .api import api

@api.route("/users/update/<user_id>", methods=['PATCH'])
@require_role(RoleRefs.ADMIN)
def api_admin_users_update_user(user_id: int):
    """Mise à jour d'un utilisateur

    Args:
        user_id (int): ID de l'utilisateur

    Returns:
        _type_: Object JSON avec un message comportant le résultat de la mise à jour
    """
    try:

        # Get all data needed from request context
        json_body = request.get_json()
        firstname = json_body.get("firstname").strip()
        lastname = json_body.get("lastname").strip()
        email = json_body.get("email").strip()
        password = json_body.get("password")
        assigned_roles = json_body.get("assigned_roles")

        # Make the update
        us = UserService()
        user = us.make_checks_and_update_user(user_id, email, firstname, lastname, password, assigned_roles)

        # Log the action
        us.log_update_user(get_current_user_id(), user)

        # Forge the response
        response = {}
        response["message"] = Messages.UPDATE_OK
        response["user_id"] = user_id
        response["mode"] = ProcessingMode.UPDATE
        response["redirect_url"] = url_for('admin.users_update_user', user_id = user_id)
        return response
    except BusinessError as exc:
        return format_business_error_response(exc)
    except Exception as exc:
        return format_exception_error_response(exc)

@api.route("/users/create", methods=['POST'])
@require_role(RoleRefs.ADMIN)
def api_admin_users_create_user()-> dict:
    """Create a user

    Returns:
        dict: 
        {
            "message" : "xxx",
            "mode" : "create",
            "generated_password" : "zzzzz",
            "created_user_id" : 123
        }
    """
    try:

        # Get all data needed from request context
        json_body = request.get_json()
        firstname = json_body.get("firstname").strip()
        lastname = json_body.get("lastname").strip()
        email = json_body.get("email").strip()
        password = json_body.get("password")
        assigned_roles = json_body.get("assigned_roles")

        # Create the user
        us = UserService()
        new_user, generated_password = us.make_checks_and_create_user(email, firstname, lastname, password, assigned_roles)

        # Log the action
        us.log_create_user(get_current_user_id(), new_user)

        # Forge the response
        new_user_id = new_user.get("id")
        response = {}
        response["message"] = Messages.CREATE_OK
        response["mode"] = ProcessingMode.CREATE
        response["user_id"] = new_user_id
        response["generated_password"] = generated_password
        response["redirect_url"] = url_for('admin.users_update_user', user_id = new_user_id)
        return response
    except BusinessError as exc:
        return format_business_error_response(exc)
    except Exception as exc:
        return format_exception_error_response(exc)

## For console output
print(" - Loaded module : "+__name__)
