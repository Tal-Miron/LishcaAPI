"""
Merged configuration module combining Flask settings with database and business logic.
All magic numbers and config numbers.
"""

import os
from typing import List
from dataclasses import dataclass
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class FlaskConfig:
    """Flask application configuration."""
    
    # Flask settings
    SECRET_KEY = os.getenv('SECRET_KEY', os.getenv('APP_SECRET', 'SECRET_KEY'))
    DEBUG = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
    TESTING = os.getenv('FLASK_TESTING', 'False').lower() == 'true'
    
    # Server settings
    HOST = os.getenv('FLASK_HOST', '0.0.0.0')
    PORT = int(os.getenv('FLASK_PORT', '5000'))
    
    # CORS settings
    CORS_ENABLED = os.getenv('CORS_ENABLED', 'True').lower() == 'true'
    CORS_ORIGINS = os.getenv('CORS_ORIGINS', '*')
    
    # JSON settings
    JSON_SORT_KEYS = False
    JSONIFY_PRETTYPRINT_REGULAR = True
    JSON_AS_ASCII = False  # Support for Hebrew characters
    
    # Request settings
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max request size


class DatabaseConfig:
    """Database connection and pool configuration."""
    
    # Connection Pool Settings
    MIN_CONNECTIONS = int(os.getenv('DB_MIN_CONNECTIONS', '1'))
    MAX_CONNECTIONS = int(os.getenv('DB_MAX_CONNECTIONS', '10'))
    
    # Database Connection Settings
    HOST = os.getenv('DB_HOST', 'localhost')
    DATABASE = os.getenv('DB_NAME', 'secret')
    USER = os.getenv('DB_USER', 'user')
    PASSWORD = os.getenv('DB_PASSWORD', 'password')
    PORT = int(os.getenv('DB_PORT', '0000'))
    
    # Connection timeout settings
    CONNECTION_TIMEOUT = int(os.getenv('DB_CONNECTION_TIMEOUT', '30'))
    COMMAND_TIMEOUT = int(os.getenv('DB_COMMAND_TIMEOUT', '30'))


class BusinessConfig:
    """Business logic configuration and constants."""
    
    # Default unit settings
    DEFAULT_MOTHER_UNIT_ID = 6
    MAIN_UNIT_ID = int(os.getenv('MAIN_UNIT_ID', '6'))
    
    # Email domain validation
    VALID_EMAIL_DOMAINS: List[str] = [
        'secret',
        'secret', 
        'secret'
    ]
        
    # Personal number extraction settings
    PN_PREFIX_MAPPING = {
        'c': '9',  # Civilian prefix gets 9 prefix
        's': '',   # Soldier prefix stays as is
        'm': ''    # Military prefix stays as is
    }
    
    # Personal number validation
    MIN_PN_LENGTH = 8
    PN_DIGIT_START = 1
    PN_DIGIT_END = 8
    
    # Phone number validation
    PHONE_NUMBER_LENGTH = int(os.getenv('PHONE_NUMBER_LENGTH', '9'))


class APIConfig:
    """API-specific configuration."""
    
    # Pagination settings
    DEFAULT_PAGE_SIZE = 50
    MAX_PAGE_SIZE = 500
    
    # Request validation
    MIN_ADDRESSES_REQUIRED = 1
    MAX_ADDRESSES_PER_REQUEST = int(os.getenv('MAX_ADDRESSES_PER_REQUEST', '1000'))
    
    # Rate limiting
    RATE_LIMIT_ENABLED = os.getenv('RATE_LIMIT_ENABLED', 'False').lower() == 'true'
    RATE_LIMIT_PER_MINUTE = int(os.getenv('RATE_LIMIT_PER_MINUTE', '60'))
    
    # Response settings
    INCLUDE_NULL_FIELDS = False
    DATETIME_FORMAT = '%Y-%m-%d %H:%M:%S'
    
    # API versioning
    API_VERSION = 'v1'
    API_PREFIX = f'/api/{API_VERSION}'


class HTTPStatusCodes:
    """HTTP status codes for consistency."""
    
    # Success codes
    HTTP_OK = 200
    HTTP_CREATED = 201
    HTTP_ACCEPTED = 202
    HTTP_NO_CONTENT = 204
    
    # Client error codes
    HTTP_BAD_REQUEST = 400
    HTTP_UNAUTHORIZED = 401
    HTTP_FORBIDDEN = 403
    HTTP_NOT_FOUND = 404
    HTTP_METHOD_NOT_ALLOWED = 405
    HTTP_UNPROCESSABLE_ENTITY = 422
    
    # Server error codes
    HTTP_INTERNAL_SERVER_ERROR = 500


class QueryConfig:
    """SQL query configuration and limits."""
    
    DEFAULT_QUERY_LIMIT = 1000
    SINGLE_RESULT_LIMIT = 1
    MAX_BATCH_SIZE = 100
    MAX_ADDRESS_BATCH = 50


class LoggingConfig:
    """Logging configuration."""
    
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    LOG_FILE = os.getenv('LOG_FILE', 'app.log')
    FLASK_LOG_FILE = os.getenv('FLASK_LOG_FILE', 'flask_access.log')


class ErrorMessages:
    """Standardized error messages."""
    
    CONNECTION_ERROR = "Failed to establish database connection"
    QUERY_EXECUTION_ERROR = "Failed to execute database query"
    TRANSACTION_ROLLBACK = "Transaction rolled back due to error"
    INVALID_EMAIL_FORMAT = "Invalid email address format"
    INVALID_PHONE_NUMBER = "Invalid phone number format"
    MISSING_REQUIRED_FIELD = "Required field is missing: {field}"
    INVALID_JSON = "Invalid JSON format in request body"
    CONTACT_NOT_FOUND = "Contact not found with given criteria"
    UNIT_NOT_FOUND = "Unit not found with ID: {unit_id}"
    DUPLICATE_ENTRY = "Entry already exists"
    UNAUTHORIZED = "Authentication required"
    FORBIDDEN = "Insufficient permissions"
    NOT_FOUND = "Resource not found"
    METHOD_NOT_ALLOWED = "HTTP method not allowed for this endpoint"
    INTERNAL_SERVER_ERROR = "Internal server error occurred"


# Legacy config object for backward compatibility
@dataclass
class AppConfig:
    """Legacy application configuration (backward compatible)."""
    
    MAIN_UNIT_ID: int = BusinessConfig.MAIN_UNIT_ID
    PHONE_NUMBER_LENGTH: int = BusinessConfig.PHONE_NUMBER_LENGTH
    MIN_ADDRESSES_REQUIRED: int = APIConfig.MIN_ADDRESSES_REQUIRED
    MAX_ADDRESSES_PER_REQUEST: int = APIConfig.MAX_ADDRESSES_PER_REQUEST
    HTTP_OK: int = HTTPStatusCodes.HTTP_OK
    HTTP_CREATED: int = HTTPStatusCodes.HTTP_CREATED
    HTTP_ACCEPTED: int = HTTPStatusCodes.HTTP_ACCEPTED
    HTTP_NO_CONTENT: int = HTTPStatusCodes.HTTP_NO_CONTENT
    HTTP_BAD_REQUEST: int = HTTPStatusCodes.HTTP_BAD_REQUEST
    HTTP_NOT_FOUND: int = HTTPStatusCodes.HTTP_NOT_FOUND
    HTTP_UNPROCESSABLE_ENTITY: int = HTTPStatusCodes.HTTP_UNPROCESSABLE_ENTITY


# Global configuration instance for backward compatibility
config = AppConfig()