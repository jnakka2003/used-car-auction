"""Administration (T-40, UR-14, UR-15, docs/04 5.10 and 5.11) and the manual close button."""

from conftest import fetch_one, run_sql


def text(r):
    return r.get_data(as_text=True)


NEW = {"FirstName": "Jamie", "LastName": "Fox", "WorkEmail": "Jamie@Demo.test", "WorkPhone": "603-555-0199",
       "RoleCode": "Sales Staff", "Password": "long-enough-1"}


def test_create_employee(as_admin, seeded):
    response = as_admin.post("/admin/employees/new", data=NEW)
    assert response.status_code == 302
    row = fetch_one(seeded, "SELECT * FROM EMPLOYEE WHERE WorkEmail = 'jamie@demo.test'")
    assert row["RoleCode"] == "Sales Staff" and row["WorkPhone"] == "6035550199" and row["IsActive"]
    assert row["PasswordHash"] != NEW["Password"]
    assert f"Employee #{row['EmployeeID']} saved as Sales Staff." in text(as_admin.get("/admin/employees"))


def test_t40_duplicate_email_and_field_errors(as_admin):
    response = as_admin.post("/admin/employees/new", data={**NEW, "WorkEmail": "staff@demo.test"})
    assert response.status_code == 400 and "An employee account with this email already exists." in text(response)
    response = as_admin.post("/admin/employees/new", data={**NEW, "RoleCode": "", "Password": "short", "WorkPhone": "12"})
    html = text(response)
    assert "Choose a role." in html and "Password must be at least 10 characters." in html
    assert "Phone number must be 10 to 15 digits." in html


def test_t40_self_deactivate_and_demote(as_admin, seeded):
    base = {"FirstName": "Avery", "LastName": "Kim", "WorkEmail": "admin@demo.test", "RoleCode": "Administrator"}
    response = as_admin.post("/admin/employees/1/edit", data=base)        # IsActive unticked
    assert "You can&#39;t deactivate or demote your own account." in text(response)
    response = as_admin.post("/admin/employees/1/edit", data={**base, "RoleCode": "Sales Manager", "IsActive": "1"})
    assert "You can&#39;t deactivate or demote your own account." in text(response)
    assert fetch_one(seeded, "SELECT RoleCode, IsActive FROM EMPLOYEE WHERE EmployeeID = 1") == \
        {"RoleCode": "Administrator", "IsActive": True}


def test_t40_last_admin(as_admin, seeded):
    # With two active admins, one may demote the other.
    run_sql(seeded, "UPDATE EMPLOYEE SET RoleCode = 'Administrator' WHERE EmployeeID = 2")
    from conftest import sign_in_as
    sign_in_as(as_admin, "employee", 2)
    ok = as_admin.post("/admin/employees/1/edit", data={"FirstName": "Avery", "LastName": "Kim", "WorkEmail": "admin@demo.test",
                                                         "RoleCode": "Sales Staff", "IsActive": "1"})
    assert ok.status_code == 302                       # Morgan stays an active admin, so this is allowed


def test_last_admin_rule_when_editing_another_admin(app, seeded, client):
    from app.services import admin
    with app.test_request_context():
        clean = {"FirstName": "Avery", "LastName": "Kim", "WorkEmail": "admin@demo.test", "WorkPhone": None,
                 "RoleCode": "Sales Staff", "IsActive": True}
        _, errors = admin.save_employee(clean, employee_id=1, acting_id=99)
    assert errors == {"IsActive": "At least one active administrator is required."}


def test_deactivate_staff_and_reset_password(as_admin, seeded):
    response = as_admin.post("/admin/employees/4/edit", data={"FirstName": "Taylor", "LastName": "Brooks",
                             "WorkEmail": "staff2@demo.test", "RoleCode": "Sales Staff", "Password": "a-new-password"})
    assert response.status_code == 302
    row = fetch_one(seeded, "SELECT IsActive, PasswordHash FROM EMPLOYEE WHERE EmployeeID = 4")
    assert not row["IsActive"] and row["PasswordHash"].startswith("scrypt:")


def test_t40_settings(as_admin, seeded):
    response = as_admin.post("/admin/settings/DefaultBidIncrement", data={"SettingValue": "250", "SettingDescription": "Per bid"})
    assert response.status_code == 302
    row = fetch_one(seeded, "SELECT * FROM SYSTEM_SETTING WHERE SettingName = 'DefaultBidIncrement'")
    assert row["SettingValue"] == "250.00" and row["UpdatedByEmployeeID"] == 1 and row["SettingDescription"] == "Per bid"
    assert "Setting DefaultBidIncrement changed to 250.00." in text(as_admin.get("/admin/settings"))
    bad = as_admin.post("/admin/settings/DefaultBidIncrement", data={"SettingValue": "0.50"})
    assert bad.status_code == 400 and "Default bid increment must be a number from 1.00 to 999999.99." in text(bad)
    bad = as_admin.post("/admin/settings/SecondChanceHours", data={"SettingValue": "200"})
    assert "Second chance hours must be a whole number from 1 to 168." in text(bad)
    bad = as_admin.post("/admin/settings/SecondChanceHours", data={"SettingValue": "48", "SettingDescription": "x" * 256})
    assert "Description must be 255 characters or fewer." in text(bad)


def test_new_default_increment_prefills_new_listing(as_admin, seeded, client):
    as_admin.post("/admin/settings/DefaultBidIncrement", data={"SettingValue": "250"})
    from conftest import sign_in_as
    sign_in_as(as_admin, "employee", 3)
    assert 'value="250.00"' in text(as_admin.get("/staff/auctions/new"))


def test_close_job_button(as_admin, seeded):
    run_sql(seeded, "UPDATE AUCTION SET CloseDateTime = UTC_TIMESTAMP(6) - INTERVAL 1 SECOND WHERE AuctionID = 2")
    as_admin.post("/admin/close-job")
    assert fetch_one(seeded, "SELECT AuctionStatus FROM AUCTION WHERE AuctionID = 2")["AuctionStatus"] == "Sold"
    assert "1 expired auction closed: #2 Sold." in text(as_admin.get("/admin/settings"))
    as_admin.post("/admin/close-job")
    assert "No auction was waiting to close." in text(as_admin.get("/admin/settings"))


def test_t38_role_access(as_manager, client, seeded):
    assert as_manager.get("/admin/settings").status_code == 403
    assert as_manager.post("/admin/close-job").status_code == 403
    from conftest import sign_in_as
    sign_in_as(client, "employee", 3)
    assert client.get("/manager/reports").status_code == 403
    sign_in_as(client, "customer", 1)
    assert client.get("/staff").status_code == 403
