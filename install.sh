#!/bin/sh
# Installs or updates Recollie on macOS and Linux. Needs neither Python nor Node nor administrator rights, only curl and tar.
#
#   curl -fsSL https://github.com/alakyahya/recollie/releases/latest/download/install.sh | sh
#
# Inside an unpacked download or a git checkout it installs right there; otherwise it downloads the newest release into ~/Recollie.
# Running it again updates the program. data/, backups/ and .venv/ are never replaced. Everything it downloads stays inside the folder.
#
#   --dir PATH     where to install
#   --tar FILE     a recollie.tar.gz on this computer, instead of the download
#   --files-only   bring the program and its packages, and leave the questions to setup.py; AGENT-INSTALL.md does it like this
#   anything else goes to scripts/setup.py, which explains it: --yes --language --name --agents --others --secrets --ai --meaning --folders --autostart --port --no-start
set -eu

release='https://github.com/alakyahya/recollie/releases/latest/download/recollie.tar.gz'
uv_version='0.11.24'

fail() { printf '\nRecollie was not installed: %s\n' "$1" >&2; exit 1; }

install_recollie() {
    dir='' tar='' files_only=''
    # What belongs to setup.py stays in "$@"; what belongs here is taken out.
    left=$#
    while [ "$left" -gt 0 ]; do
        word=$1; shift; left=$((left - 1))
        case $word in
            --dir) [ "$left" -gt 0 ] || fail '--dir needs a folder'; dir=$1; shift; left=$((left - 1)) ;;
            --tar) [ "$left" -gt 0 ] || fail '--tar needs a file'; tar=$1; shift; left=$((left - 1)) ;;
            --files-only) files_only=yes ;;
            *) set -- "$@" "$word" ;;
        esac
    done

    sum() { if command -v sha256sum >/dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d ' ' -f 1; }
    command -v curl >/dev/null || fail 'curl is needed. Install it with the package manager of this system.'
    case "$(uname -s) $(uname -m)" in
        'Darwin arm64') target='aarch64-apple-darwin' hash='7578c6087c5cd76981732b1f5d126248101faebdf81016ba780a65ce03653cdf' ;;
        'Darwin x86_64') target='x86_64-apple-darwin' hash='8e026ec796a2760c33c832298b0910bf07fb369d00cc075761c321923ac37522' ;;
        'Linux x86_64') target='x86_64-unknown-linux-gnu' hash='5ce1ad074a78f96c5c8122088bb85a12eb282195bc1453151a48762e4fc31fed' ;;
        'Linux aarch64' | 'Linux arm64') target='aarch64-unknown-linux-gnu' hash='e22c66d36a0098b17cff80a8647e0b8c58202af899d4e9eb820fc7ad126435a1' ;;
        *) fail "$(uname -s) on $(uname -m) is not supported. On Windows use install.ps1." ;;
    esac

    # 1. The program
    here=''
    if [ -f "$0" ]; then here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd); [ -f "$here/backend/server.py" ] || here=''; fi
    if [ -n "$here" ] && [ -z "$dir" ] && [ -z "$tar" ]; then root=$here
    else
        if [ -n "$tar" ]; then case $tar in /*) ;; *) tar="$PWD/$tar" ;; esac; [ -f "$tar" ] || fail "$tar was not found."; fi
        root=${dir:-$HOME/Recollie}
        [ ! -e "$root/.git" ] || fail "$root is a git checkout. Update it with git pull, then run ./install.sh in it."
        if [ ! -f "$root/backend/server.py" ] && [ -d "$root" ] && [ -n "$(ls -A "$root")" ]; then fail "$root already has other files in it. Choose another folder with --dir."; fi
        mkdir -p "$root"; root=$(CDPATH='' cd -- "$root" && pwd)
        new="$root/runtime/new"
        rm -rf "$new"; mkdir -p "$new"
        if [ -z "$tar" ]; then
            echo 'Downloading Recollie...'
            tar="$new/recollie.tar.gz"
            curl -fsSL "$release" -o "$tar" && curl -fsSL "$release.sha256" -o "$tar.sha256" || fail 'the download did not work.'
            [ "$(sum "$tar")" = "$(cut -d ' ' -f 1 "$tar.sha256")" ] || fail 'the download of Recollie is damaged. Try again.'
        fi
        tar -xzf "$tar" -C "$new" || fail 'the download is damaged. Try again.'
        fresh="$new/Recollie"
        if [ ! -f "$fresh/backend/server.py" ] || [ ! -f "$fresh/dist/index.html" ]; then fail 'the download is not a Recollie release.'; fi
        if [ -x "$root/.venv/bin/python" ] && [ -f "$root/scripts/launch.py" ]; then "$root/.venv/bin/python" "$root/scripts/launch.py" --stop || fail 'the running service could not be stopped.'; fi
        # The version from before goes into backups/.
        before="$root/backups/program-$(date +%Y%m%d-%H%M%S)"
        for item in "$fresh"/* "$fresh"/.[!.]*; do
            [ -e "$item" ] || continue
            name=$(basename -- "$item")
            case $name in data | backups | runtime | .venv) continue ;; esac
            if [ -e "$root/$name" ]; then mkdir -p "$before"; mv "$root/$name" "$before/" || fail "$root/$name could not be replaced. The earlier version is in $before."; fi
            mv "$item" "$root/" || fail "$name could not be put in place. The earlier version is in $before."
        done
        rm -rf "$new"
    fi
    echo "Folder: $root"
    cd "$root"
    mkdir -p runtime

    # 2. Python and the packages, by uv. Both stay inside the folder and change nothing else on the computer.
    uv="$root/runtime/uv/uv"
    if [ ! -x "$uv" ]; then
        echo 'Downloading uv, which brings Python along...'
        file="$root/runtime/uv.tar.gz"
        curl -fsSL "https://github.com/astral-sh/uv/releases/download/$uv_version/uv-$target.tar.gz" -o "$file" || fail 'uv could not be downloaded.'
        if [ "$(sum "$file")" != "$hash" ]; then rm -f "$file"; fail 'the download of uv is damaged. Try again.'; fi
        mkdir -p runtime/uv
        tar -xzf "$file" -C runtime/uv --strip-components 1
        rm -f "$file"
    fi
    export UV_PYTHON_INSTALL_DIR="$root/runtime/python" UV_CACHE_DIR="$root/runtime/cache" UV_PYTHON_PREFERENCE=only-managed UV_NO_CONFIG=1 UV_PYTHON_INSTALL_BIN=0
    unset VIRTUAL_ENV
    python="$root/.venv/bin/python"
    if [ ! -x "$python" ] || ! "$python" -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then
        echo 'Preparing Python...'
        "$uv" venv --quiet --clear --python 3.11 .venv || fail 'Python could not be prepared; the message above says why.'
    fi
    echo 'Installing packages...'
    "$uv" pip install --quiet --python "$python" -r requirements.lock.txt -r requirements-media.txt || fail 'the packages could not be installed; the message above says why.'
    rm -rf "$root/runtime/cache"

    # 3. The interface. A release has it ready; a git checkout builds it.
    if [ ! -f dist/index.html ] || [ -e .git ]; then
        command -v npx >/dev/null || fail 'a git checkout has no ready interface. Install Node.js 20 or newer, or use recollie.tar.gz from the releases page.'
        echo 'Building the interface...'
        npx --yes pnpm@11 install --frozen-lockfile && npx --yes pnpm@11 build || fail 'the interface could not be built.'
    fi

    # 4. Questions, agents, start
    if [ -n "$files_only" ]; then echo 'The program is ready. Next: ./.venv/bin/python scripts/setup.py --who'; return; fi
    if [ ! -t 0 ] && [ -r /dev/tty ] && [ -t 1 ]; then "$python" scripts/setup.py "$@" </dev/tty   # "curl | sh": the answers come from the terminal
    else "$python" scripts/setup.py "$@"; fi
}

install_recollie "$@"
