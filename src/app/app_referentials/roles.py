""" Référentiel des rôles """
class RoleRefs:
    """Classe statique référentiel des rôles
    """
    ADMIN = "admin"
    SUPER_ADMIN = "super_admin"
    USERS_MANAGER = "users_manager"

PROTECTED_ROLES = [RoleRefs.SUPER_ADMIN, RoleRefs.ADMIN]

## For console output
print(" - Loaded module : "+__name__)
