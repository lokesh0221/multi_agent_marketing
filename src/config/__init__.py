"""
Configuration Package
Contains system configuration and settings.
"""

from .config import settings, AGENT_TYPES, RESOURCE_URIS, HANDOFF_REASONS, ACTION_TYPES

__all__ = [
    'settings',
    'AGENT_TYPES',
    'RESOURCE_URIS', 
    'HANDOFF_REASONS',
    'ACTION_TYPES'
]
