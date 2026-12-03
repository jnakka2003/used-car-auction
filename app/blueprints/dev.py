"""Development-only style guide: every shared component on one page.

Registered only in debug and test runs (never on Railway). Used to check
the design system at 375px and desktop widths, and as a reference while
building later screens.
"""

from datetime import datetime
from decimal import Decimal

from flask import Blueprint, flash, render_template

bp = Blueprint("dev", __name__, url_prefix="/dev")


@bp.get("/styleguide")
def styleguide():
    flash("Bid accepted. You're the high bidder at $12,600.00.", "success")
    flash("Bidding opens Dec 3, 2026 9:00 AM ET.", "info")
    flash("This auction ends in under an hour.", "warning")
    flash("Your bid must be at least $12,700.00.", "error")
    sample_rows = [
        {"id": 12, "vehicle": "2019 Honda Accord EX", "status": "Active",
         "start": Decimal("14000"), "high": Decimal("15200"),
         "closes": datetime(2026, 12, 4, 21, 0)},
        {"id": 6, "vehicle": "2015 Jeep Wrangler Sport", "status": "Sold",
         "start": Decimal("14000"), "high": Decimal("17400"),
         "closes": datetime(2026, 11, 27, 21, 0)},
        {"id": 8, "vehicle": "2014 BMW 328i", "status": "No Qualifying Bid",
         "start": Decimal("8000"), "high": Decimal("9800"),
         "closes": datetime(2026, 11, 20, 17, 30)},
    ]
    return render_template("dev/styleguide.html", rows=sample_rows)
