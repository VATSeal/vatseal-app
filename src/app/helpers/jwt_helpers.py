""" Module avec des fonctions communes"""
import jwt
from jwt.exceptions import DecodeError


def decode_savee_jwt_token(savee_jwt_token: str, verify_signature = False) -> dict:
    """Décode un token JWT savee

    Args:
        savee_jwt_token (str): token jwt de savee
        verify_signature (bool, optional): vérifie la signature du token. Defaults to False.

    Returns:
        Any: Le token sous format de dict ou None si erreur de décodage
    """
    try:
        clear_jwt  = jwt.decode(savee_jwt_token, algorithms=['HS256'],
                    options={"verify_signature": verify_signature})
    except DecodeError:
        return None

    return clear_jwt

## For console output
print(" - Loaded module : "+__name__)
