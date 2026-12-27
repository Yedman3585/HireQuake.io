"""
Collects new jobs and layoffs by itself, also when the map is not open:

    python collector.py install      every 12 hours, in the background (--every 6 for more often)
    python collector.py status       when each source was last read, and when it is next looked at
    python collector.py run          collect now, in this window
    python collector.py remove       stop collecting; the data stays

On Windows it is a task of the Task Scheduler, elsewhere a line for cron. It
looks once an hour which sources are due and reads only those. So a collection
cut short by sleep, a restart or a lost connection goes on where it stopped,
and an hour with nothing due costs a few seconds.

What it does is written to backend/logs/collect.log. Once a day the database and
the texts of the ads are copied to backend/backups first: their history cannot be
collected again. That is the same disk, so copy the folder elsewhere now and then.
"""
import argparse
import ctypes
import os
import sqlite3
import subprocess
import sys
import traceback
from contextlib import closing
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
LOG = BACKEND / "logs" / "collect.log"
BACKUPS = BACKEND / "backups"
TASK = "Hire Quake collector"
WINDOWS = os.name == "nt"
SOURCES = ["--no-demo", "--live", "--no-gdelt", "--ats", "--workday", "--warn-states", "--europe", "--national", "--jobpostings"]
MAX_LOG = 5_000_000
KEEP_BACKUPS = 3
KEEP_TEXT_BACKUPS = 2       # a large file that only grows


def texts_file():
    """Where app/adtext.py keeps the texts, or None when it keeps none."""
    chosen = os.getenv("AD_TEXTS", "ad_texts.db").strip()
    return None if chosen.lower() in ("", "off", "0", "no") else BACKEND / chosen


def back_up(database, folder=BACKUPS, today=None, keep=KEEP_BACKUPS):
    """One copy a day, the newest few are kept. Only for SQLite."""
    copy = folder / f"{database.stem}-{today or date.today()}.db"
    if not database.is_file() or copy.exists():
        return None
    folder.mkdir(parents=True, exist_ok=True)
    unfinished = copy.with_suffix(".part")
    unfinished.unlink(missing_ok=True)
    with closing(sqlite3.connect(database)) as source, closing(sqlite3.connect(unfinished)) as target:
        source.backup(target)
    unfinished.replace(copy)
    for old in sorted(folder.glob(f"{database.stem}-????-??-??.db"))[:-keep]:
        old.unlink()
    return copy


def run(every, background):
    env = {**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONUTF8": "1"}
    python, out, flags = sys.executable, None, 0
    if background:      # pythonw has no window and nowhere to print
        LOG.parent.mkdir(exist_ok=True)
        if LOG.is_file() and LOG.stat().st_size > MAX_LOG:
            LOG.replace(LOG.with_suffix(".old.log"))
        out = open(LOG, "a", encoding="utf8")
        if WINDOWS:
            python = str(Path(python).with_name("python.exe"))
            flags = subprocess.CREATE_NO_WINDOW
            below_normal, itself = 0x4000, -1
            ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(itself), below_normal)
        else:
            os.nice(10)

    def say(text):
        print(f"{datetime.now():%Y-%m-%d %H:%M} {text}", file=out, flush=True)

    def call(*args):
        return subprocess.run([python, *args], cwd=BACKEND, env=env, stdout=out, stderr=out, creationflags=flags).returncode

    files = [] if "DATABASE_URL" in env else [(BACKEND / "jobmap.db", KEEP_BACKUPS)]
    if texts_file():
        files.append((texts_file(), KEEP_TEXT_BACKUPS))
    for file, keep in files:
        try:
            if copy := back_up(file, keep=keep):
                say(f"{file.name} copied to {copy}")
        except (OSError, sqlite3.Error) as error:       # a full disk: new data still matters more
            say(f"{file.name} was not copied: {error}")
    if call("-m", "alembic", "upgrade", "head"):
        say("the database schema could not be updated, nothing collected")
        return 1
    say("collecting what is due")
    options = [*SOURCES, "--every", str(every)]
    # Not as another process in the background: ending the task would leave that one running.
    code = collect_here(options, out) if background else call("run_ingest.py", *options)
    say("done" if not code else f"stopped with code {code}")
    return code


def collect_here(options, out):
    os.chdir(BACKEND)
    sys.path.insert(0, str(BACKEND))
    sys.argv = ["run_ingest.py", *options]
    sys.stdout = sys.stderr = out
    out.reconfigure(line_buffering=True)
    try:
        import run_ingest
        run_ingest.main()
    except SystemExit as stop:
        return stop.code or 0
    except Exception:       # without a window nobody would see it
        traceback.print_exc()
        return 1
    return 0


def powershell(script):
    done = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", "$ErrorActionPreference='Stop';" + script],
                          capture_output=True, text=True, errors="replace")
    return done.returncode, (done.stdout + done.stderr).strip()


def quoted(text):
    return "'" + str(text).replace("'", "''") + "'"


def install(every):
    try:
        import alembic, pandas, requests, sqlalchemy  # noqa: F401, E401
    except ImportError as missing:
        sys.exit(f"{missing.name} is not installed for {sys.executable}. Run: pip install -r backend/requirements.txt")
    if not WINDOWS:
        print("Add this line with `crontab -e`:\n")
        print(f'17 * * * * "{sys.executable}" -X utf8 "{Path(__file__).resolve()}" run --background --every {every:g}')
        return
    quiet = Path(sys.executable).with_name("pythonw.exe")
    arguments = f'-X utf8 "{Path(__file__).resolve()}" run --background --every {every:g}'
    code, said = powershell(
        f"$a=New-ScheduledTaskAction -Execute {quoted(quiet)} -Argument {quoted(arguments)} -WorkingDirectory {quoted(ROOT)};"
        "$t=New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Hours 1);"
        # Not started on battery, but not cut off either when the plug is pulled.
        "$s=New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopIfGoingOnBatteries -RunOnlyIfNetworkAvailable"
        " -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 8);"
        f"Register-ScheduledTask -TaskName {quoted(TASK)} -Action $a -Trigger $t -Settings $s -Force"
        " -Description 'Collects tech jobs and layoffs for the map. Remove it with: python collector.py remove' | Out-Null")
    if code:
        sys.exit(f"Windows did not accept the task:\n{said}")
    print(f"Installed. Every source is read every {every:g} hours; the first look is in a minute.\nLog: {LOG}")


def remove():
    if not WINDOWS:
        print("Remove its line with `crontab -e`.")
        return
    code, said = powershell(f"Stop-ScheduledTask -TaskName {quoted(TASK)}; Unregister-ScheduledTask -TaskName {quoted(TASK)} -Confirm:$false")
    print("Removed. The data stays." if not code else f"Nothing removed: {said.splitlines()[0]}")


def status():
    if WINDOWS:
        code, said = powershell(
            f"$t=Get-ScheduledTask -TaskName {quoted(TASK)}; $i=$t|Get-ScheduledTaskInfo;"
            "\"Task: $($t.State), last started $($i.LastRunTime.ToString('yyyy-MM-dd HH:mm')), next look $($i.NextRunTime.ToString('yyyy-MM-dd HH:mm'))\"")
        print(said if not code else "Not installed: python collector.py install")
    os.chdir(BACKEND)
    sys.path.insert(0, str(BACKEND))
    from app.database import SessionLocal
    from app.models import IngestionRun
    now = datetime.utcnow()
    with SessionLocal() as db:
        rows = db.query(IngestionRun).filter(IngestionRun.started_at > now - timedelta(days=14)).order_by(IngestionRun.id).all()
    last, good = {}, {}
    for r in rows:
        last[r.source_name] = r
        if r.status == "ok":
            good[r.source_name] = r
    for name, r in sorted(last.items(), key=lambda item: item[1].started_at, reverse=True):
        ok = good.get(name)
        age = f"read {(now - ok.started_at).total_seconds() / 3600:5.1f} h ago, {ok.inserted or 0:6} new" if ok else "not read in 14 days"
        after = "" if r is ok else "   now: running or cut short" if r.status == "running" else f"   last try failed: {(r.error or '')[:70]}"
        print(f"  {name:18} {age}{after}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["install", "status", "run", "remove"])
    parser.add_argument("--every", type=float, default=12, metavar="HOURS", help="how old a source may get (default 12, at least 3)")
    parser.add_argument("--background", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.every < 3:
        parser.error("--every below 3 is not allowed: these are other people's servers.")
    if args.command == "run":
        sys.exit(run(args.every, args.background))
    elif args.command == "install":
        install(args.every)
    else:
        {"status": status, "remove": remove}[args.command]()


if __name__ == "__main__":
    main()
