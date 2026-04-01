"""Module dédié aux modèles"""
#pylint: disable=too-few-public-methods
# WARNING : if you add some imports here be sure to exclduie them from the autoassign code in __ini__.py of the app start
from datetime import datetime, timezone
from sqlalchemy.orm import attributes

# DB objects - automapped in init_db_mapping
class User:
    """Classe associée à une table"""
class ActionLogs:
    """Classe associée à une table"""
class Role:
    """Classe associée à une table"""

def map_fields(dest_object, source_dict:dict):
    """Maps data from source_dict to dest_object.
    If the destination object has fields of type dict,
    we attempt to map the values that already exist.
    If the value does not exist in source_dict, a default value
    will not be created in dest_object.

    Args:
        dest_object (Any): Destination object
        source_dict (dict): Source data object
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

print(" - Loaded module : "+__name__)
