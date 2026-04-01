"""Helpers JSON"""

def forge_action_dict(http_verb : str, http_url : str) -> dict:
    """
    Creates a dictionary representing an action with an HTTP verb and URL.

    Args:
        http_verb (str): The HTTP verb for the action (e.g., GET, POST).
        http_url (str): The URL associated with the action.

    Returns:
        dict: A dictionary containing the HTTP verb and URL, with keys 'action_http_verb' and 'action_http_url'.
    """
    return {
        "action_http_verb" : http_verb,
        "action_http_url" : http_url
    }

def forge_standard_api_response(message, http_redirect_url, is_request_by_api_key : bool = False) -> dict:
    """
    Constructs a standard API response dictionary.

    This function creates a dictionary that represents a standard API response,
    containing a message and an HTTP redirect URL.

    Args:
        message (str): The message to be included in the response.
        http_redirect_url (str): The URL to which the client should be redirected.

    Returns:
        dict: A dictionary with keys 'message' and 'http_redirect_url', containing
              the provided message and redirect URL respectively.
    """
    response = {
        "message" : message
    }
    if not is_request_by_api_key:
        response.update({
            "http_redirect_url" : http_redirect_url
        })
    return response

## For console output
print(" - Loaded module : "+__name__)
