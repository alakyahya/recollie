"""Makes release/recollie.zip, and recollie.tar.gz for macOS and Linux, each with its SHA-256 beside it for the installers: the files of the repository and the built interface, which is all an install needs.

Run `pnpm build` before it. Only files that git knows or would add go in, so data, keys and private notes stay out.
"""
import hashlib
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEFT_OUT = ('tests/', 'demo/', '.github/', '.gitattributes', '.gitignore', 'assets/social-card.png', 'assets/readme/', 'glama.json')


def main():
    if not (ROOT / 'dist' / 'index.html').is_file():
        sys.exit('dist/ is missing: run pnpm build first.')
    listed = subprocess.run(['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard'], cwd=ROOT, capture_output=True, check=True, encoding='utf-8').stdout
    names = sorted({name for name in listed.split('\0') if name and not name.startswith(LEFT_OUT) and (ROOT / name).is_file()}
                   | {path.relative_to(ROOT).as_posix() for path in (ROOT / 'dist').rglob('*') if path.is_file()})
    target = ROOT / 'release' / 'recollie.zip'
    target.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as made:
        for name in names:
            made.write(ROOT / name, 'Recollie/' + name)

    def mode(entry):
        entry.mode = 0o755 if entry.name.endswith('.sh') else 0o644
        entry.uid = entry.gid = 0
        entry.uname = entry.gname = ''
        return entry
    with tarfile.open(target.with_name('recollie.tar.gz'), 'w:gz', compresslevel=9) as made:
        for name in names:
            made.add(ROOT / name, 'Recollie/' + name, filter=mode)
    for made in (target, target.with_name('recollie.tar.gz')):
        made.with_name(made.name + '.sha256').write_bytes(f'{hashlib.sha256(made.read_bytes()).hexdigest()}  {made.name}\n'.encode())
    print(f'{target}: {len(names)} files, {target.stat().st_size / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
