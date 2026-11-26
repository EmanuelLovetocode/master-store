# Master Store

Catálogo oficial de juegos de **Master**, la consola de videojuegos para Mac.

- `catalog.json` — la lista de juegos que Master muestra en su tienda (se publica en GitHub Pages).
- `covers/` — portadas de los juegos.
- Los juegos se descargan desde las **Releases** de este repositorio (un `.zip` por versión).

## Formato de un juego
Cada `.zip` contiene la carpeta del juego con su `index.html` y un `master.json`:

```json
{ "id": "mi-juego", "title": "Mi Juego", "version": "1.0.0", "entry": "index.html",
  "genre": "Acción", "developer": "Mi Estudio", "description": "…",
  "pad": { "a": "Enter", "b": "Backspace", "up": "ArrowUp", "down": "ArrowDown", "left": "ArrowLeft", "right": "ArrowRight" } }
```

Master verifica cada descarga con su `sha256` antes de instalarla.
