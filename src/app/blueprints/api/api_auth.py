""" Auth API """
#pylint: disable=broad-exception-caught

from flask import request
from app.helpers.error_helpers import format_business_error_response, format_exception_error_response
from app.helpers.template_helpers import render_template_minified
from app.helpers.session_helpers import create_user_session
from app.services.user_service import UserService, LoginChallengeStatus
from app.core.exceptions import BusinessError
from app.app_referentials.messages import Messages
from .api import api

API_AUTH_URL_PREFIX = "auth"

@api.route(f"{API_AUTH_URL_PREFIX}/alternate_login", methods=['POST'])
def api_auth_alternate_login():
    """
    API route for alternate login

    This endpoint allows a user to log in using an alternate method. It expects a JSON body with the following fields:
    - email: The user's email address.
    - password: The user's password.
    - redirect_url: The URL to redirect to after a successful login.

    Returns:
        A JSON response with a message indicating the login status.
    """

    try:
        json_body = request.get_json()

        # Check mandatory fields presence

        if  "email" not in json_body:
            raise BusinessError(Messages.JSON_PROPERTY_NOT_FOUND.format(property="email"))
        if  "password" not in json_body:
            raise BusinessError(Messages.JSON_PROPERTY_NOT_FOUND.format(property="password"))
        if  "redirect_url" not in json_body:
            raise BusinessError(Messages.JSON_PROPERTY_NOT_FOUND.format(property="redirect_url"))

        email = str(json_body.get("email"))
        if not email:
            raise BusinessError(Messages.API_JSON_PROPERTY_IS_EMPTY_OR_NONE_OR_NOT_EXPECTED_TYPE.format(
                property_name = "email",
            ))

        password = str(json_body.get("password"))
        if not password:
            raise BusinessError(Messages.API_JSON_PROPERTY_IS_EMPTY_OR_NONE_OR_NOT_EXPECTED_TYPE.format(
                property_name = "password",
            ))

        redirect_url = str(json_body.get("redirect_url"))
        if not redirect_url:
            raise BusinessError(Messages.API_JSON_PROPERTY_IS_EMPTY_OR_NONE_OR_NOT_EXPECTED_TYPE.format(
                property_name = "redirect_url",
            ))

        user_service = UserService()
        print(f"Login challenge for {email} with password [{password}]")
        login_result = user_service.login_attempt(email, password)
        print(login_result)

        if login_result.status != LoginChallengeStatus.LOGIN_OK:
            raise BusinessError(Messages.get(login_result.status))


        create_user_session(login_result.user)

        html_response = render_template_minified('auth/partials/login_result_ok.html')
        response = {
            "html_response" : html_response,
            "login_status" : login_result.status,
            "redirect_url" : redirect_url
        }
        return response

    except BusinessError as e:
        return format_business_error_response(str(e))
    except Exception as e:
        return format_exception_error_response(e,
            response = None,
            exception_override_display_message = Messages.API_ERROR_GENERIC_UNHANDLED_EXCEPTION_MESSAGE)

## For console output
print(" - Loaded module : "+__name__)
