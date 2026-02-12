"""
Contact routes updated to use the service layer
"""

from flask import Blueprint, request, session
from typing import Any

from services.contact_service import ContactService
from repositories.mail_repository import UserSettingsRepository
from models import Contact
from config import config
from utils.validation_utils import (
    validate_addresses_param, validate_phone_number, 
    validate_numeric_id, validate_contact_data
)
from utils.response_helpers import (
    success_response, error_response, not_found_response, 
    validation_error_response
)
from exceptions import (
    ContactSystemError, ValidationError, ContactNotFoundError,
    UnitNotFoundError, DatabaseError
)
import logging

# Create blueprint
contacts_bp = Blueprint('contacts', __name__)

# Initialize services
contact_service = ContactService()
user_settings_repo = UserSettingsRepository()

logger = logging.getLogger(__name__)


@contacts_bp.route("/add-ignored-address", methods=['POST', 'PUT'])
def add_ignored_address() -> tuple[str, int]:
    """Add an ignored address for a user."""
    try:
        upn = request.args.get("upn")
        address = request.args.get("address")
        
        if not upn or not address:
            return error_response("Bad Request - No addresses or upn")
        
        success = user_settings_repo.add_ignored_email(upn, address)
        if success:
            return success_response(status_code=config.HTTP_NO_CONTENT)
        
        return error_response("Error saving Ignored Address", config.HTTP_NOT_FOUND)
        
    except Exception as e:
        logger.error(f"Error adding ignored address: {e}")
        return error_response(f"Error adding ignored address: {str(e)}", config.HTTP_UNPROCESSABLE_ENTITY)


@contacts_bp.route("/get-gul-contacts-from-addresses")
def get_gul_contacts_from_addresses() -> tuple[Any, int]:
    """Get GUL contacts from addresses."""
    try:
        upn = request.args.get("upn")
        addresses_param = request.args.get("addresses")
        
        if not upn:
            return error_response("Bad Request - No upn provided")
        
        addresses = validate_addresses_param(addresses_param)
        if addresses is None:
            return error_response(f"Bad Request - Invalid addresses (need at least {config.MIN_ADDRESSES_REQUIRED})")
        
        # Search using the contact service with user filtering
        addresses_set = set(addresses)
        results = contact_service.search_contacts_by_emails(addresses_set, upn)
        
        # Get only unsaved addresses from GUL
        gul_contacts = results.get('gul', [])
        
        if len(gul_contacts) == 0:
            return success_response(status_code=config.HTTP_NO_CONTENT)
        
        return success_response({"contacts": Contact.list_to_dict(gul_contacts)})
        
    except ContactSystemError as e:
        logger.error(f"Contact system error: {e}")
        return error_response(str(e), config.HTTP_UNPROCESSABLE_ENTITY)
    except Exception as e:
        logger.error(f"Unexpected error retrieving GUL contacts: {e}")
        return error_response(f"Error retrieving GUL contacts: {str(e)}", config.HTTP_UNPROCESSABLE_ENTITY)


@contacts_bp.route("/get-saved-contacts-from-addresses")
def get_saved_contacts_from_addresses() -> tuple[Any, int]:
    """Get saved contacts from addresses."""
    try:
        upn = request.args.get("upn")
        addresses_param = request.args.get("addresses")
        
        if not upn:
            return error_response("Bad Request - No upn provided")
        
        addresses = validate_addresses_param(addresses_param)
        if addresses is None:
            return error_response(f"Bad Request - Invalid addresses (need at least {config.MIN_ADDRESSES_REQUIRED})")
        
        # Search using the contact service with user filtering
        addresses_set = set(addresses)
        results = contact_service.search_contacts_by_emails(addresses_set, upn)
        
        # Get only saved contacts
        saved_contacts = results.get('saved', [])
        
        if len(saved_contacts) == 0:
            return success_response("No saved contacts found", config.HTTP_NO_CONTENT)
        
        return success_response({"contacts": Contact.list_to_dict(saved_contacts)})
        
    except ContactSystemError as e:
        logger.error(f"Contact system error: {e}")
        return error_response(str(e), config.HTTP_UNPROCESSABLE_ENTITY)
    except Exception as e:
        logger.error(f"Unexpected error retrieving saved contacts: {e}")
        return error_response(f"Error retrieving saved contacts: {str(e)}", config.HTTP_UNPROCESSABLE_ENTITY)


@contacts_bp.route("/get-saved-contacts-from-phonenum")
def get_saved_contacts_from_phone_num() -> tuple[Any, int]:
    """Get saved contacts by phone number."""
    try:
        phone_num = validate_phone_number(request.args.get("phonenum"))
        if phone_num is None:
            return error_response(f"Bad Request - Phone number must be {config.PHONE_NUMBER_LENGTH} digits")
        
        contacts = contact_service.search_contacts_by_phone([phone_num])
        
        if not contacts:
            return success_response({"contacts": []})
        
        return success_response({"contacts": Contact.list_to_dict(contacts)})
        
    except ContactSystemError as e:
        logger.error(f"Contact system error: {e}")
        return error_response(str(e), config.HTTP_UNPROCESSABLE_ENTITY)
    except Exception as e:
        logger.error(f"Unexpected error retrieving contacts by phone: {e}")
        return error_response(f"Error retrieving contacts by phone: {str(e)}", config.HTTP_UNPROCESSABLE_ENTITY)


@contacts_bp.route("/get-saved-contacts-from-fullname")
def get_saved_contacts_from_full_name() -> tuple[Any, int]:
    """Get saved contacts by full name."""
    try:
        full_name = request.args.get("fullname")
        if not full_name:
            return error_response("Bad Request - No Name")
        
        contacts = contact_service.search_contacts_by_names([full_name])
        
        if not contacts:
            return success_response({"contacts": []})
        
        return success_response({"contacts": Contact.list_to_dict(contacts)})
        
    except ContactSystemError as e:
        logger.error(f"Contact system error: {e}")
        return error_response(str(e), config.HTTP_UNPROCESSABLE_ENTITY)
    except Exception as e:
        logger.error(f"Unexpected error retrieving contacts by name: {e}")
        return error_response(f"Error retrieving contacts by name: {str(e)}", config.HTTP_UNPROCESSABLE_ENTITY)


@contacts_bp.route("/get-saved-contacts-from-unitid")
def get_saved_contacts_from_unit_id() -> tuple[Any, int]:
    """Get saved contacts by unit ID."""
    try:
        unit_id = validate_numeric_id(request.args.get("unitid"))
        if unit_id is None:
            return error_response("Bad Request - Unit ID must be numeric")
        
        contacts = contact_service.get_unit_contacts(unit_id)
        
        if not contacts:
            return success_response({"contacts": []})
        
        return success_response({"contacts": Contact.list_to_dict(contacts)})
        
    except UnitNotFoundError as e:
        logger.warning(f"Unit not found: {e}")
        return error_response(str(e), config.HTTP_NOT_FOUND)
    except ContactSystemError as e:
        logger.error(f"Contact system error: {e}")
        return error_response(str(e), config.HTTP_UNPROCESSABLE_ENTITY)
    except Exception as e:
        logger.error(f"Unexpected error retrieving contacts by unit: {e}")
        return error_response(f"Error retrieving contacts by unit: {str(e)}", config.HTTP_UNPROCESSABLE_ENTITY)


@contacts_bp.route("/contact", methods=['POST', 'PUT', 'DELETE'])
def manage_contact() -> tuple[Any, int]:
    """Add, update, or delete a contact."""
    try:
        if request.method == 'DELETE':
            return _delete_contact()
        
        # POST and PUT both need JSON data
        data = request.get_json()
        if not data:
            return error_response("No JSON data provided")
        
        if request.method == 'POST':
            return _add_contact(data)
        elif request.method == 'PUT':
            return _update_contact(data)
            
    except Exception as e:
        logger.error(f"Unexpected error managing contact: {e}")
        return error_response(f"Error managing contact: {str(e)}", config.HTTP_UNPROCESSABLE_ENTITY)
    
    return error_response("Unknown Method")


def _add_contact(data: dict[str, Any]) -> tuple[Any, int]:
    """Add a new contact."""
    try:
        validation = validate_contact_data(data)
        if not validation['is_valid']:
            return validation_error_response(validation['errors'])
        
        validated_data = validation['data']
        
        # Prepare contact data for service
        contact_data = {
            'rank_code': validated_data['rankcode'],
            'phone_number': validated_data['phonenum'],
            'full_name': validated_data['fullname'],
            'is_commander': validated_data['pakid'],
            'unit_id': validated_data['unitid'],
            'email_addresses': [validated_data['address']] if validated_data.get('address') else []
        }
        
        contact = contact_service.create_contact(contact_data)
        
        return success_response(str(contact.id))
        
    except ValidationError as e:
        logger.warning(f"Validation error adding contact: {e}")
        return error_response(str(e), config.HTTP_BAD_REQUEST)
    except UnitNotFoundError as e:
        logger.warning(f"Unit not found when adding contact: {e}")
        return error_response(str(e), config.HTTP_NOT_FOUND)
    except ContactSystemError as e:
        logger.error(f"System error adding contact: {e}")
        return error_response(str(e), config.HTTP_UNPROCESSABLE_ENTITY)


def _update_contact(data: dict[str, Any]) -> tuple[Any, int]:
    """Update an existing contact."""
    try:
        if 'id' not in data:
            return error_response("Contact ID required for update")
        
        validation = validate_contact_data(data)
        if not validation['is_valid']:
            return validation_error_response(validation['errors'])
        
        validated_data = validation['data']
        contact_id = validated_data['id']
        
        # Prepare update data
        update_data = {
            'rank_code': validated_data['rankcode'],
            'phone_number': validated_data['phonenum'],
            'full_name': validated_data['fullname'],
            'is_commander': validated_data['pakid'],
            'unit_id': validated_data['unitid']
        }
        
        contact = contact_service.update_contact(contact_id, update_data)
        
        return success_response(str(contact.id))
        
    except ValidationError as e:
        logger.warning(f"Validation error updating contact: {e}")
        return error_response(str(e), config.HTTP_BAD_REQUEST)
    except ContactNotFoundError as e:
        logger.warning(f"Contact not found for update: {e}")
        return error_response(str(e), config.HTTP_NOT_FOUND)
    except UnitNotFoundError as e:
        logger.warning(f"Unit not found when updating contact: {e}")
        return error_response(str(e), config.HTTP_NOT_FOUND)
    except ContactSystemError as e:
        logger.error(f"System error updating contact: {e}")
        return error_response(str(e), config.HTTP_UNPROCESSABLE_ENTITY)


def _delete_contact() -> tuple[Any, int]:
    """Delete a contact."""
    try:
        contact_id = validate_numeric_id(request.args.get("id"))
        if contact_id is None:
            return error_response("Bad Request - Invalid contact ID")
        
        success = contact_service.delete_contact(contact_id)
        
        if success:
            return success_response("Contact deleted successfully")
        
        return error_response("Failed to delete contact", config.HTTP_UNPROCESSABLE_ENTITY)
        
    except ContactNotFoundError as e:
        logger.warning(f"Contact not found for deletion: {e}")
        return error_response(str(e), config.HTTP_NOT_FOUND)
    except ContactSystemError as e:
        logger.error(f"System error deleting contact: {e}")
        return error_response(str(e), config.HTTP_UNPROCESSABLE_ENTITY)


@contacts_bp.route("/pakud", methods=['POST', 'DELETE'])
def manage_pakid() -> tuple[Any, int]:
    """Add or delete a commander relationship."""
    try:
        contact_id = validate_numeric_id(request.args.get("contactid"))
        pakod_id = validate_numeric_id(request.args.get("pakodid"))
        
        if contact_id is None or pakod_id is None:
            return error_response("Bad Request - Contact ID and Pakod ID must be numeric")
        
        action = 'add' if request.method == 'POST' else 'remove'
        
        success = contact_service.manage_commander_relationship(
            subordinate_id=contact_id,
            commander_id=pakod_id,
            action=action
        )
        
        if success:
            return success_response(status_code=config.HTTP_ACCEPTED)
        
        return error_response(f"No success in {action}ing Pakid", config.HTTP_UNPROCESSABLE_ENTITY)
        
    except ValidationError as e:
        logger.warning(f"Validation error managing pakid: {e}")
        return error_response(str(e), config.HTTP_BAD_REQUEST)
    except ContactNotFoundError as e:
        logger.warning(f"Contact not found when managing pakid: {e}")
        return error_response(str(e), config.HTTP_NOT_FOUND)
    except ContactSystemError as e:
        logger.error(f"System error managing pakid: {e}")
        return error_response(str(e), config.HTTP_UNPROCESSABLE_ENTITY)