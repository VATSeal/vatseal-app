"""Méthodes utilitaires pour gérer les accès via les rôles"""
# pylint: disable=line-too-long
# pylint: disable=too-few-public-methods
from functools import wraps
from flask import g, session
from app.helpers.error_helpers import error_401, error_403
from app.app_referentials.roles import PROTECTED_ROLES

class RequestRequiredRolesCheckType:
    """Représente les types de vérifications possibles pour les rôles associés à une route
    """
    SINGLE = "SINGLE"
    MULTI_AND = "MULTI_AND"
    MULTI_OR = "MULTI_OR"

class RequestRequiredRoles:
    """Classe qui permet de gérer la sécurité des routes via les rôle.
    représente le type de vérification qui sera faite (SINGLE, MULTI_AND, MULTI_OR)
    et la liste des rôles requis.
    
    Returns:
        RequestRequiredRoles: _description_
    """
    roles = None
    check_type = None

    def __init__(self, roles, check_type):
        self.roles = roles
        self.check_type = check_type

    def __repr__(self):
        return f"<RequestRequiredRoles: roles({self.roles})|check_type({self.check_type})>"

def check_empty_role(role_tag):
    """vérifie que le role n'est pas vide

    Args:
        role_tag (_type_): _description_

    Returns:
        _type_: retourne le tag du role si non vide sinon <ERROR_EMPTY_ROLE_PARAM_USED>
    """
    return "<ERROR_EMPTY_ROLE_PARAM_USED>" if role_tag == "" else role_tag

def is_authenticated():
    """Vérifie que l'utilisateur est authentifié

    Returns:
        bool: True ou False
    """
    user = session.get('user')
    return user is not None

def has_role(role_tag):
    """Vérifie si l'utilisateur a le rôle demandé

    Args:
        role_tag (_type_): tag du rôle à vérifier

    Returns:
        bool: True ou False
    """
    if not role_tag:
        raise ValueError("No tag value")
    user = session.get('user')
    if user is None :
        return False

    # print(f"Check if has role {role_tag}")
    roles = user['roles']
    # If user has roles in main_roles
    if roles:
        for role in roles:
            if role_tag == role :
                return True

    return False

def has_roles_or(*roles):
    """vérifie si l'utilisateur a au moins un des rôle listé en argument

    Returns:
        bool: True ou False
    """
    has_at_least_1_valid_role = False
    #print(roles)
    for role in roles:
        role = check_empty_role(role)
        #print(f"has_roles_or: Check if user has role {role}")
        if has_role(role):
            has_at_least_1_valid_role = True

    return has_at_least_1_valid_role

def has_roles_and(*roles):
    """Vérifie si l'utilisateur a tous les rôles fournis en argument

    Returns:
        bool: True ou False
    """
    has_all_required_roles = False
    for role in roles:
        role = check_empty_role(role)
        has_all_required_roles = has_role(role)
    return has_all_required_roles

def get_request_required_roles():
    """Retourne la liste des rôle requis s'il y en a.
    Méthode à usage interne aux role_helpers uniquement

    Returns:
        RequestRequiredRoles: Décrit le type de vérification de rôle pour la requête executée
    """
    if 'request_required_roles' in g:
        return g.request_required_roles

    return None

def require_authenticated(func):
    """Décorateur de route, Effecture une vérif pour savori si on est authentifié ou pas
    """
    @wraps(func)
    def decorated_function(*args, **kwargs):
        if not is_authenticated():
            return error_401()
        return func(*args, **kwargs)
    return decorated_function

def require_role(role_tag):
    """Décorateur de route, Effectue une vérification de sécurité sur l'utilisateur
    afin de savoir s'il possède le rôle requis pour accéder à la route

    Args:
        role_tag (str): Tag du Rôle
    """
    def decorator(function):
        @wraps(function)
        def decorated_function(*args, **kwargs):

            role = check_empty_role(role_tag)
            # print(f"Requiert role {role_tag}")
            g.request_required_roles = RequestRequiredRoles((role,), RequestRequiredRolesCheckType.SINGLE)

            # First check if user is authenticated
            if not is_authenticated() :
                return error_401()

            if not has_role(role_tag) :
                return error_403()

            return function(*args, **kwargs)
        return decorated_function
    return decorator

def require_roles_or(*roles):
    """Décorateur de route, Effectue une vérification de sécurité sur l'utilisateur
    afin de savoir s'il possède le rôle requis pour accéder à la route

    Args:
        *roles (args): Différents rôles
    """
    def decorator(function):
        @wraps(function)
        def decorated_function(*args, **kwargs):

            g.request_required_roles = RequestRequiredRoles(roles, RequestRequiredRolesCheckType.MULTI_OR)
            if len(roles)== 1:
                g.request_required_roles.check_type = RequestRequiredRolesCheckType.SINGLE

            # First check if user is authenticated
            if  not is_authenticated() :
                return error_401()

            # Check if we are ok for at least 1 role since it is a "OR" check
            if not has_roles_or(*roles):
                return error_403()

            return function(*args, **kwargs)
        return decorated_function
    return decorator

def require_roles_and(*roles):
    """ Décorateur de route, Effectue une vérification de sécurité pour voir 
    si l'utilisateur est connecté et si il a TOUS les rôles passés en paramètre.
    
    """
    def decorator(function):
        @wraps(function)
        def decorated_function(*args, **kwargs):

            g.request_required_roles = RequestRequiredRoles(roles, RequestRequiredRolesCheckType.MULTI_AND)
            if len(roles)== 1:
                g.request_required_roles.check_type = RequestRequiredRolesCheckType.SINGLE

            # First check if user is authenticated
            if  not is_authenticated() :
                return error_401()

            # Check if we are ok for at least 1 role since it is a "AND" check
            if not has_roles_and(*roles):
                return error_403()

            return function(*args, **kwargs)
        return decorated_function
    return decorator

def extract_protected_roles(role_tags : list[str]) -> list[str]:
    """
    Extract protected roles from a list of role tags.

    Args:
        role_tags (list[str]): A list of role tags to check.

    Returns:
        list[str]: A list of protected roles found in the input list.
    """
    return [] if not role_tags else [role for role in role_tags if role in PROTECTED_ROLES]


## For console output
print(" - Loaded module : "+__name__)
