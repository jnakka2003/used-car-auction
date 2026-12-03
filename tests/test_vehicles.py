"""Process 2.0: vehicle inventory (form 5.6) and eligibility approval (T-39, form 5.7)."""

import pytest

from conftest import fetch_one, run_sql

GOOD = {"VIN": "1hgcv1f30ka099999", "Make": "Honda", "Model": "Accord", "ModelYear": "2019",
        "Mileage": "48,200", "ExteriorColor": "", "ConditionGrade": "Good", "DateAcquired": "2026-10-01",
        "AskingPrice": "$18,995", "BuyersGuideURL": "", "PhotoURL": ""}


def text(r):
    return r.get_data(as_text=True)


def test_inventory_list(as_staff):
    html = text(as_staff.get("/staff/vehicles"))
    assert "Vehicle inventory" in html and "2013 Mazda Mazda3 i Touring" in html
    assert "13 vehicles" in html
    assert "2016 Ford Escape SE" in text(as_staff.get("/staff/vehicles?show=not-eligible"))
    listed = text(as_staff.get("/staff/vehicles?show=listed"))
    assert "Nissan" in listed and "Jeep" not in listed        # Scheduled A5 yes, Sold A6 no


def test_reserve_hidden_from_staff_actions_for_non_managers(as_staff):
    assert "/manager/vehicles/" not in text(as_staff.get("/staff/vehicles"))


def test_add_vehicle(as_staff, seeded):
    response = as_staff.post("/staff/vehicles/new", data=GOOD)
    assert response.status_code == 302
    row = fetch_one(seeded, "SELECT * FROM VEHICLE WHERE VIN = '1HGCV1F30KA099999'")
    assert row["Mileage"] == 48200 and str(row["AskingPrice"]) == "18995.00"
    assert row["IsAuctionEligible"] is False and row["ExteriorColor"] is None
    assert "Vehicle 2019 Honda Accord (VIN …099999) saved." in text(as_staff.get("/staff/vehicles"))


@pytest.mark.parametrize("changes, message", [
    ({"VIN": "1HGCV1F30KA09999O"}, "VIN must be 17 letters and digits, without I, O or Q."),
    ({"VIN": "1HGCV1F36KA028415"}, "A vehicle with this VIN is already in inventory."),
    ({"Make": ""}, "Enter the make."),
    ({"ModelYear": "1979"}, "Model year must be between 1980 and"),
    ({"Mileage": "-1"}, "Mileage must be a whole number from 0 to 999,999."),
    ({"ConditionGrade": "Great"}, "Choose a condition grade."),
    ({"DateAcquired": "2999-01-01"}, "Date acquired can&#39;t be in the future."),
    ({"AskingPrice": "12.345"}, "Asking price must be $0.00 or more, with at most 2 decimals."),
    ({"BuyersGuideURL": "http://example.com"}, "Buyers Guide link must start with https://"),
    ({"PhotoURL": "ftp://x"}, "Photo link must start with https://"),
])
def test_vehicle_validation(as_staff, changes, message):
    response = as_staff.post("/staff/vehicles/new", data={**GOOD, **changes})
    assert response.status_code == 400 and message in text(response)


def test_edit_keeps_buyers_guide_while_eligible(as_staff, seeded):
    response = as_staff.post("/staff/vehicles/1/edit", data={**GOOD, "VIN": "1HGCV1F36KA028415", "BuyersGuideURL": ""})
    assert "Buyers Guide link is required while the vehicle is approved for auction." in text(response)


def test_customer_cannot_open_staff_screens(as_customer):
    assert as_customer.get("/staff/vehicles").status_code == 403


# ---- T-39 Eligibility ------------------------------------------------------------

def test_staff_cannot_approve(as_staff):
    assert as_staff.get("/manager/vehicles/12/eligibility").status_code == 403


def test_approve_needs_buyers_guide(as_manager, seeded):
    response = as_manager.post("/manager/vehicles/12/eligibility", data={"IsAuctionEligible": "1", "ReservePrice": ""})
    assert "Add the Buyers Guide link to this vehicle before approving it for auction." in text(response)
    assert fetch_one(seeded, "SELECT IsAuctionEligible FROM VEHICLE WHERE VehicleID = 12")["IsAuctionEligible"] is False


def test_approve_records_manager_and_time(as_manager, seeded):
    run_sql(seeded, "UPDATE VEHICLE SET BuyersGuideURL = 'https://example.com/g' WHERE VehicleID = 12")
    response = as_manager.post("/manager/vehicles/12/eligibility", data={"IsAuctionEligible": "1", "ReservePrice": "20,000"})
    assert response.status_code == 302
    row = fetch_one(seeded, "SELECT * FROM VEHICLE WHERE VehicleID = 12")
    assert row["IsAuctionEligible"] is True and row["ApprovedByEmployeeID"] == 2
    assert row["EligibilityApprovedAt"] is not None and str(row["ReservePrice"]) == "20000.00"
    assert "2021 Honda Civic Sport approved for auction. Reserve: $20,000.00." in text(as_manager.get("/staff/vehicles"))


def test_cannot_unapprove_with_open_auction(as_manager, seeded):
    response = as_manager.post("/manager/vehicles/1/eligibility", data={"ReservePrice": "15000"})
    assert "Cancel the auction before removing approval." in text(response)


def test_reserve_locked_while_active(as_manager, seeded):
    response = as_manager.post("/manager/vehicles/1/eligibility", data={"IsAuctionEligible": "1", "ReservePrice": "16000"})
    assert "The reserve can&#39;t change while this vehicle&#39;s auction is active." in text(response)


def test_reserve_can_change_when_scheduled_and_blank_means_none(as_manager, seeded):
    response = as_manager.post("/manager/vehicles/5/eligibility", data={"IsAuctionEligible": "1", "ReservePrice": ""})
    assert response.status_code == 302
    assert fetch_one(seeded, "SELECT ReservePrice FROM VEHICLE WHERE VehicleID = 5")["ReservePrice"] is None


def test_unapprove_without_open_auction(as_manager, seeded):
    response = as_manager.post("/manager/vehicles/9/eligibility", data={"ReservePrice": ""})
    assert response.status_code == 302
    assert fetch_one(seeded, "SELECT IsAuctionEligible FROM VEHICLE WHERE VehicleID = 9")["IsAuctionEligible"] is False
