"""Offline check and optional manual Project C session with the course runner."""

import argparse
import getpass
import json
import os
from pathlib import Path
import subprocess
import sys
import warnings
from xml.etree import ElementTree


PROJECT = Path(__file__).resolve().parent / "SablonFaza2CS"
RUNNER = PROJECT / "bpa_runner.py"
# Student guide, page 1. The runner obtains a different BASE_URL for each run.
HUB = "https://apb.majordom.tech"


def check_files():
    if sys.version_info < (3, 10):
        raise ValueError("The course runner requires Python 3.10 or later.")
    compile(RUNNER.read_bytes(), str(RUNNER), "exec")
    api = json.loads((PROJECT / "openapi/C-procurement.json").read_text("utf-8-sig"))
    for path, method in [("/context", "get"), ("/config", "get"), ("/report", "post")]:
        if method not in api["paths"][path]:
            raise ValueError(f"Missing {method.upper()} {path} in the Project C API.")
    manifest = json.loads((PROJECT / "project.json").read_text("utf-8-sig"))
    if manifest["main"] != "Main.xaml":
        raise ValueError("Expected Main.xaml as the project entry point.")
    main = ElementTree.parse(PROJECT / "Main.xaml")
    ElementTree.parse(PROJECT / "HubRequest.xaml")
    xaml = "{http://schemas.microsoft.com/winfx/2006/xaml}"
    args = main.findall(f"./{xaml}Members/{xaml}Property")
    if [(a.get("Name"), a.get("Type")) for a in args] != [("in_BaseUrl", "InArgument(x:String)")]:
        raise ValueError("Expected a single String input named in_BaseUrl.")
    print(f"Project C API {api['info']['version']} | Main.xaml (in_BaseUrl) | runner syntax OK")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--start", choices=["sandbox", "public", "restart"],
                        help="Create a live manual run. Restart uses public with a pause after 5 writes.")
    args = parser.parse_args(argv)
    try:
        check_files()
    except (OSError, ValueError, KeyError, SyntaxError, ElementTree.ParseError) as error:
        parser.error(f"Offline check failed. {error}")
    if not args.start:
        print("Offline check complete. No credentials requested or network calls made.")
        return 0

    suite = "sandbox" if args.start == "sandbox" else "public"
    command = [sys.executable, "-I", "-B", str(RUNNER), "--project", "C", "--suite", suite, "--manual"]
    if args.start == "restart":
        command.extend(["--kill-after-writes", "5"])
    if not sys.stdin.isatty() or not sys.stdout.isatty() or not sys.stderr.isatty():
        parser.error("Use an interactive terminal. The runner displays a private run URL.")
    print(f"Live Project C session at {HUB} ({args.start}). Press Ctrl+C now to cancel.")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            key = getpass.getpass("Personal BPA key (hidden): ").strip()
        except (getpass.GetPassWarning, EOFError):
            parser.error("Cannot read the key privately. Use an interactive terminal.")
    if not key:
        parser.error("No key entered. No run started.")
    env = os.environ.copy()
    env.pop("BPA_STAFF_KEY", None)
    env.update(BPA_HUB=HUB, BPA_KEY=key)
    return subprocess.run(command, env=env).returncode


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
