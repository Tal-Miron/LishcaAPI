"""
Unit routes updated to use the service layer
"""

from flask import Blueprint, request
from typing import Any

from services.unit_service import UnitService, RankService, SapSymbolService
from models import Unit
from config import config
from utils.validation_utils import validate_numeric_id
from utils.response_helpers import (
    success_response, error_response, not_found_response, csv_response
)
from exceptions import (
    UnitNotFoundError, ValidationError, ContactSystemError
)
import logging

# Create blueprint
units_bp = Blueprint('units', __name__)

# Initialize services
unit_service = UnitService()
rank_service = RankService()
sap_service = SapSymbolService()

logger = logging.getLogger(__name__)


@units_bp.route("/get-main-unit")
def get_main_unit() -> tuple[Any, int]:
    """Get the main unit from configuration."""
    try:
        unit = unit_service.get_unit_details(config.MAIN_UNIT_ID)
        return success_response(unit.to_dict())
        
    except UnitNotFoundError as e:
        logger.warning(f"Main unit not found: {e}")
        return not_found_response("Main unit")
    except Exception as e:
        logger.error(f"Error retrieving main unit: {e}")
        return error_response(f"Error retrieving main unit: {str(e)}", config.HTTP_UNPROCESSABLE_ENTITY)


@units_bp.route("/unit", methods=['GET', 'DELETE'])
def unit() -> tuple[Any, int]:
    """Get or delete a specific unit."""
    # Validate unit ID
    unit_id = validate_numeric_id(request.args.get("id"))
    if unit_id is None:
        return error_response("Bad Request - unit id not numeric")
    
    try:
        if request.method == 'GET':
            return _get_unit(unit_id)
        elif request.method == 'DELETE':
            return _delete_unit(unit_id)
            
    except Exception as e:
        logger.error(f"Error processing unit request: {e}")
        return error_response(f"Error processing unit request: {str(e)}", config.HTTP_UNPROCESSABLE_ENTITY)
    
    return error_response("Unknown method")


def _get_unit(unit_id: int) -> tuple[Any, int]:
    """Get a unit by ID."""
    try:
        unit = unit_service.get_unit_details(unit_id)
        return success_response(unit.to_dict())
        
    except UnitNotFoundError as e:
        logger.warning(f"Unit not found: {e}")
        return not_found_response("Unit")
    except ContactSystemError as e:
        logger.error(f"System error getting unit: {e}")
        return error_response(str(e), config.HTTP_UNPROCESSABLE_ENTITY)


def _delete_unit(unit_id: int) -> tuple[Any, int]:
    """Delete a unit by ID."""
    try:
        success = unit_service.delete_unit(unit_id)
        
        if success:
            return success_response(f"Deleted unit {unit_id}")
        
        return error_response("Failed to delete unit", config.HTTP_UNPROCESSABLE_ENTITY)
        
    except UnitNotFoundError as e:
        logger.warning(f"Unit not found for deletion: {e}")
        return not_found_response("Unit")
    except ValidationError as e:
        logger.warning(f"Validation error deleting unit: {e}")
        return error_response(str(e), config.HTTP_BAD_REQUEST)
    except ContactSystemError as e:
        logger.error(f"System error deleting unit: {e}")
        return error_response(str(e), config.HTTP_UNPROCESSABLE_ENTITY)


@units_bp.route("/unitedit", methods=['POST', 'PUT'])
def unitedit() -> tuple[Any, int]:
    """Add or update a unit."""
    try:
        data = request.get_json()
        if not data:
            return error_response("No JSON data provided")
        
        # Validate required fields
        if not data.get('name') or not data.get('sapsymbol'):
            return error_response("Missing required fields: name and sapsymbol")
        
        unit_id = data.get('id')
        
        # Prepare unit data
        unit_data = {
            'name': data.get('name'),
            'sap_symbol': data.get('sapsymbol'),
            'mother_unit_id': data.get('motherunit')
        }
        
        # Add or update unit
        if unit_id is None:
            # Create new unit
            result_unit = unit_service.create_unit(unit_data)
        else:
            # Update existing unit
            unit_data['id'] = unit_id
            result_unit = unit_service.update_unit(unit_id, unit_data)
        
        return success_response(result_unit.to_dict())
        
    except ValidationError as e:
        logger.warning(f"Validation error saving unit: {e}")
        return error_response(str(e), config.HTTP_BAD_REQUEST)
    except UnitNotFoundError as e:
        logger.warning(f"Unit not found for update: {e}")
        return error_response(str(e), config.HTTP_NOT_FOUND)
    except ContactSystemError as e:
        logger.error(f"System error saving unit: {e}")
        return error_response(str(e), config.HTTP_UNPROCESSABLE_ENTITY)
    except Exception as e:
        logger.error(f"Unexpected error saving unit: {e}")
        return error_response(f"Error saving unit: {str(e)}", config.HTTP_UNPROCESSABLE_ENTITY)


@units_bp.route("/get-all-units")
def get_all_units() -> tuple[Any, int]:
    """Get all units as CSV."""
    try:
        csv_data = unit_service.export_units_csv()
        return csv_response(csv_data, "units.csv")
        
    except ContactSystemError as e:
        logger.error(f"System error retrieving units: {e}")
        return error_response(str(e), config.HTTP_NOT_FOUND)
    except Exception as e:
        logger.error(f"Unexpected error retrieving units: {e}")
        return error_response(f"Error retrieving units: {str(e)}", config.HTTP_UNPROCESSABLE_ENTITY)


@units_bp.route("/get-all-ranks")
def get_all_ranks() -> tuple[Any, int]:
    """Get all ranks as CSV."""
    try:
        csv_data = rank_service.export_ranks_csv()
        return csv_response(csv_data, "ranks.csv")
        
    except ContactSystemError as e:
        logger.error(f"System error retrieving ranks: {e}")
        return error_response(str(e), config.HTTP_NOT_FOUND)
    except Exception as e:
        logger.error(f"Unexpected error retrieving ranks: {e}")
        return error_response(f"Error retrieving ranks: {str(e)}", config.HTTP_UNPROCESSABLE_ENTITY)


@units_bp.route("/get-all-sap-symbols")
def get_all_sap_symbols() -> tuple[Any, int]:
    """Get all SAP symbols."""
    try:
        csv_data = sap_service.export_sap_symbols_csv()
        return success_response(csv_data)
        
    except ContactSystemError as e:
        logger.error(f"System error retrieving SAP symbols: {e}")
        return error_response(str(e), config.HTTP_NOT_FOUND)
    except Exception as e:
        logger.error(f"Unexpected error retrieving SAP symbols: {e}")
        return error_response(f"Error retrieving SAP symbols: {str(e)}", config.HTTP_UNPROCESSABLE_ENTITY)