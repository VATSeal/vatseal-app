"""Codes HTTP"""
class HttpVerb:
    """
    This class defines standard HTTP verbs used in HTTP requests.

    Attributes:
        GET (str): The GET method requests a representation of the specified resource. Requests using GET should only retrieve data.
        POST (str): The POST method submits an entity to the specified resource, often causing a change in state or side effects on the server.
        PATCH (str): The PATCH method applies partial modifications to a resource.
        DELETE (str): The DELETE method deletes the specified resource.
        PUT (str): The PUT method replaces all current representations of the target resource with the request payload.
        HEAD (str): The HEAD method asks for a response identical to a GET request, but without the response body.
        OPTIONS (str): The OPTIONS method is used to describe the communication options for the target resource.
        TRACE (str): The TRACE method performs a message loop-back test along the path to the target resource.
        CONNECT (str): The CONNECT method establishes a tunnel to the server identified by the target resource.
    """
    GET = "GET"
    POST = "POST"
    PATCH = "PATCH"
    DELETE = "DELETE"
    PUT = "PUT"
    HEAD = "HEAD"
    OPTIONS = "OPTIONS"
    TRACE = "TRACE"
    CONNECT = "CONNECT"

### For console output
print(" - Loaded module : "+__name__)
