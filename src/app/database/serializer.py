"""Module de serialisation"""
from typing import List
from .marshmallow import ma

def serialize_db_object_from_schema(S:ma.SQLAlchemyAutoSchema, obj: object, many: bool) -> (dict | List[dict]):
    """Retourne la versions erialisée de obj selon le schéma S

    Args:
        S (_type_): Schéma qui hérite de ma.SQLAlchemyAutoSchema

    Raises:
        TypeError: Erreur de type poru la serialisation

    Returns:
        (dict | List[dict]): Version serialisée
    """

    if not obj:
        return [] if many else {}

    obj_type = None
    obj_to_test = obj
    # Check Typing
    if not many:
        obj_type = type(obj)
    else:
        obj_to_test = obj[0]
        obj_type = type(obj_to_test)

    if issubclass(obj_type, type(S.Meta.model)):
        raise TypeError(f"Serialization entre types incompatible {obj_type} -> {S.Meta.model}")

    schema = S(many=many)

    serialized_output = schema.dump(obj)

    return  serialized_output

print(" - Loaded module : "+__name__)
