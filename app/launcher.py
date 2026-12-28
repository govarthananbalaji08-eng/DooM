"""Unified command-line launcher for DOOM."""

from __future__ import annotations

import argparse
import importlib.metadata
import importlib.util
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path
from typing import Sequence

ROOT_DIR = Path(__file__).resolve().parents[1]
APP_VERSION = "0.3.0"
OLLAMA_TAGS_URL = "http://127.0.0.1:11434/api/tags"
DEFAULT_MODEL = "qwen2.5:3b"
REQUIRED_MODULES = {
    "fastapi": "fastapi",
    "uvicorn": "uvicorn",
    "textual": "textual",
    "rich": "rich",
    "requests": "requests",
    "jinja2": "jinja2",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="doom",
        description="DOOM — your local-first personal AI assistant.",
        add_help=True,
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"DOOM {APP_VERSION}",
    )
    commands = parser.add_subparsers(dest="command")

    web_parser = commands.add_parser(
        "web",
        help="start the local web dashboard and open your browser",
        description="Run the DOOM web dashboard on your local machine.",
    )
    web_parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="interface to bind (default: 127.0.0.1; keep local unless you understand the risks)",
    )
    web_parser.add_argument(
        "--port",
        type=_valid_port,
        default=8000,
        help="local web port (default: 8000)",
    )
    web_parser.add_argument(
        "--no-browser",
        action="store_true",
        help="start the server without opening a browser",
    )

    commands.add_parser("doctor", help="check DOOM's installation and local AI connection")
    commands.add_parser("update", help="safely update the current Git branch")
    commands.add_parser("version", help="show the installed DOOM version")
    commands.add_parser("help", help="show the command reference")
    return parser


def _valid_port(value: str) -> int:
    try:
        port = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("port must be a number") from exc
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError("port must be between 1 and 65535")
    return port


def _prepare_runtime() -> None:
    """Run relative-path application code from the installed project root."""
    os.chdir(ROOT_DIR)


def run_cli() -> int:
    _prepare_runtime()
    try:
        from app.cli.tui import DoomTUI
    except ImportError as exc:
        print(f"DOOM CLI could not start: {exc}", file=sys.stderr)
        print("Run 'doom doctor' to inspect the installation.", file=sys.stderr)
        return 1

    DoomTUI().run()
    return 0


def _open_browser_when_ready(server: object, url: str) -> None:
    """Open the browser only after Uvicorn has completed startup."""
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if getattr(server, "started", False):
            webbrowser.open(url)
            return
        if getattr(server, "should_exit", False):
            return
        time.sleep(0.2)
    print(f"DOOM is starting. Open this address manually: {url}")


def run_web(host: str, port: int, open_browser: bool = True) -> int:
    _prepare_runtime()
    try:
        import uvicorn
    except ImportError:
        print("Uvicorn is missing. Run 'doom doctor' or reinstall DOOM.", file=sys.stderr)
        return 1

    # Fail early with a clear message instead of a long server traceback.
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            probe.bind((host, port))
    except OSError as exc:
        print(f"Cannot start DOOM Web on {host}:{port}: {exc}", file=sys.stderr)
        suggestion = f"doom web --port {port + 1}" if port < 65535 else "doom web --port 8001"
        print(f"Try another port: {suggestion}", file=sys.stderr)
        return 1

    browser_host = "127.0.0.1" if host in {"0.0.0.0", "::"} else host
    url = f"http://{browser_host}:{port}/dashboard"
    print(f"Starting DOOM Web at {url}")
    print("Press Ctrl+C to stop the web server.")

    server = uvicorn.Server(
        uvicorn.Config(
            "app.api.server:app",
            host=host,
            port=port,
            log_level="info",
            reload=False,
        )
    )
    if open_browser:
        threading.Thread(
            target=_open_browser_when_ready,
            args=(server, url),
            daemon=True,
            name="doom-browser-opener",
        ).start()

    try:
        server.run()
    except KeyboardInterrupt:
        print("\nDOOM Web stopped.")
    return 0


def _print_check(label: str, ok: bool, detail: str = "") -> None:
    mark = "[OK]" if ok else "[MISSING]"
    suffix = f" — {detail}" if detail else ""
    print(f"{mark:10} {label}{suffix}")


def run_doctor() -> int:
    _prepare_runtime()
    print(f"DOOM Doctor — version {APP_VERSION}")
    print(f"Project: {ROOT_DIR}")
    print(f"Python:  {sys.version.split()[0]}")
    print()

    python_ok = sys.version_info >= (3, 11)
    _print_check("Python 3.11+", python_ok)
    venv_ok = sys.prefix != sys.base_prefix
    _print_check("Virtual environment", venv_ok, sys.prefix)

    missing: list[str] = []
    for label, module_name in REQUIRED_MODULES.items():
        available = importlib.util.find_spec(module_name) is not None
        _print_check(f"Python package: {label}", available)
        if not available:
            missing.append(label)

    ollama_path = shutil.which("ollama")
    _print_check("Ollama command", bool(ollama_path), ollama_path or "install Ollama to use the default local model")

    try:
        with urllib.request.urlopen(OLLAMA_TAGS_URL, timeout=2) as response:
            payload = json.loads(response.read().decode("utf-8"))
        model_names = {
            item.get("name", "") for item in payload.get("models", [])
            if isinstance(item, dict)
        }
        model_found = any(name == DEFAULT_MODEL or name.startswith(DEFAULT_MODEL + "-") for name in model_names)
        _print_check("Ollama service", True, "reachable at 127.0.0.1:11434")
        _print_check(f"Model: {DEFAULT_MODEL}", model_found, "available" if model_found else f"run: ollama pull {DEFAULT_MODEL}")
    except (OSError, urllib.error.URLError, json.JSONDecodeError, TimeoutError):
        _print_check("Ollama service", False, "start Ollama, then run: ollama pull " + DEFAULT_MODEL)
        _print_check(f"Model: {DEFAULT_MODEL}", False, "not checked because Ollama is unavailable")

    database_path = ROOT_DIR / "database" / "doom.db"
    if database_path.exists():
        _print_check("Local conversation database", True, str(database_path))
    else:
        print(f"[INFO]     Local conversation database — not created yet: {database_path}")

    print()
    if missing or not python_ok or not venv_ok:
        print("Some required components are missing. Re-run ./install.sh from the DOOM folder.")
        return 1
    print("DOOM's Python installation looks healthy.")
    print("Ollama/model checks are reported separately because Ollama is installed and managed by the user.")
    return 0


def _git(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=ROOT_DIR,
        text=True,
        check=check,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )


def _install_requirements() -> None:
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "-r", str(ROOT_DIR / "requirements.txt")],
        cwd=ROOT_DIR,
        check=True,
    )


def _validate_project() -> None:
    subprocess.run(
        [sys.executable, "-m", "compileall", "-q", "app"],
        cwd=ROOT_DIR,
        check=True,
    )
    subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
        cwd=ROOT_DIR,
        check=True,
    )


def run_update() -> int:
    _prepare_runtime()
    if not (ROOT_DIR / ".git").exists() or shutil.which("git") is None:
        print("DOOM update requires a Git clone of the repository.", file=sys.stderr)
        return 1

    status = _git("status", "--porcelain", check=False)
    if status.returncode != 0:
        print(status.stdout.strip(), file=sys.stderr)
        return 1
    if status.stdout.strip():
        print("DOOM update stopped because this project has local changes or untracked files.", file=sys.stderr)
        print("Commit or safely back up those files first, then run 'doom update' again.", file=sys.stderr)
        print(status.stdout.rstrip(), file=sys.stderr)
        return 1

    upstream = _git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}", check=False)
    if upstream.returncode != 0:
        print("This Git branch has no upstream tracking branch.", file=sys.stderr)
        print("Set one with: git push -u origin <branch>", file=sys.stderr)
        return 1

    old_head = _git("rev-parse", "HEAD").stdout.strip()
    print(f"Updating DOOM from {upstream.stdout.strip()} using fast-forward only...")
    pull = _git("pull", "--ff-only", check=False)
    if pull.returncode != 0:
        print(pull.stdout, file=sys.stderr)
        print("Update was not applied. Resolve the Git issue manually.", file=sys.stderr)
        return 1
    print(pull.stdout or "Already up to date.")

    try:
        _install_requirements()
        _validate_project()
    except (subprocess.CalledProcessError, OSError) as exc:
        print(f"Update validation failed: {exc}", file=sys.stderr)
        print("Restoring the previous Git revision...", file=sys.stderr)
        rollback = _git("reset", "--hard", old_head, check=False)
        if rollback.returncode == 0:
            print("Code was rolled back to the previous revision.", file=sys.stderr)
        else:
            print(rollback.stdout, file=sys.stderr)
        return 1

    print("DOOM update completed successfully.")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        return run_cli()
    if args.command == "web":
        return run_web(args.host, args.port, open_browser=not args.no_browser)
    if args.command == "doctor":
        return run_doctor()
    if args.command == "update":
        return run_update()
    if args.command == "version":
        print(f"DOOM {APP_VERSION}")
        return 0
    if args.command == "help":
        parser.print_help()
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
