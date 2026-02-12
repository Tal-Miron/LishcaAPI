"""
Attendees routes updated to use the service layer
"""

from flask import Blueprint, request
from typing import Any
from collections import defaultdict

from services.contact_service import ContactService
from config import config
from utils.validation_utils import validate_addresses_param
from utils.response_helpers import success_response, error_response
from exceptions import ContactSystemError
import logging

# Create blueprint
attendees_bp = Blueprint('attendees', __name__)

# Initialize service
contact_service = ContactService()

logger = logging.getLogger(__name__)


@attendees_bp.route("/attendees-list-from-addresses")
def get_attendees_list_from_addresses() -> tuple[Any, int]:
    """Generate attendees list formatted by unit from email addresses."""
    try:
        addresses_param = request.args.get("addresses")
        addresses = validate_addresses_param(addresses_param)
        
        if addresses is None:
            return error_response(f"Bad Request - Invalid addresses (need at least {config.MIN_ADDRESSES_REQUIRED})")
        
        addresses_set = set(addresses)
        attendees = contact_service.get_meeting_attendee_summary(addresses_set)
        
        if attendees is None:
            return error_response("Error: Did Not Find Addresses", config.HTTP_UNPROCESSABLE_ENTITY)
        
        if not attendees:
            return success_response("No Data For Addresses Given", config.HTTP_ACCEPTED)
        
        # Group contacts by unit
        unit_dict = defaultdict(list)
        for attendee in attendees:
            contact_name = attendee['contact_name']
            unit_id = attendee['unit_id']
            unit_name = attendee['unit_name']
            unit_dict[(unit_name, unit_id)].append(contact_name)
        
        # Format output
        output = []
        for (unit_name, unit_id), contact_names in unit_dict.items():
            if output:  # Add empty line between units
                output.append("")
            output.append(f"{unit_name}//{str(unit_id)}")
            output.extend(contact_names)
        
        result_string = "\n".join(output)
        return success_response(result_string)
        
    except ContactSystemError as e:
        logger.error(f"System error generating attendees list: {e}")
        return error_response(str(e), config.HTTP_UNPROCESSABLE_ENTITY)
    except Exception as e:
        logger.error(f"Unexpected error generating attendees list: {e}")
        return error_response(f"Error generating attendees list: {str(e)}", config.HTTP_UNPROCESSABLE_ENTITY)