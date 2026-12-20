"""Open the running VMware lab and show the actual service journal on tty8."""
import argparse
import json
from pathlib import Path
import subprocess
import time
import webbrowser
from urllib.request import build_opener, ProxyHandler, Request

from scripts.sync_vm import DEST, ROOT, SSH

# The VM menu can only request one of these registered, static checks.
CHECKS = {
    b"check:1\n": "public_python2024.bin",
    b"check:2\n": "public_gomorrah.bin",
    b"check:3\n": "clean_ms_aspnet_compiler.bin",
}


def request_check(origin, sample):
    local = build_opener(ProxyHandler({}))
    with local.open(origin + "/api/init", timeout=10) as response:
        state = json.load(response)
    if state["history_only"] or not state["managed_lab"]:
        raise ValueError("Use the managed web lab.")
    request = Request(origin + "/api/vm-check", json.dumps({"sample": sample}).encode(),
                      headers={"Origin": origin, "Content-Type": "application/json",
                               "X-Lab-Key": state["key"]})
    with local.open(request, timeout=180) as response:
        receipt = json.load(response)
    print(receipt["run"], sample, receipt["branch"], receipt["sha256"][:12], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", default=4180, type=int)
    parser.add_argument("--open-browser", action="store_true")
    args = parser.parse_args()
    origin = f"http://127.0.0.1:{args.port}"
    work = Path(r"C:\Program Files (x86)\VMware\VMware Workstation")
    vmx = (ROOT / "private/lab-vm/StealerLab.vmx").resolve(strict=True)
    running = subprocess.check_output([work / "vmrun.exe", "-T", "ws", "list"], text=True)
    if vmx not in [Path(line) for line in running.splitlines()[1:]]:
        raise SystemExit("Open the managed lab with scripts/Start-Web.ps1 first.")
    if args.open_browser:
        local = build_opener(ProxyHandler({}))
        for _ in range(30):
            try:
                with local.open(origin + "/api/init", timeout=45) as response:
                    state = json.load(response)
                if not state["managed_lab"] or state["history_only"]:
                    raise SystemExit("Live lab required.")
                break
            except OSError:
                time.sleep(1)
        else:
            raise SystemExit("The web lab did not respond.")
        # The operator chooses a sample after the VM monitor has drawn its first frame.
        print("Waiting for the VM console before opening a new investigation.", flush=True)
    subprocess.Popen([work / "vmware.exe", vmx], cwd=ROOT)
    print("VM console active. Keep this window open until the demo ends.", flush=True)
    viewer = Path(__file__).with_name("vm_console.py")
    command = ["ssh", *SSH, "-o", "ConnectTimeout=6", DEST, "sudo -n python3 -"]
    if args.open_browser:
        command[-1] += " --observe"
    opened = False
    with viewer.open("rb") as script, subprocess.Popen(command, stdin=script, stdout=subprocess.PIPE) as guest:
        for line in guest.stdout:
            if args.open_browser and not opened and line == b"live\n":
                webbrowser.open_new_tab(origin + "/#new")
                opened = True
            elif not args.open_browser and line in CHECKS:
                try:
                    request_check(origin, CHECKS[line])
                except (ValueError, OSError, KeyError):
                    print("VM check unavailable. Check the web status and retry when idle.", flush=True)
        if guest.wait() not in (0, 255):
            raise SystemExit("The VM console closed unexpectedly.")


if __name__ == "__main__":
    main()
