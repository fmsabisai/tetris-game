# UNAM Tetris

A Tetris-style falling-block game in University of Namibia colours, written in Python.
[Brython](https://brython.info) runs the Python code directly in the browser.

**Play:** https://fmsabisai.github.io/tetris-game/

It can be installed as an app: Add to Home Screen on iPhone and iPad, Install on
other devices. Once installed it also opens offline.

## Controls

- Left and right arrows, or A and D: move
- Up arrow, W or X: turn clockwise; Z: turn the other way
- Down arrow or S: drop faster
- Space or Enter: drop (and start, or play again)
- P or Escape: pause
- M: sound on or off
- Phone: drag to move, tap to turn, flick down to drop

## Run it on your computer

```
python -m http.server 8000 --bind 127.0.0.1
```

Run that in this folder, then open http://localhost:8000. You need an internet
connection the first time, because Brython loads from a CDN.

## Files

- `tetris.py`: the game, the light effects and the sounds
- `rules.py`: the rules of the game, kept apart from the drawing
- `index.html`, `style.css`: the page around it
- `manifest.webmanifest`, `sw.js`: let it be installed and run offline
- `assets/`: the official UNAM logo and the app icons

The UNAM name and logo belong to the University of Namibia.
