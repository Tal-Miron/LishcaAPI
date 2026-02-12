"""
Enhanced response helpers with exception handling support.
"""

import json
from typing import Any
from flask import Response
from config import config


def jsonify(data: Any) -> Response:
    """Create a JSON response with proper UTF-8 encoding."""
    return Response(
        json.dumps(data, ensure_ascii=False),
        content_type="application/json;charset=utf-8"
    )


def success_response(data: Any = None, status_code: int = config.HTTP_OK) -> tuple[Response, int] | tuple[str, int]:
    """Create a successful response."""
    if data is None:
        return "Success", status_code
    
    if isinstance(data, (dict, list)):
        return jsonify(data), status_code
    
    return str(data), status_code


def error_response(message: str, status_code: int = config.HTTP_BAD_REQUEST) -> tuple[str, int]:
    """Create an error response."""
    return message, status_code


def validation_error_response(errors: list[str]) -> tuple[str, int]:
    """Create a validation error response."""
    error_message = "Validation errors: " + "; ".join(errors)
    return error_response(error_message, config.HTTP_BAD_REQUEST)


def csv_response(csv_data: str, filename: str = "data.csv") -> tuple[Response, int]:
    """Create a CSV response."""
    response = Response(
        csv_data, 
        content_type="text/csv; charset=utf-8"
    )
    response.headers["Content-Disposition"] = f"attachment; filename={filename}"
    return response, config.HTTP_OK


def not_found_response(resource: str = "Resource") -> tuple[str, int]:
    """Create a not found response."""
    return f"{resource} Not Found", config.HTTP_NOT_FOUND


def exception_response(exception: Exception) -> tuple[Any, int]:
    """
    Convert exceptions to appropriate HTTP responses.
    Maps custom exceptions to HTTP status codes.
    """
    from exceptions import (
        ValidationError, ContactNotFoundError, UnitNotFoundError,
        DatabaseError, QueryError, ContactSystemError
    )
    
    # Map exception types to status codes and messages
    if isinstance(exception, ValidationError):
        return error_response(str(exception), config.HTTP_BAD_REQUEST)
    
    elif isinstance(exception, ContactNotFoundError):
        return error_response(str(exception), config.HTTP_NOT_FOUND)
    
    elif isinstance(exception, UnitNotFoundError):
        return error_response(str(exception), config.HTTP_NOT_FOUND)
    
    elif isinstance(exception, (QueryError, DatabaseError)):
        return error_response(str(exception), config.HTTP_UNPROCESSABLE_ENTITY)
    
    elif isinstance(exception, ContactSystemError):
        return error_response(str(exception), config.HTTP_INTERNAL_SERVER_ERROR)
    
    else:
        # Generic error for unknown exceptions
        return error_response("Internal server error", config.HTTP_INTERNAL_SERVER_ERROR)


def paginated_response(items: list, page: int, per_page: int, total: int) -> tuple[Response, int]:
    """
    Create a paginated response with metadata.
    
    Args:
        items: List of items for current page
        page: Current page number
        per_page: Items per page
        total: Total number of items
    
    Returns:
        Tuple of (Response, status_code)
    """
    response_data = {
        "success": True,
        "data": items,
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "pages": (total + per_page - 1) // per_page
        }
    }
    return jsonify(response_data), config.HTTP_OK