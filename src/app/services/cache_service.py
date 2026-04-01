""" Cache Service"""
from enum import Enum, auto
from flask_caching import Cache
cache = Cache()

class ManualCacheKey(Enum):
    """Classe statique pour gérer les clés de cache manuelles non gérée par Flask automatiquement
    """
    TODO = auto()

## For console output
print(" - Loaded module : "+__name__)
