
"""Module for dict helpers """
import uuid
from app.core.exceptions import BusinessError
from app.app_referentials.messages import Messages

def check_required_fields(json_body : dict, required_fields: list[str]) -> dict:
    """
    Validates that all required fields are present in the given JSON body.

    This function checks if each field specified in the `required_fields` list
    is present in the `json_body` dictionary. If any field is missing, a 
    `BusinessError` is raised with a message indicating the missing property.

    Args:
        json_body (dict): The JSON body to validate.
        required_fields (list[str]): A list of field names that are required to be present in the JSON body.

    Returns:
        dict: The original `json_body` if all required fields are present.

    Raises:
        BusinessError: If any required field is missing from the `json_body`.
    """
    for field in required_fields:
        if field not in json_body:
            raise BusinessError(Messages.JSON_PROPERTY_NOT_FOUND.format(property=field))
    return json_body

def check_banned_fields(json_body: dict, banned_fields: list[str]) -> dict:
    """
    Validates that none of the banned fields are present in the given JSON body.

    This function checks if any field specified in the `banned_fields` list
    is present in the `json_body` dictionary. If any banned field is found,
    a `BusinessError` is raised with a message indicating the banned property.

    Args:
        json_body (dict): The JSON body to validate.
        banned_fields (list[str]): A list of field names that should not be present in the JSON body.

    Returns:
        dict: The original `json_body` if no banned fields are present.

    Raises:
        BusinessError: If any banned field is found in the `json_body`.
    """
    for field in banned_fields:
        if field in json_body:
            raise BusinessError(Messages.JSON_PROPERTY_IS_BANNED.format(property=field))
    return json_body

def check_fields_not_none_or_empty(json_body: dict, fields: list[str]) -> dict:
    """
    Validates that specified fields in the given JSON body are neither None nor empty.

    This function checks if each field specified in the `fields` list is present in the 
    `json_body` dictionary and ensures that its value is neither None nor an empty string.
    If any field is None or empty, a `BusinessError` is raised with a message indicating 
    the problematic property.

    Args:
        json_body (dict): The JSON body to validate.
        fields (list[str]): A list of field names that should not be None or empty in the JSON body.

    Returns:
        dict: The original `json_body` if all specified fields are neither None nor empty.

    Raises:
        BusinessError: If any specified field is None or empty in the `json_body`.
    """
    for field in fields:
        if json_body[field] is None or json_body[field] == "":
            raise BusinessError(Messages.API_JSON_PROPERTY_IS_EMPTY_OR_NONE.format(property_name=field))
    return json_body

def extract_fields_from_dict(source_dict: dict, fields: list[str]) -> dict:
    """
    Extracts specified fields from the source dictionary and returns a new dictionary.

    This function iterates over the list of fields and constructs a new dictionary
    containing only the key-value pairs from the source dictionary where the key
    is present in the fields list.

    Args:
        source_dict (dict): The source dictionary to extract fields from.
        fields (list[str]): A list of field names to extract from the source dictionary.

    Returns:
        dict: A new dictionary containing only the specified fields and their values
              from the source dictionary.
    """
    return {field: source_dict[field] for field in fields if field in source_dict}

def get_first_dict_with_field_value(dict_list: list[dict], field_key: str, field_value) -> dict:
    """
    Finds the first dictionary in a list where the specified field key matches the given field value.

    This function iterates over a list of dictionaries and returns the first dictionary
    where the value associated with `field_key` matches `field_value`. If no such dictionary
    is found, it returns None.

    Args:
        dict_list (list[dict]): A list of dictionaries to search through.
        field_key (str): The key to look for in each dictionary.
        field_value: The value to match against the value associated with `field_key`.

    Returns:
        dict: The first dictionary where `field_key` matches `field_value`, or None if no match is found.
    """
    for dictionary in dict_list:
        if dictionary.get(field_key) == field_value:
            return dictionary
    return None

def convert_uuids_as_strings(data):
    """
    Cleans UUIDs in the provided data structure.

    This function traverses through a nested data structure, which can be a dictionary or a list,
    and converts any UUID objects found into their string representation. This is useful for
    ensuring that UUIDs are in a format that can be easily serialized to JSON or other text-based
    formats.

    Args:
        data (dict or list): The data structure to clean. It can be a dictionary or a list
                             containing nested dictionaries or lists.

    Returns:
        None: The function modifies the input data structure in place.
    """
    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, (dict, list)):
                convert_uuids_as_strings(value)
            elif isinstance(value, uuid.UUID):
                data[key] = str(value)
    elif isinstance(data, list):
        for item in data:
            convert_uuids_as_strings(item)

## For console output
print(" - Loaded module : "+__name__)
