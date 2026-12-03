"""flask backup-db (Q-6): a full SQL backup that restores the same rows."""

from conftest import fetch_one, run_sql
from app.db import split_sql


def test_backup_round_trip(app, seeded, tmp_path):
    result = app.test_cli_runner().invoke(args=["backup-db", "--out", str(tmp_path)])
    assert result.exit_code == 0 and "Backed up" in result.output
    dump = next(tmp_path.glob("*.sql")).read_text(encoding="utf-8")
    assert "INSERT INTO BID" in dump and "@demo.test" in dump

    before = fetch_one(seeded, "SELECT COUNT(*) AS n, SUM(BidAmount) AS total FROM BID")
    run_sql(seeded, "DELETE FROM BID WHERE AuctionID = 6")
    with seeded.cursor() as cursor:
        for statement in split_sql(dump):
            cursor.execute(statement)
    assert fetch_one(seeded, "SELECT COUNT(*) AS n, SUM(BidAmount) AS total FROM BID") == before
    assert fetch_one(seeded, "SELECT IsActive FROM CUSTOMER WHERE CustomerID = 4")["IsActive"] is False
