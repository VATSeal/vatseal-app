"""Méthodes liées à la manipulation des chaînes de caractère"""
import re
import uuid
import random
import string
from uuid import UUID, uuid4
import base64
from binascii import Error as BinasciiError

def value_if_none(value, p_value_if_none: str = "") -> str:
    """Retourne une valeur donnée si jamais la valeur fournie est None

    Args:
        value (_type_): Valeur à tester
        p_value_if_none (str, optional): Valeur de remplacement. Defaults to "".

    Returns:
        str: Valeur de sortie si value == None
    """
    if value is None:
        return p_value_if_none
    return value

def value_if_none_or_empty(value, p_value_if_none_or_empty: str = "") -> str:
    """Retourne une valeur si celle passé en paramètre est None ou vide

    Args:
        value (_type_): Valeur à tester
        p_value_if_none_or_empty (str, optional): Valeur de remplacement. Defaults to "".

    Returns:
        str: Valeur de sortie si value == None ou ""
    """
    if value is None or str(value).strip() == "":
        return p_value_if_none_or_empty
    return value

def value_if_eq(value: str, compared_to : str, desired_out_value : str, value_if_not_equal : str = "") -> str:
    """Retourne une valeur spécifique si celle passée an paramètre vaut une valeur donnée en paramètre

    Args:
        value (_type_): Valeur à tester
        compared_to (str): Valeur à comparer
        desired_out_value (str): Valeur remplaçante si value == compared_to
        value_if_not_equal (str, optional): Valeur si les différent. Defaults to "".

    Returns:
        str: _description_
    """
    if value == compared_to:
        return desired_out_value
    return value_if_none_or_empty(value_if_not_equal)

def ellipsis(value: str, nb_cars : int, suffix : str="...") -> str:
    """Effectue uen ellipse de texte

    Args:
        value (str): Chaîne à ellipser
        nb_cars (int): nomrbe de caractères à laisser
        suffix (str, optional): Suffixe de l'éllipse. Defaults to "...".

    Returns:
        str: La chaîne ellipsée
    """
    if value is None:
        return ""

    if len(value) > nb_cars:
        return value[:nb_cars]+suffix
    return value

def is_valid_email(email: str) -> bool:
    """Détermine si une chaîne de caractères est un email valide

    Args:
        email (str): Email

    Returns:
        bool: True ou False
    """
    # Expression régulière pour vérifier si l'email est valide
    email_pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'

    # Utilisation de re.match pour vérifier la correspondance
    if re.match(email_pattern, email):
        return True
    else:
        return False

def is_valid_siret(siret: str) -> bool:
    """vérifie si une chaîen de caractères est un SIREN valide
    vérifie aussi le catactère de contrôle

    Args:
        siret (str): SIREN

    Returns:
        bool: True ou False
    """
    if len(siret) != 14:
        return False

    try:
        _ = int(siret)
    except ValueError:
        return False

    # Calcul du contrôle SIRET
    total = 0
    for i in range(13):
        digit = int(siret[i])
        if i % 2 == 0:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit

    control_digit = (10 - (total % 10)) % 10

    return control_digit == int(siret[13])

def is_valid_postcode(postcode : str) -> bool:
    """vérifie si une chaîne de caractère est un code postal valide

    Args:
        postcode (str): Code postal

    Returns:
        bool: True ou False
    """
    if len(postcode) != 5:
        return False

    try:
        postcode_int = int(postcode)
    except ValueError:
        return False

    return 1000 <= postcode_int <= 99999

def is_valid_uuid(value):
    """Vérifie si une valeur est assimilable à un UUID

    Args:
        value (any): Valeur a tester

    Returns:
        _type_: True ou False
    """
    try:
        uuid.UUID(str(value))
        return True
    except ValueError:
        return False

def generate_guid(as_str : bool = False) -> (UUID|str):
    """Retourne un UUID

    Args:
        as_str (bool, optional): Renvoie un string si True. Defaults to False.

    Returns:
        (UUID|str): UUID généré
    """
    # Générer un GUID
    guid = uuid4()
    if not as_str:
        return guid
    return str(guid)

def is_valid_base64_bytes(base64_str: str) -> tuple[bool, bytes]:
    """Détermine si une chaîne de caractères est bien de type base64
    Si oui elle renvoit les bytes associés

    Args:
        base64_str (str): Chaîne de caractère en base64 sensée représenté des octets

    Returns:
        tuple[bool, bytes]: True ou False suivi des bytes décodé dans le tuple de retour
    """
    try:
        # Tentative de décodage de la chaîne en base64
        decoded_bytes = base64.b64decode(base64_str, validate=True)


        # Si tout se passe bien jusqu'ici, la chaîne est valide en base64
        return True, decoded_bytes

    except (BinasciiError, UnicodeDecodeError):
        # Si une exception est levée, la chaîne n'est pas valide en base64
        return False, None

def to_adapted_data_size(value : any, out_unit_locale = "frFR", round_decimals : int = 2, base_unit : str = "B") -> str:
    """_summary_

    Args:
        value (any): _description_
        out_unit_locale (str, optional): desired locale. Defaults to "frFR".
        round_decimals (int, optional): Number of decimals. Defaults to 2.
        base_unit (str, optional): Base unit. Defaults to "B" as Bytes

    Returns:
        str: _description_
    """
    # Gestion des locales pour les suffixes d'unité
    suffix_locale = {
        "B": "o" if out_unit_locale == "frFR" else "B",
        "KB": "Ko" if out_unit_locale == "frFR" else "KB",
        "MB": "Mo" if out_unit_locale == "frFR" else "MB",
        "GB": "Go" if out_unit_locale == "frFR" else "GB",
        "TB": "To" if out_unit_locale == "frFR" else "TB",
    }

    # Conversion de la valeur en un float nettoyé
    if isinstance(value, str):
        value = value.replace(" ", "").replace(",", ".")
        value = float(re.sub(r"[^\d.]", "", value))
    else:
        value = float(value)

    # Unités de mesure
    units = ["B", "KB", "MB", "GB", "TB"]
    unit_index = units.index(base_unit)

    # Conversion de la valeur en bytes si nécessaire
    value *= 1024 ** unit_index

    # Réduction de la valeur aux unités plus grandes si nécessaire
    while value >= 1000 and unit_index < len(units) - 1:
        value /= 1024
        unit_index += 1

    # Formater la valeur avec le nombre de décimales souhaitées et ajouter le suffixe localisé
    formatted_value = f"{value:.{round_decimals}f} {suffix_locale[units[unit_index]]}"

    return formatted_value

def generate_password(length: int = 12) -> str:
    """Generates a random password with a specified length

    Args:
        length (int): Length of the password

    Returns:
        str: Generated password
    """

    if length <= 0:
        raise ValueError("Password length must be greater than 0")

    # Allowed characters: uppercase and lowercase letters, digits, and special characters
    allowed_chars = string.ascii_letters + string.digits

    # Generate the password
    password = ''.join(random.choice(allowed_chars) for _ in range(length))

    return password



## For console output
print(" - Loaded module : "+__name__)
        