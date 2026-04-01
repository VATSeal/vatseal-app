"""Module de gestion des rôles"""
from datetime import datetime,timezone
from sqlalchemy.sql import text
from app.database.db_conn import db
from app.database.models import Role
from app.database.schemas import RoleSchema
from app.database.serializer import serialize_db_object_from_schema
from app.app_referentials.roles import PROTECTED_ROLES
from app.app_referentials.messages import Messages
from app.database.db_helpers import raw_sql_execute_get_rows_with_names
from app.core.exceptions import BusinessError
from app.services.actionlogs_service import ActionLogService

class RoleService:
    """Roles management class"""

    NON_DELETABLE_ROLES = ["admin"]

    def get_all_roles_with_wandering_ones(self) -> list[dict]:
        """Retrieve the list of roles including those that are assigned but do not actually exist in the referential
        """

        raw_sql = """
        SELECT
            ref_tag ,
            name ,
            description ,
            created_at ,
            updated_at ,
            affected_tag ,
            usage_count
        FROM get_zvalue_roles_including_wandering_ones() order by ref_tag asc
        """

        rows = raw_sql_execute_get_rows_with_names(db.session.execute(text(raw_sql)))

        return rows

    def get_all_roles(self):
        """Récupère tous les rôles

        Returns:
            _type_: _description_
        """
        rows = db.session.query(Role).order_by(Role.tag).all()

        return rows

    def get_role_and_usagecount_by_tag(self, role_tag: str) -> dict:
        """
        Retrieve a role and its usage count by its tag.

        Args:
            role_tag (str): The tag of the role to retrieve.

        Returns:
            dict: A dictionary containing the role details and its usage count if found, otherwise None.
        """
        raw_sql = """
        SELECT
            ref_tag ,
            name ,
            description ,
            created_at ,
            updated_at ,
            affected_tag ,
            usage_count
        FROM get_zvalue_roles_including_wandering_ones()
        WHERE ref_tag = :role_tag
        """
        rows = raw_sql_execute_get_rows_with_names(db.session.execute(text(raw_sql), {"role_tag":role_tag}))
        item = None
        if rows is not None and len(rows)> 0:
            item = rows[0]

        return item

    def get_role_by_tag(self, role_tag: str, serialize: bool = True) -> [dict|Role]:
        """
        Retrieve a role by its tag.

        Args:
            role_tag (str): The tag of the role to retrieve.
            serialize (bool, optional): If True, serialize the role object to a dictionary. Defaults to True.

        Returns:
            dict|Role: The role object or its serialized dictionary representation if found, otherwise None.
        """
        role = db.session.query(Role).filter_by(tag=role_tag).first()
        if serialize:
            return serialize_db_object_from_schema(RoleSchema, role, many=False)
        return role

    def update_role(self, role_data : dict, commit=True):
        """
        Update the details of an existing role.

        Args:
            role_base_object (Role): The role object containing updated details.
            commit (bool, optional): If True, commit the transaction after updating the role. Defaults to True.

        Returns:
            None
        """
        # Update date updated
        role_obj = self.get_role_by_tag(role_data.get("tag"), False)
        role_obj.description = role_data.get("description")
        role_obj.name = role_data.get("name")
        role_obj.updated_at = datetime.now(timezone.utc).astimezone()

        if commit:
            db.session.commit()

    def log_update_role(self, user_id, role_data : dict, commit : bool = True):
        """
        Log the update action for a role.

        Args:
            user_id (int): The ID of the user performing the update action.
            role_data (dict): A dictionary containing the updated role details.
            commit (bool, optional): If True, commit the transaction after logging the action. Defaults to True.

        Returns:
            None
        """

        ActionLogService().log_action_table_row_update(user_id, Role.__table__.name, role_data, commit)

    def delete_role(self, role_tag : dict, commit : bool =True):
        """
        Delete a role by its tag.

        Args:
            role_tag (str): The tag of the role to be deleted.
            commit (bool, optional): If True, commit the transaction after deleting the role. Defaults to True.

        Returns:
            None
        """
        db.session.query(Role).filter(Role.tag == role_tag).delete()
        if commit:
            db.session.commit()

    def log_delete_role(self, user_id, role_data : dict, commit : bool = True):
        """
        Log the delete action for a role.

        Args:
            user_id (int): The ID of the user performing the delete action.
            role_data (dict): A dictionary containing the details of the role being deleted.
            commit (bool, optional): If True, commit the transaction after logging the action. Defaults to True.

        Returns:
            None
        """

        ActionLogService().log_action_table_row_delete(user_id, Role.__table__.name, role_data, commit)

    def create_role(self, role_data: dict, serialize : bool = True, commit : bool = True) -> [dict|Role]:
        """
        Create a new role.

        Args:
            role_tag (str): The tag of the role to be created.
            role_name (str): The name of the role to be created.
            role_description (str): The description of the role to be created.
            serialize (bool, optional): If True, return the serialized dictionary representation of the role. Defaults to True.
            commit (bool, optional): If True, commit the transaction after creating the role. Defaults to True.

        Returns:
            dict|Role: The newly created role object or its serialized dictionary representation.
        """
        new_role_object = Role(**role_data)
        db.session.add(new_role_object)
        if commit:
            db.session.commit()
        if serialize:
            return serialize_db_object_from_schema(RoleSchema, new_role_object, many=False)
        return new_role_object

    def log_create_role(self, user_id : int, role_data : dict, commit : bool = True) -> None:
        """
        Log the creation action for a role.

        Args:
            user_id (int): The ID of the user performing the create action.
            role_data (dict): A dictionary containing the role details.
            commit (bool, optional): If True, commit the transaction after logging the action. Defaults to True.

        Returns:
            None
        """

        ActionLogService().log_action_table_row_create(user_id, Role.__table__.name, role_data, commit)

    def check_roles_existence(self, role_tags: list[str]) -> None:
        """
        Check if the given role tags exist in the database.

        Args:
            role_tags (list[str]): A list of role tags to check for existence.

        Raises:
            BusinessError: If any of the role tags do not exist in the database.
        """
        all_roles_objects = self.get_all_roles()
        ref_role_tags = [role.tag for role in all_roles_objects]
        for role in role_tags:
            if role not in ref_role_tags:
                raise BusinessError(Messages.ROLES_ROLE_NOT_EXISTS.format(
                    role = role
                ))

    def check_roles_are_not_protected(self, role_tags: list[str]) -> None:
        """
        Check if the given role tags are not protected.

        Args:
            role_tags (list[str]): A list of role tags to check.

        Raises:
            BusinessError: If any of the role tags are protected and cannot be assigned.
        """
        for role in role_tags:
            for p_role in PROTECTED_ROLES:
                if p_role == role:
                    raise BusinessError(Messages.ROLES_ROLE_PROETCTED_CANNOT_BE_ASSIGNED.format(
                        role = p_role
                    ))

## For console output
print(" - Loaded module : "+__name__)
