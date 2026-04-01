""" Custom Exceptions """
class TooManyHTTPRequestsError(Exception):
    """Handle 429 errors """

class ResourceNotFoundError(Exception):
    """Handle notFound errors"""
class BusinessError(Exception):
    """Handle business errors """
class NotFoundError(Exception):
    """Handle business errors """
class ExternalAPIError(Exception):
    """Handle external API errors """

print(" - Loaded module : "+__name__)
