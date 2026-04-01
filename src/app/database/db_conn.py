"""Module dédié a la base de données"""
#pylint: disable=unused-argument
import re
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.ext.automap import automap_base

db = SQLAlchemy()

Base = automap_base()

# Used to override classical behavior
# See : https://docs.sqlalchemy.org/en/20/orm/extensions/automap.html#sqlalchemy.ext.automap.classname_for_table
def camelize_classname(base, tablename, table):
    """
    Convert a table name to a camelized class name.

    Args:
        base (Any): The base class.
        tablename (str): The name of the table.
        table (Table): The Table object.

    Returns:
        str: The camelized class name.

    Example:
        'words_and_underscores' -> 'WordsAndUnderscores'
    """

    return str(
        tablename[0].upper()
        + re.sub(
            r"_([a-z])",
            lambda m: m.group(1).upper(),
            tablename[1:],
        )
    )

print(" - Loaded module : "+__name__)
