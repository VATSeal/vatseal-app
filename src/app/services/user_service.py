"""Module UserService """
#pylint: disable = too-many-arguments, too-few-public-methods
import hashlib
from enum import Enum
from typing import Union
from datetime import datetime, timezone
from sqlalchemy.sql import text
from app.database.db_conn import db
from app.database.models import User
from app.database.schemas import UserSchema
from app.database.db_helpers import (
    raw_sql_execute_get_rows_with_names,
    set_explicit_db_null_fields_when_value_is_none,
    map_fields,
    set_explicit_db_null_fields_when_value_is_none_or_empty_dict
)
from app.database.serializer import serialize_db_object_from_schema
from app.helpers.string_helpers import is_valid_email, generate_password
from app.helpers.role_helpers import extract_protected_roles
from app.services.actionlogs_service import ActionLogService
from app.services.role_service import RoleService
from app.app_referentials.messages import Messages
from app.core.exceptions import BusinessError


class LoginChallengeStatus(str, Enum):
    """Enum for Login challenge status"""
    LOGIN_OK = "LOGIN_OK"
    UNKNONWN_EMAIL = "UNKNONWN_EMAIL"
    INCORRECT_PASSWORD = "INCORRECT_PASSWORD"

class LoginAttemptResult:
    """Class used to represent a login attempt"""

    user = None
    status = None

    def __init__(self, user, status):
        self.user = user
        self.status = status

    def __repr__(self):
        user_descr = "None" if self.user is None else f"{self.user.get('email')}"
        return f"<LoginChallengeResult:user({user_descr})|status({self.status})>"

class UserService:
    """UserService class that exposes methods for manipulating users
    """

    def login_attempt(self, email: str, password: str) -> LoginAttemptResult:
        """Make a login attempt using email & password

        Args:
            email (str): Email
            password (str): Password

        Returns:
            LoginChallengeResult: Login attempt result
        """

        email = email.strip()
        password = password.strip()

        if(email == "" or password == ""):
            print("DirectReturn empty vars")
            return LoginAttemptResult(None, LoginChallengeStatus.UNKNONWN_EMAIL)

        hash_to_challenge = self.get_hash_for_auth_attempt(email, password)

        #print("hashtochallenge:"+hash_to_challenge)

        # Try to get user from DB if exists
        user = self.get_user_by_email(email)

        if not user:
            return LoginAttemptResult(None, LoginChallengeStatus.UNKNONWN_EMAIL)

        # User exists but is the password correct ?
        if hash_to_challenge!= user.get("sha_pass") :
            return LoginAttemptResult(None, LoginChallengeStatus.INCORRECT_PASSWORD)

        return LoginAttemptResult(user, LoginChallengeStatus.LOGIN_OK)

    def get_hash_for_auth_attempt(self, email: str, password: str) -> str:
        """_summary_

        Args:
            email (str): _description_
            password (str): _description_

        Returns:
            str: _description_
        """
        CYCLES = 4 # NEEVER CHANGE THIS !!!!!!

        clear_seed = email+":"+password
        #print("clearseed: "+clear_seed)

        hex_out = hashlib.sha512(str.encode(clear_seed)).hexdigest()
        #print(" hashseed: "+hex_out)

        for _ in range(CYCLES-1):
            hex_out = hashlib.sha512(str.encode(hex_out)).hexdigest()
            #print(f" iter {c} : " + hex_out)

        return hex_out

    def get_all_users(self) -> list[dict]:
        """Get all users as dict

        Returns:
            list[dict]: List of all users (as user under dict form including role display_name)
        """

        raw_sql = """
        SELECT
            u.id,
            u.email,
            u.firstname,
            u.lastname,
            u.sha_pass,
            u.sha_pass_reset_data,
            u.roles,
            u.created_at,
            u.updated_at,
            CASE
                WHEN u.roles IS NULL OR u.roles = '[]'::jsonb THEN NULL
                ELSE json_agg(json_build_object('role_tag', r.tag, 'role_display_name', r."name"))
            END AS roles_with_display_names
        FROM
            public."user" u
        LEFT OUTER JOIN
            jsonb_array_elements_text(u.roles) AS r_tag ON TRUE
        LEFT OUTER JOIN
            public."role" r ON r.tag = r_tag
        GROUP BY
            u.id, u.email, u.firstname, u.lastname, u.sha_pass, u.sha_pass_reset_data, u.roles, u.created_at, u.updated_at
        """

        rows = raw_sql_execute_get_rows_with_names(db.session.execute(text(raw_sql)))

        return rows

    def get_user_by_id(self, user_id: int, serialize : bool = True) -> User:
        """Get a user by its ID

        Args:
            user_id (int): User ID

        Returns:
            User: User object
        """
        user_id = int(user_id)
        user  = db.session.query(User).where(User.id == user_id).first()
        if serialize:
            return serialize_user(user)
        return user

    def get_user_by_api_key(self, api_key: str, serialize : bool = True) -> User:
        """Get a user by its ID

        Args:
            user_id (int): User ID

        Returns:
            User: User object
        """
        user  = db.session.query(User).where(User.api_key == api_key).first()
        if serialize:
            return serialize_user(user)
        return user

    def get_user_by_email(self, email: str, serialize: bool = True) -> dict|User:
        """Get a user by its email

        Args:
            email (str): User eMail

        Returns:
            User: User object
        """

        user = db.session.query(User).where(User.email == email).first()
        if user is None:
            return {}
        if serialize:
            return serialize_user(user)
        return user

    def check_user_data(self, email: str, firstname: str, lastname: str):
        """
        Check user data for validity.

        Args:
            email (str): The email address of the user.
            firstname (str): The first name of the user.
            lastname (str): The last name of the user.

        Raises:
            BusinessError: If the first name is empty.
            BusinessError: If the last name is empty.
            BusinessError: If the email is empty.
            BusinessError: If the email format is invalid.
        """
        if not firstname or firstname == "":
            raise BusinessError(Messages.GENERIC_FIELD_IS_EMPTY.format(
                field_name = "PRÉNOM")
            )
        if not lastname or lastname == "":
            raise BusinessError(Messages.GENERIC_FIELD_IS_EMPTY.format(
                field_name = "NOM")
            )
        if not email or email == "":
            raise BusinessError(Messages.GENERIC_FIELD_IS_EMPTY.format(
                field_name = "EMAIL")
            )
        if not is_valid_email(email):
            raise BusinessError(Messages.USERS_USER_EMAIL_IS_NOT_VALID.format(
                email = email)
            )

    def make_checks_and_create_user(self, email: str, firstname: str, lastname: str, password: str, assigned_roles: dict) -> dict:
        """
        Create a new user after performing necessary checks.

        Args:
            email (str): The email address of the user.
            firstname (str): The first name of the user.
            lastname (str): The last name of the user.
            password (str): The password for the user. If not provided, a random password will be generated.
            assigned_roles (dict): A dictionary of roles to be assigned to the user.

        Returns:
            dict: A dictionary containing the new user's data and the generated password (if applicable).

        Raises:
            BusinessError: If the email is already associated with an existing user.
            BusinessError: If any of the provided roles do not exist.
        """
        # Basic verifications
        self.check_user_data(email, firstname, lastname)

        # Check if the user already exists (email)
        user_by_mail = self.get_user_by_email(email)
        if user_by_mail:
            raise BusinessError(Messages.USERS_USER_WITH_EMAIL_ALREADY_EXISTS.format(
                email = email
            ))

        # Clean data like we want
        lastname = lastname.upper()
        firstname = firstname.capitalize()

        # Generate password if needed
        generated_password = ""
        if not password:
            generated_password = password = generate_password(24)

        # Check assigned_roles exists in the referential
        rs = RoleService()
        rs.check_roles_existence(assigned_roles)

        # Generate Hash for password
        user_sha_hash = self.get_hash_for_auth_attempt(email, password)

        # Create new user
        user_data = {
            "email": email,
            "firstname": firstname,
            "lastname": lastname,
            "sha_pass": user_sha_hash,
            "roles": None if not assigned_roles else assigned_roles
        }

        new_user = self.create_user(user_data)

        return new_user, generated_password

    def create_user(self, user_data: dict, serialize: bool = True, commit: bool = True) -> Union[User, dict]:
        """Creates a new user

        Args:
            email (str): _description_
            firstname (str): User firstname
            lastname (str): User lastname
            user_pass_hash (str): USer hashed password
            roles (list[str]): Roles list
            commit (bool, optional): Commits in db. Defaults to True.

        Returns:
            User: User object
        """
        user_data = set_explicit_db_null_fields_when_value_is_none(user_data, ["roles"])
        new_user = User(**user_data)
        new_user.created_at = datetime.now(timezone.utc).astimezone()
        db.session.add(new_user)
        if commit:
            db.session.commit()

        if serialize:
            return serialize_db_object_from_schema(UserSchema, new_user, many=False)
        return new_user

    def log_create_user(self, creator_user_id : int, user_data: dict, commit: bool = True) -> None :
        """
        Logs the creation of a new user in the action logs.

        Args:
            creator_user_id (int): The ID of the user who created the user.
            user_data (dict): A dictionary containing the user's data.
            commit (bool, optional): Whether to commit the log entry to the database. Defaults to True.
        """
        als = ActionLogService()
        als.log_action_table_row_create(creator_user_id, User.__table__.name, user_data, commit)

    def make_checks_and_update_user(self, user_id: int, email: str, firstname: str, lastname: str, password: str, assigned_roles: dict) -> dict:
        """
        Perform checks and update user information.

        Args:
            user_id (int): The ID of the user to update.
            email (str): The new email of the user.
            firstname (str): The new first name of the user.
            lastname (str): The new last name of the user.
            password (str): The new password of the user.
            assigned_roles (dict): The roles to assign to the user.

        Returns:
            dict: The updated user information.

        Raises:
            ValueError: If the user_id is not an integer.
            BusinessError: If the user does not exist, if the email is invalid, 
                           if the roles do not exist, or if protected roles are assigned.
        """
        # Basic verifications
        self.check_user_data(email, firstname, lastname)

        if not user_id.isdigit():
            raise ValueError(Messages.API_DATA_IS_NOT_INTEGER.format(value = user_id))

        # Get the user using the provided ID
        user = self.get_user_by_id(user_id, False)
        if not user:
            raise BusinessError(Messages.USERS_USER_DOES_NOT_EXIST.format(
                user_id = user_id
            ))

        # Clean data like we want
        lastname = lastname.upper()
        firstname = firstname.capitalize()

        # Update fields
        user.firstname = firstname
        user.lastname = lastname

        # If password is not empty update the password
        if password :
            new_hash = self.get_hash_for_auth_attempt(user.email, password)
            user.sha_pass = new_hash

        # Check assigned_roles exists in the referential
        rs = RoleService()
        rs.check_roles_existence(assigned_roles)

        # Check that protected roles are not set
        rs.check_roles_are_not_protected(assigned_roles)


        # Forge the new role list
        # Add protected roles if used had any previously
        updated_user_roles = []
        user_protected_roles = extract_protected_roles(user.roles)
        for u_p_role in user_protected_roles:
            updated_user_roles.append(u_p_role)
        # Add provided roles in the update
        for assigned_role in assigned_roles:
            updated_user_roles.append(assigned_role)
        # Assign new roles to the user object
        user.roles = updated_user_roles

        # Replace None with null() sqlalchemy
        #   in order to get a real NULL value in PostgreSQL
        user = set_explicit_db_null_fields_when_value_is_none_or_empty_dict(user, ["roles"])

        # Save updates in DB
        db.session.commit()

        # Serialize before return
        user = serialize_user(user)
        return user

    def update_user_from_dict(self, user_id: int, user_data : dict, commit: bool = True):
        """
        Updates an existing user with the provided data.

        Args:
            user_id (int): The ID of the user to update.
            user_data (dict): A dictionary containing the user's updated data.
            commit (bool, optional): Whether to commit the changes to the database. Defaults to True.

        Returns:
            None
        """
        user = self.get_user_by_id(user_id, False) # gets the real instance not serialiqzed
        map_fields(user, user_data)
        if commit:
            db.session.commit()

    def log_update_user(self, creator_user_id : int, user_dict_or_object : Union[dict, User], commit : bool = True):
        """
        Logs the update of an existing user in the action logs.

        Args:
            creator_user_id (int): The ID of the user who performed the update.
            user_dict_or_object (Union[dict, User]): The updated user data, either as a dictionary or a User object.
            commit (bool, optional): Whether to commit the log entry to the database. Defaults to True.
        """
        if isinstance(user_dict_or_object, User):
            user_dict_or_object = serialize_user(user_dict_or_object)
        ActionLogService().log_action_table_row_update(creator_user_id, User.__table__.name, user_dict_or_object, commit)

def serialize_user(user : User) -> dict :
    """
    Serialize a User object into a dictionary.

    Args:
        user (User): The User object to serialize.

    Returns:
        dict: A dictionary representation of the User object.
    """
    if not isinstance(user, User):
        raise TypeError("Expected user to be of type User")
    return serialize_db_object_from_schema(UserSchema, user, many = False)

## For console output
print(" - Loaded module : "+__name__)
