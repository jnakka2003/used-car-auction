"""Process 7.0 Administer System (UR-14, UR-15, docs/04 sections 5.10 and 5.11)."""

import pymysql
from werkzeug.security import generate_password_hash

from app.db import query_all, query_one, transaction
from app.services import validators as v

ROLES = ("Sales Staff", "Sales Manager", "Administrator")

MESSAGES = {
    "employee_email_taken": "An employee account with this email already exists.",
    "role_required": "Choose a role.",
    "self_demote": "You can't deactivate or demote your own account.",
    "last_admin": "At least one active administrator is required.",
    "work_email_required": "Enter the work email address.",
    "DefaultBidIncrement": "Default bid increment must be a number from 1.00 to 999999.99.",
    "SecondChanceHours": "Second chance hours must be a whole number from 1 to 168.",
    "description_long": "Description must be 255 characters or fewer.",
}


# ---- Employees (UR-14) --------------------------------------------------------------------

def list_employees():
    return query_all("""SELECT EmployeeID, FirstName, LastName, WorkEmail, WorkPhone, RoleCode, CreatedAt, IsActive
                        FROM EMPLOYEE ORDER BY IsActive DESC, FIELD(RoleCode, 'Administrator', 'Sales Manager', 'Sales Staff'),
                                 LastName, FirstName""")


def get_employee(employee_id):
    return query_one("""SELECT EmployeeID, FirstName, LastName, WorkEmail, WorkPhone, RoleCode, IsActive
                        FROM EMPLOYEE WHERE EmployeeID = %s""", (employee_id,))


def validate_employee(form, is_new):
    """Form 5.10. Returns (clean, errors)."""
    clean, errors = {}, {}
    clean["FirstName"], errors["FirstName"] = v.validate_name(form.get("FirstName"), "first name")
    clean["LastName"], errors["LastName"] = v.validate_name(form.get("LastName"), "last name")
    clean["WorkEmail"], errors["WorkEmail"] = v.validate_email(form.get("WorkEmail"))
    if errors["WorkEmail"] == v.message("email_required"):
        errors["WorkEmail"] = MESSAGES["work_email_required"]
    phone = v.clean(form.get("WorkPhone"))
    if phone:
        clean["WorkPhone"], errors["WorkPhone"] = v.validate_phone(phone)
    else:
        clean["WorkPhone"] = None
    clean["RoleCode"] = v.clean(form.get("RoleCode"))
    if clean["RoleCode"] not in ROLES:
        errors["RoleCode"] = MESSAGES["role_required"]
    clean["IsActive"] = bool(form.get("IsActive")) if not is_new else True
    password = form.get("Password") or ""
    if is_new or password:
        if len(password) < v.PASSWORD_MIN:
            errors["Password"] = v.message("password_short")
        clean["Password"] = password
    return clean, {k: m for k, m in errors.items() if m}


def save_employee(clean, employee_id=None, acting_id=None):
    """Insert or update. Returns (employee_id, errors). The last-administrator
    and self-demotion rules are checked under a lock on the administrator rows,
    so two admins can't demote each other at the same moment."""
    try:
        with transaction() as cur:
            if employee_id:
                if employee_id == acting_id and (not clean["IsActive"] or clean["RoleCode"] != "Administrator"):
                    return employee_id, {"IsActive": MESSAGES["self_demote"]}
                cur.execute("""SELECT EmployeeID FROM EMPLOYEE WHERE RoleCode = 'Administrator' AND IsActive = 1
                               FOR UPDATE""")
                admins = {r["EmployeeID"] for r in cur.fetchall()}
                losing_admin = employee_id in admins and (not clean["IsActive"] or clean["RoleCode"] != "Administrator")
                if losing_admin and len(admins) <= 1:
                    return employee_id, {"IsActive": MESSAGES["last_admin"]}
                cur.execute("""UPDATE EMPLOYEE SET FirstName = %s, LastName = %s, WorkEmail = %s, WorkPhone = %s,
                                      RoleCode = %s, IsActive = %s WHERE EmployeeID = %s""",
                            (clean["FirstName"], clean["LastName"], clean["WorkEmail"], clean["WorkPhone"],
                             clean["RoleCode"], clean["IsActive"], employee_id))
                if clean.get("Password"):
                    cur.execute("UPDATE EMPLOYEE SET PasswordHash = %s WHERE EmployeeID = %s",
                                (generate_password_hash(clean["Password"]), employee_id))
                return employee_id, {}
            cur.execute("""INSERT INTO EMPLOYEE (FirstName, LastName, WorkEmail, WorkPhone, RoleCode, PasswordHash)
                           VALUES (%s, %s, %s, %s, %s, %s)""",
                        (clean["FirstName"], clean["LastName"], clean["WorkEmail"], clean["WorkPhone"],
                         clean["RoleCode"], generate_password_hash(clean["Password"])))
            return cur.lastrowid, {}
    except pymysql.err.IntegrityError as error:
        if error.args and error.args[0] == 1062:
            return employee_id, {"WorkEmail": MESSAGES["employee_email_taken"]}
        raise


# ---- System settings (UR-15) ------------------------------------------------------------------

def list_settings():
    return query_all("""SELECT s.SettingID, s.SettingName, s.SettingValue, s.SettingDescription, s.UpdatedAt,
                               e.FirstName, e.LastName
                        FROM SYSTEM_SETTING s JOIN EMPLOYEE e ON e.EmployeeID = s.UpdatedByEmployeeID
                        ORDER BY s.SettingName""")


def validate_setting(name, value, description):
    """Form 5.11. Returns (clean_value, clean_description, errors)."""
    from decimal import Decimal

    errors = {}
    value = v.clean(value)
    if name == "DefaultBidIncrement":
        amount = v.parse_money(value)
        if amount is None or not Decimal("1.00") <= amount <= Decimal("999999.99"):
            errors["SettingValue"] = MESSAGES[name]
        else:
            value = f"{amount:.2f}"
    elif name == "SecondChanceHours":
        if not value.isdigit() or not 1 <= int(value) <= 168:
            errors["SettingValue"] = MESSAGES[name]
        else:
            value = str(int(value))
    description = v.clean(description) or None
    if description and len(description) > 255:
        errors["SettingDescription"] = MESSAGES["description_long"]
    return value, description, errors


def update_setting(name, value, description, employee_id):
    """Each save records who changed it and when (UpdatedByEmployeeID, UpdatedAt)."""
    with transaction() as cur:
        return cur.execute("""UPDATE SYSTEM_SETTING SET SettingValue = %s, SettingDescription = %s,
                                     UpdatedByEmployeeID = %s, UpdatedAt = UTC_TIMESTAMP(6)
                              WHERE SettingName = %s""", (value, description, employee_id, name))
