"""Exercise the production UI against a temporary Flask database."""
import os
import secrets
import socket
import subprocess
import threading
import time
from datetime import date, timedelta
from pathlib import Path
from urllib.request import urlopen

import pytest
from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

from app import create_app
from app.extensions import db
from app.models import Activity, Equipment, Room, RoomType, ScheduleNotification, User

FRONTEND = Path(__file__).resolve().parents[1]


@pytest.fixture
def site():
    app = create_app("testing")
    with app.app_context():
        db.session.add(Room(
            code="B-201", building="B", capacity=30, room_type=RoomType(name="lab"),
            equipment=[Equipment(name="projector"), Equipment(name="whiteboard")],
        ))
        db.session.commit()

    api = make_server("127.0.0.1", 0, app)
    threading.Thread(target=api.serve_forever, daemon=True).start()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    origin = f"http://127.0.0.1:{port}"
    process = subprocess.Popen(
        ["node", "node_modules/next/dist/bin/next", "start", "-H", "127.0.0.1", "-p", str(port)],
        cwd=FRONTEND,
        env=dict(os.environ, FLASK_API_ORIGIN=f"http://127.0.0.1:{api.server_port}"),
    )
    try:
        for _ in range(60):
            if process.poll() is not None:
                raise RuntimeError("Build the frontend before running this test")
            try:
                with urlopen(origin + "/login", timeout=2):
                    break
            except OSError:
                time.sleep(0.25)
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel=os.getenv("BROWSER_CHANNEL"))
            page = browser.new_page(base_url=origin, viewport={"width": 360, "height": 800})
            page.set_default_timeout(8000)
            yield app, page
            browser.close()
    finally:
        process.terminate()
        process.wait(timeout=10)
        api.shutdown()
        api.server_close()


def sign_in(app, page, *, admin=False):
    email = "reviewer@example.test"
    password = secrets.token_urlsafe(24)
    account = app.test_client().post("/api/v1/auth/register", json={
        "email": email, "password": password, "full_name": "Demo Reviewer",
    })
    assert account.status_code == 201
    if admin:
        with app.app_context():
            db.session.get(User, account.json["id"]).role = "admin"
            db.session.commit()
    page.goto("/login")
    page.locator("input[name=email]").fill(email)
    page.locator("input[name=password]").fill(password)
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_url("**/rooms")


def test_login_book_and_find_confirmed_booking(site):
    app, page = site
    sign_in(app, page)
    day = (date.today() + timedelta(days=7)).isoformat()
    page.goto(f"/rooms/1/book?date={day}&start=10:00&end=11:00")
    page.locator("input[name=title]").fill("Robotics workshop")
    page.locator("input[name=attendees]").fill("12")
    page.get_by_role("button", name="Confirm booking").click()
    page.locator("main").get_by_role("link", name="My Bookings").click()
    page.wait_for_url("**/bookings")
    page.reload()
    booking = page.get_by_role("listitem").filter(has_text="Robotics workshop")
    expect(booking).to_contain_text("B-201")
    expect(booking).to_contain_text("10:00")
    expect(booking).to_contain_text("confirmed", ignore_case=True)


def test_admin_import_adjust_and_publish(site):
    app, page = site
    with app.app_context():
        lab = db.session.get(Room, 1).room_type
        db.session.add(Room(code="B-202", building="B", capacity=40, room_type=lab))
        db.session.commit()
    page.set_viewport_size({"width": 1280, "height": 900})
    sign_in(app, page, admin=True)
    page.goto("/admin/import")
    page.locator("input[type=file]").set_input_files(FRONTEND / "public" / "sample-activities.csv")
    page.get_by_role("button", name="Import activities").click()
    page.get_by_text("Open Schedule").click()
    page.get_by_role("button", name="Generate", exact=True).click()
    room = page.get_by_label("Room for activity #1", exact=True)
    expect(room).to_have_value("1")
    room.select_option(label="B-202")
    expect(page.get_by_text("Draft room changed to B-202")).to_be_visible()
    expect(room).to_have_value("2")
    page.get_by_role("button", name="Publish", exact=True).click()
    page.get_by_role("button", name="Confirm publish").click()
    expect(page.get_by_text("Schedule published", exact=True)).to_be_visible()
    with app.app_context():
        activities = db.session.query(Activity).order_by(Activity.id).all()
        assert [(a.status, a.room_id) for a in activities] == [("published", 2), ("published", 1)]


def test_feedback(site):
    app, page = site
    password, replacement = secrets.token_urlsafe(20), secrets.token_urlsafe(20)
    email = "student@example.test"
    day = (date.today() + timedelta(days=30)).isoformat()
    path = f"/rooms/1/book?date={day}&start=10:00&end=11:00"

    def click(name):
        page.get_by_role("button", name=name, exact=True).click()

    def fill(name, value):
        page.locator(f'input[name="{name}"]').fill(value)

    def notice(kind, message):
        expect(page.locator(f'[data-toast="{kind}"]')).to_contain_text(message)

    def fits():
        # The navigation underline moves on the next ResizeObserver callback.
        page.wait_for_function("document.documentElement.scrollWidth <= innerWidth", timeout=1500)

    page.goto("/sign-in?next=%2Fprofile")
    page.wait_for_url("**/login?next=*")
    page.goto(path)
    page.get_by_role("link", name="Create an account").click()
    click("Create account")
    expect(page.locator('[aria-invalid="true"]')).to_have_count(3)
    fill("full_name", "Test Student")
    fill("email", email)
    fill("password", password)
    click("Create account")
    notice("success", "Account created")
    page.wait_for_url("**/login?*")
    fill("email", email)
    fill("password", "incorrect")
    click("Sign in")
    notice("error", "Invalid email or password")
    fill("password", password)
    click("Sign in")
    page.wait_for_url("**/rooms/1/book?*")
    notice("success", "Signed in")
    expect(page.locator('input[name=start]')).to_have_value("10:00")
    click("Confirm booking")
    expect(page.locator("#title-error")).to_be_visible()
    fill("title", "Seminar")
    fill("attendees", "40")
    click("Confirm booking")
    expect(page.locator("#attendees-error")).to_contain_text("30 seats")
    fill("attendees", "10")
    click("Confirm booking")
    notice("success", "Booking confirmed")
    click("Toggle navigation menu")
    expect(page.get_by_role("link", name="My account")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.get_by_role("button", name="Toggle navigation menu")).to_be_focused()
    page.goto("/bookings")
    click("Reschedule")
    fill("end", day + "T09:30")
    click("Save new time")
    expect(page.locator("#end-1-error")).to_be_visible()
    fits()
    fill("end", day + "T11:30")
    click("Save new time")
    notice("success", "Booking rescheduled")
    click("Cancel booking")
    click("Confirm cancellation")
    notice("success", "Booking cancelled")
    page.goto("/profile")
    click("Save password")
    expect(page.locator("#current_password-error")).to_contain_text("required")
    expect(page.locator("#new_password-error")).to_contain_text("required")
    expect(page.locator("#current_password")).to_be_focused()
    fill("current_password", password)
    fill("new_password", password)
    click("Save password")
    expect(page.locator("#new_password-error")).to_contain_text("different")
    fill("current_password", "incorrect")
    fill("new_password", replacement)
    click("Save password")
    expect(page.locator("#current_password-error")).to_contain_text("incorrect")
    expect(page.locator("#new_password")).to_have_value(replacement)
    fill("current_password", password)
    click("Save password")
    notice("success", "Password changed")
    for name in ("current_password", "new_password"):
        expect(page.locator("#" + name)).to_have_value("")
    page.reload()
    expect(page.get_by_text(email)).to_be_visible()
    fits()
    click("Sign out")
    page.wait_for_url("**/login")
    notice("success", "Signed out")

    client = app.test_client()
    admin = dict(email="admin@example.test", password=secrets.token_urlsafe(20))
    uid = client.post("/api/v1/auth/register", json=dict(**admin, full_name="Test Admin")).json["id"]
    with app.app_context():
        db.session.get(User, uid).role = "admin"
        db.session.commit()
    fill("email", admin["email"])
    fill("password", admin["password"])
    click("Sign in")
    page.wait_for_url("**/rooms")
    page.set_viewport_size({"width": 1280, "height": 900})
    nav = page.get_by_role("navigation", name="Main navigation")
    expect(nav.get_by_role("button", name="Toggle navigation menu")).to_be_hidden()
    expect(nav.get_by_text("Admin", exact=True)).to_be_visible()
    assert nav.bounding_box()["height"] < 80
    filters = page.locator("summary")
    expect(page.locator("details")).not_to_have_attribute("open", "")
    filters.click()
    page.get_by_role("combobox", name="Building").select_option("B")
    page.get_by_role("combobox", name="Room type").select_option("lab")
    fill("min_capacity", "25")
    page.get_by_label("projector").check()
    page.get_by_label("whiteboard").check()
    click("Find rooms")
    expect(filters).to_contain_text("Projector")
    expect(page.get_by_role("link", name="View room B-201")).to_be_visible()
    page.set_viewport_size({"width": 320, "height": 800})
    filters.click()
    expect(page.get_by_label("projector")).to_be_checked()
    expect(page.get_by_label("whiteboard")).to_be_checked()
    fits()
    page.get_by_text("Clear filters", exact=True).click()
    page.wait_for_url("**/rooms")
    page.goto("/rooms?start=12:00")
    expect(page.get_by_text("Enter an end time.")).to_be_visible()
    page.set_viewport_size({"width": 1280, "height": 900})
    with app.app_context():
        lab = db.session.get(Room, 1).room_type
        db.session.add(Room(code="B-202", building="B", capacity=20, room_type=lab))
        db.session.commit()
    page.emulate_media(reduced_motion="no-preference")
    page.goto("/admin")
    rows = page.locator("tbody tr")
    expect(rows).to_have_count(2)
    click("Room")
    click("Room")
    expect(rows.first).to_contain_text("B-202")
    page.emulate_media(reduced_motion="reduce")
    click("Room")
    expect(rows.first).to_contain_text("B-201")
    expect(page.locator("th[aria-sort]")).to_have_attribute("aria-sort", "ascending")
    page.emulate_media(reduced_motion="no-preference")
    page.goto("/admin/rooms")
    tabs = page.get_by_role("navigation", name="Catalog categories")
    tabs.get_by_text("Room Types").click()
    expect(tabs.get_by_text("Room Types")).to_have_attribute("aria-current", "page")
    tabs.get_by_text("Rooms", exact=True).click()
    click("Add room")
    click("Save changes")
    expect(page.locator("#code-error")).to_be_visible()
    expect(page.locator("#capacity-error")).to_be_visible()
    click("Cancel")
    page.goto("/admin/import")
    file = page.locator('input[type=file]')
    file.set_input_files({"name": "invalid.csv", "mimeType": "text/csv", "buffer": b"title\nSeminar\n"})
    click("Import activities")
    expect(page.locator("#file-error")).to_contain_text("missing required columns")
    sample = FRONTEND / "public" / "sample-activities.csv"
    transfer = page.evaluate_handle("""content => {
        const transfer = new DataTransfer();
        transfer.items.add(new File([content], "drop.csv", {type: "text/csv"}));
        return transfer;
    }""", sample.read_text(encoding="utf-8"))
    drop = page.locator(".file-drop")
    drop.dispatch_event("dragover", {"dataTransfer": transfer})
    expect(drop).to_have_attribute("data-dragging", "true")
    drop.dispatch_event("drop", {"dataTransfer": transfer})
    transfer.dispose()
    filename = page.get_by_text("drop.csv", exact=True)
    expect(filename).to_be_visible()
    click("Remove file")
    expect(filename).not_to_be_visible()
    click("Undo removal")
    expect(filename).to_be_visible()
    mixed = sample.read_bytes().replace(b"lecture,30,", b"lecture,0,")
    file.set_input_files({"name": "mixed.csv", "mimeType": "text/csv", "buffer": mixed})
    click("Import activities")
    notice("warning", "failed")
    expect(page.get_by_text("Row 2", exact=False)).to_be_visible()
    file.set_input_files(sample)
    shot = page.locator("[data-shot]")

    def shoot(dx):
        shot.scroll_into_view_if_needed()
        box = shot.bounding_box()
        x = box["x"] + box["width"] / 2
        y = box["y"] + box["height"] / 2
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x + dx, y + 20, steps=6)
        expect(page.locator("svg polyline")).to_be_visible()
        page.mouse.up()

    shoot(25)
    expect(page.get_by_text("Missed.", exact=False)).to_be_visible()
    expect(page.get_by_role("button", name="Import activities")).to_be_enabled()
    page.set_viewport_size({"width": 360, "height": 800})
    fits()
    shoot(-22)
    notice("success", "1 created, 1 updated")
    expect(shot).to_have_count(0)
    page.set_viewport_size({"width": 1280, "height": 900})
    page.get_by_text("Open Schedule").click()
    click("Generate")
    recipient = page.get_by_label("Recipients for activity #1", exact=True)
    expect(page.locator("tbody")).to_contain_text("Algorithm exercises")
    recipient.fill("abc")
    expect(page.get_by_role("button", name="Publish", exact=True)).to_be_disabled()
    recipient.fill(str(uid))
    click("Publish")
    click("Back to review")
    expect(recipient).to_have_value(str(uid))
    click("Publish")
    click("Confirm publish")
    expect(recipient).to_have_attribute("aria-invalid", "true")
    recipient.fill("1")
    for width in (320, 768, 1280):
        page.set_viewport_size({"width": width, "height": 800})
        fits()
    click("Publish")
    click("Confirm publish")
    notice("success", "published")
    with app.app_context():
        assert [row.user_id for row in db.session.query(ScheduleNotification)] == [1]
    page.goto("/profile")
    click("Sign out")
    page.wait_for_url("**/login")
    fill("email", email)
    fill("password", replacement)
    click("Sign in")
    page.wait_for_url("**/rooms")
    page.goto("/notifications")
    expect(page.get_by_text("An academic schedule", exact=False)).to_be_visible()
    page.goto("/profile")
    click("Delete account")
    fill("password", replacement)
    click("Delete my account")
    expect(page.locator("#confirm-error")).to_be_visible()
    page.get_by_role("checkbox").check()
    click("Delete my account")
    page.wait_for_url("**/login")
    notice("success", "Account deleted")
