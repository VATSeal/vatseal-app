"""Session Helpers Module"""
from flask import session

def create_user_session(user_dict : dict) -> None:
    """
    Create a user session.

    This function initializes a user session with the provided user dictionary.
    
    Args:
        user_dict (dict): A dictionary containing user information. Expected keys are:
            - id (int): The user's ID.
            - email (str): The user's email address.
            - firstname (str): The user's first name.
            - lastname (str): The user's last name.
            - roles (list[str]): A list of roles assigned to the user.
    """
    session['user'] = {
        "id" : user_dict.get("id"),
        "email" : user_dict.get("email"),
        "firstname" : user_dict.get("firstname"),
        "lastname" : user_dict.get("lastname"),
        "api_key" : user_dict.get("api_key"),
        "api_key_expiration_date" : user_dict.get("api_key_expiration_date"),
        "roles" : user_dict.get("roles")
    }
    session.permanent = True

def clear_user_session() -> None:
    """
    Clear the user session.

    This function removes all data from the current user session.
    """
    session.clear()

def get_current_user_id() -> int:
    """
    Get the current user ID from the session.

    This function retrieves the user ID of the currently logged-in user from the session.

    Returns:
        int: The ID of the current user.

    Raises:
        KeyError: If the user ID is not found in the session.
    """
    return session.get("user")["id"]

def get_current_user_display_name() -> int:
    """
    Get the current user's display name from the session.

    This function constructs and retrieves the display name of the currently logged-in user
    from the session. The display name is composed of the user's last name followed by their
    first name.

    Returns:
        str: The display name of the current user.

    Raises:
        KeyError: If the user's first name or last name is not found in the session.
    """

    display_name = session.get("user")["lastname"] + " " + session.get("user")["firstname"]
    return display_name

def get_current_user_api_key_expiration_date() -> int:
    """
    Get the current user's API key expiration date from the session.

    This function retrieves the API key expiration date of the currently logged-in user from the session.

    Returns:
        int: The expiration date of the current user's API key.

    Raises:
        KeyError: If the API key expiration date is not found in the session.
    """
    return session.get("user")["api_key_expiration_date"]

## For console output
print(" - Loaded module : "+__name__)
