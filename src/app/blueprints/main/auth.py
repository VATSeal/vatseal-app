""" Module Authentification """
from flask import request, url_for
from flask_assets import Bundle
from app.helpers.asset_helpers import register_bundles
from app.helpers.session_helpers import clear_user_session
from app.helpers.template_helpers import render_template_minified

from .main import main

auth_css_bundle = Bundle(
    "css/auth/auth.css",
    output="compressed/css/bp_auth_packed.css",
    filters="cssmin"
)

login_js_bundle = Bundle(
    "js/htmx-1.9.2.min.js",
    "js/auth/auth.js",
    output="compressed/js/bp_auth_packed.js",
    filters="rjsmin"
)

register_bundles([
    ("logout_css_bundle", auth_css_bundle),
    ("login_css_bundle", auth_css_bundle),
    ("login_js_bundle", login_js_bundle)
])

@main.route('login', methods=['GET', 'POST'])
def login():
    """Page d'accueil de login
    """
    redirect_url = request.args.get("redirect_url")
    redirect_url = redirect_url if redirect_url is not None else url_for('main.home')
    bypass_sso = request.args.get("bypass_sso")
    if bypass_sso is None:
        bypass_sso = 1

    page_vars = {
        "bypass_sso" : bypass_sso,
        "redirect_url" : redirect_url,
        "action_http_url" : url_for('api.api_auth_alternate_login')
    }

    return render_template_minified('auth/login.html', title = "Se connecter", pageVars = page_vars)

@main.route('logout')
def logout():
    """Page de Logout
    """
    clear_user_session()
    return render_template_minified('auth/logout.html', title = "Déconnexion")

## For console output
print(" - Loaded module : "+__name__)
