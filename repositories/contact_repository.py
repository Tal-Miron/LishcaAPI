"""
Contact repository - handles all contact-related database operations.
Provides clean separation between data access and business logic.
"""

from typing import List, Optional, Set
import logging
from database_connection import get_db_cursor
from models import Contact, Unit, GulContact
from exceptions import ContactNotFoundError, QueryError, ValidationError
from utils import EmailUtils, ValidationUtils, DataTransformUtils

logger = logging.getLogger(__name__)


class ContactRepository:
    """Repository for contact-related database operations."""
    
    def get_contact_by_id(self, contact_id: int) -> Optional[Contact]:
        """
        Retrieve a single contact by ID.
        
        Args:
            contact_id: The contact ID to search for
            
        Returns:
            Contact object if found, None otherwise
        """
        contacts = self._get_contacts_by_criteria("contacts.id = %s", [contact_id])
        return contacts[0] if contacts else None
    
    def get_contacts_by_email_addresses(self, email_addresses: Set[str]) -> List[Contact]:
        """
        Retrieve contacts by their email addresses.
        
        Args:
            email_addresses: Set of email addresses to search for
            
        Returns:
            List of Contact objects
        """
        if not email_addresses:
            return []
        
        return self._get_contacts_by_criteria(
            "mails.address = ANY(%s)",
            [list(email_addresses)]
        )
    
    def get_contacts_by_phone_numbers(self, phone_numbers: List[str]) -> List[Contact]:
        """
        Retrieve contacts by their phone numbers.
        
        Args:
            phone_numbers: List of phone numbers to search for
            
        Returns:
            List of Contact objects
        """
        if not phone_numbers:
            return []
        
        return self._get_contacts_by_criteria(
            "contacts.phone_num = ANY(%s)",
            [phone_numbers]
        )
    
    def get_contacts_by_full_names(self, full_names: List[str]) -> List[Contact]:
        """
        Retrieve contacts by their full names.
        
        Args:
            full_names: List of full names to search for
            
        Returns:
            List of Contact objects
        """
        if not full_names:
            return []
        
        return self._get_contacts_by_criteria(
            "contacts.full_name = ANY(%s)",
            [full_names]
        )
    
    def get_contacts_by_unit_id(self, unit_id: int) -> List[Contact]:
        """
        Retrieve all contacts in a specific unit.
        
        Args:
            unit_id: The unit ID to search for
            
        Returns:
            List of Contact objects
        """
        return self._get_contacts_by_criteria(
            "contacts.unit_id = %s",
            [unit_id]
        )
    
    def _get_contacts_by_criteria(self, where_clause: str, parameters: List) -> List[Contact]:
        """
        Generic method to retrieve contacts based on SQL criteria.
        
        Args:
            where_clause: SQL WHERE clause
            parameters: Parameters for the query
            
        Returns:
            List of Contact objects
        """
        query = """
            WITH RECURSIVE contact_hierarchy (contact_id, commander_id) AS (
                SELECT DISTINCT COALESCE(contact_id, search_ids.id), commander_id
                FROM public.contact_commanders
                RIGHT JOIN search_ids ON contact_commanders.contact_id = search_ids.id
                UNION
                SELECT DISTINCT ch1.contact_id, ch1.commander_id
                FROM public.contact_commanders ch1
                INNER JOIN contact_hierarchy ch2 ON ch2.commander_id = ch1.contact_id
            ),
            search_ids AS (
                SELECT DISTINCT(contact_id) AS "id"
                FROM public.mails
                WHERE """ + where_clause + """
            ),
            aggregated_addresses (id, addresses) AS (
                SELECT contact_id, ARRAY_AGG(address)
                FROM public.mails
                GROUP BY contact_id
            ),
            aggregated_commanders (id, commanders) AS (
                SELECT contact_id, ARRAY_AGG(CAST(commander_id AS VARCHAR))
                FROM public.contact_commanders
                GROUP BY contact_id
            )
            SELECT DISTINCT 
                contacts.id,
                contacts.rank_code,
                contacts.phone_num,
                contacts.full_name,
                contacts.pakId,
                contacts.unit_id,
                contacts.job,
                units.sap_name,
                units.input_name,
                units.mother_unit_id,
                aggregated_addresses.addresses,
                aggregated_commanders.commanders
            FROM public.contacts
            INNER JOIN contact_hierarchy ON contacts.id = contact_hierarchy.contact_id 
                OR contacts.id = contact_hierarchy.commander_id
            INNER JOIN public.units ON contacts.unit_id = units.id
            LEFT JOIN aggregated_addresses ON contacts.id = aggregated_addresses.id
            LEFT JOIN aggregated_commanders ON contacts.id = aggregated_commanders.id
        """
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, parameters)
                rows = cursor.fetchall()
                
                return self._build_contacts_from_rows(rows)
                
        except Exception as e:
            logger.error(f"Failed to retrieve contacts: {e}")
            raise QueryError(f"Failed to retrieve contacts: {e}")
    
    def _build_contacts_from_rows(self, rows) -> List[Contact]:
        """
        Build Contact objects from database rows.
        
        Args:
            rows: Database query result rows
            
        Returns:
            List of Contact objects
        """
        contacts = []
        
        for row in rows:
            unit = Unit(
                id=row[5],
                sap_symbol=row[7],
                name=row[8],
                mother_unit_id=row[9]
            )
            
            email_addresses = row[10] if row[10] else []
            commander_ids = row[11] if row[11] else []
            
            contact = Contact(
                id=row[0],
                rank_code=row[1],
                phone_number=row[2],
                full_name=row[3],
                is_commander=bool(row[4]),
                unit_id=row[5],
                unit=unit,
                job=row[6],
                email_addresses=email_addresses,
                commander_ids=commander_ids
            )
            
            contacts.append(contact)
        
        return contacts
    
    def add_contact(self, contact: Contact) -> int:
        """
        Add a new contact to the database.
        
        Args:
            contact: Contact object to add
            
        Returns:
            The ID of the newly created contact
        """
        if not contact.full_name or not contact.unit_id:
            raise ValidationError("Contact must have full_name and unit_id")
        
        query = """
            INSERT INTO contacts (
                rank_code, phone_num, full_name, pakId, unit_id, job
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id
        """
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, (
                    contact.rank_code,
                    contact.phone_number,
                    contact.full_name,
                    contact.is_commander,
                    contact.unit_id,
                    contact.job
                ))
                
                result = cursor.fetchone()
                if not result:
                    raise QueryError("Failed to insert contact - no ID returned")
                
                contact_id = result[0]
                
                # Add email addresses if provided
                if contact.email_addresses:
                    self._add_contact_emails(cursor, contact_id, contact.email_addresses)
                
                logger.info(f"Successfully added contact with ID: {contact_id}")
                return contact_id
                
        except Exception as e:
            logger.error(f"Failed to add contact: {e}")
            raise QueryError(f"Failed to add contact: {e}")
    
    def update_contact(self, contact: Contact) -> bool:
        """
        Update an existing contact.
        
        Args:
            contact: Contact object with updated information
            
        Returns:
            True if update was successful
        """
        if not contact.id:
            raise ValidationError("Contact must have an ID to update")
        
        query = """
            UPDATE contacts SET
                rank_code = %s,
                phone_num = %s,
                full_name = %s,
                pakId = %s,
                unit_id = %s,
                job = %s
            WHERE id = %s
        """
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, (
                    contact.rank_code,
                    contact.phone_number,
                    contact.full_name,
                    contact.is_commander,
                    contact.unit_id,
                    contact.job,
                    contact.id
                ))
                
                if cursor.rowcount == 0:
                    raise ContactNotFoundError(contact.id)
                
                logger.info(f"Successfully updated contact ID: {contact.id}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to update contact: {e}")
            raise QueryError(f"Failed to update contact: {e}")
    
    def delete_contact(self, contact_id: int) -> bool:
        """
        Delete a contact by ID.
        
        Args:
            contact_id: ID of contact to delete
            
        Returns:
            True if deletion was successful
        """
        query = "DELETE FROM contacts WHERE id = %s"
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, [contact_id])
                
                if cursor.rowcount == 0:
                    raise ContactNotFoundError(contact_id)
                
                logger.info(f"Successfully deleted contact ID: {contact_id}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to delete contact: {e}")
            raise QueryError(f"Failed to delete contact: {e}")
    
    def get_gul_contacts(self, email_addresses: Set[str]) -> List[Contact]:
        """
        Retrieve contacts from the GUL (Global User List) system by email addresses.
        
        Args:
            email_addresses: Set of email addresses to search for
            
        Returns:
            List of Contact objects from GUL data
        """
        if not email_addresses:
            return []
        
        # Extract personal numbers from email addresses
        extraction_result = EmailUtils.batch_extract_personal_numbers(email_addresses)
        pns = extraction_result['valid_pns']
        pn_to_email = extraction_result['pn_to_email']
        email_to_pn = extraction_result['email_to_pn']
        
        contacts = []
        
        if pns:
            gul_contacts = self._get_gul_contacts_by_pns(pns)
            
            for gul_contact in gul_contacts:
                email = pn_to_email.get(gul_contact.personal_number)
                if email:
                    contact = gul_contact.to_contact(email)
                    contacts.append(contact)
                    # Remove processed email
                    email_to_pn.pop(email, None)
        
        # Add placeholder contacts for emails that couldn't be processed
        for email, pn in email_to_pn.items():
            if pn is None:  # Email that couldn't be processed
                placeholder_contact = Contact(email_addresses=[email])
                contacts.append(placeholder_contact)
        
        return contacts
    
    def _get_gul_contacts_by_pns(self, personal_numbers: List[int]) -> List[GulContact]:
        """
        Retrieve contacts from GUL table by personal numbers.
        
        Args:
            personal_numbers: List of personal numbers to search for
            
        Returns:
            List of GulContact objects
        """
        query = """
            SELECT 
                pn, first_name, last_name, phone_number, 
                unit_name, job, role, rank_id, username, misgeret
            FROM gul
            WHERE pn = ANY(%s)
        """
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, [personal_numbers])
                rows = cursor.fetchall()
                
                gul_contacts = []
                for row in rows:
                    gul_contact = GulContact(
                        personal_number=row[0],
                        first_name=row[1] or "",
                        last_name=row[2] or "",
                        phone_number=row[3],
                        unit_name=row[4],
                        job=row[5],
                        role=row[6],
                        rank_id=row[7],
                        username=row[8],
                        framework=row[9]
                    )
                    gul_contacts.append(gul_contact)
                
                return gul_contacts
                
        except Exception as e:
            logger.error(f"Failed to retrieve GUL contacts: {e}")
            raise QueryError(f"Failed to retrieve GUL contacts: {e}")
    
    def get_attendee_data_from_addresses(self, email_addresses: Set[str]) -> List[tuple]:
        """
        Get simplified attendee data for meeting/event purposes.
        
        Args:
            email_addresses: Set of email addresses
            
        Returns:
            List of tuples containing (contact_name, unit_id, unit_name)
        """
        if not email_addresses:
            return []
        
        query = """
            SELECT con.full_name AS contact_name, 
                   unit.id AS unit_id, 
                   unit.input_name AS unit_name
            FROM public.mails m
            JOIN public.contacts con ON m.contact_id = con.id
            JOIN public.units unit ON con.unit_id = unit.id
            WHERE m.address = ANY(%s)
            ORDER BY unit.input_name
        """
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, [list(email_addresses)])
                return cursor.fetchall()
                
        except Exception as e:
            logger.error(f"Failed to retrieve attendee data: {e}")
            raise QueryError(f"Failed to retrieve attendee data: {e}")
    
    def _add_contact_emails(self, cursor, contact_id: int, email_addresses: List[str]):
        """
        Add email addresses for a contact within an existing transaction.
        
        Args:
            cursor: Database cursor within active transaction
            contact_id: ID of the contact
            email_addresses: List of email addresses to add
        """
        query = "INSERT INTO mails (address, contact_id) VALUES (%s, %s)"
        
        for email in email_addresses:
            cursor.execute(query, (email, contact_id))
    
    def add_commander_relationship(self, contact_id: int, commander_id: int) -> bool:
        """
        Add a commander relationship between contacts.
        
        Args:
            contact_id: ID of the subordinate contact
            commander_id: ID of the commander contact
            
        Returns:
            True if relationship was added successfully
        """
        query = "INSERT INTO contact_commanders (contact_id, commander_id) VALUES (%s, %s)"
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, (contact_id, commander_id))
                
                if cursor.rowcount == 0:
                    return False
                
                logger.info(f"Added commander relationship: {commander_id} -> {contact_id}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to add commander relationship: {e}")
            raise QueryError(f"Failed to add commander relationship: {e}")
    
    def remove_commander_relationship(self, contact_id: int, commander_id: int) -> bool:
        """
        Remove a commander relationship between contacts.
        
        Args:
            contact_id: ID of the subordinate contact
            commander_id: ID of the commander contact
            
        Returns:
            True if relationship was removed successfully
        """
        query = """
            DELETE FROM contact_commanders 
            WHERE contact_id = %s AND commander_id = %s
        """
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, (contact_id, commander_id))
                
                if cursor.rowcount == 0:
                    return False
                
                logger.info(f"Removed commander relationship: {commander_id} -> {contact_id}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to remove commander relationship: {e}")
            raise QueryError(f"Failed to remove commander relationship: {e}")
