"""UNAM Tetris, written in Python and run in the browser by Brython."""

from math import cos, pi, sin
from random import choice, uniform

from browser import document, html, window
from browser.local_storage import storage

from rules import COLS, HIDDEN, ROWS, SHAPES, BOX, Well

# UNAM brand colours. The guide does not allow tints of the red.
RED, GOLD, INK, GREY = "#e11b22", "#fec017", "#1d1d1f", "#6d6f71"
FIELD, DOT, WHITE = "#f3f3f4", "#d9dadb", "#ffffff"
HEAD_FONT = 'Avalon, "Century Gothic", Arial, sans-serif'
BODY_FONT = '"Century Gothic", Arial, sans-serif'

COLOURS = {"I": RED, "O": GOLD, "T": INK, "S": GREY,
           "Z": RED, "J": INK, "L": GOLD}

SIDE = 5.2          # width of the Next / Lines / Level column, in squares
LOCK_DELAY = 500    # milliseconds a landed piece can still slide
MAX_RESETS = 15     # moves allowed while landed before it locks anyway
CLEAR_TIME = 0.32   # seconds the cleared rows glow before they go
BEST_KEY, SOUND_KEY = "unam-tetris-best", "unam-tetris-sound"

canvas = document["stage"]
ctx = canvas.getContext("2d")
calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches

# The licensed UNAM fonts are only on the development computer. The public
# site uses Century Gothic or Arial, the guide's fonts for electronic media.
if window.location.hostname in ("localhost", "127.0.0.1"):
    document.head <= html.LINK(rel="stylesheet", href="fonts/fonts.css")


class Sound:
    """Small synthesised effects, so there are no audio files to load."""

    SCALE = (0, 2, 4, 7, 9)  # pentatonic: every clear sounds in tune

    def __init__(self):
        self.on = storage.get(SOUND_KEY, "on") == "on"
        self.audio = None
        self.show()

    def show(self):
        document["sound"].setAttribute("aria-pressed", "true" if self.on else "false")

    def toggle(self):
        self.on = not self.on
        storage[SOUND_KEY] = "on" if self.on else "off"
        self.show()
        if self.on:
            self.unlock()
            self.note(660, 0, 0.12)

    def unlock(self):
        """Browsers only allow audio after the player clicks or presses a key."""
        if self.audio is None and hasattr(window, "AudioContext"):
            self.audio = window.AudioContext.new()
        if self.audio and self.audio.state == "suspended":
            self.audio.resume()

    def note(self, pitch, wait, length, wave="sine", volume=0.2, end=None):
        if not self.on or self.audio is None:
            return
        start = self.audio.currentTime + wait
        tone, gain = self.audio.createOscillator(), self.audio.createGain()
        tone.type = wave
        tone.frequency.setValueAtTime(pitch, start)
        if end:
            tone.frequency.exponentialRampToValueAtTime(end, start + length)
        gain.gain.setValueAtTime(0.0001, start)
        gain.gain.exponentialRampToValueAtTime(volume, start + 0.01)
        gain.gain.exponentialRampToValueAtTime(0.0001, start + length)
        tone.connect(gain)
        gain.connect(self.audio.destination)
        tone.start(start)
        tone.stop(start + length + 0.02)

    def start(self):
        for i, pitch in enumerate((392, 523, 659)):
            self.note(pitch, i * 0.08, 0.18, "triangle")

    def move(self):
        self.note(880, 0, 0.03, "square", 0.025)

    def turn(self):
        self.note(520, 0, 0.06, "triangle", 0.12, end=780)

    def land(self):
        self.note(140, 0, 0.08, "triangle", 0.25, end=70)

    def drop(self):
        self.note(900, 0, 0.12, "sine", 0.12, end=180)

    def clear(self, count, lines):
        octave, step = divmod(lines, len(self.SCALE))
        base = 440 * 2 ** (min(octave % 2, 1) + self.SCALE[step] / 12)
        ratios = (1, 1.25, 1.5, 2, 2.5, 3)[:count + 2]
        for i, ratio in enumerate(ratios):
            self.note(base * ratio, 0.03 + i * 0.05, 0.32, "sine", 0.16)
        if count == 4:
            for i, pitch in enumerate((523, 659, 784, 1047)):
                self.note(pitch, 0.3 + i * 0.07, 0.25, "triangle", 0.14)

    def level_up(self):
        for i, pitch in enumerate((523, 659, 784, 1047, 1319)):
            self.note(pitch, i * 0.06, 0.2, "triangle", 0.15)

    def crash(self):
        self.note(220, 0, 0.5, "triangle", 0.35, end=55)
        self.note(330, 0.02, 0.35, "sine", 0.15, end=110)


class Effects:
    """Light, rings and sparks, drawn across the whole screen."""

    def __init__(self):
        self.sparks = []
        self.rings = []  # [x, y, age, life, size, colour]

    def burst(self, x, y, size, colours, count, ring=True):
        if ring:
            self.rings.append([x, y, 0, 0.6, size * 5, colours[0]])
        if calm:
            return
        for _ in range(count):
            angle, speed = uniform(0, 2 * pi), uniform(4, 17) * size
            self.sparks.append([x, y, cos(angle) * speed, sin(angle) * speed,
                                0, uniform(0.4, 0.9), size * uniform(0.1, 0.26),
                                choice(colours)])

    def draw(self, dt):
        for ring in self.rings:
            x, y, age, life, size, colour = ring
            part = age / life
            radius = size * (1 - (1 - part) ** 3)
            if radius > 1 and not calm:
                glow = ctx.createRadialGradient(x, y, 0, x, y, radius * 1.4)
                glow.addColorStop(0, GOLD)
                glow.addColorStop(1, "rgba(254, 192, 23, 0)")
                ctx.globalAlpha = 0.6 * (1 - part)
                ctx.fillStyle = glow
                circle(x, y, radius * 1.4)
                ctx.fill()
            ctx.globalAlpha = 1 - part
            ctx.strokeStyle = colour
            ctx.lineWidth = max(0.5, size * 0.07 * (1 - part))
            circle(x, y, radius)
            ctx.stroke()
            ring[2] += dt
        self.rings = [r for r in self.rings if r[2] < r[3]]

        drag = max(0, 1 - 3.2 * dt)
        ctx.lineCap = "round"
        for s in self.sparks:
            s[0] += s[2] * dt
            s[1] += s[3] * dt
            s[2] *= drag
            s[3] *= drag
            s[4] += dt
            left = max(0, 1 - s[4] / s[5])
            ctx.globalAlpha = left
            ctx.strokeStyle = s[7]
            ctx.lineWidth = s[6] * (0.4 + left)
            ctx.beginPath()  # a short streak of light along its path
            ctx.moveTo(s[0], s[1])
            ctx.lineTo(s[0] - s[2] * 0.05, s[1] - s[3] * 0.05)
            ctx.stroke()
        self.sparks = [s for s in self.sparks if s[4] < s[5]]
        ctx.globalAlpha = 1


def circle(x, y, radius):
    ctx.beginPath()
    ctx.arc(x, y, radius, 0, 2 * pi)


class Game:
    def __init__(self):
        self.best = int(storage.get(BEST_KEY, "0"))
        self.sound = Sound()
        self.effects = Effects()
        self.well = Well()
        self.state = "ready"
        self.last_frame = None
        self.trails = []   # light left behind by a hard drop
        self.toast = None  # [text, age]
        self.pad = None    # USB controllers, set up once the game exists
        self.reset()
        self.fit()
        document["best"].text = str(self.best)
        window.requestAnimationFrame(self.frame)

    # ---------- layout ----------

    def fit(self, *args):
        """Match the canvas to the screen and the well to the space left."""
        self.ratio = min(window.devicePixelRatio or 1, 2)
        self.width, self.height = window.innerWidth, window.innerHeight
        self.set_size(canvas)
        box = document["field"].getBoundingClientRect()
        self.cell = min(box.height / ROWS, box.width / (COLS + SIDE))
        group = self.cell * (COLS + SIDE)
        self.left = box.left + (box.width - group) / 2
        self.top = box.top + (box.height - self.cell * ROWS) / 2
        self.paint_board()
        # The message panel covers the well and its side column.
        panel = document["panel"].style
        panel.left = panel.right = f"{self.left - box.left}px"
        panel.top = panel.bottom = f"{self.top - box.top}px"

    def set_size(self, target):
        # In Brython, target.width would set the CSS width instead.
        target.setAttribute("width", int(self.width * self.ratio))
        target.setAttribute("height", int(self.height * self.ratio))

    def paint_board(self):
        """Draw the unchanging background once and reuse it every frame."""
        self.board = document.createElement("canvas")
        self.set_size(self.board)
        pen = self.board.getContext("2d")
        pen.scale(self.ratio, self.ratio)
        c = self.cell
        radius = min(20, c * 0.6)
        pen.fillStyle = FIELD
        pen.beginPath()
        pen.roundRect(self.left, self.top, c * COLS, c * ROWS, radius)
        pen.fill()
        pen.fillStyle = DOT
        for x in range(1, COLS):
            for y in range(1, ROWS):
                pen.fillRect(self.left + x * c - 1, self.top + y * c - 1, 2, 2)
        # The side column: a box for the next piece.
        sx = self.side_x()
        pen.fillStyle = FIELD
        pen.beginPath()
        pen.roundRect(sx, self.top + c * 0.9, c * (SIDE - 0.6), c * 3.6, radius)
        pen.fill()

    def side_x(self):
        return self.left + self.cell * (COLS + 0.6)

    def spot(self, x, y):
        """Top-left of a well square, in screen pixels (hidden rows above)."""
        return self.left + x * self.cell, self.top + (y - HIDDEN) * self.cell

    # ---------- rules ----------

    def reset(self):
        self.well.reset()
        self.waited = 0
        self.lock_time = 0
        self.resets = 0
        self.clearing = None  # [rows, age]
        self.show_score()

    def try_move(self, dx, dy=0):
        if self.well.move(dx, dy):
            self.after_shift()
            return True
        return False

    def after_shift(self):
        # Moving a landed piece buys it a little more time, but not forever.
        if self.lock_time and self.resets < MAX_RESETS:
            self.lock_time = 0
            self.resets += 1

    def left_right(self, dx):
        if self.try_move(dx):
            self.sound.move()

    def turn(self, way=1):
        if self.well.rotate(way):
            self.after_shift()
            self.sound.turn()

    def soft_drop(self):
        if self.well.move(0, 1):
            self.well.score += 1
            self.show_score()
            self.waited = 0
            return True
        return False

    def hard_drop(self):
        well = self.well
        before = well.piece.cells()
        n = well.hard_drop()
        if n and not calm:
            for x, y in before:
                self.trails.append([x, y, y + n, 0])
        self.sound.drop()
        self.show_score()
        self.lock()

    def lock(self):
        well = self.well
        cells = well.piece.cells()
        full = well.lock()
        self.lock_time = self.resets = self.waited = 0
        self.sound.land()
        if full:
            self.clearing = [full, 0]
            c = self.cell
            for y in full:
                for x in range(0, COLS, 2):
                    px, py = self.spot(x + 1, y + 0.5)
                    self.effects.burst(px, py, c * 0.7, (GOLD, GOLD, RED), 8,
                                       ring=False)
            self.sound.clear(len(full), well.lines)
            if len(full) == 4:
                cx, cy = self.spot(COLS / 2, sum(full) / 4 + 0.5)
                self.effects.burst(cx, cy, c * 1.4, (GOLD, RED, GOLD), 40)
                self.show_toast("Tetris!")
        else:
            # A small puff of dust where the piece came to rest.
            if not calm:
                for x, y in cells:
                    px, py = self.spot(x + 0.5, y + 1)
                    self.effects.burst(px, py, self.cell * 0.25, (GREY, DOT), 2,
                                       ring=False)
            self.finish_lock([])

    def finish_lock(self, full):
        well = self.well
        lines = len(full)
        levelled = well.clear(full)
        self.clearing = None
        if lines:
            self.show_score(pop=True)
        if levelled:
            self.sound.level_up()
            self.show_toast(f"Level {well.level}")
        if well.over:
            self.finish()

    def finish(self):
        well = self.well
        self.state = "over"
        if well.score > self.best:
            self.best = well.score
            storage[BEST_KEY] = str(self.best)
            document["best"].text = str(self.best)
        c = self.cell
        for x, y in well.piece.cells():
            px, py = self.spot(x + 0.5, y + 0.5)
            self.effects.burst(px, py, c, (RED, RED, INK), 12)
        self.sound.crash()
        lines = "1 line" if well.lines == 1 else f"{well.lines} lines"
        record = " A new best!" if well.score and well.score == self.best else ""

        def show():
            if self.state == "over":
                self.show_panel("Game over", f"You cleared {lines}.{record}",
                                "Play again")

        window.setTimeout(show, 700)  # let the final burst play first

    # ---------- controls ----------

    def action(self, *args):
        """The button, the space bar when the panel is up, or the pause button."""
        self.sound.unlock()
        if self.state == "running":
            self.state = "paused"
            self.show_panel("Paused", "Take a breath.", "Resume")
            return
        if self.state == "over":
            self.state = "ready"
            self.reset()
        if self.state == "ready":
            self.sound.start()
        self.state = "running"
        document["panel"].hidden = True
        self.last_frame = None

    def pause(self, *args):
        if self.state == "running":
            self.action()

    # ---------- display ----------

    def show_panel(self, title, detail, button):
        document["title"].text = title
        document["detail"].text = detail
        document["play"].text = button
        document["tagline"].hidden = True
        document["panel"].hidden = False

    def show_score(self, pop=False):
        label = document["score"]
        label.text = str(self.well.score)
        label.classList.remove("pop")
        if pop:
            label.offsetWidth  # makes the browser restart the animation
            label.classList.add("pop")

    def show_toast(self, text):
        self.toast = [text, 0]

    def frame(self, now):
        dt = min(100, now - self.last_frame) if self.last_frame else 0
        self.last_frame = now
        if self.pad:
            self.pad.poll(now)
        if self.state == "running":
            self.tick(dt)
        self.draw(dt / 1000)
        window.requestAnimationFrame(self.frame)

    def tick(self, dt):
        if self.clearing:
            self.clearing[1] += dt / 1000
            if self.clearing[1] >= CLEAR_TIME:
                self.finish_lock(self.clearing[0])
            return
        well = self.well
        if well.landed():
            self.lock_time += dt
            if self.lock_time >= LOCK_DELAY:
                self.lock()
            return
        self.lock_time = 0
        self.waited += dt
        while self.waited >= well.delay() and not well.landed():
            self.waited -= well.delay()
            well.move(0, 1)

    def draw(self, dt):
        ctx.setTransform(1, 0, 0, 1, 0, 0)
        ctx.clearRect(0, 0, self.width * self.ratio, self.height * self.ratio)
        ctx.drawImage(self.board, 0, 0)
        ctx.scale(self.ratio, self.ratio)
        self.draw_well(dt)
        self.draw_side()
        self.effects.draw(dt)
        self.draw_toast(dt)

    def block(self, x, y, size, colour, alpha=1):
        """One rounded square, with a soft highlight along its top."""
        gap = max(1, size * 0.06)
        ctx.globalAlpha = alpha
        ctx.fillStyle = colour
        ctx.beginPath()
        ctx.roundRect(x + gap, y + gap, size - 2 * gap, size - 2 * gap, size * 0.22)
        ctx.fill()
        ctx.globalAlpha = alpha * 0.22
        ctx.fillStyle = WHITE
        ctx.beginPath()
        ctx.roundRect(x + gap * 2.5, y + gap * 2.5, size - 5 * gap, size * 0.2,
                      size * 0.1)
        ctx.fill()
        ctx.globalAlpha = 1

    def draw_well(self, dt):
        well, c = self.well, self.cell
        ctx.save()
        ctx.beginPath()  # nothing shows above the top of the well
        ctx.rect(self.left - c, self.top, c * (COLS + 2), c * ROWS + c)
        ctx.clip()

        glowing = self.clearing[0] if self.clearing else []
        for y in range(HIDDEN, ROWS + HIDDEN):
            row = well.grid[y]
            for x in range(COLS):
                if row[x]:
                    px, py = self.spot(x, y)
                    self.block(px, py, c, COLOURS[row[x]])
        for y in glowing:
            part = self.clearing[1] / CLEAR_TIME
            px, py = self.spot(0, y)
            ctx.globalAlpha = 0.9 * (1 - part)
            ctx.fillStyle = GOLD if part > 0.35 else WHITE
            ctx.beginPath()
            ctx.roundRect(px, py, c * COLS, c, c * 0.25)
            ctx.fill()
            ctx.globalAlpha = 1

        if not glowing and self.state != "over":
            self.draw_trails(dt)
            piece = well.piece
            colour = COLOURS[piece.kind]
            drop = well.ghost_drop()
            if drop:  # where the piece will land
                ctx.strokeStyle = colour
                ctx.globalAlpha = 0.35
                ctx.lineWidth = max(1.5, c * 0.07)
                for x, y in piece.cells(0, drop):
                    px, py = self.spot(x, y)
                    ctx.beginPath()
                    ctx.roundRect(px + c * 0.12, py + c * 0.12, c * 0.76, c * 0.76,
                                  c * 0.2)
                    ctx.stroke()
                ctx.globalAlpha = 1
            # A landed piece breathes slightly while it can still slide.
            alpha = 1
            if self.lock_time and not calm:
                alpha = 0.75 + 0.25 * cos(self.lock_time / 60)
            for x, y in piece.cells():
                px, py = self.spot(x, y)
                self.block(px, py, c, colour, alpha)
        elif self.state == "over":
            for x, y in well.piece.cells():
                px, py = self.spot(x, y)
                self.block(px, py, c, COLOURS[well.piece.kind], 0.5)
        ctx.restore()

    def draw_trails(self, dt):
        c = self.cell
        for t in self.trails:
            x, top, bottom, age = t
            left = max(0, 1 - age / 0.28)
            px, y1 = self.spot(x, top)
            _, y2 = self.spot(x, bottom)
            light = ctx.createLinearGradient(0, y1, 0, y2)
            light.addColorStop(0, "rgba(254, 192, 23, 0)")
            light.addColorStop(1, GOLD)
            ctx.globalAlpha = 0.55 * left
            ctx.fillStyle = light
            ctx.fillRect(px + c * 0.18, y1, c * 0.64, y2 - y1 + c * 0.5)
            t[3] += dt
        ctx.globalAlpha = 1
        self.trails = [t for t in self.trails if t[3] < 0.28]

    def draw_side(self):
        well, c = self.well, self.cell
        sx = self.side_x()
        width = c * (SIDE - 0.6)
        middle = sx + width / 2
        ctx.textAlign = "center"
        ctx.textBaseline = "alphabetic"
        label = max(11, c * 0.5)
        value = max(16, c * 1.05)

        ctx.fillStyle = GREY
        ctx.font = f"{label}px {BODY_FONT}"
        ctx.fillText("Next", middle, self.top + c * 0.6)
        # The next piece, centred in its box.
        kind = well.next
        cells = SHAPES[kind]
        xs = [x for x, _ in cells]
        ys = [y for _, y in cells]
        small = c * 0.8
        w = (max(xs) - min(xs) + 1) * small
        h = (max(ys) - min(ys) + 1) * small
        ox = middle - w / 2 - min(xs) * small
        oy = self.top + c * 2.7 - h / 2 - min(ys) * small
        for x, y in cells:
            self.block(ox + x * small, oy + y * small, small, COLOURS[kind])

        y = self.top + c * 6.4
        for name, number in (("Lines", well.lines), ("Level", well.level)):
            ctx.fillStyle = GREY
            ctx.font = f"{label}px {BODY_FONT}"
            ctx.fillText(name, middle, y)
            ctx.fillStyle = INK
            ctx.font = f"700 {value}px {HEAD_FONT}"
            ctx.fillText(str(number), middle, y + value * 1.1)
            y += value * 1.1 + c * 1.4

    def draw_toast(self, dt):
        if not self.toast:
            return
        text, age = self.toast
        life = 1.2
        if age >= life:
            self.toast = None
            return
        part = age / life
        c = self.cell
        x = self.left + c * COLS / 2
        y = self.top + c * ROWS * 0.4 - (0 if calm else part * c * 1.2)
        ctx.globalAlpha = min(1, (1 - part) * 2.5)
        ctx.textAlign = "center"
        ctx.textBaseline = "middle"
        ctx.font = f"700 {max(22, c * 1.3)}px {HEAD_FONT}"
        ctx.lineWidth = max(4, c * 0.25)
        ctx.strokeStyle = WHITE
        ctx.lineJoin = "round"
        ctx.strokeText(text, x, y)
        ctx.fillStyle = RED
        ctx.fillText(text, x, y)
        ctx.globalAlpha = 1
        self.toast[1] += dt


game = Game()

MOVES = {"ArrowLeft": -1, "a": -1, "ArrowRight": 1, "d": 1}


def on_key(event):
    if event.ctrlKey or event.altKey or event.metaKey:
        return
    key = event.key if len(event.key) > 1 else event.key.lower()
    running = game.state == "running" and not game.clearing
    if key in MOVES or key in ("ArrowUp", "w", "x", "z", "ArrowDown", "s"):
        event.preventDefault()
        if game.state == "ready":
            game.action()
            return
        if not running:
            return
        if key in MOVES:
            game.left_right(MOVES[key])
        elif key in ("ArrowUp", "w", "x"):
            game.turn(1)
        elif key == "z":
            game.turn(-1)
        else:
            game.soft_drop()
    elif event.repeat:
        return
    elif key == "m":
        game.sound.toggle()
    elif key in ("p", "Escape"):
        if game.state in ("running", "paused"):
            game.action()
    elif key in (" ", "Enter") and event.target.nodeName != "BUTTON":
        # A focused button already responds to the space bar by itself.
        event.preventDefault()
        if running:
            game.hard_drop()
        elif game.state != "running":
            game.action()


def on_button(handler):
    def press(event):
        handler()
        if event.detail:  # clicked, not keyed: give the space bar back to the game
            event.currentTarget.blur()
    return press


# Touch: drag sideways to move, drag down to drop faster, flick down to
# drop at once, tap to turn.
touch = None


def on_pointer_down(event):
    global touch
    if event.target.id != "field" or game.state != "running":
        touch = None
        return
    event.preventDefault()
    touch = {"x": event.clientX, "y": event.clientY, "ax": event.clientX,
             "ay": event.clientY, "t": window.performance.now(), "moved": False}


def on_pointer_move(event):
    if not touch or game.state != "running" or game.clearing:
        return
    step = game.cell * 0.9
    while event.clientX - touch["ax"] >= step:
        touch["ax"] += step
        touch["moved"] = True
        game.left_right(1)
    while touch["ax"] - event.clientX >= step:
        touch["ax"] -= step
        touch["moved"] = True
        game.left_right(-1)
    while event.clientY - touch["ay"] >= game.cell:
        touch["ay"] += game.cell
        touch["moved"] = True
        game.soft_drop()


def on_pointer_up(event):
    global touch
    if not touch or game.state != "running" or game.clearing:
        touch = None
        return
    dx = event.clientX - touch["x"]
    dy = event.clientY - touch["y"]
    quick = window.performance.now() - touch["t"] < 260
    if quick and dy > game.cell * 1.5 and dy > abs(dx) * 1.5:
        game.hard_drop()
    elif not touch["moved"] and max(abs(dx), abs(dy)) < game.cell * 0.6:
        game.turn(1)
    touch = None


# USB game controllers and joysticks, read through the browser's Gamepad API.

DEAD = 0.5          # how far a stick must lean before it counts
FIRST_REPEAT = 170  # ms a held left or right waits before it repeats
REPEAT = 50         # ms between repeats after that
DROP_REPEAT = 40    # ms between steps while down is held

# Pads with the browser's standard layout: Xbox, PlayStation, most USB pads.
STANDARD = {0: "cw", 1: "ccw", 2: "ccw", 3: "drop", 4: "ccw", 5: "cw",
            8: "sound", 9: "start", 12: "drop", 13: "down", 14: "left",
            15: "right"}
# Simple USB joysticks report no layout: their buttons turn, Start pauses.
GENERIC = {0: "cw", 1: "ccw", 2: "cw", 3: "drop", 4: "ccw", 5: "cw",
           6: "ccw", 7: "cw", 8: "sound", 9: "start"}
# A hat switch on a generic joystick shows up as axis 9, in eight steps from
# up, going clockwise. Up on its own drops; up and a side just moves.
HAT = (("drop",), ("right",), ("right",), ("down", "right"), ("down",),
       ("down", "left"), ("left",), ("left",))


class Pad:
    """Reads every connected controller once a frame."""

    def __init__(self, game):
        self.game = game
        self.held = set()   # what was pressed last frame
        self.next_at = {}   # when a held direction repeats next
        self.seen = set()   # controllers connected last frame

    def read(self):
        held, seen = set(), set()
        if not hasattr(window.navigator, "getGamepads"):
            return held, seen
        for gp in window.navigator.getGamepads():
            if not gp or not gp.connected:
                continue
            seen.add(gp.index)
            names = STANDARD if gp.mapping == "standard" else GENERIC
            buttons, axes = gp.buttons, gp.axes
            for i, name in names.items():
                if i < len(buttons) and buttons[i].pressed:
                    held.add(name)
            # The stick counts in whichever direction it leans most.
            x = axes[0] if len(axes) > 0 else 0
            y = axes[1] if len(axes) > 1 else 0
            if max(abs(x), abs(y)) > DEAD:
                if abs(x) >= abs(y):
                    held.add("left" if x < 0 else "right")
                else:
                    held.add("drop" if y < 0 else "down")
            if gp.mapping != "standard" and len(axes) > 9 and -1.1 < axes[9] < 1.1:
                held.update(HAT[round((axes[9] + 1) * 3.5) % 8])
        return held, seen

    def poll(self, now):
        held, seen = self.read()
        if seen != self.seen:
            if seen - self.seen:
                self.game.show_toast("Controller ready")
            elif not seen:
                self.game.pause()  # unplugged mid-game
            document.body.classList.toggle("has-pad", bool(seen))
            self.seen = seen
        new = held - self.held
        self.held = held
        game = self.game
        if "sound" in new:
            game.sound.toggle()
        if game.state != "running":
            # On the panel, Start or any turn or drop button plays or resumes.
            # After a game ends, wait until the panel is up.
            if new & {"start", "cw", "ccw", "drop"} and (
                    game.state != "over" or not document["panel"].hidden):
                game.action()
            return
        if "start" in new:
            game.action()  # pause
            return
        if game.clearing:
            return
        if "cw" in new:
            game.turn(1)
        if "ccw" in new:
            game.turn(-1)
        for name, dx in (("left", -1), ("right", 1)):
            if name in new:
                game.left_right(dx)
                self.next_at[name] = now + FIRST_REPEAT
            elif name in held and now >= self.next_at.get(name, 0):
                game.left_right(dx)
                self.next_at[name] = now + REPEAT
        if "down" in held and ("down" in new or now >= self.next_at.get("down", 0)):
            game.soft_drop()
            self.next_at["down"] = now + DROP_REPEAT
        if "drop" in new:
            game.hard_drop()


game.pad = Pad(game)
document.bind("keydown", on_key)
document["play"].bind("click", game.action)
document["sound"].bind("click", on_button(game.sound.toggle))
document["pause"].bind("click", on_button(game.pause))
document["field"].bind("pointerdown", on_pointer_down)
document["field"].bind("pointermove", on_pointer_move)
document["field"].bind("pointerup", on_pointer_up)
document["field"].bind("pointercancel", on_pointer_up)
window.bind("resize", game.fit)
window.bind("blur", game.pause)
document.bind("visibilitychange",
              lambda e: game.pause() if document.hidden else None)
