"""Module Blueprint admin - Routage"""
from flask import Blueprint
from flask_assets import Bundle
from sqlalchemy.exc import ProgrammingError
from app.helpers.role_helpers import require_role
from app.helpers.template_helpers import render_template_minified
from app.helpers.error_helpers import format_exception_error_response
from app.helpers.asset_helpers import register_bundles
from app.app_referentials.roles import RoleRefs
from app.services.actionlogs_service import ActionLogService

admin = Blueprint('admin', __name__,
    url_prefix='/admin',
    static_folder='static',
    template_folder='templates')

#------------------------------
# ADMIN : HISTORY
#------------------------------

# region global_history_resources_bundle
register_bundles([
    (
        "global_history_css_bundle",
        Bundle(
            "css/datatables-1.13.6.min.css",
            "css/global_history.css",
            output="compressed/css/bp_global_history_packed.css",
            filters="cssmin"
        )
    ),
    (
        "global_history_js_bundle",
        Bundle(
            "js/datatables-1.13.6.min.js",
            "js/datatables-custom-extensions.js",
            "js/global_history.js",
            output="compressed/js/bp_global_history_packed.js",
            filters="rjsmin"
        )
    )
])
# endregion

@admin.route("/actions-history")
@require_role(RoleRefs.ADMIN)
def global_history():
    """ 
    Homepage of recorded action logs.
    """
    try:
        logs = ActionLogService().get_all()
        page_vars = {
            "logs" : logs
        }
        return render_template_minified('global_history.html',
                            title = "Historique global des actions", pageVars = page_vars)

    except ProgrammingError as e:
        return format_exception_error_response(e)

## For console output
print(" - Loaded module : "+__name__)
