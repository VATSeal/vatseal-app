"""Module of helper functions for the database"""
from datetime import datetime, date, timezone
from zoneinfo import ZoneInfo
from typing import Union
from sqlalchemy import null
from sqlalchemy.orm import attributes

def raw_sql_execute_get_rows_with_names(rows):
    """Retourne les donées d'uen requête RAW avec les entêtes de colonne pour chaque ligne

    Args:
        rows (_type_): _description_

    Returns:
        _type_: _description_
    """
    columns = rows.keys()
    paris_tz = ZoneInfo("Europe/Paris")  # Fuseau horaire local
    out_rows = []
    for row in rows:
        formatted_row = {
            key: (
                value.astimezone(paris_tz).isoformat()  # Convertit les datetime avec timezone
                if isinstance(value, datetime) and value.tzinfo is not None else
                value.isoformat()  # Formate les datetime sans timezone ou les dates
                if isinstance(value, (datetime, date)) else
                value  # Conserve tout autre type tel quel
            )
            for key, value in zip(columns, row)
        }
        out_rows.append(formatted_row)
    return out_rows

def map_fields(dest_object, source_dict:dict):
    """Mappe les données de source_dict vers dest_object
    Si jamais l'objet de destination a des chamsp de type dict
    nous tentons de mapper les valeurs qui existent déjà
    Si la valeur n'existe pas dans source_dict une valeur
    par défaut ne sera pas créée dans dest_object

    Args:
        dest_object (Any): Objet de destinbation
        source_dict (dict): Objet source de données
    """
    for property_name, property_value in source_dict.items():
        if isinstance(dest_object, dict):
            if property_name in dest_object:
                dest_object[property_name] = property_value
        else:
            if hasattr(dest_object, property_name):
                field = getattr(dest_object, property_name)
                if isinstance(field, dict):
                    map_fields(field, property_value)
                    attributes.flag_modified(dest_object, property_name)
                else:
                    setattr(dest_object, property_name, property_value)

    #check for updated_at value
    if hasattr(dest_object, "updated_at"):
        dest_object.updated_at = datetime.now(timezone.utc).astimezone()

    return dest_object

def set_explicit_db_null_fields_when_value_is_none(data : Union[dict, object], field_list: list[str]) -> dict:
    """Replace None Value with explicit NULL value

    Args:
        data (dict or object): Data
        field_list (list[str]): list of strings

    Returns:
        dict or object: data with explicit null
    """
    for field in field_list:
        if isinstance(data, dict):
            if data.get(field) is None:
                data[field] = null()
        else:
            if getattr(data, field, None) is None:
                setattr(data, field, null())
    return data

def set_explicit_db_null_fields_when_value_is_none_or_empty_dict(data : Union[dict, object], field_list: list[str]) -> dict:
    """Replace None Value with explicit NULL value

    Args:
        data (dict or object): Data
        field_list (list[str]): list of strings

    Returns:
        dict or object: data with explicit null
    """
    for field in field_list:
        if isinstance(data, dict):
            field_value = data.get(field)
            if not field_value:
                data[field] = null()
        else:
            field_value = getattr(data, field, None)
            if not field_value:
                setattr(data, field, null())
    return data

print(" - Loaded module : "+__name__)
