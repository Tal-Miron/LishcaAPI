"""
Repositories package initialization.
Exports all repository classes for easy importing.
"""

from .contact_repository import ContactRepository
from .unit_repository import UnitRepository, RankRepository, SapSymbolRepository
from .mail_repository import MailRepository, UserSettingsRepository

__all__ = [
    'ContactRepository',
    'UnitRepository',
    'RankRepository',
    'SapSymbolRepository',
    'MailRepository',
    'UserSettingsRepository'
]