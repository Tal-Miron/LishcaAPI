"""
Data models for the contact management system.
Clean, typed data structures with validation and serialization methods.
"""

from typing import List, Optional, Dict, Any
from dataclasses import dataclass, field
import re
from config import BusinessConfig
from exceptions import ValidationError, InvalidEmailError, InvalidPhoneNumberError


@dataclass
class Unit:
    """Represents a military unit."""
    
    id: Optional[int] = None
    sap_symbol: Optional[str] = None
    name: Optional[str] = None
    mother_unit_id: int = BusinessConfig.DEFAULT_MOTHER_UNIT_ID
    
    def __post_init__(self):
        """Validate unit data after initialization."""
        if self.name and len(self.name.strip()) == 0:
            raise ValidationError("Unit name cannot be empty")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert unit to dictionary representation."""
        return {
            "id": self.id,
            "sap_symbol": self.sap_symbol,
            "name": self.name,
            "mother_unit_id": self.mother_unit_id
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Unit':
        """Create Unit instance from dictionary."""
        return cls(
            id=data.get('id'),
            sap_symbol=data.get('sap_symbol'),
            name=data.get('name'),
            mother_unit_id=data.get('mother_unit_id', BusinessConfig.DEFAULT_MOTHER_UNIT_ID)
        )


@dataclass
class Rank:
    """Represents a military rank."""
    
    id: int
    name: str
    
    def __post_init__(self):
        """Validate rank data after initialization."""
        if not self.name or len(self.name.strip()) == 0:
            raise ValidationError("Rank name cannot be empty")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert rank to dictionary representation."""
        return {
            "id": self.id,
            "name": self.name
        }


@dataclass
class Contact:
    """Represents a military contact with comprehensive validation."""
    
    full_name: Optional[str] = None
    phone_number: Optional[str] = None
    rank_code: Optional[int] = None
    unit_id: Optional[int] = None
    unit: Optional[Unit] = None
    job: Optional[str] = None
    id: Optional[int] = None
    is_commander: bool = False
    commander_ids: List[str] = field(default_factory=list)
    email_addresses: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        """Validate contact data after initialization."""
        self._validate_phone_number()
        self._validate_email_addresses()
        self._validate_names()
    
    def _validate_phone_number(self):
        """Validate phone number format."""
        if self.phone_number:
            # Remove common separators
            cleaned = re.sub(r'[-\s\(\)]', '', self.phone_number)
            if not cleaned.isdigit() or len(cleaned) < 7:
                raise InvalidPhoneNumberError(self.phone_number, "Must contain at least 7 digits")
    
    def _validate_email_addresses(self):
        """Validate all email addresses."""
        for email in self.email_addresses:
            self._validate_email(email)
    
    def _validate_email(self, email: str):
        """Validate individual email address."""
        if not email or '@' not in email:
            raise InvalidEmailError(email, "Missing @ symbol")
        
        domain = email.split('@')[1].lower()
        if domain not in [d.lower() for d in BusinessConfig.VALID_EMAIL_DOMAINS]:
            raise InvalidEmailError(email, f"Domain must be one of: {BusinessConfig.VALID_EMAIL_DOMAINS}")
    
    def _validate_names(self):
        """Validate name fields."""
        if self.full_name and len(self.full_name.strip()) == 0:
            raise ValidationError("Full name cannot be empty string")
    
    def add_email_address(self, email: str):
        """Add an email address with validation."""
        self._validate_email(email)
        if email not in self.email_addresses:
            self.email_addresses.append(email)
    
    def remove_email_address(self, email: str):
        """Remove an email address."""
        if email in self.email_addresses:
            self.email_addresses.remove(email)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert contact to dictionary representation."""
        result = {
            "id": self.id,
            "full_name": self.full_name,
            "phone_number": self.phone_number,
            "rank_code": self.rank_code,
            "unit_id": self.unit_id,
            "job": self.job,
            "is_commander": self.is_commander,
            "commander_ids": self.commander_ids,
            "email_addresses": self.email_addresses
        }
        
        if self.unit:
            result["unit"] = self.unit.to_dict()
        
        return result
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Contact':
        """Create Contact instance from dictionary."""
        unit = None
        if data.get('unit'):
            unit = Unit.from_dict(data['unit'])
        
        return cls(
            id=data.get('id'),
            full_name=data.get('full_name'),
            phone_number=data.get('phone_number'),
            rank_code=data.get('rank_code'),
            unit_id=data.get('unit_id'),
            unit=unit,
            job=data.get('job'),
            is_commander=data.get('is_commander', False),
            commander_ids=data.get('commander_ids', []),
            email_addresses=data.get('email_addresses', [])
        )
    
    @classmethod
    def list_to_dict(cls, contacts: List['Contact']) -> List[Dict[str, Any]]:
        """Convert list of contacts to list of dictionaries."""
        return [contact.to_dict() for contact in contacts]


@dataclass
class UserSettings:
    """Represents user-specific settings."""
    
    upn: str
    ignored_emails: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        """Validate user settings after initialization."""
        if not self.upn or '@' not in self.upn:
            raise ValidationError("UPN must be a valid email-like identifier")
    
    def add_ignored_email(self, email: str):
        """Add an email to the ignored list."""
        if email not in self.ignored_emails:
            self.ignored_emails.append(email)
    
    def remove_ignored_email(self, email: str):
        """Remove an email from the ignored list."""
        if email in self.ignored_emails:
            self.ignored_emails.remove(email)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert user settings to dictionary representation."""
        return {
            "upn": self.upn,
            "ignored_emails": self.ignored_emails
        }


@dataclass
class SapSymbol:
    """Represents a SAP symbol mapping."""
    
    id: str
    symbol: str
    allocation: str
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert SAP symbol to dictionary representation."""
        return {
            "id": self.id,
            "symbol": self.symbol,
            "allocation": self.allocation
        }


@dataclass
class GulContact:
    """Represents a contact from the GUL (Global User List) system."""
    
    personal_number: int
    first_name: str
    last_name: str
    phone_number: Optional[str] = None
    unit_name: Optional[str] = None
    job: Optional[str] = None
    role: Optional[str] = None
    rank_id: Optional[str] = None
    username: Optional[str] = None
    framework: Optional[str] = None  # misgeret
    
    @property
    def full_name(self) -> str:
        """Get the full name of the contact."""
        return f"{self.first_name} {self.last_name}".strip()
    
    @property
    def job_description(self) -> str:
        """Get formatted job description."""
        job_parts = []
        if self.job:
            job_parts.append(self.job)
        if self.role:
            job_parts.append(self.role)
        
        if not job_parts:
            return "נתון לא נמצא"  # "Data not found" in Hebrew
        
        return " - ".join(job_parts)
    
    def to_contact(self, email_address: Optional[str] = None) -> Contact:
        """Convert GUL contact to regular Contact object."""
        email_addresses = [email_address] if email_address else []
        
        return Contact(
            full_name=self.full_name,
            phone_number=self.phone_number,
            job=self.job_description,
            rank_code=int(self.rank_id) if self.rank_id and self.rank_id.isdigit() else None,
            email_addresses=email_addresses
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert GUL contact to dictionary representation."""
        return {
            "personal_number": self.personal_number,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "full_name": self.full_name,
            "phone_number": self.phone_number,
            "unit_name": self.unit_name,
            "job": self.job,
            "role": self.role,
            "job_description": self.job_description,
            "rank_id": self.rank_id,
            "username": self.username,
            "framework": self.framework
        }
