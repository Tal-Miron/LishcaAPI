"""
Contact service - Business logic layer for contact management.
Orchestrates repository operations and implements business rules.
"""

from typing import List, Set, Optional, Dict, Any
import logging
from contact_repository import ContactRepository
from unit_repository import UnitRepository, RankRepository, SapSymbolRepository
from mail_repository import MailRepository, UserSettingsRepository
from models import Contact, Unit, UserSettings
from exceptions import ContactNotFoundError, ValidationError, UnitNotFoundError
from utils import EmailUtils, ValidationUtils, CollectionUtils, DataTransformUtils

logger = logging.getLogger(__name__)


class ContactService:
    """Service layer for contact management operations."""
    
    def __init__(self):
        self.contact_repo = ContactRepository()
        self.unit_repo = UnitRepository()
        self.rank_repo = RankRepository()
        self.mail_repo = MailRepository()
        self.user_settings_repo = UserSettingsRepository()
    
    def search_contacts_by_emails(self, email_addresses: Set[str], upn: Optional[str] = None) -> Dict[str, List[Contact]]:
        """
        Search for contacts by email addresses, combining saved contacts and GUL data.
        
        Args:
            email_addresses: Set of email addresses to search for
            upn: User private number for filtering ignored addresses
            
        Returns:
            Dictionary with saved and gul contact lists
        """
        if not email_addresses:
            return {'saved': [], 'gul': []}
        
        # Filter out ignored addresses for the user
        if upn:
            email_addresses = self.user_settings_repo.filter_ignored_addresses(upn, email_addresses)
        
        # Normalize email addresses
        normalized_addresses = {EmailUtils.normalize_email(addr) for addr in email_addresses}
        
        # Get saved contacts
        saved_contacts = self.contact_repo.get_contacts_by_email_addresses(normalized_addresses)
        
        # Get addresses that don't have saved contacts
        saved_addresses = set()
        for contact in saved_contacts:
            saved_addresses.update(contact.email_addresses)
        
        unsaved_addresses = normalized_addresses - saved_addresses
        
        # Search GUL for unsaved addresses
        gul_contacts = []
        if unsaved_addresses:
            gul_contacts = self.contact_repo.get_gul_contacts(unsaved_addresses)
        
        logger.info(f"Found {len(saved_contacts)} saved contacts and {len(gul_contacts)} GUL contacts")
        
        return {
            'saved': saved_contacts,
            'gul': gul_contacts
        }
    
    def create_contact(self, contact_data: Dict[str, Any]) -> Contact:
        """
        Create a new contact with validation.
        
        Args:
            contact_data: Dictionary containing contact information
            
        Returns:
            Created Contact object with assigned ID
        """
        # Validate required fields
        required_fields = ['full_name', 'unit_id']
        missing_fields = ValidationUtils.validate_required_fields(contact_data, required_fields)
        if missing_fields:
            raise ValidationError(f"Missing required fields: {missing_fields}")
        
        # Validate unit exists
        unit = self.unit_repo.get_unit_by_id(contact_data['unit_id'])
        if not unit:
            raise UnitNotFoundError(contact_data['unit_id'])
        
        # Create contact object
        contact = Contact.from_dict(contact_data)
        contact.unit = unit
        
        # Add contact to database
        contact_id = self.contact_repo.add_contact(contact)
        contact.id = contact_id
        
        logger.info(f"Successfully created contact: {contact.full_name} (ID: {contact_id})")
        return contact
    
    def update_contact(self, contact_id: int, contact_data: Dict[str, Any]) -> Contact:
        """
        Update an existing contact.
        
        Args:
            contact_id: ID of contact to update
            contact_data: Dictionary containing updated contact information
            
        Returns:
            Updated Contact object
        """
        # Check if contact exists
        existing_contact = self.contact_repo.get_contact_by_id(contact_id)
        if not existing_contact:
            raise ContactNotFoundError(contact_id)
        
        # Validate unit if provided
        if 'unit_id' in contact_data:
            unit = self.unit_repo.get_unit_by_id(contact_data['unit_id'])
            if not unit:
                raise UnitNotFoundError(contact_data['unit_id'])
            contact_data['unit'] = unit
        
        # Update contact object
        updated_data = existing_contact.to_dict()
        updated_data.update(contact_data)
        updated_data['id'] = contact_id
        
        updated_contact = Contact.from_dict(updated_data)
        
        # Update in database
        success = self.contact_repo.update_contact(updated_contact)
        if not success:
            raise ContactNotFoundError(contact_id)
        
        logger.info(f"Successfully updated contact ID: {contact_id}")
        return updated_contact
    
    def delete_contact(self, contact_id: int) -> bool:
        """
        Delete a contact by ID.
        
        Args:
            contact_id: ID of contact to delete
            
        Returns:
            True if deletion was successful
        """
        success = self.contact_repo.delete_contact(contact_id)
        if success:
            logger.info(f"Successfully deleted contact ID: {contact_id}")
        return success
    
    def get_contact_details(self, contact_id: int) -> Contact:
        """
        Get detailed information about a contact.
        
        Args:
            contact_id: ID of contact to retrieve
            
        Returns:
            Contact object with full details
        """
        contact = self.contact_repo.get_contact_by_id(contact_id)
        if not contact:
            raise ContactNotFoundError(contact_id)
        
        return contact
    
    def search_contacts_by_phone(self, phone_numbers: List[str]) -> List[Contact]:
        """
        Search for contacts by phone numbers.
        
        Args:
            phone_numbers: List of phone numbers to search for
            
        Returns:
            List of matching Contact objects
        """
        if not phone_numbers:
            return []
        
        # Validate phone numbers
        valid_numbers = []
        for number in phone_numbers:
            if ValidationUtils.validate_phone_number(number):
                valid_numbers.append(number)
            else:
                logger.warning(f"Invalid phone number format: {number}")
        
        if not valid_numbers:
            return []
        
        return self.contact_repo.get_contacts_by_phone_numbers(valid_numbers)
    
    def search_contacts_by_names(self, full_names: List[str]) -> List[Contact]:
        """
        Search for contacts by full names.
        
        Args:
            full_names: List of full names to search for
            
        Returns:
            List of matching Contact objects
        """
        if not full_names:
            return []
        
        # Sanitize names
        sanitized_names = [ValidationUtils.sanitize_string(name) for name in full_names if name.strip()]
        
        if not sanitized_names:
            return []
        
        return self.contact_repo.get_contacts_by_full_names(sanitized_names)
    
    def get_unit_contacts(self, unit_id: int) -> List[Contact]:
        """
        Get all contacts in a specific unit.
        
        Args:
            unit_id: ID of the unit
            
        Returns:
            List of Contact objects in the unit
        """
        # Verify unit exists
        unit = self.unit_repo.get_unit_by_id(unit_id)
        if not unit:
            raise UnitNotFoundError(unit_id)
        
        return self.contact_repo.get_contacts_by_unit_id(unit_id)
    
    def add_contact_email(self, contact_id: int, email_address: str) -> bool:
        """
        Add an email address to a contact.
        
        Args:
            contact_id: ID of the contact
            email_address: Email address to add
            
        Returns:
            True if email was added successfully
        """
        # Verify contact exists
        contact = self.contact_repo.get_contact_by_id(contact_id)
        if not contact:
            raise ContactNotFoundError(contact_id)
        
        # Validate email
        normalized_email = EmailUtils.normalize_email(email_address)
        if not EmailUtils.validate_email_domain(normalized_email):
            raise ValidationError(f"Invalid email domain: {email_address}")
        
        # Add email
        success = self.mail_repo.add_email_address(normalized_email, contact_id)
        if success:
            logger.info(f"Added email {normalized_email} to contact {contact_id}")
        
        return success
    
    def remove_contact_email(self, contact_id: int, email_address: str) -> bool:
        """
        Remove an email address from a contact.
        
        Args:
            contact_id: ID of the contact
            email_address: Email address to remove
            
        Returns:
            True if email was removed successfully
        """
        normalized_email = EmailUtils.normalize_email(email_address)
        success = self.mail_repo.remove_email_address(normalized_email, contact_id)
        
        if success:
            logger.info(f"Removed email {normalized_email} from contact {contact_id}")
        
        return success
    
    def manage_commander_relationship(self, subordinate_id: int, commander_id: int, action: str) -> bool:
        """
        Add or remove a commander relationship between contacts.
        
        Args:
            subordinate_id: ID of the subordinate contact
            commander_id: ID of the commander contact
            action: 'add' or 'remove'
            
        Returns:
            True if operation was successful
        """
        # Verify both contacts exist
        subordinate = self.contact_repo.get_contact_by_id(subordinate_id)
        if not subordinate:
            raise ContactNotFoundError(subordinate_id, "subordinate")
        
        commander = self.contact_repo.get_contact_by_id(commander_id)
        if not commander:
            raise ContactNotFoundError(commander_id, "commander")
        
        # Prevent self-command
        if subordinate_id == commander_id:
            raise ValidationError("A contact cannot be their own commander")
        
        if action.lower() == 'add':
            return self.contact_repo.add_commander_relationship(subordinate_id, commander_id)
        elif action.lower() == 'remove':
            return self.contact_repo.remove_commander_relationship(subordinate_id, commander_id)
        else:
            raise ValidationError(f"Invalid action: {action}. Must be 'add' or 'remove'")
    
    def get_meeting_attendee_summary(self, email_addresses: Set[str]) -> List[Dict[str, Any]]:
        """
        Get a summary of attendees for meeting purposes.
        
        Args:
            email_addresses: Set of attendee email addresses
            
        Returns:
            List of attendee information dictionaries
        """
        if not email_addresses:
            return []
        
        normalized_addresses = {EmailUtils.normalize_email(addr) for addr in email_addresses}
        raw_attendee_data = self.contact_repo.get_attendee_data_from_addresses(normalized_addresses)
        
        # Transform to more usable format
        attendee_summary = []
        for row in raw_attendee_data:
            attendee_info = {
                'contact_name': row[0],
                'unit_id': row[1],
                'unit_name': row[2]
            }
            attendee_summary.append(attendee_info)
        
        return attendee_summary
    
    def find_missing_contacts(self, email_addresses: Set[str]) -> Set[str]:
        """
        Find email addresses that don't have associated contacts.
        
        Args:
            email_addresses: Set of email addresses to check
            
        Returns:
            Set of email addresses without associated contacts
        """
        if not email_addresses:
            return set()
        
        normalized_addresses = {EmailUtils.normalize_email(addr) for addr in email_addresses}
        return self.mail_repo.remove_saved_addresses(normalized_addresses)
    
    def bulk_import_contacts_from_gul(self, email_addresses: Set[str], default_unit_id: Optional[int] = None) -> Dict[str, int]:
        """
        Import contacts from GUL system in bulk.
        
        Args:
            email_addresses: Set of email addresses to import
            default_unit_id: Default unit ID for contacts without unit information
            
        Returns:
            Dictionary with import statistics
        """
        if not email_addresses:
            return {'imported': 0, 'failed': 0, 'skipped': 0}
        
        # Get GUL contacts
        gul_contacts = self.contact_repo.get_gul_contacts(email_addresses)
        
        imported_count = 0
        failed_count = 0
        skipped_count = 0
        
        for contact in gul_contacts:
            try:
                # Skip contacts without essential information
                if not contact.full_name:
                    skipped_count += 1
                    continue
                
                # Use default unit if contact doesn't have one
                unit_id = default_unit_id
                if contact.unit_id:
                    unit_id = contact.unit_id
                
                if not unit_id:
                    logger.warning(f"No unit specified for contact {contact.full_name}")
                    skipped_count += 1
                    continue
                
                # Verify unit exists
                unit = self.unit_repo.get_unit_by_id(unit_id)
                if not unit:
                    logger.error(f"Unit {unit_id} not found for contact {contact.full_name}")
                    failed_count += 1
                    continue
                
                # Create contact
                contact.unit_id = unit_id
                contact_id = self.contact_repo.add_contact(contact)
                
                if contact_id:
                    imported_count += 1
                    logger.info(f"Imported contact: {contact.full_name} (ID: {contact_id})")
                else:
                    failed_count += 1
                    
            except Exception as e:
                logger.error(f"Failed to import contact {contact.full_name}: {e}")
                failed_count += 1
        
        logger.info(f"Bulk import completed: {imported_count} imported, {failed_count} failed, {skipped_count} skipped")
        
        return {
            'imported': imported_count,
            'failed': failed_count,
            'skipped': skipped_count
        }
        
