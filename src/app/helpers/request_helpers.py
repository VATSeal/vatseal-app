"""Module request Helpers"""

from flask import request

def get_request_api_key() -> str:
    """
    Retrieve the API key from the request context.

    This function accesses the Flask `g` object to obtain the API key associated with the current request.
    The API key is expected to be stored in the `g` object as `request_api_key`.

    Returns:
        str: The API key associated with the current request.

    Example:
        api_key = get_request_api_key()
        print(api_key)  # Output will be the API key string
    """
    return request.headers.get('X-API-Key')

def is_request_by_api_key() -> bool:
    """
    Check if the request is made using an API key.

    This function checks the request headers for the presence of an 'X-API-Key'.
    
    Returns:
        bool: True if the 'X-API-Key' is present in the request headers, False otherwise.
    """
    return 'X-API-Key' in request.headers

## For console output
print(" - Loaded module : "+__name__)
