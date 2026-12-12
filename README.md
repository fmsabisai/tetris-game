# UNAM Tetris

A Tetris-style falling-block game in University of Namibia colours, written in Python.
[Brython](https://brython.info) runs the Python code directly in the browser.

**Play:** https://fmsabisai.github.io/tetris-game/

Or scan this with your phone camera:

<a href="https://fmsabisai.github.io/tetris-game/"><img src="assets/unam-tetris-qr.png" width="320" alt="QR code that opens UNAM Tetris at fmsabisai.github.io/tetris-game"></a>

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

### USB game controllers and joysticks

Plug in a controller and press any button: the game says "Controller ready".

- Stick or D-pad left and right: move (hold to keep sliding)
- Stick or D-pad down: drop faster
- Stick or D-pad up: drop
- A / Cross, RB: turn clockwise
- B / Circle, X / Square, LB: turn the other way
- Y / Triangle: drop
- Start: start, pause, resume
- Back / Select: sound on or off

Xbox, PlayStation and most modern USB pads use the layout above. A simpler USB
joystick steers with its stick or hat switch and turns with its buttons. Unplugging
the controller pauses the game. Browsers only start sending a controller's input
after one of its buttons is pressed while the page is open.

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
- `assets/`: the official UNAM logo, the app icons and the QR code card

The UNAM name and logo belong to the University of Namibia.
