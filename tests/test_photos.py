"""Step 7a: licensed vehicle photos (Q-11), their credits, and the hero entrance."""

from pathlib import Path

from app.templating import photo_credits

STATIC = Path(__file__).resolve().parent.parent / "app" / "static"


def text(r):
    return r.get_data(as_text=True)


def test_every_seed_photo_exists_and_is_credited():
    credits = photo_credits()
    assert len(credits) == 13
    for name, c in credits.items():
        assert (STATIC / "img" / "vehicles" / name).exists(), name
        assert c["author"] and c["source"].startswith("https://commons.wikimedia.org/")
        assert c["license"].startswith(("CC BY", "CC0", "Public domain"))


def test_credits_page(client, seeded):
    html = text(client.get("/photo-credits"))
    assert "not the exact vehicle on our lot" in html and "Ghostofakina" in html
    assert 'href="/photo-credits"' in text(client.get("/"))          # footer link on every page


def test_detail_caption_says_same_model(client, seeded):
    html = text(client.get("/auctions/1"))
    assert 'src="/static/img/vehicles/v01.jpg"' in html
    assert "Photo of the same model, not this exact vehicle." in html


def test_hero_has_one_entrance_and_priority_photo(client, seeded):
    html = text(client.get("/"))
    assert html.count('class="rise') == 1 and "rise rise-late" in html
    assert 'fetchpriority="high"' in html


def test_vehicle_form_accepts_local_photo_path(as_staff, seeded):
    data = {"VIN": "1HGCV1F30KA099998", "Make": "Honda", "Model": "Accord", "ModelYear": "2019", "Mileage": "1",
            "ConditionGrade": "Good", "DateAcquired": "2026-10-01", "AskingPrice": "1",
            "PhotoURL": "/static/img/vehicles/v01.jpg"}
    assert as_staff.post("/staff/vehicles/new", data=data).status_code == 302
    bad = as_staff.post("/staff/vehicles/new", data={**data, "VIN": "1HGCV1F30KA099997", "PhotoURL": "/etc/passwd"})
    assert "Photo link must start with https://" in text(bad)
