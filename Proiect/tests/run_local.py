"""Exercise a UiPath project only against an ephemeral loopback Hub."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from threading import Thread

from mock_hub import FAULTS, PAUSE_AFTER, HTTPServer, Handler, Hub


def execute(project, port, expected_error=None):
    cli = shutil.which("uip.cmd" if os.name == "nt" else "uip")
    if not cli:
        raise RuntimeError("The UiPath CLI must be on PATH")
    result = subprocess.run([cli, "rpa", "run", "--project-dir", str(project),
                             "--file-path", "Main.xaml", "--output", "json",
                             "--input-arguments", f"in_BaseUrl=http://127.0.0.1:{port}"],
                            stdout=subprocess.PIPE, encoding="utf-8", errors="replace")
    print(result.stdout, flush=True)
    envelope = json.loads(result.stdout[result.stdout.rfind("\n{") + 1:])
    data = envelope.get("Data") or {}
    if "hasErrors" in data:
        passed = data["hasErrors"] is False and data.get("errorMessage") is None and data.get("debugState") in (None, "Completed")
    else:
        passed = data.get("output") == "Session ended" and data.get("errors") == []
    if expected_error:
        if passed or result.returncode == 0 or expected_error not in result.stdout:
            raise RuntimeError("Expected an unsuccessful exit with " + expected_error)
    elif not passed or result.returncode:
        raise RuntimeError("UiPath run did not complete successfully")


def check(mode, project):
    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        hub = server.hub = Hub(mode if mode in FAULTS else "normal")
        server.errors = []
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            fault = {"validation": "HTTP 422", "ambiguous": "Ambiguous POST",
                     "timeout": "Ambiguous POST", "mixed-notification": "Ambiguous POST"}.get(mode)
            execute(project, server.server_port, "RUN_PAUSED" if mode in PAUSE_AFTER else fault)
            if mode == "template":
                if hub.reads != {"/context", "/config"} or hub.attempts:
                    raise RuntimeError("Expected only the template reads")
            else:
                print(hub.verify())
                if mode in ("normal", "ambiguous", "timeout", "mixed-notification") or mode in PAUSE_AFTER:
                    execute(project, server.server_port)
                    print(hub.verify())
                    if hub.starts != 2:
                        raise RuntimeError("Missing second execution")
            if server.errors:
                raise RuntimeError(server.errors)
            print("PASS", mode, flush=True)
        finally:
            server.shutdown()
            worker.join()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("modes", nargs="+", choices=["template", *FAULTS])
    args = parser.parse_args()
    for mode in args.modes:
        check(mode, Path(__file__).resolve().parents[1] / "SablonFaza2CS")
