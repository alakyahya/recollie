#!/bin/sh
# Installs the release files the way a person does: from a web address, then again as an update, then with a damaged download.
# Usage, after scripts/package.py:  sh tests/from_web.sh <folder to install into> [port of the service]
# With RECOLLIE_HOME set to an empty folder the agents and shortcuts of this computer are left alone.
set -eu
cd "$(dirname "$0")/.."
target=$1 port=${2:-8790} web=8123
work=$(mktemp -d)
python=.venv/bin/python script=install.sh file=recollie.tar.gz
case "$(uname -s)" in
    MINGW* | MSYS*) python=.venv/Scripts/python.exe script=install.ps1 file=recollie.zip; work=$(cygpath -m "$work") ;;
esac
"$python" -m http.server "$web" --bind 127.0.0.1 --directory release >"$work/web.log" 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null || true' EXIT
sleep 2
sed "s#https://github.com/alakyahya/recollie/releases/latest/download#http://127.0.0.1:$web#" "$script" >"$work/$script"
grep -q "127.0.0.1:$web" "$work/$script"

install() {
    if [ "$script" = install.sh ]; then sh "$work/$script" --dir "$target" --yes --agents all --language en --port "$port"
    else powershell -NoProfile -ExecutionPolicy Bypass -File "$work/$script" -Dir "$target" -Yes -Agents all -Language en -Port "$port"; fi
}

echo '--- a new install'
install
"$target/$python" "$target/scripts/setup.py" --check
token=$(cat "$target/data/api-token.txt")
echo '--- an update'
install
"$target/$python" "$target/scripts/setup.py" --check
[ "$token" = "$(cat "$target/data/api-token.txt")" ]
ls "$target/backups" | grep -q '^program-'
echo '--- a damaged download'
cp "release/$file" "$work/$file"
printf x >>"release/$file"
if install; then echo 'A damaged download was installed.'; exit 1; fi
cp "$work/$file" "release/$file"
"$target/$python" "$target/scripts/setup.py" --check >/dev/null  # the version that was there goes on running
"$target/$python" "$target/scripts/setup.py" --uninstall
echo '--- all good'
