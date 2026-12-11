from rest_framework import status
from rest_framework.response import Response


def success_response(message, data=None, status_code=status.HTTP_200_OK):
    body = {"success": True, "message": message}
    if data is not None:
        body["data"] = data
    return Response(body, status=status_code)


def error_body(message, errors=None):
    body = {"success": False, "message": message}
    if errors:
        body["errors"] = errors
    return body
