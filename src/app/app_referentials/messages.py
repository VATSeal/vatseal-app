""" Classe de Messages """
# pylint: disable=line-too-long
# pylint: disable=too-few-public-methods

class Messages:
    """Classe qui définit les messages ou chaînes de caractères récurentes dans l'application
    Utile si besoin de faire uen traduction un jour...
    """

    LOGIN_OK = "Authentification correcte, vous allez être redirigé."
    UNKNONWN_EMAIL = "L'adresse mail renseignée ne correspond à aucun utilisateur."
    INCORRECT_PASSWORD = "Le mot de passe est erroné."

    EMPTY_DATA_DETECTED = "Un ou plusieurs champs requis sont vides"
    UPDATE_OK = "Mise à jour effectuée avec succès."
    CREATE_OK = "Création effectuée avec succès."

    API_KEY_MISSING = "Vous devez fournir une entête avec une clé d'API."
    API_KEY_INVALID = "La clé d'API fournie est invalide."
    API_KEY_INVALID_FORMAT = "La clé d'API fournie n'a pas le format requis (GUID)."
    API_KEY_EXPIRED = "La clé d'API a expiré depuis le : {expiration_date}."

    # -- general errors messages
    API_ERROR_GENERIC_EXCEPTION_MESSAGE = "Une erreur interne empêche le bon déroulement du traitement de la requête.<br>Rapprochez-vous d'un administrateur."
    API_ERROR_GENERIC_EXTERNAL_EXCEPTION_MESSAGE = "Une externe empêche le bon déroulement du traitement de la requête.<br>Rapprochez-vous d'un administrateur."
    API_ERROR_GENERIC_UNHANDLED_EXCEPTION_MESSAGE = "Une exception inantendue empêche le bon déroulement du traitement de la requête.<br>Rapprochez-vous d'un administrateur."
    API_JSON_BODY_IS_EMPTY_OR_NONE_OR_NOT_DICT = "Le JSON attendu est vide ou n'a pas pu être converti en dict."
    API_JSON_PROPERTY_IS_EMPTY_OR_NONE_OR_NOT_EXPECTED_TYPE = "La propriété <span class='font_weight_600'>{property_name}</span> est vide ou n'est pas du type attendu."
    API_JSON_PROPERTY_IS_EMPTY_OR_NONE = "La propriété <span class='font_weight_600'>{property_name}</span> est vide."
    JSON_PROPERTY_IS_BANNED = "La propriété {property} est interdite."
    GENERIC_FIELD_IS_EMPTY = "Le champ <span class='font_weight_600'>{field_name}</span> est vide."
    API_JSON_PROPERTY_IS_NOT_VALID_TYPE = "La propriété <span class='font_weight_600'>{property_name}</span> n'est pas du type attendu ({expected_type})"
    API_JSON_PROPERTY_MISSING = "La propriété <span class='font_weight_600'>{property_name} est manquante."
    API_DATA_IS_NOT_CORRECT_UUID = "La valeur [{guid}] n'est pas de type UUID."
    API_DATA_IS_NOT_INTEGER = "La valeur [{value}] n'est pas de type int."
    API_DATA_IS_NOT_CORRECT_UUID_FOR_PROPERTY = "La valeur [{guid}] pour la propriété {property} n'est pas de type UUID."
    SESSION_PROPERTY_NOT_FOUND = "La propriété {property} n'a pas été trouvé en session."
    JSON_PROPERTY_NOT_FOUND = "La propriété <span class='font_weight_600'>{property}</span> n'a pas été trouvé dans les données soumises."
    PROPERTY_MISSING = "La propriété <span class='font_weight_600'>{property}</span> est manquante."
    API_JSON_PROPERTY_IS_NOT_VALID_BASE64 = "La propriété {property} n'est pas une chaîne base64 valide."
    DEFAULT_EXTERNAL_API_HTTP_429_ERROR_MESSAGE = "Trop requêtes ont été envoyées sur une API externe. Tentez de recommencer l'opération d'ici quelques secondes."
    # --- Roles
    ROLES_DELETED_ROLE_OK = "Le rôle [{role}] a été supprimé"
    ROLES_ROLE_NOT_EXISTS = "Le rôle [{role}] n'existe pas."
    ROLES_ROLE_ALREADY_EXISTS = "Le rôle [{role}] existe déjà."
    ROLES_ROLE_PROTECTED_CANNOT_BE_DELETED = "Le rôle [{role}] ne peut pas être supprimé. Il fait partie des rôles protégés."
    ROLES_ROLE_ATTRIBUTED_CANNOT_BE_DELETED ="Le rôle [{role}] ne peut pas être supprimé car il est affecté à des utilisateurs."
    ROLES_ROLE_PROETCTED_CANNOT_BE_ASSIGNED = "Le rôle [{role}] ne peut pas être assigné car il fait partie des rôles protégés."
    ROLES_UPDATE_OR_CREATE_BUTTON_UPDATE_TEXT = "Sauvegarder le rôle"
    ROLES_UPDATE_OR_CREATE_BUTTON_CREATE_TEXT = "Créer le nouveau rôle"
    ROLES_CREATED_ROLE_OK = "Le rôle [{role}] a bien été créé"
    ROLES_CREATE_ROLE_REGEX_MISMATCH = "Le tag du rôle ne doit comporter que des caractères alphanumériques minuscules ou des '_'."

    # --- Users
    USERS_CREATE_BUTTON_CREATE_TEXT = "Créer l'utilisateur"
    USERS_UPDATE_BUTTON_UPDATE_TEXT = "Sauvegarder les modification"
    GENERIC_UPDATE_BUTTON_UPDATE_TEXT = "Sauvegarder les modification"
    USERS_UPDATE_PAGE_TITLE = "Editer un utilisateur"
    USERS_UPDATE_STYLED_TEXT = "Editer l'utilisateur <span class='fcblue'>{user_email}</span>"
    USERS_CREATE_PAGE_TITLE = "Création d'un utilisateur"
    USERS_USER_DOES_NOT_EXIST = "L'utilisateur <span class='font_weight_600'>{user_id}</span> n'existe pas."
    USERS_USER_WITH_EMAIL_ALREADY_EXISTS = "Un utilisateur possédant le mail <span class='font_weight_600'>{email}</span> existe déjà."
    USERS_USER_EMPTY_PASSWORD = "Le mot de passe est vide."
    USERS_USER_EMAIL_IS_NOT_VALID = "L'adresse <span class='font_weight_600'>{email}</span> n'est pas un mail valide"
    USERS_USER_GET_PROTECTED_ROLES_INVALID_PARAMETER = "Le paramètre 'user' est de type {user_param_type} et n'est pas du type attendu (User ou dict)"

    @staticmethod
    def get(message_property_key: str) -> str:
        """Permet de récupérer une property via sa clé

        Args:
            message_property_key (str): Clé identifiant la chaîne de caractère à récupérer

        Returns:
            str: Chaîne de caractère correspondante
        """
        return getattr(Messages, message_property_key)

## For console output
print(" - Loaded module : "+__name__)
