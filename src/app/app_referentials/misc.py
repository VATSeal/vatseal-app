"""Miscellaneous"""
# pylint: disable=too-few-public-methods
from enum import Enum

class ProcessingMode:
    """Static class for data processing modes"""
    CREATE="create"
    UPDATE="update"
    DELETE="delete"

class UserType(str, Enum):
    """
    Enum class to manage user types.
    """
    INTERNAL = "internal"
    EXTERNAL = "external"

class ActionLogDetailsType:
    """Static class for ActionLogs"""
    CREATE_TABLE_ROW = "create_table_row"
    CREATE_BULK_TABLE_ROWS = "create_bulk_table_rows"
    UPDATE_TABLE_ROW = "update_table_row"
    DELETE_TABLE_ROW = "delete_table_row"
    DELETE_BULK_TABLE_ROWS = "delete_bulk_table_rows"

class AssetType:
    """Static class for differentiating asset types"""
    CSS = "css"
    JS = "js"

class PageMode:
    """Static class for edit mode page"""
    EDIT = "edit"

## For console output
print(" - Loaded module : "+__name__)
