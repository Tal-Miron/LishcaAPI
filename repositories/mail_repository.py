"""
Mail repository - handles all email-related database operations.
Provides clean data access layer for email and user settings management.
"""

from typing import Set, List, Optional
import logging
from database_connection import get_db_cursor
from models import UserSettings
from exceptions import QueryError, ValidationError
from utils import EmailUtils, CollectionUtils

logger = logging.getLogger(__name__)


class MailRepository:
    """Repository for email-related database operations."""
    
    def add_email_address(self, email_address: str, contact_id: int) -> bool:
        """
        Add an email address for a contact.
        
        Args:
            email_address: Email address to add
            contact_id: ID of the contact
            
        Returns:
            True if email was added successfully
        """
        if not EmailUtils.validate_email_domain(email_address):
            raise ValidationError(f"Invalid email domain: {email_address}")
        
        query = "INSERT INTO mails (address, contact_id) VALUES (%s, %s)"
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, (email_address, contact_id))
                
                success = cursor.rowcount == 1
                if success:
                    logger.info(f"Added email {email_address} for contact {contact_id}")
                
                return success
                
        except Exception as e:
            logger.error(f"Failed to add email address: {e}")
            raise QueryError(f"Failed to add email address: {e}")
    
    def remove_email_address(self, email_address: str, contact_id: int) -> bool:
        """
        Remove an email address from a contact.
        
        Args:
            email_address: Email address to remove
            contact_id: ID of the contact
            
        Returns:
            True if email was removed successfully
        """
        query = "DELETE FROM mails WHERE address = %s AND contact_id = %s"
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, (email_address, contact_id))
                
                success = cursor.rowcount > 0
                if success:
                    logger.info(f"Removed email {email_address} from contact {contact_id}")
                
                return success
                
        except Exception as e:
            logger.error(f"Failed to remove email address: {e}")
            raise QueryError(f"Failed to remove email address: {e}")
    
    def get_emails_for_contact(self, contact_id: int) -> List[str]:
        """
        Get all email addresses for a specific contact.
        
        Args:
            contact_id: ID of the contact
            
        Returns:
            List of email addresses
        """
        query = "SELECT address FROM mails WHERE contact_id = %s ORDER BY address"
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, [contact_id])
                rows = cursor.fetchall()
                
                return [row[0] for row in rows]
                
        except Exception as e:
            logger.error(f"Failed to get emails for contact {contact_id}: {e}")
            raise QueryError(f"Failed to get emails for contact: {e}")
    
    def get_contacts_by_email_domain(self, domain: str) -> List[tuple]:
        """
        Get all contacts that have email addresses from a specific domain.
        
        Args:
            domain: Email domain to search for
            
        Returns:
            List of tuples (contact_id, email_address)
        """
        query = """
            SELECT contact_id, address 
            FROM mails 
            WHERE address LIKE %s
            ORDER BY address
        """
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, [f"%@{domain}"])
                return cursor.fetchall()
                
        except Exception as e:
            logger.error(f"Failed to get contacts by domain {domain}: {e}")
            raise QueryError(f"Failed to get contacts by domain: {e}")
    
    def remove_saved_addresses(self, email_addresses: Set[str]) -> Set[str]:
        """
        Filter out email addresses that are already saved in the database.
        
        Args:
            email_addresses: Set of email addresses to check
            
        Returns:
            Set of email addresses that are NOT in the database
        """
        if not email_addresses:
            return set()
        
        query = """
            SELECT unnest(%s::text[])
            EXCEPT
            SELECT address FROM mails
        """
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, [list(email_addresses)])
                missing_rows = cursor.fetchall()
                
                missing_addresses = {row[0] for row in missing_rows}
                return missing_addresses
                
        except Exception as e:
            logger.error(f"Failed to filter saved addresses: {e}")
            raise QueryError(f"Failed to filter saved addresses: {e}")
    
    def bulk_add_email_addresses(self, email_contact_pairs: List[tuple]) -> int:
        """
        Add multiple email addresses in a single transaction.
        
        Args:
            email_contact_pairs: List of (email_address, contact_id) tuples
            
        Returns:
            Number of email addresses successfully added
        """
        if not email_contact_pairs:
            return 0
        
        query = "INSERT INTO mails (address, contact_id) VALUES (%s, %s)"
        
        try:
            with get_db_cursor() as cursor:
                cursor.executemany(query, email_contact_pairs)
                
                success_count = cursor.rowcount
                logger.info(f"Bulk added {success_count} email addresses")
                
                return success_count
                
        except Exception as e:
            logger.error(f"Failed to bulk add email addresses: {e}")
            raise QueryError(f"Failed to bulk add email addresses: {e}")
    
    def get_duplicate_email_addresses(self) -> List[tuple]:
        """
        Find email addresses that are associated with multiple contacts.
        
        Returns:
            List of tuples (email_address, contact_count)
        """
        query = """
            SELECT address, COUNT(DISTINCT contact_id) as contact_count
            FROM mails
            GROUP BY address
            HAVING COUNT(DISTINCT contact_id) > 1
            ORDER BY contact_count DESC, address
        """
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query)
                return cursor.fetchall()
                
        except Exception as e:
            logger.error(f"Failed to find duplicate email addresses: {e}")
            raise QueryError(f"Failed to find duplicate email addresses: {e}")


class UserSettingsRepository:
    """Repository for user settings and preferences."""
    
    def get_user_settings(self, upn: str) -> Optional[UserSettings]:
        """
        Retrieve user settings by UPN.
        
        Args:
            upn: User Principal Name
            
        Returns:
            UserSettings object if found, None otherwise
        """
        query = "SELECT upn, ignore_mails FROM usettings WHERE upn = %s"
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, [upn])
                row = cursor.fetchone()
                
                if row:
                    return UserSettings(
                        upn=row[0],
                        ignored_emails=row[1] if row[1] else []
                    )
                return None
                
        except Exception as e:
            logger.error(f"Failed to get user settings for {upn}: {e}")
            raise QueryError(f"Failed to get user settings: {e}")
    
    def create_user_settings(self, user_settings: UserSettings) -> bool:
        """
        Create new user settings.
        
        Args:
            user_settings: UserSettings object to create
            
        Returns:
            True if settings were created successfully
        """
        query = "INSERT INTO usettings (upn, ignore_mails) VALUES (%s, %s)"
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, (user_settings.upn, user_settings.ignored_emails))
                
                success = cursor.rowcount == 1
                if success:
                    logger.info(f"Created user settings for {user_settings.upn}")
                
                return success
                
        except Exception as e:
            logger.error(f"Failed to create user settings: {e}")
            raise QueryError(f"Failed to create user settings: {e}")
    
    def update_user_settings(self, user_settings: UserSettings) -> bool:
        """
        Update existing user settings.
        
        Args:
            user_settings: UserSettings object with updated data
            
        Returns:
            True if settings were updated successfully
        """
        query = "UPDATE usettings SET ignore_mails = %s WHERE upn = %s"
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, (user_settings.ignored_emails, user_settings.upn))
                
                success = cursor.rowcount > 0
                if success:
                    logger.info(f"Updated user settings for {user_settings.upn}")
                
                return success
                
        except Exception as e:
            logger.error(f"Failed to update user settings: {e}")
            raise QueryError(f"Failed to update user settings: {e}")
    
    def add_ignored_email(self, upn: str, email_address: str) -> bool:
        """
        Add an email address to user's ignored list.
        
        Args:
            upn: User Principal Name
            email_address: Email address to ignore
            
        Returns:
            True if email was added to ignored list
        """
        query = """
            UPDATE usettings
            SET ignore_mails = ignore_mails || %s
            WHERE upn = %s AND NOT %s = ANY(ignore_mails)
        """
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, ([email_address], upn, email_address))
                
                success = cursor.rowcount > 0
                if success:
                    logger.info(f"Added {email_address} to ignored list for {upn}")
                else:
                    # Email might already be in ignored list or user doesn't exist
                    logger.warning(f"Failed to add {email_address} to ignored list for {upn}")
                
                return success
                
        except Exception as e:
            logger.error(f"Failed to add ignored email: {e}")
            raise QueryError(f"Failed to add ignored email: {e}")
    
    def remove_ignored_email(self, upn: str, email_address: str) -> bool:
        """
        Remove an email address from user's ignored list.
        
        Args:
            upn: User Principal Name
            email_address: Email address to remove from ignored list
            
        Returns:
            True if email was removed from ignored list
        """
        query = """
            UPDATE usettings
            SET ignore_mails = array_remove(ignore_mails, %s)
            WHERE upn = %s
        """
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, (email_address, upn))
                
                success = cursor.rowcount > 0
                if success:
                    logger.info(f"Removed {email_address} from ignored list for {upn}")
                
                return success
                
        except Exception as e:
            logger.error(f"Failed to remove ignored email: {e}")
            raise QueryError(f"Failed to remove ignored email: {e}")
    
    def filter_ignored_addresses(self, upn: str, email_addresses: Set[str]) -> Set[str]:
        """
        Filter out ignored email addresses for a specific user.
        
        Args:
            upn: User Principal Name
            email_addresses: Set of email addresses to filter
            
        Returns:
            Set of email addresses with ignored ones removed
        """
        user_settings = self.get_user_settings(upn)
        if not user_settings or not user_settings.ignored_emails:
            return email_addresses
        
        return CollectionUtils.remove_ignored_items(email_addresses, user_settings.ignored_emails)
    
    def get_all_ignored_emails(self, upn: str) -> List[str]:
        """
        Get all ignored email addresses for a user.
        
        Args:
            upn: User Principal Name
            
        Returns:
            List of ignored email addresses
        """
        user_settings = self.get_user_settings(upn)
        if user_settings:
            return user_settings.ignored_emails
        return []
    
    def clear_all_ignored_emails(self, upn: str) -> bool:
        """
        Clear all ignored email addresses for a user.
        
        Args:
            upn: User Principal Name
            
        Returns:
            True if ignored list was cleared
        """
        query = "UPDATE usettings SET ignore_mails = '{}' WHERE upn = %s"
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, [upn])
                
                success = cursor.rowcount > 0
                if success:
                    logger.info(f"Cleared all ignored emails for {upn}")
                
                return success
                
        except Exception as e:
            logger.error(f"Failed to clear ignored emails: {e}")
            raise QueryError(f"Failed to clear ignored emails: {e}")
