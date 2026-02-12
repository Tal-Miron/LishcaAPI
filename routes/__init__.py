"""
Routes package initialization.
"""

from .units import units_bp
from .contacts import contacts_bp
from .mail import mail_bp
from .attendees import attendees_bp

__all__ = ['units_bp', 'contacts_bp', 'mail_bp', 'attendees_bp']