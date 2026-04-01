"""Module de schémas pour la serialisaion JSON des données retournées par l'API"""
# pylint: disable=too-many-ancestors
# pylint: disable=too-few-public-methods

from .marshmallow import ma
from .models import (
    User,
    ActionLogs,
    Role,
)

class UserSchema(ma.SQLAlchemyAutoSchema):
    """Classe de schéma"""
    class Meta:
        """Metadonnées utilisées pour le schéma"""
        model = User
        load_instance = True
class RoleSchema(ma.SQLAlchemyAutoSchema):
    """Classe de schéma"""
    class Meta:
        """Metadonnées utilisées pour le schéma"""
        model = Role
        load_instance = True
class ActionLogSchema(ma.SQLAlchemyAutoSchema):
    """Classe de schéma"""
    class Meta:
        """Metadonnées utilisées pour le schéma"""
        model = ActionLogs
        load_instance = True

print(" - Loaded module : "+__name__)
