"""Méthodes utilitaires autour des dates """
import re
from datetime import datetime, date, timezone
import babel
import babel.dates

def iso_date_string_to_datetime_object(value: str) -> datetime:
    """Transforme une date au format ISO en objet datetime python

    Args:
        value (str): Valeur de date au format ISO
        Peut prendre une date ou un datetime avec ou sans Timezone

    Raises:
        ValueError: Mauvais format

    Returns:
        datetime: objet datetime
    """
    formats = ["%Y-%m-%d", "%Y-%m-%d %H:%M:%S","%Y-%m-%d %H:%M:%S%z",
               "%Y-%m-%dT%H:%M:%S%z", 
                "%Y-%m-%dT%H:%M:%S.%f%z","%Y-%m-%d %H:%M:%S.%f%z",
               "%Y-%m-%dT%H:%M:%S"
               ]

    for format_str in formats:
        try:
            datetime_obj = datetime.strptime(value, format_str)
            return datetime_obj
        except ValueError:
            pass

    raise ValueError("Format de date invalide")

def iso_date_string_to_date_object(value: str) -> date:
    """Transforme une date string au format ISO en date objet python

    Args:
        value (str): date au format ISO yyyy-mm-dd

    Returns:
        date: Objet date
    """
    datetime_obj = iso_date_string_to_datetime_object(value)
    date_obj = datetime_obj.date()
    return date_obj

def format_datetime(value, custom_format='fr_with_time',
                    date_time_separator = " ", value_if_none_or_empty= "") -> str:
    """Formatte une date selon le format desiré

    Args:
        value (_type_): _description_
        format (str, optional): _description_. Defaults to 'fr_with_time'.
        date_time_separator (str, optional): _description_. Defaults to " ".
        value_if_none_or_empty (str, optional): _description_. Defaults to "".

    Returns:
        str: Chaîne de caractère représentant uen date selon le format désiré
    """

    # Check if value is string conver to date
    if value is None or value == "" or value == "None":
        return value_if_none_or_empty

    # Gérer le cas si on ne passe pas un objet datetime on essaye de le convertir
    if isinstance(value, str):
        value = iso_date_string_to_datetime_object(value)
    datetime_format = ""
    if custom_format == 'iso_date_with_time':
        datetime_format=f"yyyy-MM-dd{date_time_separator}HH:mm:ss"
    elif custom_format == 'fr_with_time':
        datetime_format=f"dd/MM/yyyy{date_time_separator}HH:mm"
    elif custom_format == "fr_date":
        datetime_format = "dd/MM/yyyy"
    elif custom_format == "iso_date":
        datetime_format = "yyyy-MM-dd"

    formatted_result  =  babel.dates.format_datetime(value, format = datetime_format, locale='fr_FR')

    # print(f"format_datetime called with : {value} - format {format} | out = {formatted_result}")

    return formatted_result

def is_iso_date(value: str) -> bool:
    """Vérifie si une date est au format "YYYY-mm-dd"

    Args:
        value (str): chaine de caractères

    Returns:
        bool: True ou False
    """
    pattern = r'^\d{4}-\d{2}-\d{2}$'
    if re.match(pattern, value):
        return True

    return False

def datetime_to_iso_str_date(value: any, include_time: bool = False) -> str:
    """Transforme une datetime en date au format string ISO

    Args:
        value (any): Datetime object
        include_time (bool, optional): Inclure ou pas l'heure  en sortie. Defaults to False.

    Raises:
        ValueError: Erreur de valeur

    Returns:
        str: Retourne la date au format ISO yyyy-mm-dd HH:MM:SS
    """
    # Vérifier le type de l'objet fourni
    if isinstance(value, datetime):
        if include_time:
            return value.strftime("%Y-%m-%d %H:%M:%S")
        else:
            return value.strftime("%Y-%m-%d")
    elif isinstance(value, date):
        return value.strftime("%Y-%m-%d")
    else:
        raise ValueError("Le paramètre 'value' doit être de type datetime ou date.")

def now_datetime_tz() -> datetime:
    """Retourne l'objet datetime

    Returns:
        datetime: datetime avec la timezone
    """
    return datetime.now(timezone.utc).astimezone()

def now_date() -> date:
    """Renvoie une date du jour

    Returns:
        date: Date object
    """
    return datetime.now(timezone.utc).date()

## For console output
print(" - Loaded module : "+__name__)
