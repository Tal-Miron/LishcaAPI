"""
 Validation utils combining Flask validators
"""

from typing import Any, List, Optional
import re
from config import config, BusinessConfig


def validate_numeric_id(id_value: Any) -> Optional[int]:
    """Validate that a value is a numeric ID."""
    if not id_value or not str(id_value).isdigit():
        return None
    return int(id_value)


def validate_addresses_param(addresses_param: Optional[str]) -> Optional[List[str]]:
    """Validate and parse addresses parameter from request."""
    if not addresses_param:
        return None
    
    addresses = [addr.strip() for addr in addresses_param.split(",") if addr.strip()]
    
    if len(addresses) < config.MIN_ADDRESSES_REQUIRED:
        return None
    
    if len(addresses) > config.MAX_ADDRESSES_PER_REQUEST:
        return None
        
    return addresses


def validate_phone_number(phone_num: Optional[str]) -> Optional[str]:
    """Validate phone number format."""
    if not phone_num:
        return None
    
    phone_num = phone_num.strip()
    if len(phone_num) != config.PHONE_NUMBER_LENGTH:
        return None
        
    return phone_num


def validate_required_fields(**kwargs: Any) -> List[str]:
    """Return list of missing required fields."""
    missing = []
    for field_name, field_value in kwargs.items():
        if field_value is None or field_value == "":
            missing.append(field_name)
    return missing


def validate_contact_data(data: dict[str, Any]) -> dict[str, Any]:
    """Validate contact data and return validation results."""
    errors = []
    validated_data = {}
    
    # Required fields
    required_fields = ['rankcode', 'phonenum', 'fullname', 'unitid']
    for field in required_fields:
        if field not in data or data[field] is None:
            errors.append(f"Missing required field: {field}")
            continue
        validated_data[field] = data[field]
    
    # Type validation
    try:
        if 'rankcode' in validated_data:
            validated_data['rankcode'] = int(validated_data['rankcode'])
    except (ValueError, TypeError):
        errors.append("rankcode must be a valid integer")
    
    try:
        if 'unitid' in validated_data:
            validated_data['unitid'] = int(validated_data['unitid'])
    except (ValueError, TypeError):
        errors.append("unitid must be a valid integer")
    
    # Phone number validation
    if 'phonenum' in validated_data:
        phone = validate_phone_number(validated_data['phonenum'])
        if phone is None:
            errors.append(f"Phone number must be {config.PHONE_NUMBER_LENGTH} digits")
        else:
            validated_data['phonenum'] = phone
    
    # Optional fields
    validated_data['pakid'] = bool(data.get('pakid', False))
    validated_data['address'] = data.get('address')
    validated_data['id'] = data.get('id')
    
    return {
        'errors': errors,
        'data': validated_data,
        'is_valid': len(errors) == 0
    }


# Additional validation utilities from refactored code

class ValidationUtils:
    """Additional validation utility functions."""
    
    @staticmethod
    def validate_phone_number_format(phone_number: str) -> bool:
        """Validate phone number format (more comprehensive)."""
        if not phone_number:
            return False
        
        # Remove common separators and spaces
        cleaned = re.sub(r'[-\s\(\)\+]', '', phone_number)
        
        # Check if contains only digits and has reasonable length
        if not cleaned.isdigit():
            return False
        
        # Israeli phone numbers are typically 9-10 digits
        return 7 <= len(cleaned) <= 15
    
    @staticmethod
    def validate_required_fields_dict(data: dict, required_fields: List[str]) -> List[str]:
        """Validate that required fields are present and not empty."""
        missing_fields = []
        
        for field in required_fields:
            if field not in data or not data[field] or str(data[field]).strip() == '':
                missing_fields.append(field)
        
        return missing_fields
    
    @staticmethod
    def sanitize_string(value: str, max_length: Optional[int] = None) -> str:
        """Sanitize string input by stripping whitespace and limiting length."""
        if not value:
            return ""
        
        sanitized = value.strip()
        
        if max_length and len(sanitized) > max_length:
            sanitized = sanitized[:max_length].strip()
        
        return sanitized
    
    @staticmethod
    def validate_email_domain(email_address: str) -> bool:
        """Validate that email address has an approved domain."""
        if not email_address or '@' not in email_address:
            return False
        
        domain = email_address.split('@')[1].lower()
        return domain in [d.lower() for d in BusinessConfig.VALID_EMAIL_DOMAINS]