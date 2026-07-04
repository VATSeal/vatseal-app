""" Module d'initialisationd e l'application Flask """
# from __future__ import absolute_import
# pylint: disable=line-too-long, too-many-statements,import-outside-toplevel
import os
import sys
import datetime
import logging
import locale
import json
import types
from json import JSONDecodeError
from flask_assets import Environment, Bundle
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.utils import import_string
from dotenv import load_dotenv
from requests.utils import quote
from flask import Flask
from flask_mail import Mail
from redis.exceptions import ConnectionError as RedisConnectionError
import app.services as app_services
import app.database.models as app_models
from app.core.http_verbs import HttpVerb
from app.app_referentials.roles import RoleRefs
from app.app_referentials.config_keys import ConfigKey, get_config_val
from app.app_referentials.misc import ProcessingMode, ActionLogDetailsType, AssetType
from app.database.db_conn import db, camelize_classname
from app.database.marshmallow import ma
from app.helpers.role_helpers import (
    is_authenticated,
    has_role,
    has_roles_and,
    has_roles_or,
    RequestRequiredRoles,
    RequestRequiredRolesCheckType,
    get_request_required_roles
)
from app.services.mail_service import mail
from app.services.cache_service import cache
from app.helpers.date_helpers import format_datetime
from app.helpers.list_helpers import join_dict_property, join_string_list, get_item_property_value_from_dict_list
from app.helpers.string_helpers import value_if_none, value_if_none_or_empty, value_if_eq, ellipsis, to_adapted_data_size
from app.helpers.console_helpers import Color
from app.helpers.asset_helpers import register_bundles
from app.helpers.error_helpers import page_not_found, method_not_allowed
from app.helpers.json_helpers import forge_action_dict
from app.app_referentials.messages import Messages

locale.setlocale(locale.LC_ALL, "")

def create_app():
    """_summary_

    Args:
        config_file (str, optional): _description_. Defaults to 'config.dev.cfg'.

    Returns:
        app : Application Flask initialisée
    """
    print("FLASK APP STARTING ...")
    app = Flask(__name__, static_url_path="/common-static")
    load_dotenv()

    #===================================================================
    # Loggers
    #===================================================================

    LOGGING_LEVEL = logging.DEBUG

    LOGGER_OUTPUT_FORMAT_STR = '[%(asctime)s] %(levelname)s in %(module)s: %(funcName)s - %(message)s'

    # Modify default Console logger
    console_logging_handler = app.logger.handlers[0]  # Utilise la console comme sortie
    console_logging_handler.setLevel(LOGGING_LEVEL)  # Niveau de journalisation
    console_logging_handler.setFormatter(logging.Formatter(LOGGER_OUTPUT_FORMAT_STR))

    # Add a File logger
    log_folder = os.path.join(app.root_path, '../logs')
    if not os.path.exists(log_folder):
        os.makedirs(log_folder)
    file_logging_handler = logging.FileHandler(os.path.join(log_folder, 'app.log'), mode='a', encoding='utf-8', delay=False)  # errors logged to this file
    file_logging_handler.setLevel(LOGGING_LEVEL)
    file_logging_handler.setFormatter(logging.Formatter(LOGGER_OUTPUT_FORMAT_STR))
    app.logger.addHandler(file_logging_handler)

    # Push the app context. Never delete !!!!
    app.app_context().push()

    print("FLASK APP LOADING CONFIG ...")
    # app.config.from_object(Config())
    app.config.from_prefixed_env(prefix = "APP")
    session_lifetime_delta = app.config.get("PERMANENT_SESSION_LIFETIME_DELTA_HOURS", 24)
    print(f"DELTA SESSION LIFETIME HOURS = {session_lifetime_delta}")
    app.config['PERMANENT_SESSION_LIFETIME'] = datetime.timedelta(session_lifetime_delta)
    app.config['SESSION_COOKIE_NAME'] = app.config.get("SESSION_COOKIE_NAME", "NO_SESSION_COOKIENAME_SET_IN_ENV")
    # DB remap SQLALCHEMY_ENGINE_OPTIONS in dict
    sqlalchemy_engine_options = get_config_val(ConfigKey.SQLALCHEMY_ENGINE_OPTIONS)
    # print(f"SQLALCHEMY_ENGINE_OPTIONS = {sqlalchemy_engine_options}  AS {type(sqlalchemy_engine_options)}")
    if sqlalchemy_engine_options and isinstance(sqlalchemy_engine_options, str):
        #convert to dict
        try:
            app.config['SQLALCHEMY_ENGINE_OPTIONS'] = json.loads(sqlalchemy_engine_options.replace("'", '"'))
        except JSONDecodeError as e:
            app.logger.exception("%s", e)
            sys.exit(1)

    #===================================================================
    # Default template folder change
    #===================================================================
    app.template_folder = "core/templates"

    #===================================================================
    # Default static folder change
    #===================================================================
    #app.static_url_path = "/xxx"
    app.static_folder = "core/static"
    #===================================================================
    # DB mapping Initialization
    #===================================================================
    init_db_mapping(app)

    #===================================================================
    # Mail sender Initialization
    #===================================================================
    mail.mail = Mail(app)
    # app.config['MAIL_SERVER']= 'example.gmail.com'
    # Confoig Mail from init_app fails...
    # services.mail.mail.init_app(app)

    print(f"Mail default sender {mail.mail.default_sender}, server = {mail.mail.server}")

    #===================================================================
    # Redis Cache Initialization
    #===================================================================
    cache.init_app(app, config={
        'CACHE_TYPE': 'redis', 
        'CACHE_REDIS_URL': app.config.get("CACHE_REDIS_URL"),
        'CACHE_KEY_PREFIX' : 'flask_bp_app_'
        })

    clear_cache = app.config.get("CLEAR_CACHE_AT_STARTUP")
    app.logger.debug("CLEAR_CACHE_AT_STARTUP : %s", clear_cache)
    try:
        if clear_cache :
            cache.clear()
            app.logger.debug("Cache vidé")

        cache.set("test_after_app_boot", "value_in_cache_after_app_boot", 120)
    except RedisConnectionError as exc:
        app.logger.error(" %s \nLe cache n'est pas joignable.\nVérifiez si redis-server est en cours de'éxécution\nLancez 'sudo service redis-server start'", str(exc))
        exit(0)
    #===================================================================
    # Usefull functions and types to embeed in jinja templates context
    #===================================================================
    app.jinja_env.globals.update(is_authenticated=is_authenticated)
    app.jinja_env.globals.update(RoleRefs = RoleRefs)
    app.jinja_env.globals.update(has_role=has_role)
    app.jinja_env.globals.update(has_roles_or=has_roles_or)
    app.jinja_env.globals.update(has_roles_and=has_roles_and)
    app.jinja_env.globals.update(get_request_required_roles=get_request_required_roles)
    app.jinja_env.globals.update(RequestRequiredRolesCheckType = RequestRequiredRolesCheckType)
    app.jinja_env.globals.update(RequestRequiredRoles = RequestRequiredRoles)
    app.jinja_env.globals.update(url_quote = quote)
    app.jinja_env.globals.update(ConfigKey = ConfigKey)
    app.jinja_env.globals.update(ProcessingMode = ProcessingMode)
    app.jinja_env.globals.update(Messages = Messages)
    app.jinja_env.globals.update(str = str)
    app.jinja_env.globals.update(get_item_property_value_from_dict_list = get_item_property_value_from_dict_list)
    app.jinja_env.globals.update(get_config_val = get_config_val)
    app.jinja_env.globals.update(to_adapted_data_size = to_adapted_data_size)
    app.jinja_env.globals.update(ActionLogDetailsType = ActionLogDetailsType)
    app.jinja_env.globals.update(HttpVerb = HttpVerb)
    app.jinja_env.globals.update(AssetType = AssetType)
    app.jinja_env.globals.update(forge_action_dict = forge_action_dict)

    #=============================================
    # Filters to be used in Jinja2 templates
    #=============================================
    # Refernce here by : app.jinja_env.filters['funcname'] = funcname
    # Usage in template {{ variable | funcname(args) }}
    app.jinja_env.filters['format_datetime'] = format_datetime
    app.jinja_env.filters['value_if_none'] = value_if_none
    app.jinja_env.filters['value_if_none_or_empty'] = value_if_none_or_empty
    app.jinja_env.filters['value_if_eq'] = value_if_eq
    app.jinja_env.filters['len'] = len
    app.jinja_env.filters['ellipsis'] = ellipsis
    app.jinja_env.filters['url_quote'] = quote
    app.jinja_env.filters['join_dict_property'] = join_dict_property
    app.jinja_env.filters['join_string_list'] = join_string_list
    app.jinja_env.filters['get_item_property_value_from_dict_list'] = get_item_property_value_from_dict_list
    app.jinja_env.filters['to_adapted_data_size'] = to_adapted_data_size
    #============================================
    # Global before request overrides
    #============================================
    from app.services.autologin_service import api_session_autologin
    app.before_request(api_session_autologin)

    #==============================
    # Flask Assets
    #==============================

    assets = Environment()
    assets.init_app(app)
    assets_debug = os.getenv("APP_ASSETS_DEBUG") == "True"
    app.config['ASSETS_DEBUG'] = assets_debug
    app.config['ASSETS_AUTO_BUILD'] = True

    # Add absloute static path
    absolute_core_static_folder_path = os.path.join(app.root_path, app.static_folder)
    assets.load_path.append(absolute_core_static_folder_path)
    print(f" - Core static path loaded : {absolute_core_static_folder_path}")
    # Main static folder since it is the only blueprint that has a "/" prefix
    absolute_main_blueprint_static_folder_path = os.path.join(app.root_path, "blueprints/main/static")
    assets.load_path.append(absolute_main_blueprint_static_folder_path)
    print(f" - Main static path loaded : {absolute_main_blueprint_static_folder_path}")

    # Creating an "asset" property that wll be accessibel via "current_app" in other modules
    app.assets = assets

    #============================================
    # Dynamic route loading
    #============================================
    dynamic_load_routes(app)

    #============================================
    # Common/shared bundles register
    #============================================
    register_common_bundles()

    #==============================
    # Static routes initilazations
    #==============================

    # (None)

    #==============================
    # Specific error handlers
    #==============================
    app.register_error_handler(404, page_not_found)
    app.register_error_handler(405, method_not_allowed)


    #==============================
    # Proxy Fix
    #==============================
    behind_proxy = app.config.get("BEHIND_PROXY")
    if behind_proxy:
        app.wsgi_app = ProxyFix(
        app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1
        )
        app.logger.info("ProxyFix has been configured")
    else:
        app.logger.info("No ProxyFix")

    app.logger.info("App started !")

    return app

def init_db_mapping(app):
    """ Initialise le mapping de données de la base

    Args:
        app (Flask Application): Instance de l'application Flask
    """

    # Database initial
    db.init_app(app)

    print(f"{Color.HEADER}Tables automapping using SQLAlchemy...{Color.ENDC}")

    from app.database.db_conn import Base as DbBase

    DbBase.prepare(
        autoload_with = db.engine,
        reflect = True,
        classname_for_table = camelize_classname)

    for table_name in DbBase.metadata.tables.keys():
        print(f" - {table_name}")
    print(f"{Color.OKGREEN}✅ Tables mapped.{Color.ENDC}\n")

    print("---------------------------------")
    print(f"{Color.HEADER}> Assigning sqlalchemy automapped classes to empty class models{Color.ENDC}")
    models_module_defined_names = dir(app_models)
    for attr_name in models_module_defined_names:
        # Ignore attributes that start with an underscore
        if attr_name.startswith("_"):
            continue

        # Get the attribute value from the models module
        attr_value = getattr(app_models, attr_name)

        if isinstance(attr_value, (types.ModuleType, types.FunctionType)):
            continue

        if attr_value.__module__ != 'app.database.models':
            continue

        # Check if the attribute is a class
        if isinstance(attr_value, type):
            # Get the class object from the Base.classes namespace using the attribute name directly
            class_obj = getattr(DbBase.classes, attr_name)

            # Assign the class object to the attribute in the models module
            setattr(app_models, attr_name, class_obj)
            print(f"Assign {class_obj} to <class 'app.database.models.{attr_name}'>")
    print(f"{Color.OKGREEN}✅ SQLAlchemy DB Models classes assigned.{Color.ENDC}\n")

    # Init marshmallow
    ma.init_app(app)

def dynamic_load_routes(app) -> None:
    """
    Dynamically loads and registers all Flask blueprints found in the specified routes directory.

    This function scans the 'routes' directory for subdirectories, each representing a blueprint.
    For each subdirectory, it imports the main module and any additional modules, then registers
    the blueprint with the Flask application.

    Args:
        app (Flask): The Flask application instance.

    Returns:
        None
    """
    blueprints_folder_name = "blueprints"
    rootdir = app.root_path +'/'+ blueprints_folder_name
    for item in os.scandir(rootdir):
        if not item.is_dir() or item.name == "__pycache__":
            continue
        blueprint = None
        # print(f"Found blueprints in : {item.path} :")
        print("---------------------------------")
        print(f"{Color.HEADER}> Loading [{item.name}] Blueprint...{Color.ENDC}")
        module_path = f"{__name__}.{blueprints_folder_name}.{item.name}.{item.name}"

        # Add the blueprint's static folder to the webassets load_path (if present)
        bp_static_path = os.path.join(item.path, 'static')
        if os.path.isdir(bp_static_path):
            print(f" - Adding static folder to webassets load_path: {bp_static_path}")
            app.assets.load_path.append(bp_static_path)

        #Import the module
        print(f" - Import module : {module_path}")
        import_string(module_path)

        bp_object_path = f"{module_path}.{item.name}"
        print(f" - Import BluePrint object : {bp_object_path}")
        blueprint = import_string(bp_object_path)

        # Import all other files from folder except the main module routing declaration
        for file in os.scandir(item.path):
            if file.is_file() and file.name not in {"__init__.py", f"{item.name}.py"}:
                module_name = file.name[:-3]
                import_path = f"{__name__}.{blueprints_folder_name}.{item.name}.{module_name}"
                print(f" - Import module : {import_path}")
                import_string(import_path)

        # Finallys register Blueprint object
        print(f" - Registering blueprint : {item.name} (path : {bp_object_path})")
        app.register_blueprint(blueprint)
        print(f"{Color.OKGREEN}✅ Blueprint loaded : {item.name}{Color.ENDC}\n")

def register_common_bundles():
    """
    This function registers common asset bundles used across the application.
    It defines CSS and JavaScript bundles that are utilized in the core templates,
    specifically in 'core/static/templates/_skeleton.html'. These bundles are
    registered with unique identifiers and include various stylesheets and scripts
    that are compressed and filtered for optimized loading.

    The CSS bundle includes styles for normalization, fonts, root variables, and
    common styles, while the JavaScript bundle includes common constants, jQuery,
    Mustache templates, and various utility scripts.

    Returns:
        None
    """
    print("---------------------------------")
    print(f"{Color.HEADER}> Loading shared bundles...{Color.ENDC}")
    register_bundles([
        (
            "common_packed_css",
            Bundle(
                "css/normalize.css", 
                "css/font-iconic.css", 
                "css/font-iconic-animation.css", 
                "css/root_variables.css",
                "css/custom_fonts.css",
                "css/common.css",
                output="compressed/css/_common_packed.css",
                filters="cssmin"
            )
        ),
        (
            "common_packed_js",
            Bundle(
                "js/common_constants.js", 
                "js/jquery-3.7.0.min.js", 
                "js/mustache-13.2.0-min.js", 
                "js/common_functions.js",
                "js/overlay_popup.js",
                "js/slide_down_arrow_custom_plugin.js",
                "js/common_error_function.js",
                "js/common_ui_handlers.js",
                output="compressed/js/_common_packed.js",
                filters="rjsmin"
            )
        ),
        (
            "_no_nav_left_layout_css",
            Bundle(
                "css/no_nav_left_layout.css",
                output="compressed/css/_no_nav_left_layout_packed.css",
                filters="cssmin"
            )
        ),
        (
            "_nav_left_layout_css",
            Bundle(
                "css/nav_left_layout.css",
                output="compressed/css/_nav_left_layout_packed.css",
                filters="cssmin"
            )
        )
    ])
    print(f"{Color.OKGREEN}✅ Shared bundles loaded {Color.ENDC}\n")
## For console output
print(" - Loaded module : "+__name__)
