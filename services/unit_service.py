"""
Unit service - Business logic layer for unit and organizational management.
Handles unit operations, hierarchies, and related data exports.
"""

from typing import List, Optional, Dict, Any
import logging
from unit_repository import UnitRepository, RankRepository, SapSymbolRepository
from models import Unit, Rank, SapSymbol
from exceptions import UnitNotFoundError, ValidationError
from utils import ValidationUtils, DataTransformUtils
from config import BusinessConfig

logger = logging.getLogger(__name__)


class UnitService:
    """Service layer for unit management operations."""
    
    def __init__(self):
        self.unit_repo = UnitRepository()
        self.rank_repo = RankRepository()
        self.sap_symbol_repo = SapSymbolRepository()
    
    def create_unit(self, unit_data: Dict[str, Any]) -> Unit:
        """
        Create a new unit with validation.
        
        Args:
            unit_data: Dictionary containing unit information
            
        Returns:
            Created Unit object with assigned ID
        """
        # Validate required fields
        required_fields = ['name']
        missing_fields = ValidationUtils.validate_required_fields(unit_data, required_fields)
        if missing_fields:
            raise ValidationError(f"Missing required fields: {missing_fields}")
        
        # Sanitize input
        unit_data['name'] = ValidationUtils.sanitize_string(unit_data['name'], max_length=255)
        if unit_data.get('sap_symbol'):
            unit_data['sap_symbol'] = ValidationUtils.sanitize_string(unit_data['sap_symbol'], max_length=50)
        
        # Set default mother unit if not provided
        if 'mother_unit_id' not in unit_data:
            unit_data['mother_unit_id'] = BusinessConfig.DEFAULT_MOTHER_UNIT_ID
        
        # Validate mother unit exists (unless it's the default)
        mother_unit_id = unit_data.get('mother_unit_id')
        if mother_unit_id and mother_unit_id != BusinessConfig.DEFAULT_MOTHER_UNIT_ID:
            mother_unit = self.unit_repo.get_unit_by_id(mother_unit_id)
            if not mother_unit:
                raise UnitNotFoundError(mother_unit_id)
        
        # Create unit object and save
        unit = Unit.from_dict(unit_data)
        created_unit = self.unit_repo.add_unit(unit)
        
        logger.info(f"Successfully created unit: {created_unit.name} (ID: {created_unit.id})")
        return created_unit
    
    def update_unit(self, unit_id: int, unit_data: Dict[str, Any]) -> Unit:
        """
        Update an existing unit.
        
        Args:
            unit_id: ID of unit to update
            unit_data: Dictionary containing updated unit information
            
        Returns:
            Updated Unit object
        """
        # Check if unit exists
        existing_unit = self.unit_repo.get_unit_by_id(unit_id)
        if not existing_unit:
            raise UnitNotFoundError(unit_id)
        
        # Sanitize input
        if 'name' in unit_data:
            unit_data['name'] = ValidationUtils.sanitize_string(unit_data['name'], max_length=255)
        if 'sap_symbol' in unit_data:
            unit_data['sap_symbol'] = ValidationUtils.sanitize_string(unit_data['sap_symbol'], max_length=50)
        
        # Validate mother unit if being updated
        if 'mother_unit_id' in unit_data:
            mother_unit_id = unit_data['mother_unit_id']
            if mother_unit_id and mother_unit_id != BusinessConfig.DEFAULT_MOTHER_UNIT_ID:
                mother_unit = self.unit_repo.get_unit_by_id(mother_unit_id)
                if not mother_unit:
                    raise UnitNotFoundError(mother_unit_id)
                
                # Prevent circular references
                if mother_unit_id == unit_id:
                    raise ValidationError("Unit cannot be its own parent")
        
        # Update unit object
        updated_data = existing_unit.to_dict()
        updated_data.update(unit_data)
        updated_data['id'] = unit_id
        
        updated_unit = Unit.from_dict(updated_data)
        result_unit = self.unit_repo.update_unit(updated_unit)
        
        logger.info(f"Successfully updated unit ID: {unit_id}")
        return result_unit
    
    def delete_unit(self, unit_id: int, force: bool = False) -> bool:
        """
        Delete a unit by ID.
        
        Args:
            unit_id: ID of unit to delete
            force: If True, ignore dependency checks (use with caution)
            
        Returns:
            True if deletion was successful
        """
        if not force:
            # Check for dependencies (this is handled in the repository)
            pass
        
        deleted_count = self.unit_repo.delete_unit(unit_id)
        success = deleted_count > 0
        
        if success:
            logger.info(f"Successfully deleted unit ID: {unit_id}")
        
        return success
    
    def get_unit_details(self, unit_id: int) -> Unit:
        """
        Get detailed information about a unit.
        
        Args:
            unit_id: ID of unit to retrieve
            
        Returns:
            Unit object with full details
        """
        unit = self.unit_repo.get_unit_by_id(unit_id)
        if not unit:
            raise UnitNotFoundError(unit_id)
        
        return unit
    
    def search_units(self, name_pattern: str) -> List[Unit]:
        """
        Search for units by name pattern.
        
        Args:
            name_pattern: Pattern to search for in unit names
            
        Returns:
            List of matching Unit objects
        """
        if not name_pattern or len(name_pattern.strip()) < 2:
            raise ValidationError("Search pattern must be at least 2 characters long")
        
        sanitized_pattern = ValidationUtils.sanitize_string(name_pattern)
        return self.unit_repo.get_units_by_name_pattern(sanitized_pattern)
    
    def get_unit_hierarchy(self, root_unit_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Get the hierarchical structure of units.
        
        Args:
            root_unit_id: ID of root unit, None for complete hierarchy
            
        Returns:
            List of dictionaries representing unit hierarchy
        """
        if root_unit_id:
            # Verify root unit exists
            root_unit = self.unit_repo.get_unit_by_id(root_unit_id)
            if not root_unit:
                raise UnitNotFoundError(root_unit_id)
        
        hierarchy = self.unit_repo.get_unit_hierarchy(root_unit_id)
        
        # Add metadata to hierarchy
        self._enrich_unit_hierarchy(hierarchy)
        
        return hierarchy
    
    def _enrich_unit_hierarchy(self, hierarchy: List[Dict[str, Any]]):
        """
        Add additional metadata to unit hierarchy.
        
        Args:
            hierarchy: List of unit dictionaries to enrich
        """
        for unit_dict in hierarchy:
            # Add depth and child count
            unit_dict['child_count'] = len(unit_dict.get('children', []))
            unit_dict['has_children'] = unit_dict['child_count'] > 0
            
            # Recursively enrich children
            if unit_dict.get('children'):
                self._enrich_unit_hierarchy(unit_dict['children'])
    
    def get_child_units(self, mother_unit_id: int) -> List[Unit]:
        """
        Get all direct child units of a mother unit.
        
        Args:
            mother_unit_id: ID of the mother unit
            
        Returns:
            List of child Unit objects
        """
        # Verify mother unit exists
        mother_unit = self.unit_repo.get_unit_by_id(mother_unit_id)
        if not mother_unit:
            raise UnitNotFoundError(mother_unit_id)
        
        return self.unit_repo.get_child_units(mother_unit_id)
    
    def export_units_csv(self) -> str:
        """
        Export all units to CSV format.
        
        Returns:
            CSV string containing units data
        """
        csv_data = self.unit_repo.get_all_units_csv()
        logger.info("Exported units to CSV format")
        return csv_data
    
    def get_unit_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about units in the system.
        
        Returns:
            Dictionary containing unit statistics
        """
        try:
            hierarchy = self.unit_repo.get_unit_hierarchy()
            
            total_units = self._count_units_in_hierarchy(hierarchy)
            max_depth = self._calculate_max_depth(hierarchy)
            top_level_units = len(hierarchy)
            
            stats = {
                'total_units': total_units,
                'top_level_units': top_level_units,
                'max_hierarchy_depth': max_depth,
                'average_children_per_unit': total_units / top_level_units if top_level_units > 0 else 0
            }
            
            logger.info(f"Generated unit statistics: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"Failed to generate unit statistics: {e}")
            raise
    
    def _count_units_in_hierarchy(self, hierarchy: List[Dict[str, Any]]) -> int:
        """Count total units in hierarchy recursively."""
        count = len(hierarchy)
        for unit_dict in hierarchy:
            if unit_dict.get('children'):
                count += self._count_units_in_hierarchy(unit_dict['children'])
        return count
    
    def _calculate_max_depth(self, hierarchy: List[Dict[str, Any]], current_depth: int = 1) -> int:
        """Calculate maximum depth of unit hierarchy."""
        if not hierarchy:
            return current_depth - 1
        
        max_child_depth = current_depth
        for unit_dict in hierarchy:
            if unit_dict.get('children'):
                child_depth = self._calculate_max_depth(unit_dict['children'], current_depth + 1)
                max_child_depth = max(max_child_depth, child_depth)
        
        return max_child_depth


class RankService:
    """Service layer for rank management operations."""
    
    def __init__(self):
        self.rank_repo = RankRepository()
    
    def get_all_ranks(self) -> List[Rank]:
        """
        Get all available ranks.
        
        Returns:
            List of Rank objects
        """
        return self.rank_repo.get_all_ranks()
    
    def get_rank_details(self, rank_id: int) -> Rank:
        """
        Get details of a specific rank.
        
        Args:
            rank_id: ID of the rank
            
        Returns:
            Rank object
        """
        rank = self.rank_repo.get_rank_by_id(rank_id)
        if not rank:
            raise ValidationError(f"Rank not found with ID: {rank_id}")
        
        return rank
    
    def export_ranks_csv(self) -> str:
        """
        Export all ranks to CSV format.
        
        Returns:
            CSV string containing ranks data
        """
        csv_data = self.rank_repo.get_all_ranks_csv()
        logger.info("Exported ranks to CSV format")
        return csv_data
    
    def get_ranks_by_ids(self, rank_ids: List[int]) -> List[Rank]:
        """
        Get multiple ranks by their IDs.
        
        Args:
            rank_ids: List of rank IDs
            
        Returns:
            List of Rank objects (may be fewer than requested if some IDs are invalid)
        """
        ranks = []
        for rank_id in rank_ids:
            rank = self.rank_repo.get_rank_by_id(rank_id)
            if rank:
                ranks.append(rank)
            else:
                logger.warning(f"Rank ID {rank_id} not found")
        
        return ranks


class SapSymbolService:
    """Service layer for SAP symbol management operations."""
    
    def __init__(self):
        self.sap_symbol_repo = SapSymbolRepository()
    
    def get_all_sap_symbols(self) -> List[SapSymbol]:
        """
        Get all available SAP symbols.
        
        Returns:
            List of SapSymbol objects
        """
        return self.sap_symbol_repo.get_all_sap_symbols()
    
    def get_sap_symbol_details(self, symbol_id: str) -> SapSymbol:
        """
        Get details of a specific SAP symbol.
        
        Args:
            symbol_id: ID of the SAP symbol
            
        Returns:
            SapSymbol object
        """
        symbol = self.sap_symbol_repo.get_sap_symbol_by_id(symbol_id)
        if not symbol:
            raise ValidationError(f"SAP Symbol not found with ID: {symbol_id}")
        
        return symbol
    
    def export_sap_symbols_csv(self) -> str:
        """
        Export all SAP symbols to CSV format.
        
        Returns:
            CSV string containing SAP symbols data
        """
        csv_data = self.sap_symbol_repo.get_all_sap_symbols_csv()
        logger.info("Exported SAP symbols to CSV format")
        return csv_data
    
    def search_sap_symbols(self, search_term: str) -> List[SapSymbol]:
        """
        Search SAP symbols by symbol or allocation text.
        
        Args:
            search_term: Term to search for
            
        Returns:
            List of matching SapSymbol objects
        """
        if not search_term or len(search_term.strip()) < 2:
            return []
        
        # Get all symbols and filter (could be optimized with database search)
        all_symbols = self.sap_symbol_repo.get_all_sap_symbols()
        
        search_term_lower = search_term.lower().strip()
        matching_symbols = []
        
        for symbol in all_symbols:
            if (search_term_lower in symbol.symbol.lower() or 
                search_term_lower in symbol.allocation.lower()):
                matching_symbols.append(symbol)
        
        return matching_symbols
