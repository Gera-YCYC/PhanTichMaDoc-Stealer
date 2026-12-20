"""Show only VM tool metadata on a spare Linux console during the live demo."""
from collections import deque
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import pwd
import re
import select
import tempfile
import termios
import subprocess
import sys
import time

ACTIVE = Path("/sys/class/tty/tty0/active")
TTY = "/dev/tty8"
LOCAL = timezone(timedelta(hours=7))


def visible(value, limit=32):
    return re.sub(r"[^a-zA-Z0-9._-]", "_", str(value))[:limit]


def consume(stream, rows, counts):
    while True:
        pos = stream.tell()
        line = stream.readline()
        if not line.endswith(b"\n"):
            stream.seek(pos)
            return
        event = json.loads(line)
        kind = event["event"]
        if kind not in ("tool_requested", "tool_completed", "request_rejected"):
            continue
        when = datetime.fromisoformat(event["timestamp"]).astimezone(LOCAL)
        request = event.get("request", {})
        result = event.get("result", {})
        tool = visible(request.get("action") or result.get("tool") or "-")
        state = "START"
        duration = ""
        if kind == "tool_requested":
            counts["calls"] += 1
        elif kind == "tool_completed":
            state = visible(result["status"], 8).upper()
            counts["done"] += 1
            counts["ok"] += int(state == "OK")
            duration = f"{float(result['duration_s']):.3f}s"
        else:
            counts["rejected"] += 1
            state = "REJECT"
        digest = visible(result.get("sample_sha256", ""), 12)
        rows.append(f"{when:%H:%M:%S}  {int(event['sequence']):>4}   {tool:<24.24} {state:<8} {duration:>8}   {digest}")


def current_session(folder):
    # A VM boot can precede clock synchronization. Match systemd, not the
    # lexicographically last log on a disk shared across guest boots.
    started = subprocess.check_output(
        ["systemctl", "show", "stealer-lab.service", "-p", "ActiveEnterTimestamp", "--value"],
        env={**os.environ, "LC_ALL": "C", "TZ": "UTC"}, text=True, timeout=3,
    ).strip()
    entered = datetime.strptime(started, "%a %Y-%m-%d %H:%M:%S UTC")
    found = []
    for log in folder.glob("server_*/events.jsonl"):
        if not re.fullmatch(r"server_\d{8}T\d{12}Z", log.parent.name):
            continue
        created = datetime.strptime(log.parent.name, "server_%Y%m%dT%H%M%S%fZ")
        if 0 <= (created - entered).total_seconds() < 15:
            found.append(log)
    if len(found) != 1:
        raise RuntimeError("Cannot identify a unique journal for this service startup.")
    return found[0]


def show(console, observe):
    config = json.loads(Path("/opt/stealer-lab/config/vm.json").read_bytes())
    folder = Path(config["evidence_dir"])
    log = current_session(folder)
    rows = deque(maxlen=26)
    counts = dict(calls=0, done=0, ok=0, rejected=0)
    started = time.monotonic()
    check_at = 0
    next_request = 0
    hint = "Choose a sample and press Enter. Static tools only, no model inference."
    termios.tcflush(console, termios.TCIFLUSH)
    with log.open("rb") as stream:
        while ACTIVE.read_text().strip() == "tty8" and time.monotonic() - started < 7200:
            if time.monotonic() >= check_at:
                if current_session(folder) != log:
                    return
                status = subprocess.run(["systemctl", "is-active", "stealer-lab.service"],
                                        capture_output=True, text=True, timeout=3)
                route = subprocess.check_output(["ip", "route", "show", "default"], timeout=3)
                check_at = time.monotonic() + 5
            if not observe and select.select([console], [], [], 0)[0]:
                choice = os.read(console, 128).strip()
                if choice in (b"1", b"2", b"3") and time.monotonic() >= next_request:
                    print("check:" + choice.decode("ascii"), flush=True)
                    next_request = time.monotonic() + 6
                    hint = f"Option {choice.decode('ascii')} requested at {datetime.now(LOCAL):%H:%M:%S}. Confirm START / OK below."
                else:
                    hint = "Use 1, 2 or 3 and Enter. Please wait six seconds between checks."
            consume(stream, rows, counts)
            now = datetime.now(LOCAL)
            width, height = os.get_terminal_size(console)
            available = int(next(s.split()[1] for s in Path("/proc/meminfo").read_text().splitlines()
                                 if s.startswith("MemAvailable:"))) // 1024
            lines = [
                f"  STEALERLAB    /    VM  TOOL  MONITOR             {now:%H:%M:%S}   UTC+7",
                "",
                f"  Ubuntu   |   stealer-lab.service: {visible(status.stdout.strip())}   |   RAM available: {available} MiB",
                "  Default route: " + ("PRESENT" if route.strip() else "none") + "   |   Session: " + visible(log.parent.name),
                "",
                "  LIVE  |  Static analysis in this VM  |  Agent on Windows" if observe else
                "  STATIC CHECK  |  1 PythonStealer   2 Gomorrah .NET   3 ASP.NET   + Enter",
                "  " + ("Session totals from the current VM service" if observe else hint),
                "",
                "  Calls: {calls}     Completed: {done}     OK: {ok}     Rejected: {rejected}".format(**counts),
                "",
                "  TIME       SEQ   TOOL                     STATE     ELAPSED   SHA256 prefix",
                "  " + "-" * 74,
            ]
            if not rows:
                lines.append("  Waiting for the first VM tool request ...")
            else:
                lines.extend("  " + row for row in list(rows)[-max(1, height - 16):])
            lines += ["", "  Source: VM events.jsonl    |    Local static analysis    |    UTC+7"]
            frame = ["\033[H"]
            for index, line in enumerate(lines[:height-1]):
                color = 96 if index in (0, 5, 8, 10) else 97
                if index >= 9 and " OK " in line:
                    color = 92
                elif index >= 9 and " START " in line:
                    color = 93
                elif index >= 9 and (" ERROR " in line or " REJECT " in line):
                    color = 91
                frame.append(f"\033[{color}m{line[:width-1]}\033[0m\033[K\r\n")
            os.write(console, ("".join(frame) + "\033[J").encode("ascii"))
            print("live", flush=True)
            time.sleep(1)


def main():
    if ACTIVE.read_text().strip() != "tty1" or subprocess.run(["fuser", TTY], capture_output=True).returncode != 1:
        raise SystemExit("Need idle tty8 and foreground tty1.")
    if subprocess.run(["systemctl", "is-active", "--quiet", "stealer-lab.service"]).returncode:
        raise SystemExit("Start the lab first.")
    account = pwd.getpwnam("analyst")
    console = os.open(TTY, os.O_RDWR | os.O_NOCTTY)
    previous = termios.tcgetattr(console)
    font = Path("/usr/share/consolefonts/Lat15-TerminusBold28x14.psf.gz")
    saved = tempfile.TemporaryDirectory(dir="/run")
    backup = Path(saved.name) / "before.psf"
    try:
        menu = termios.tcgetattr(console)
        menu[3] = (menu[3] | termios.ICANON) & ~termios.ECHO
        termios.tcsetattr(console, termios.TCSAFLUSH, menu)
        subprocess.run(["chvt", "8"], check=True)
        if font.exists() and os.get_terminal_size(console).columns >= 140:
            subprocess.run(["setfont", "-C", TTY, "-O", str(backup), str(font)], check=True)
        os.write(console, b"\033[2J\033[?25l")
        # Only the display switch needs root. Parse guest evidence as the lab user.
        if os.fork() == 0:
            try:
                os.setgroups([])
                os.setgid(account.pw_gid)
                os.setuid(account.pw_uid)
                show(console, "--observe" in sys.argv)
            except BrokenPipeError:
                os._exit(0)
            except BaseException:
                import traceback
                traceback.print_exc()
                os._exit(1)
            os._exit(0)
        _, status = os.wait()
        if status:
            raise SystemExit("VM monitor stopped unexpectedly.")
    finally:
        os.write(console, b"\033[0m\033[2J\033[H\033[?25h")
        if backup.is_file():
            subprocess.run(["setfont", "-C", TTY, str(backup)], check=False)
        saved.cleanup()
        termios.tcsetattr(console, termios.TCSAFLUSH, previous)
        os.close(console)
        if ACTIVE.read_text().strip() == "tty8":
            subprocess.run(["chvt", "1"], check=True)


if __name__ == "__main__":
    main()
