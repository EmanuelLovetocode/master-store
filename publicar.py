#!/usr/bin/env python3
"""Publica un juego (o una versión nueva) en la Master Store.

Uso:  python3 publicar.py <id-del-juego> [versión]
  - Lee la entrada del juego en app/js/catalog.js (título, textos, botones del control).
  - Crea/actualiza master.json dentro de app/games/<id>/.
  - Empaqueta el juego en dist/<id>-<versión>.zip y calcula su sha256.
  - Copia la portada, sube la Release a GitHub y actualiza catalog.json (commit + push).
"""
import hashlib, json, os, re, subprocess, sys, zipfile, datetime, shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(ROOT, '..', 'app')
REPO = 'EmanuelLovetocode/master-store'
GH = os.path.expanduser('~/.local/bin/gh')


def catalog_entry(gid):
    """Saca la entrada del juego de app/js/catalog.js (es JS, así que se convierte a JSON con cuidado)."""
    src = open(os.path.join(APP, 'js', 'catalog.js'), encoding='utf-8').read()
    m = re.search(r"\{\s*id:\s*'" + re.escape(gid) + r"'(.*?)\n  \}", src, re.S)
    if not m:
        sys.exit('No encontré "' + gid + '" en app/js/catalog.js')
    body = "{ id: '" + gid + "'" + m.group(1) + "\n}"
    body = re.sub(r"^\s*//.*$", '', body, flags=re.M)                 # comentarios
    body = re.sub(r"([{,]\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:", r'\1"\2":', body)  # claves
    body = re.sub(r"'((?:[^'\\]|\\.)*)'", lambda q: json.dumps(q.group(1).replace("\\'", "'")), body)
    body = re.sub(r",\s*([}\]])", r"\1", body)
    return json.loads(body)


def run(*a):
    r = subprocess.run(a, cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        sys.exit('Falló: ' + ' '.join(a) + '\n' + r.stderr)
    return r.stdout.strip()


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    gid = sys.argv[1]
    e = catalog_entry(gid)
    ver = sys.argv[2] if len(sys.argv) > 2 else (e.get('version', '1.0') + '.0' if e.get('version', '1.0').count('.') == 1 else e.get('version'))
    gdir = os.path.join(APP, 'games', gid)
    man = {k: e[k] for k in ('id', 'title', 'kicker', 'genre', 'description', 'accent', 'pad', 'pad2', 'kind', 'web', 'ua', 'minShell') if k in e}
    man.update(version=ver, entry='index.html', developer='Master')
    json.dump(man, open(os.path.join(gdir, 'master.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

    os.makedirs(os.path.join(ROOT, 'dist'), exist_ok=True)
    zpath = os.path.join(ROOT, 'dist', gid + '-' + ver + '.zip')
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
        for base, dirs, files in os.walk(gdir):
            dirs[:] = [d for d in dirs if not d.startswith('.')]
            for f in files:
                if f.startswith('.'):
                    continue
                p = os.path.join(base, f)
                z.write(p, os.path.relpath(p, gdir))
    sha = hashlib.sha256(open(zpath, 'rb').read()).hexdigest()

    cover = 'covers/' + gid + '.jpg'
    shutil.copyfile(os.path.join(gdir, 'cover.jpg'), os.path.join(ROOT, cover))

    tag = gid + '-' + ver
    run(GH, 'release', 'create', tag, zpath, '--repo', REPO, '--title', e['title'] + ' ' + ver, '--notes', 'Versión ' + ver + ' de ' + e['title'] + ' para Master.')

    cpath = os.path.join(ROOT, 'catalog.json')
    cat = json.load(open(cpath, encoding='utf-8'))
    item = dict(man, cover=cover, size=os.path.getsize(zpath), sha256=sha, minMaster='0.2',
                download='https://github.com/' + REPO + '/releases/download/' + tag + '/' + gid + '-' + ver + '.zip')
    cat['games'] = [g for g in cat['games'] if g['id'] != gid] + [item]
    cat['updated'] = datetime.date.today().isoformat()
    json.dump(cat, open(cpath, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

    run('git', 'add', '-A')
    run('git', 'commit', '-m', 'Publica ' + e['title'] + ' ' + ver + '\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>')
    run('git', 'push')
    print('Publicado:', e['title'], ver, '·', round(os.path.getsize(zpath) / 1e6, 2), 'MB · sha256', sha[:12])


if __name__ == '__main__':
    main()
