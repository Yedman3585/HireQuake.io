"""The collector that runs by itself: it goes on where it stopped, and never twice at once."""
import sqlite3
import sys
from argparse import Namespace
from datetime import datetime, timedelta
from pathlib import Path

import pytest
import sqlalchemy as sa
from sqlalchemy.orm import sessionmaker

import run_ingest
from app import database
from app.models import Base, IngestionRun
from ingestion.one_at_a_time import alone, lock_path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import collector  # noqa: E402

FLAGS = dict(no_demo=True, live=False, no_gdelt=True, warn=None, warn_states=False, europe=False, national=True, jobpostings=False,
             adzuna=False, ats=False, workday=False, no_backoff=False)


@pytest.fixture
def runs(monkeypatch):
    engine = sa.create_engine("sqlite://", poolclass=sa.pool.StaticPool, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)
    monkeypatch.setattr(database, "SessionLocal", session)

    def add(name, status, hours):
        with session() as db:
            db.add(IngestionRun(source_name=name, status=status, started_at=datetime.utcnow() - timedelta(hours=hours)))
            db.commit()
    return add


def test_only_sources_that_are_due_are_read(runs, monkeypatch):
    runs("jobtech", "ok", 2), runs("czechia", "ok", 13), runs("career_sites", "running", 1)     # the last was cut short
    runs("jobs_ge", "ok", 13), runs("jobs_ge", "error", 0.1)                                   # failing: waits as before
    read = []
    monkeypatch.setattr(run_ingest, "_run_pipeline", lambda label, fn: read.append(label) or True)
    args = Namespace(**FLAGS, every=12)
    assert run_ingest._run_all(args) == (["czechia", "career_sites", "jobsearch_az"], [])
    assert read == ["czechia", "career_sites", "jobsearch_az"] and args.skipped == ["jobtech", "jobs_ge"]


def test_nothing_due_is_not_an_error(runs, monkeypatch, tmp_path, capsys):
    for name in ("jobtech", "czechia", "career_sites", "jobs_ge", "jobsearch_az"):
        runs(name, "ok", 1)
    monkeypatch.setattr(database, "engine", sa.create_engine(f"sqlite:///{tmp_path}/a.db"))
    monkeypatch.setattr(sys, "argv", ["run_ingest.py", "--no-demo", "--national", "--every", "12"])
    run_ingest.main()
    assert "Pipelines run: none" in capsys.readouterr().out


def test_a_second_collection_stays_away(monkeypatch, tmp_path, capsys):
    engine = sa.create_engine(f"sqlite:///{tmp_path}/a.db")
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(run_ingest, "_run_all", lambda args: pytest.fail("two at once"))
    monkeypatch.setattr(sys, "argv", ["run_ingest.py", "--no-demo", "--national"])
    with alone(lock_path(engine.url)) as free:
        assert free
        run_ingest.main()
    assert "Another collection is running" in capsys.readouterr().out
    with alone(lock_path(engine.url)) as free:
        assert free


def test_one_copy_a_day_and_only_the_newest_are_kept(tmp_path):
    source = tmp_path / "jobmap.db"
    with sqlite3.connect(source) as db:
        db.execute("CREATE TABLE a (b)"), db.execute("INSERT INTO a VALUES (7)")
    db.close()
    folder = tmp_path / "backups"
    for day in range(1, 6):
        assert collector.back_up(source, folder, f"2026-12-0{day}")
    assert collector.back_up(source, folder, "2026-12-05") is None
    assert [p.name for p in sorted(folder.iterdir())] == [f"jobmap-2026-12-0{d}.db" for d in (3, 4, 5)]
    copy = sqlite3.connect(folder / "jobmap-2026-12-05.db")
    assert copy.execute("SELECT b FROM a").fetchone() == (7,)
    copy.close()


def test_the_texts_are_copied_beside_the_database(tmp_path):
    folder = tmp_path / "backups"
    for name in ("jobmap.db", "ad_texts.db"):
        sqlite3.connect(tmp_path / name).close()
    for day in range(1, 5):
        collector.back_up(tmp_path / "jobmap.db", folder, f"2026-12-0{day}")
        collector.back_up(tmp_path / "ad_texts.db", folder, f"2026-12-0{day}", keep=2)
    assert [p.name for p in sorted(folder.iterdir())] == [
        "ad_texts-2026-12-03.db", "ad_texts-2026-12-04.db", "jobmap-2026-12-02.db", "jobmap-2026-12-03.db", "jobmap-2026-12-04.db"]


def test_where_the_texts_are(monkeypatch, tmp_path):
    monkeypatch.delenv("AD_TEXTS")
    assert collector.texts_file() == collector.BACKEND / "ad_texts.db"
    monkeypatch.setenv("AD_TEXTS", str(tmp_path / "t.db"))
    assert collector.texts_file() == tmp_path / "t.db"
    monkeypatch.setenv("AD_TEXTS", "off")
    assert collector.texts_file() is None


def test_nothing_to_copy(tmp_path):
    assert collector.back_up(tmp_path / "none.db", tmp_path / "backups") is None and not list(tmp_path.iterdir())
