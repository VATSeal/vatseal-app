"""Module dedicated to activity logging"""
from sqlalchemy.sql import text
from app.database.db_conn import db
from app.database.db_helpers import raw_sql_execute_get_rows_with_names
from app.database.models import ActionLogs
from app.core.flask_thread import FlaskThread
from app.app_referentials.misc import ActionLogDetailsType
from app.helpers.dict_helpers import convert_uuids_as_strings

class ActionLogService:
    """Class that logs activities"""

    def get_all(self):
        """Retrieve all actions

        Returns:
            _type_: List of logged actions
        """
        raw_sql = """
        SELECT 
            a.created_at,
            a.user_id,
            a.details,
            u.id,
            u.firstname,
            u.lastname,
            TEXT(u.lastname || ' ' || u.firstname) AS user_displayed_name
        FROM 
        action_logs a
        LEFT OUTER JOIN "user" u ON u.id = a.user_id 
        ORDER BY created_at DESC
        ;
        """
        rows = raw_sql_execute_get_rows_with_names(db.session.execute(text(raw_sql)))
        return rows

    def __log_action(self, action_log_data: dict, commit : bool = True, exec_async: bool = True) -> FlaskThread:
        """Logs the action in db

        Args:
            user_id (int): User identifier
            details (dict): Action details depending on the type of action
            created_at (datetime, optional): Action date, if None the current DateTime is used. Defaults to None.
            commit (bool, optional): Commit the transaction. Defaults to True.
        """
        def __inner_log_action(action_log_data: dict, commit : bool = True, exec_async: bool = True):

            # Clean UUIDs in action_log_data.details by converting them to strings. This can be in a field or nested field, which can be a dict or a list of dicts.
            convert_uuids_as_strings(action_log_data.get('details', {}))

            new_action_log = ActionLogs(**action_log_data)
            #new_action_log.created_at = created_at = datetime.now(timezone.utc).astimezone()
            # print(f"Action log : {action_log_data}")
            db.session.add(new_action_log)

            # Will always commit if is async because the session seems not to be the same even if app_context is the same
            if exec_async or (not exec_async and commit) :
                db.session.commit()

        thread = FlaskThread(target=__inner_log_action, args=(action_log_data, commit,))
        thread.start()
        if not exec_async:
            thread.join()
        return thread

    def __forge_base_action_log(self, user_id : int) -> dict:
        action_log = {
            # created_at should be defined by DB at insert time
            "user_id" : user_id,
            "details" : {}
        }
        return action_log

    def __forge_base_action_log_table_row_create_details(self, table_name : str, created_data : dict) -> dict:
        action_log_details = {
            "action" : ActionLogDetailsType.CREATE_TABLE_ROW,
            "target_table" : table_name,
            "created_data" : created_data
        }
        return action_log_details

    def __forge_base_action_log_table_rows_bulk_create_details(self, table_name : str, created_data : list[dict]) -> dict:
        action_log_details = {
            "action" : ActionLogDetailsType.CREATE_BULK_TABLE_ROWS,
            "target_table" : table_name,
            "created_data" : created_data
        }
        return action_log_details

    def __forge_base_action_log_table_row_update_details(self, table_name : str, updated_data : dict) -> dict:
        action_log_details = {
            "action" : ActionLogDetailsType.UPDATE_TABLE_ROW,
            "target_table" : table_name,
            "updated_data" : updated_data
        }
        return action_log_details

    def __forge_base_action_log_table_row_delete_details(self, table_name : str, deleted_data : dict) -> dict:
        action_log_details = {
            "action" : ActionLogDetailsType.DELETE_TABLE_ROW,
            "target_table" : table_name,
            "deleted_data" : deleted_data
        }
        return action_log_details

    def __forge_base_action_log_table_rows_bulk_delete_details(self, table_name : str, deleted_data : list[dict]) -> dict:
        action_log_details = {
            "action" : ActionLogDetailsType.DELETE_BULK_TABLE_ROWS,
            "target_table" : table_name,
            "deleted_data" : deleted_data
        }
        return action_log_details

    def log_action_table_row_update(self, user_id : int, table_name : str, updated_data : dict, commit: bool = True):
        """
        Log the update of a table row

        Args:
            user_id (int): The ID of the user performing the update action.
            table_name (str): The name of the table where the row was updated.
            updated_data (dict): A dictionary containing the updated row details.
            commit (bool, optional): If True, commit the transaction after logging the action. Defaults to True.

        Returns:
            None
        """
        action_log_data = self.__forge_base_action_log(user_id)
        action_log_data["details"] = self.__forge_base_action_log_table_row_update_details(table_name, updated_data)
        self.__log_action(action_log_data, commit)

    def log_action_table_row_create(self, user_id : int, table_name : str, created_data : dict, commit: bool = True):
        """Log the creation of a table row

        Args:
            user_id (int): The user who did the action
            table_name (str): The table name where the row was created
            created_data (dict): The data for the creation
            commit (bool, optional): Commit to DB. Defaults to True.
        """
        # Forge the action_log details
        action_log_data = self.__forge_base_action_log(user_id)
        action_log_data["details"] = self.__forge_base_action_log_table_row_create_details(table_name, created_data)
        self.__log_action(action_log_data, commit, False)

    def log_action_table_row_delete(self, user_id : int, table_name : str, deleted_data : dict, commit: bool = True):
        """
        Log the deletion of a table row

        Args:
            user_id (int): The ID of the user performing the delete action.
            table_name (str): The name of the table where the row was deleted.
            deleted_data (dict): A dictionary containing the deleted row details.
            commit (bool, optional): If True, commit the transaction after logging the action. Defaults to True.

        Returns:
            None
        """
        action_log_data = self.__forge_base_action_log(user_id)
        action_log_data["details"] = self.__forge_base_action_log_table_row_delete_details(table_name, deleted_data)
        self.__log_action(action_log_data, commit)

    def log_action_table_rows_bulk_delete(self, user_id : int, table_name : str, deleted_data : dict, commit: bool = True):
        """
        Log the deletion of a table row

        Args:
            user_id (int): The ID of the user performing the delete action.
            table_name (str): The name of the table where the row was deleted.
            deleted_data (dict): A dictionary containing the deleted row details.
            commit (bool, optional): If True, commit the transaction after logging the action. Defaults to True.

        Returns:
            None
        """
        action_log_data = self.__forge_base_action_log(user_id)
        action_log_data["details"] = self.__forge_base_action_log_table_rows_bulk_delete_details(table_name, deleted_data)
        self.__log_action(action_log_data, commit)

    def log_action_table_rows_bulk_create(self, user_id : int, table_name : str, created_data : list[dict], commit: bool = True):
        """
        Log the creation of multiple table rows

        Args:
            user_id (int): The ID of the user performing the create action.
            table_name (str): The name of the table where the rows were created.
            created_data (list[dict]): A list of dictionaries, each containing the details of a created row.
            commit (bool, optional): If True, commit the transaction after logging the action. Defaults to True.

        Returns:
            None
        """
        action_log_data = self.__forge_base_action_log(user_id)
        action_log_data["details"] = self.__forge_base_action_log_table_rows_bulk_create_details(table_name, created_data)
        self.__log_action(action_log_data, commit)

## For console output
print(" - Loaded module : "+__name__)
