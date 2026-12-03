"""Hallmark lint for server-rendered screens (docs/04 section 11, screen checks).

sloplint reads HTML and CSS files. It can't follow a Jinja template's
{{ url_for(...) }} to its stylesheet, so linting raw templates reports false
failures. This script renders each route through the Flask app (against the
DATABASE_URL in .env), saves what a browser would receive into
.hallmark/rendered/ with the built CSS and the stamped source CSS beside it,
and runs sloplint on that.

Usage (venv active, from the project folder):
    python scripts/lint_ui.py / /login /register
    python scripts/lint_ui.py /staff --as staff
    python scripts/lint_ui.py /register?channel=kiosk --keep   (keep the rendered files)

--as signs in as a demo account from db/seed.sql (customer, staff, manager,
admin) by setting the session directly, so no password is needed.
Needs Node and the Hallmark plugin; HALLMARK_DIR overrides where it is found.
Exit code: sloplint's (non-zero when anything FAILs).
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DEMO = {
    "customer": ("customer", "customer@demo.test"),
    "staff": ("employee", "staff@demo.test"),
    "manager": ("employee", "manager@demo.test"),
    "admin": ("employee", "admin@demo.test"),
}


def find_sloplint():
    if os.environ.get("HALLMARK_DIR"):
        candidate = Path(os.environ["HALLMARK_DIR"]) / "scripts" / "sloplint.mjs"
        if candidate.exists():
            return candidate
    cache = Path.home() / ".claude" / "plugins" / "cache" / "hallmark"
    found = sorted(cache.glob("**/hallmark/scripts/sloplint.mjs"))
    if not found:
        sys.exit("sloplint.mjs not found: install the Hallmark plugin or set HALLMARK_DIR")
    return found[-1]


def slug(route):
    name = re.sub(r"[^A-Za-z0-9]+", "-", route).strip("-") or "home"
    return name[:60]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("routes", nargs="+", help="paths to render, e.g. / /login")
    parser.add_argument("--as", dest="role", choices=sorted(DEMO), help="sign in as this demo account")
    parser.add_argument("--keep", action="store_true", help="keep .hallmark/rendered/ afterwards")
    parser.add_argument("--stage", choices=["hero", "page"], help="pass through to sloplint (hero = first screen only)")
    args = parser.parse_args()

    from app import create_app
    from app.db import query_one

    app = create_app({"WTF_CSRF_ENABLED": True})
    client = app.test_client()
    if args.role:
        kind, email = DEMO[args.role]
        with app.app_context():
            if kind == "customer":
                row = query_one("SELECT CustomerID AS id FROM CUSTOMER WHERE EmailAddress = %s", (email,))
            else:
                row = query_one("SELECT EmployeeID AS id FROM EMPLOYEE WHERE WorkEmail = %s", (email,))
        if not row:
            sys.exit(f"demo account {email} not found: run scripts/reset_db.ps1 first")
        with client.session_transaction() as session:
            session["user_type"], session["user_id"] = kind, row["id"]

    out = ROOT / ".hallmark" / "rendered"
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(ROOT / "app" / "static", out / "static")
    pages = []
    for route in args.routes:
        response = client.get(route)
        if response.status_code >= 500:
            sys.exit(f"{route} returned {response.status_code}")
        html = response.get_data(as_text=True)
        html = html.replace('href="/static/', 'href="static/').replace('src="/static/', 'src="static/')
        # The stamp lives in the source stylesheet (Tailwind strips comments from the build).
        html = html.replace("</head>", '  <link rel="stylesheet" href="static/src/input.css">\n</head>', 1)
        page = out / f"{slug(route)}.html"
        page.write_text(html, encoding="utf-8")
        pages.append(page.name)
        print(f"rendered {route} -> {page.name} ({response.status_code})")

    css = ["static/src/input.css", "static/src/tokens.css", "static/src/base.css"]
    cmd = ["node", str(find_sloplint()), *pages, *css, "--genre", "modern-minimal", "--scope", "app"]
    if args.stage:
        cmd += ["--stage", args.stage]
    result = subprocess.run(cmd, cwd=out)
    if not args.keep:
        shutil.rmtree(out, ignore_errors=True)
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
