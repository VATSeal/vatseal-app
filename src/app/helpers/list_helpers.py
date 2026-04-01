"""Helpers for lists"""
from typing import List


def join_dict_property(items: List[dict], dict_property_name: (str | int), separator: str =", ") -> str:
    """Joins a list of dicts by fetching a property to join with a defined separator

    Args:
        items (List[dict]): List of elements of type dict
        dict_property_name (str | int): Property or index if it is an array
        separator (str, optional): Separator. Defaults to ", ".

    Returns:
        str: Formatted string
    """
    if not isinstance(items, list):
        return ""

    if len(items) == 0:
        return ""

    formatted_data = separator.join([item[dict_property_name] for item in items])
    return formatted_data

def join_string_list(items: List[str], separator: str =", ") -> str:
    """Joins list values

    Args:
        items (List[str]): List of elements of type str
        separator (str, optional): Separator. Defaults to ", ".
        
    Returns:
        str: Formatted string
    """
    if not isinstance(items, list):
        return ""
    if len(items) == 0:
        return ""

    formatted_data = separator.join(items)
    return formatted_data

def is_list_of_dicts(obj) -> bool:
    """Checks if an object is a list of dicts
    """
    return isinstance(obj, list) and all(isinstance(item, dict) for item in obj)

def delete_item_properties(dict_or_list : (dict|list[dict]), properties_to_delete : list[str]) ->  (dict|list[dict]):
    """Removes properties from a list of dicts or a dict

    Args:
        dict_or_list (dict|list[dict]): Dict or list of dicts

    Returns:
        _type_: The input object without the removed properties
    """
    if isinstance(dict_or_list, dict):
        for prop in properties_to_delete:
            dict_or_list.pop(prop, None)

    elif is_list_of_dicts(dict_or_list):
        for dict_to_modif in dict_or_list:
            for prop in properties_to_delete:
                dict_to_modif.pop(prop, None)
    return dict_or_list

def delete_dict_item_from_list_by_property_value(dict_list : list[dict], properties_to_search : list[dict]) -> list[dict]:
    """Removes dicts from a list of dicts based on the presence of at least one specific property/value pair

    Args:
        dict_list (list[dict]): List to clean
        properties_to_search (list[dict]): List of dicts in the format 
        [{"property_name" :"property_to_find",
         "property_value" : "corresponding_value_to_match" }]

    Returns:
        list[dict]: the cleaned dict_list
    """
    for item in dict_list[:]:
        for prop_search in properties_to_search:
            property_name = prop_search.get("property_name")
            property_value = prop_search.get("property_value")

            if property_name in item and item[property_name] == property_value:
                dict_list.remove(item)
    return dict_list

def get_item_property_value_from_dict_list(dict_list : list[dict], property_search_criteria_name : str, property_search_criteria_filter_value : str, property_return_name : str, value_if_not_found : str = None) :
    """Returns the value of a property from a dict in a list of dicts

    Args:
        dict_list (list[dict]): list of dicts
        property_search_criteria_name (str): Name of the property to base the search on
        property_search_criteria_filter_value (str): Value of the property to base the search on
        property_return_name (str): Property of the item to return

    Returns:
        _type_: _description_
    """
    if dict_list and isinstance(dict_list, list):
        for item in dict_list:
            if property_search_criteria_name in item and property_return_name in item:
                property_search_criteria_value = item.get(property_search_criteria_name)
                if property_search_criteria_value == property_search_criteria_filter_value:
                    return item.get(property_return_name)

    return value_if_not_found if value_if_not_found is not None else f"PROPERTY {property_search_criteria_name} NOT FOUND"
## For console output
print(" - Loaded module : "+__name__)
