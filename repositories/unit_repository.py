"""
Unit repository - handles all unit-related database operations.
Provides clean data access layer for military unit management.
"""

import pandas as pd
from typing import Optional, List
import logging
from database_connection import get_db_cursor, get_db_connection
from models import Unit, Rank, SapSymbol
from exceptions import UnitNotFoundError, QueryError, ValidationError

logger = logging.getLogger(__name__)


class UnitRepository:
    """Repository for unit-related database operations."""
    
    def get_unit_by_id(self, unit_id: int) -> Optional[Unit]:
        """
        Retrieve a unit by its ID.
        
        Args:
            unit_id: The unit ID to search for
            
        Returns:
            Unit object if found, None otherwise
        """
        query = """
            SELECT id, sap_name, input_name, mother_unit_id
            FROM units 
            WHERE id = %s 
            LIMIT 1
        """
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, [unit_id])
                row = cursor.fetchone()
                
                if row:
                    return Unit(
                        id=row[0],
                        sap_symbol=row[1],
                        name=row[2],
                        mother_unit_id=row[3]
                    )
                return None
                
        except Exception as e:
            logger.error(f"Failed to retrieve unit {unit_id}: {e}")
            raise QueryError(f"Failed to retrieve unit: {e}")
    
    def get_units_by_name_pattern(self, name_pattern: str) -> List[Unit]:
        """
        Retrieve units by name pattern (case-insensitive partial match).
        
        Args:
            name_pattern: Pattern to search for in unit names
            
        Returns:
            List of matching Unit objects
        """
        query = """
            SELECT id, sap_name, input_name, mother_unit_id
            FROM units 
            WHERE LOWER(input_name) LIKE LOWER(%s)
            ORDER BY input_name
        """
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, [f"%{name_pattern}%"])
                rows = cursor.fetchall()
                
                units = []
                for row in rows:
                    unit = Unit(
                        id=row[0],
                        sap_symbol=row[1],
                        name=row[2],
                        mother_unit_id=row[3]
                    )
                    units.append(unit)
                
                return units
                
        except Exception as e:
            logger.error(f"Failed to search units by pattern '{name_pattern}': {e}")
            raise QueryError(f"Failed to search units: {e}")
    
    def get_child_units(self, mother_unit_id: int) -> List[Unit]:
        """
        Retrieve all child units of a given mother unit.
        
        Args:
            mother_unit_id: ID of the mother unit
            
        Returns:
            List of child Unit objects
        """
        query = """
            SELECT id, sap_name, input_name, mother_unit_id
            FROM units 
            WHERE mother_unit_id = %s
            ORDER BY input_name
        """
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, [mother_unit_id])
                rows = cursor.fetchall()
                
                units = []
                for row in rows:
                    unit = Unit(
                        id=row[0],
                        sap_symbol=row[1],
                        name=row[2],
                        mother_unit_id=row[3]
                    )
                    units.append(unit)
                
                return units
                
        except Exception as e:
            logger.error(f"Failed to retrieve child units for {mother_unit_id}: {e}")
            raise QueryError(f"Failed to retrieve child units: {e}")
    
    def add_unit(self, unit: Unit) -> Unit:
        """
        Add a new unit to the database.
        
        Args:
            unit: Unit object to add
            
        Returns:
            Unit object with populated ID
        """
        if not unit.name:
            raise ValidationError("Unit must have a name")
        
        query = """
            INSERT INTO units (input_name, sap_name, mother_unit_id)
            VALUES (%s, %s, %s)
            RETURNING id, sap_name, input_name, mother_unit_id
        """
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, (
                    unit.name,
                    unit.sap_symbol,
                    unit.mother_unit_id
                ))
                
                row = cursor.fetchone()
                if not row:
                    raise QueryError("Failed to insert unit - no data returned")
                
                created_unit = Unit(
                    id=row[0],
                    sap_symbol=row[1],
                    name=row[2],
                    mother_unit_id=row[3]
                )
                
                logger.info(f"Successfully added unit with ID: {created_unit.id}")
                return created_unit
                
        except Exception as e:
            logger.error(f"Failed to add unit: {e}")
            raise QueryError(f"Failed to add unit: {e}")
    
    def update_unit(self, unit: Unit) -> Unit:
        """
        Update an existing unit.
        
        Args:
            unit: Unit object with updated information
            
        Returns:
            Updated Unit object
        """
        if not unit.id:
            raise ValidationError("Unit must have an ID to update")
        
        if not unit.name:
            raise ValidationError("Unit must have a name")
        
        query = """
            UPDATE units
            SET
                input_name = COALESCE(%s, input_name),
                sap_name = COALESCE(%s, sap_name),
                mother_unit_id = COALESCE(%s, mother_unit_id)
            WHERE id = %s
            RETURNING id, sap_name, input_name, mother_unit_id
        """
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, (
                    unit.name,
                    unit.sap_symbol,
                    unit.mother_unit_id,
                    unit.id
                ))
                
                row = cursor.fetchone()
                if not row:
                    raise UnitNotFoundError(unit.id)
                
                updated_unit = Unit(
                    id=row[0],
                    sap_symbol=row[1],
                    name=row[2],
                    mother_unit_id=row[3]
                )
                
                logger.info(f"Successfully updated unit ID: {unit.id}")
                return updated_unit
                
        except Exception as e:
            logger.error(f"Failed to update unit: {e}")
            raise QueryError(f"Failed to update unit: {e}")
    
    def delete_unit(self, unit_id: int) -> int:
        """
        Delete a unit by ID.
        
        Args:
            unit_id: ID of unit to delete
            
        Returns:
            Number of rows affected (should be 1)
        """
        # Check if unit has contacts
        contacts_query = "SELECT COUNT(*) FROM contacts WHERE unit_id = %s"
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(contacts_query, [unit_id])
                contact_count = cursor.fetchone()[0]
                
                if contact_count > 0:
                    raise ValidationError(f"Cannot delete unit {unit_id}: has {contact_count} associated contacts")
                
                # Check if unit has child units
                child_units_query = "SELECT COUNT(*) FROM units WHERE mother_unit_id = %s"
                cursor.execute(child_units_query, [unit_id])
                child_count = cursor.fetchone()[0]
                
                if child_count > 0:
                    raise ValidationError(f"Cannot delete unit {unit_id}: has {child_count} child units")
                
                # Proceed with deletion
                delete_query = "DELETE FROM units WHERE id = %s"
                cursor.execute(delete_query, [unit_id])
                
                if cursor.rowcount == 0:
                    raise UnitNotFoundError(unit_id)
                
                logger.info(f"Successfully deleted unit ID: {unit_id}")
                return cursor.rowcount
                
        except Exception as e:
            logger.error(f"Failed to delete unit: {e}")
            raise QueryError(f"Failed to delete unit: {e}")
    
    def get_all_units_csv(self) -> str:
        """
        Export all units to CSV format.
        
        Returns:
            CSV string containing all units data
        """
        try:
            with get_db_connection() as connection:
                df = pd.read_sql_query('SELECT * FROM units ORDER BY input_name', connection)
                return df.to_csv(index=False)
                
        except Exception as e:
            logger.error(f"Failed to export units to CSV: {e}")
            raise QueryError(f"Failed to export units: {e}")
    
    def get_unit_hierarchy(self, root_unit_id: Optional[int] = None) -> List[dict]:
        """
        Get hierarchical structure of units.
        
        Args:
            root_unit_id: ID of root unit, None for all top-level units
            
        Returns:
            List of dictionaries representing unit hierarchy
        """
        if root_unit_id:
            where_clause = "WHERE id = %s OR mother_unit_id = %s"
            params = [root_unit_id, root_unit_id]
        else:
            # Get all units for building hierarchy
            where_clause = ""
            params = []
        
        query = f"""
            SELECT id, sap_name, input_name, mother_unit_id
            FROM units 
            {where_clause}
            ORDER BY mother_unit_id, input_name
        """
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, params)
                rows = cursor.fetchall()
                
                # Build hierarchy
                units_by_id = {}
                root_units = []
                
                # First pass: create all unit objects
                for row in rows:
                    unit_dict = {
                        'id': row[0],
                        'sap_symbol': row[1],
                        'name': row[2],
                        'mother_unit_id': row[3],
                        'children': []
                    }
                    units_by_id[row[0]] = unit_dict
                
                # Second pass: build hierarchy
                for unit_dict in units_by_id.values():
                    mother_id = unit_dict['mother_unit_id']
                    if mother_id and mother_id in units_by_id:
                        units_by_id[mother_id]['children'].append(unit_dict)
                    else:
                        root_units.append(unit_dict)
                
                return root_units
                
        except Exception as e:
            logger.error(f"Failed to get unit hierarchy: {e}")
            raise QueryError(f"Failed to get unit hierarchy: {e}")


class RankRepository:
    """Repository for rank-related database operations."""
    
    def get_all_ranks(self) -> List[Rank]:
        """
        Retrieve all ranks from the database.
        
        Returns:
            List of Rank objects
        """
        query = "SELECT sap_id, text FROM ranks ORDER BY sap_id"
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query)
                rows = cursor.fetchall()
                
                ranks = []
                for row in rows:
                    rank = Rank(id=row[0], name=row[1])
                    ranks.append(rank)
                
                return ranks
                
        except Exception as e:
            logger.error(f"Failed to retrieve ranks: {e}")
            raise QueryError(f"Failed to retrieve ranks: {e}")
    
    def get_rank_by_id(self, rank_id: int) -> Optional[Rank]:
        """
        Retrieve a rank by its ID.
        
        Args:
            rank_id: The rank ID to search for
            
        Returns:
            Rank object if found, None otherwise
        """
        query = "SELECT sap_id, text FROM ranks WHERE sap_id = %s"
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, [rank_id])
                row = cursor.fetchone()
                
                if row:
                    return Rank(id=row[0], name=row[1])
                return None
                
        except Exception as e:
            logger.error(f"Failed to retrieve rank {rank_id}: {e}")
            raise QueryError(f"Failed to retrieve rank: {e}")
    
    def get_all_ranks_csv(self) -> str:
        """
        Export all ranks to CSV format.
        
        Returns:
            CSV string containing all ranks data
        """
        try:
            with get_db_connection() as connection:
                df = pd.read_sql_query('SELECT * FROM ranks ORDER BY sap_id', connection)
                return df.to_csv(index=False)
                
        except Exception as e:
            logger.error(f"Failed to export ranks to CSV: {e}")
            raise QueryError(f"Failed to export ranks: {e}")


class SapSymbolRepository:
    """Repository for SAP symbol-related database operations."""
    
    def get_all_sap_symbols(self) -> List[SapSymbol]:
        """
        Retrieve all SAP symbols from the database.
        
        Returns:
            List of SapSymbol objects
        """
        query = "SELECT id, symbol, allocation FROM sapsymbols ORDER BY id"
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query)
                rows = cursor.fetchall()
                
                symbols = []
                for row in rows:
                    symbol = SapSymbol(id=row[0], symbol=row[1], allocation=row[2])
                    symbols.append(symbol)
                
                return symbols
                
        except Exception as e:
            logger.error(f"Failed to retrieve SAP symbols: {e}")
            raise QueryError(f"Failed to retrieve SAP symbols: {e}")
    
    def get_sap_symbol_by_id(self, symbol_id: str) -> Optional[SapSymbol]:
        """
        Retrieve a SAP symbol by its ID.
        
        Args:
            symbol_id: The symbol ID to search for
            
        Returns:
            SapSymbol object if found, None otherwise
        """
        query = "SELECT id, symbol, allocation FROM sapsymbols WHERE id = %s"
        
        try:
            with get_db_cursor() as cursor:
                cursor.execute(query, [symbol_id])
                row = cursor.fetchone()
                
                if row:
                    return SapSymbol(id=row[0], symbol=row[1], allocation=row[2])
                return None
                
        except Exception as e:
            logger.error(f"Failed to retrieve SAP symbol {symbol_id}: {e}")
            raise QueryError(f"Failed to retrieve SAP symbol: {e}")
    
    def get_all_sap_symbols_csv(self) -> str:
        """
        Export all SAP symbols to CSV format.
        
        Returns:
            CSV string containing all SAP symbols data
        """
        try:
            with get_db_connection() as connection:
                df = pd.read_sql_query('SELECT * FROM sapsymbols ORDER BY id', connection)
                return df.to_csv(index=False)
                
        except Exception as e:
            logger.error(f"Failed to export SAP symbols to CSV: {e}")
            raise QueryError(f"Failed to export SAP symbols: {e}")