"""Module d'administration des utilisateurs"""
#pylint: disable=broad-exception-caught
from flask import url_for
from flask_assets import Bundle
from app.core.http_verbs import HttpVerb
from app.helpers.role_helpers import  require_role
from app.helpers.error_helpers import page_not_found, format_exception_error_response
from app.helpers.template_helpers import render_template_minified
from app.helpers.asset_helpers import register_bundles
from app.app_referentials.roles import RoleRefs
from app.app_referentials.misc import ProcessingMode
from app.services.user_service import UserService
from app.services.role_service import RoleService
from app.app_referentials.messages import Messages

from .admin import admin

#------------------------------
# ADMIN : USERS
#------------------------------

# region Register bundles for users_home.html
users_home_css_bundle = Bundle(
    "css/datatables-1.13.6.min.css",
    output="compressed/css/bp_users_home_packed.css",
    filters="cssmin"
)

users_home_js_bundle = Bundle(
    "js/datatables-1.13.6.min.js",
    "js/users/users_home.js",
    output="compressed/js/bp_users_home_packed.js",
    filters="rjsmin"
)

register_bundles([
    ("users_home_css_bundle", users_home_css_bundle),
    ("users_home_js_bundle", users_home_js_bundle)
])
# endregion


@admin.route("/users")
@require_role(RoleRefs.ADMIN)
def users_home():
    """Return the page listing users
    """
    us = UserService()
    users = us.get_all_users()
    page_vars = {"users" : users}
    return render_template_minified('users/users_home.html', title = "Administration des Utilisateurs", pageVars = page_vars)


user_create_or_update_css_bundle = Bundle(
    "css/users/user_create_or_update.css",
    output="compressed/css/bp_user_create_or_update_packed.css",
    filters="cssmin"
)

user_create_or_update_js_bundle = Bundle(
    "js/htmx-1.9.2.min.js",
    "js/users/user_create_or_update.js",
    output="compressed/js/bp_user_create_or_update_packed.js",
    filters="rjsmin"
)

register_bundles([
    ("user_create_or_update_css_bundle", user_create_or_update_css_bundle),
    ("user_create_or_update_js_bundle", user_create_or_update_js_bundle)
])

@admin.route("/users/update/<user_id>")
@require_role(RoleRefs.ADMIN)
def users_update_user(user_id : int):
    """Return the page for updating a User

    Args:
        user_id (int): _description_
    """
    try:

        #Check user_id is not str
        if not user_id or not user_id.isdigit():
            return page_not_found("")

        user_id = int(user_id)

        us = UserService()
        user = us.get_user_by_id(user_id)

        if not user:
            return page_not_found("")

        # get role referential for role editor
        rs = RoleService()
        roles_referential = rs.get_all_roles()
        user_email = user.get("email")
        page_vars = {
            "user" : user,
            "card_title" : Messages.USERS_UPDATE_STYLED_TEXT.format(user_email = user_email),
            "button_submit_text" : Messages.USERS_UPDATE_BUTTON_UPDATE_TEXT,
            "roles_referential" : roles_referential,
            "mode" : ProcessingMode.UPDATE,
            "password_placeholder" : "Laisser vide pour ne pas modifier",
            "action" : {
                "action_http_url" : url_for('api.api_admin_users_update_user',user_id= user_id),
                "action_http_verb" : HttpVerb.PATCH
                }
        }

        return render_template_minified('users/users_create_or_update_user.html', title = Messages.USERS_UPDATE_PAGE_TITLE, pageVars = page_vars)
    except Exception as e:
        return format_exception_error_response(e)

@admin.route("/users/create")
@require_role(RoleRefs.ADMIN)
def users_create_user():
    """Return the page fo creating a new user for Zvalue
    """

    # get role referential for role editor
    rs = RoleService()
    roles_referential = rs.get_all_roles()

    page_vars = {
        "user" : None,
        "button_submit_text" : Messages.USERS_CREATE_BUTTON_CREATE_TEXT,
        "roles_referential" : roles_referential,
        "card_title" : Messages.USERS_CREATE_PAGE_TITLE,
        "mode" : ProcessingMode.CREATE,
        "password_placeholder" : "Laisser vide pour générer atomatiquement",
        "action" : {
            "action_http_url" : url_for('api.api_admin_users_create_user'),
            "action_http_verb" : HttpVerb.POST
        }
    }

    return render_template_minified('users/users_create_or_update_user.html', title = Messages.USERS_CREATE_PAGE_TITLE, pageVars = page_vars)

## For console output
print(" - Loaded module : "+__name__)
