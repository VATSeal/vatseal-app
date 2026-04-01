"""Module pour des fonction de mapping vers objets de base depusi des dict"""
from datetime import datetime, timezone
from sqlalchemy.orm import attributes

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

print(" - Loaded module : "+__name__)
