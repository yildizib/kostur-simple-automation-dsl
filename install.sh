#!/bin/sh
# Installs Koştur for the current user: https://github.com/yildizib/kostur-simple-automation-dsl
#   curl -fsSL https://raw.githubusercontent.com/yildizib/kostur-simple-automation-dsl/develop/install.sh | sh
# Run it again to update. To remove: rm -r ~/.local/share/kostur ~/.local/bin/kostur
set -eu

main() {
    source="${KOSTUR_SOURCE:-https://github.com/yildizib/kostur-simple-automation-dsl/archive/refs/heads/develop.tar.gz}"
    home="$HOME/.local/share/kostur"
    bin="$HOME/.local/bin"

    case "$(uname -s)" in
        Darwin | Linux) ;;
        *) fail "Koştur macOS ve Linux'ta çalışır. / Koştur runs on macOS and Linux." ;;
    esac

    python=""
    for name in python3.14 python3.13 python3.12 python3.11 python3; do
        if command -v "$name" >/dev/null 2>&1 && "$name" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
            python="$name"
            break
        fi
    done
    [ -n "$python" ] || fail "Python 3.11 ya da üstü gerekli. / Python 3.11 or later is required: https://www.python.org/downloads/"

    # Never replace a command that this script did not install.
    if [ -e "$bin/kostur" ] || [ -L "$bin/kostur" ]; then
        [ "$(readlink "$bin/kostur" || true)" = "$home/bin/kostur" ] || fail "$bin/kostur zaten var, dokunulmadı. / $bin/kostur already exists, left as it is."
    fi

    echo "Koştur kuruluyor / Installing Koştur: $home"
    "$python" -m venv "$home" || fail "Sanal ortam kurulamadı; Debian/Ubuntu: sudo apt install python3-venv / Could not create the virtual environment."
    "$home/bin/python" -m pip install --quiet --disable-pip-version-check --upgrade --force-reinstall "$source"
    mkdir -p "$bin"
    ln -sf "$home/bin/kostur" "$bin/kostur"

    echo "Hazır / Ready: kostur --help"
    case ":$PATH:" in
        *":$bin:"*) ;;
        *) echo "Önce bu satırı kabuk ayarınıza ekleyin / First add this line to your shell profile:"
           echo "  export PATH=\"\$HOME/.local/bin:\$PATH\"" ;;
    esac
}

fail() {
    echo "$1" >&2
    exit 1
}

main  # last line: a download that stops halfway runs nothing
