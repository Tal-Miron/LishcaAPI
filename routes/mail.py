"""
Mail routes updated to use the repository layer.
"""

from flask import Blueprint, request
from typing import Any

from repositories.mail_repository import MailRepository
from utils.validation_utils import validate_numeric_id
from config import config
from utils.response_helpers import success_response, error_response
from exceptions import QueryError, ValidationError
import logging

# Create blueprint
mail_bp = Blueprint('mail', __name__)

# Initialize repository
mail_repo = MailRepository()

logger = logging.getLogger(__name__)


@mail_bp.route("/mail", methods=['POST', 'DELETE'])
def manage_mail() -> tuple[Any, int]:
    """Add or delete mail association between address and contact."""
    try:
        address = request.args.get("address")
        contact_id = validate_numeric_id(request.args.get("contactid"))
        
        if not address or contact_id is None:
            return error_response("Bad Request - Address and numeric contact ID required")
        
        if request.method == 'POST':
            result = mail_repo.add_email_address(address, contact_id)
            action = "adding"
        elif request.method == 'DELETE':
            result = mail_repo.remove_email_address(address, contact_id)
            action = "removing"
        else:
            return error_response("Unknown Method")
        
        if result:
            return success_response(status_code=config.HTTP_NO_CONTENT)
        
        return error_response(f"Error {action} mail", config.HTTP_NOT_FOUND)
        
    except ValidationError as e:
        logger.warning(f"Validation error managing mail: {e}")
        return error_response(str(e), config.HTTP_BAD_REQUEST)
    except QueryError as e:
        logger.error(f"Database error managing mail: {e}")
        return error_response(str(e), config.HTTP_UNPROCESSABLE_ENTITY)
    except Exception as e:
        logger.error(f"Unexpected error managing mail: {e}")
        return error_response(f"Error managing mail: {str(e)}", config.HTTP_UNPROCESSABLE_ENTITY)