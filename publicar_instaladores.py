#!/usr/bin/env python3
"""Publica los instaladores de Master (Mac, Windows y Linux) para la página de descargas.

Uso:  python3 publicar_instaladores.py [--run <id> | --dist]
  - Mac:  usa ../dist/Master-<versión>-mac.dmg (créalo antes con ../native/dmg.sh).
  - Windows y Linux:  baja el .exe y el .AppImage de la última compilación correcta de
    "Instaladores" en el repositorio privado master-console (o de la que digas con --run).
  - Los sube a la Release fija "descargas" con nombres que no cambian, así los enlaces de la
    página nunca se rompen:
        https://github.com/EmanuelLovetocode/master-store/releases/download/descargas/Master-mac.dmg
        https://github.com/EmanuelLovetocode/master-store/releases/download/descargas/Master-windows.exe
        https://github.com/EmanuelLovetocode/master-store/releases/download/descargas/Master-linux.AppImage
  - Anota versión, tamaños y sha256 en catalog.json ("installers" y "shell") para la página y para
    el aviso "Nueva versión del programa" dentro de Master.
"""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile, datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.join(ROOT, '..')
REPO = 'EmanuelLovetocode/master-store'
SRC = 'EmanuelLovetocode/master-console'
GH = os.path.expanduser('~/.local/bin/gh')
BASE = 'https://github.com/' + REPO + '/releases/download/descargas/'
PAGE = 'https://emanuellovetocode.github.io/master-store/'   # cámbiala por la landing de Lovable cuando exista


def run(*a, cwd=ROOT):
    r = subprocess.run(a, cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        sys.exit('Falló: ' + ' '.join(a) + '\n' + r.stderr)
    return r.stdout.strip()


def main():
    ver = re.search(r"MASTER_VERSION\s*=\s*['\"]([0-9.]+)['\"]", open(os.path.join(MASTER, 'app', 'js', 'version.js')).read()).group(1)
    shell = int(re.search(r'SHELL_VERSION\s*=\s*(\d+)', open(os.path.join(MASTER, 'desktop', 'core.js')).read()).group(1))
    dmg = os.path.join(MASTER, 'dist', 'Master-' + ver + '-mac.dmg')
    if not os.path.exists(dmg):
        sys.exit('Falta ' + dmg + ' → corre ../native/dmg.sh')

    args = sys.argv[1:]
    tmp = tempfile.mkdtemp(prefix='master-instaladores-')
    if '--dist' in args:      # usar el .exe y el .AppImage ya bajados en ../dist
        search = os.path.join(MASTER, 'dist')
    else:
        run_id = args[args.index('--run') + 1] if '--run' in args else run(
            GH, 'run', 'list', '--repo', SRC, '--workflow', 'instaladores.yml', '--status', 'success', '--limit', '1', '--json', 'databaseId', '--jq', '.[0].databaseId')
        if not run_id:
            sys.exit('No hay una compilación correcta de "Instaladores" en ' + SRC)
        run(GH, 'run', 'download', run_id, '--repo', SRC, '--dir', tmp)
        search = tmp
    found = {}
    for base, _, files in os.walk(search):
        for f in files:
            if f == 'Master-' + ver + '-win.exe': found['windows'] = os.path.join(base, f)
            if f == 'Master-' + ver + '-linux.AppImage': found['linux'] = os.path.join(base, f)
    if len(found) < 2:
        sys.exit('No encontré los instaladores de Master ' + ver + ' (encontré: ' + ', '.join(found) + ')')
    found['mac'] = dmg

    names = {'mac': 'Master-mac.dmg', 'windows': 'Master-windows.exe', 'linux': 'Master-linux.AppImage'}
    out, files = {}, []
    for k, p in found.items():
        dest = os.path.join(tmp, names[k]); shutil.copyfile(p, dest); files.append(dest)
        out[k] = {'url': BASE + names[k], 'size': os.path.getsize(dest), 'sha256': hashlib.sha256(open(dest, 'rb').read()).hexdigest()}

    notes = 'Instaladores de Master ' + ver + ' (Mac, Windows y Linux). Los enlaces de esta Release no cambian: siempre traen la última versión.'
    if subprocess.run([GH, 'release', 'view', 'descargas', '--repo', REPO], capture_output=True).returncode:
        run(GH, 'release', 'create', 'descargas', *files, '--repo', REPO, '--latest=false', '--title', 'Descargar Master', '--notes', notes)
    else:
        run(GH, 'release', 'upload', 'descargas', *files, '--repo', REPO, '--clobber')
        run(GH, 'release', 'edit', 'descargas', '--repo', REPO, '--notes', notes)

    cpath = os.path.join(ROOT, 'catalog.json')
    cat = json.load(open(cpath, encoding='utf-8'))
    cat['installers'] = dict(out, version=ver, date=datetime.date.today().isoformat())
    cat['shell'] = {'version': shell, 'page': (cat.get('shell') or {}).get('page', PAGE)}
    cat['updated'] = datetime.date.today().isoformat()
    json.dump(cat, open(cpath, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    run('git', 'add', 'catalog.json')
    run('git', 'commit', '-m', 'Instaladores de Master ' + ver + '\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>')
    run('git', 'push')
    shutil.rmtree(tmp, ignore_errors=True)
    for k, v in out.items():
        print(f"{k:8} {v['size'] / 1e6:6.1f} MB  {v['url']}")


if __name__ == '__main__':
    main()
