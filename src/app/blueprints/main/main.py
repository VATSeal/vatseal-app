""" Module de routes principal - Routes non affectées à un module en particulier"""
from flask import Blueprint
from flask_assets import Bundle
from app.helpers.template_helpers import render_template_minified
from app.helpers.role_helpers import is_authenticated
from app.helpers.asset_helpers import register_bundles
from app.app_referentials.config_keys import ConfigKey, get_config_val
from app.services.cache_service import cache

main = Blueprint('main', __name__,
    url_prefix='/',
    static_folder='static',
    template_folder='templates')

# region main home bundles
register_bundles([
    ("main_home_not_logged_css_bundle",
    Bundle(
        "css/home/home.css",
        output="compressed/css/bp_main_home_not_logged_packed.css",
        filters="cssmin"
    )),
])
# endregion
@main.route("")
def home():
    """ Page d'accueil"""
    if is_authenticated() :
        return render_template_minified('home/home.html', title = "Accueil")

    return render_template_minified('home/home_logged_out.html',
                            title = "Bienvenue")

@main.route("/changelog")
@cache.cached(timeout = get_config_val(ConfigKey.STATIC_PAGES_CACHE_TIMEOUT_SECONDS))
def changelog():
    """ Route du changelog (notes de version)"""
    return render_template_minified('changelog.html', title = "Notes de version (changelog)")

@main.route("/ping")
def ping():
    """ Méthode utilitaire de ping"""
    return "pong"


## For console output
print(" - Loaded module : "+__name__)
