#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
cd "$ROOT_DIR"
VENV_DIR="$ROOT_DIR/venv"
LOCAL_BIN="$HOME/.local/bin"
LAUNCHER="$LOCAL_BIN/doom"

say() { printf '\033[1;36m[DOOM]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[DOOM warning]\033[0m %s\n' "$*" >&2; }
fail() { printf '\033[1;31m[DOOM error]\033[0m %s\n' "$*" >&2; exit 1; }

[[ "$(uname -s)" == "Linux" ]] || fail "This installer currently supports Linux."
[[ "$EUID" -ne 0 ]] || fail "Do not run this installer with sudo. Run it as your normal user."
[[ -f "$ROOT_DIR/requirements.txt" && -d "$ROOT_DIR/app" ]] || fail "Run this script from a valid DOOM source checkout."

PYTHON="$(command -v python3 || true)"
[[ -n "$PYTHON" ]] || fail "Python 3 was not found. Install Python 3.11 or newer first."
"$PYTHON" - <<'PY' || fail "DOOM requires Python 3.11 or newer."
import sys
if sys.version_info < (3, 11):
    raise SystemExit(1)
print(f"Using Python {sys.version.split()[0]}")
PY

if [[ ! -x "$VENV_DIR/bin/python" ]]; then
    say "Creating the DOOM virtual environment..."
    if ! "$PYTHON" -m venv "$VENV_DIR"; then
        cat >&2 <<'EOF'
Could not create the virtual environment.
On Debian, Ubuntu, Kali or Parrot OS, install the venv package and retry:
  sudo apt update
  sudo apt install python3-venv python3-pip
EOF
        exit 1
    fi
else
    say "Reusing the existing DOOM virtual environment."
fi

VENV_PYTHON="$VENV_DIR/bin/python"
"$VENV_PYTHON" - <<'PY' || fail "The existing DOOM virtual environment uses an unsupported Python version."
import sys
if sys.version_info < (3, 11):
    raise SystemExit(1)
PY

say "Installing DOOM and its Python dependencies..."
"$VENV_PYTHON" -m pip install --upgrade pip
"$VENV_PYTHON" -m pip install -r "$ROOT_DIR/requirements.txt"

say "Validating the application before registering the launcher..."
"$VENV_PYTHON" -m compileall -q app
if [[ -d tests ]]; then
    "$VENV_PYTHON" -m unittest discover -s tests -v
fi

mkdir -p "$LOCAL_BIN"
if [[ -e "$LAUNCHER" || -L "$LAUNCHER" ]]; then
    if ! grep -q "DOOM launcher managed by install.sh" "$LAUNCHER" 2>/dev/null; then
        BACKUP_LAUNCHER="$LAUNCHER.backup.$(date +%Y%m%d-%H%M%S)"
        mv "$LAUNCHER" "$BACKUP_LAUNCHER"
        warn "An existing ~/.local/bin/doom command was backed up to $BACKUP_LAUNCHER"
    fi
fi

"$VENV_PYTHON" - "$ROOT_DIR" "$VENV_PYTHON" "$LAUNCHER" <<'PY'
from pathlib import Path
import shlex
import sys

root = str(Path(sys.argv[1]).resolve())
python = str(Path(root) / "venv" / "bin" / "python")
launcher = Path(sys.argv[3])
script = (
    "#!/bin/sh\n"
    "# DOOM launcher managed by install.sh\n"
    f"DOOM_ROOT={shlex.quote(root)}\n"
    f"DOOM_PYTHON={shlex.quote(python)}\n"
    'cd "$DOOM_ROOT" || exit 1\n'
    'exec "$DOOM_PYTHON" -m app.launcher "$@"\n'
)
launcher.write_text(script, encoding="utf-8")
launcher.chmod(0o755)
PY

add_path_block() {
    local file="$1"
    mkdir -p "$(dirname "$file")"
    touch "$file"
    if ! grep -q 'DOOM LOCAL BIN PATH' "$file"; then
        cat >> "$file" <<'EOF'

# >>> DOOM LOCAL BIN PATH >>>
case ":$PATH:" in
    *":$HOME/.local/bin:"*) ;;
    *) export PATH="$HOME/.local/bin:$PATH" ;;
esac
# <<< DOOM LOCAL BIN PATH <<<
EOF
    fi
}

SHELL_NAME="$(basename "${SHELL:-/bin/bash}")"
if [[ "$SHELL_NAME" == "fish" ]]; then
    FISH_CONF="$HOME/.config/fish/conf.d/doom-path.fish"
    mkdir -p "$(dirname "$FISH_CONF")"
    cat > "$FISH_CONF" <<'EOF'
# DOOM LOCAL BIN PATH
if not contains -- "$HOME/.local/bin" $PATH
    set -gx PATH "$HOME/.local/bin" $PATH
end
EOF
else
    add_path_block "$HOME/.profile"
    case "$SHELL_NAME" in
        bash) add_path_block "$HOME/.bashrc" ;;
        zsh) add_path_block "$HOME/.zshrc" ;;
        *) add_path_block "$HOME/.profile" ;;
    esac
fi

if command -v ollama >/dev/null 2>&1; then
    say "Ollama command found. Run 'ollama pull qwen2.5:3b' if the default model is not installed."
else
    warn "Ollama was not found. Install it separately to use DOOM's default local AI model."
    warn "Official download: https://ollama.com/download"
fi

printf '\nDOOM installation completed.\n'
printf 'Project: %s\n' "$ROOT_DIR"
printf 'Launcher: %s\n' "$LAUNCHER"
printf '\nOpen a new terminal, then run:\n'
printf '  doom          Launch the CLI\n'
printf '  doom web      Launch the web dashboard\n'
printf '  doom doctor   Check the installation\n'
printf '  doom help     Show all commands\n'
printf '\nTo use the command in this terminal immediately, run:\n'
printf '  export PATH="$HOME/.local/bin:$PATH"\n'
