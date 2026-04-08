"""apps/core/exceptions.py — centralised DRF exception handler."""

import logging

from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


class NodeNotFoundError(APIException):
    status_code = status.HTTP_404_NOT_FOUND
    default_code = "node_not_found"

    def __init__(self, name: str):
        super().__init__(detail=f"Node '{name}' not found.")


class DuplicateNodeError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "duplicate_node"

    def __init__(self, name: str):
        super().__init__(detail=f"Node '{name}' already exists.")


class EdgeNotFoundError(APIException):
    status_code = status.HTTP_404_NOT_FOUND
    default_code = "edge_not_found"

    def __init__(self, edge_id: int):
        super().__init__(detail=f"Edge with id={edge_id} not found.")


class DuplicateEdgeError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "duplicate_edge"

    def __init__(self, source: str, destination: str):
        super().__init__(detail=f"Edge from '{source}' to '{destination}' already exists.")


class NoPathExistsError(APIException):
    status_code = status.HTTP_404_NOT_FOUND
    default_code = "no_path"

    def __init__(self, source: str, destination: str):
        super().__init__(detail=f"No path exists between '{source}' and '{destination}'.")


class InvalidLatencyError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "invalid_latency"
    default_detail = "Latency must be a positive number greater than zero."


def custom_exception_handler(exc, context):
    """
    Wraps DRF's default exception handler to produce consistent error envelopes:

        { "error": "<human message>", "code": "<machine code>", "detail": {...} }
    """
    # Convert Django's Http404 / ValidationError to DRF equivalents
    if isinstance(exc, Http404):
        from rest_framework.exceptions import NotFound
        exc = NotFound()
    elif isinstance(exc, DjangoValidationError):
        from rest_framework.exceptions import ValidationError
        exc = ValidationError(detail=exc.message_dict if hasattr(exc, "message_dict") else exc.messages)

    response = exception_handler(exc, context)

    if response is not None:
        error_payload = {
            "error": _get_error_message(response.data),
            "code": getattr(exc, "default_code", "error"),
            "status_code": response.status_code,
        }
        if isinstance(response.data, dict) and len(response.data) > 1:
            error_payload["detail"] = response.data

        response.data = error_payload

    else:
        # Unhandled server errors — log and return 500
        logger.exception("Unhandled exception: %s", exc)
        response = Response(
            {"error": "An unexpected error occurred.", "code": "server_error", "status_code": 500},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return response


def _get_error_message(data) -> str:
    if isinstance(data, str):
        return data
    if isinstance(data, list) and data:
        return str(data[0])
    if isinstance(data, dict):
        for key in ("detail", "non_field_errors"):
            if key in data:
                val = data[key]
                return str(val[0]) if isinstance(val, list) else str(val)
        first_val = next(iter(data.values()), "")
        return str(first_val[0]) if isinstance(first_val, list) else str(first_val)
    return "An error occurred."
