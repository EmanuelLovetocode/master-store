#!/usr/bin/env python3
"""Publica una Actualización del sistema de Master (la interfaz nueva) en la Master Store.

Uso:  python3 publicar_sistema.py "Novedad 1" "Novedad 2" ...
  1. Antes: sube MASTER_VERSION en app/js/version.js (por ejemplo a '1.0.1').
  2. Este script empaqueta app/ (sin juegos descargados) en dist/sistema-<versión>.zip con su sha256,
     crea la Release "sistema-<versión>" y pone "system" en catalog.json (commit + push).
  3. Cada Master instalado lo verá en Ajustes → Actualización del sistema.

Si cambiaste algo nativo (Swift o Electron) y la interfaz nueva lo necesita, sube también SHELL_VERSION
en native/main.swift y desktop/core.js, crea instaladores nuevos y pasa  --min-shell <n>  aquí:
los Master con un programa más viejo no recibirán esta actualización y verán el aviso de descargar el instalador.
"""
import hashlib, json, os, re, subprocess, sys, zipfile, datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(ROOT, '..', 'app')
REPO = 'EmanuelLovetocode/master-store'
GH = os.path.expanduser('~/.local/bin/gh')


def run(*a):
    r = subprocess.run(a, cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        sys.exit('Falló: ' + ' '.join(a) + '\n' + r.stderr)
    return r.stdout.strip()


def main():
    args = sys.argv[1:]
    min_shell = 1
    if '--min-shell' in args:
        i = args.index('--min-shell'); min_shell = int(args[i + 1]); del args[i:i + 2]
    notes = args or ['Mejoras y correcciones']
    m = re.search(r"MASTER_VERSION\s*=\s*['\"]([0-9.]+)['\"]", open(os.path.join(APP, 'js', 'version.js'), encoding='utf-8').read())
    if not m:
        sys.exit('No encuentro MASTER_VERSION en app/js/version.js')
    ver = m.group(1)

    cpath = os.path.join(ROOT, 'catalog.json')
    cat = json.load(open(cpath, encoding='utf-8'))
    old = (cat.get('system') or {}).get('version')
    if old and [int(x) for x in old.split('.')] >= [int(x) for x in ver.split('.')]:
        sys.exit('La Master Store ya tiene Master ' + old + '. Sube MASTER_VERSION en app/js/version.js primero.')

    os.makedirs(os.path.join(ROOT, 'dist'), exist_ok=True)
    zname = 'sistema-' + ver + '.zip'
    zpath = os.path.join(ROOT, 'dist', zname)
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
        for base, dirs, files in os.walk(APP):
            rel = os.path.relpath(base, APP)
            dirs[:] = [d for d in dirs if not d.startswith('.') and not (rel == '.' and d == 'store')]
            for f in files:
                if not f.startswith('.'):
                    p = os.path.join(base, f)
                    z.write(p, os.path.relpath(p, APP))
    sha = hashlib.sha256(open(zpath, 'rb').read()).hexdigest()

    tag = 'sistema-' + ver
    run(GH, 'release', 'create', tag, zpath, '--repo', REPO, '--latest=false', '--title', 'Master ' + ver,
        '--notes', 'Actualización del sistema Master ' + ver + ':\n' + '\n'.join('- ' + n for n in notes))
    cat['system'] = {'version': ver, 'download': 'https://github.com/' + REPO + '/releases/download/' + tag + '/' + zname,
                     'sha256': sha, 'size': os.path.getsize(zpath), 'notes': notes, 'minShell': min_shell,
                     'date': datetime.date.today().isoformat()}
    cat['updated'] = datetime.date.today().isoformat()
    json.dump(cat, open(cpath, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    run('git', 'add', 'catalog.json')
    run('git', 'commit', '-m', 'Actualización del sistema Master ' + ver + '\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>')
    run('git', 'push')
    print('Publicado: Master', ver, '·', round(os.path.getsize(zpath) / 1e6, 2), 'MB · sha256', sha[:12])


if __name__ == '__main__':
    main()
