"""
ATHS FIGHTS
===========
An arcade, pixel-art, Mortal Kombat-style fighting game.

    pip install pygame
    python aths_fights.py            (on Python 3.15:  py -V:3.13 aths_fights.py)

MODES      Single Player, Two Player, Tournament, Survival, Story
AI         Easy / Normal / Hard / Expert  (smarter, not stronger)
CONTROLS   Simple or Advanced for each player (change in OPTIONS)

  PLAYER 1                        SIMPLE         ADVANCED
    move / jump / crouch          W A S D        W A S D
    punch                         F              F light   R heavy
    kick                          G              G light   T heavy
    block                         H  (or hold back)
    special                       Y
    ultimate (full meter)         U
    throw                         toward + F up close        E
    dodge                         -              Left Shift

  PLAYER 2                        SIMPLE         ADVANCED
    move / jump / crouch          arrow keys     arrow keys
    punch                         ,              , light   K heavy
    kick                          .              . light   L heavy
    block                         /  (or hold back)
    special                       ;
    ultimate (full meter)         '
    throw                         toward + , up close        M
    dodge                         -              Right Shift

  crouch + punch = uppercut (launcher)     crouch + kick = sweep (low)
  jump + punch / kick = air attacks (overhead - can't be crouch-blocked)
  ESC = pause / back

ADDING A FIGHTER: copy one entry in the FIGHTERS list, change the name, colors,
stats (must total 15), special/ultimate types and text. Nothing else to edit.
ADDING AN ARENA: add an Arena subclass and put it in ARENAS.
ANNOUNCER VOICE: drop wav files into a "sounds" folder next to this file named
round1.wav round2.wav round3.wav fight.wav final_round.wav ko.wav perfect.wav
victory.wav time.wav and they will play instead of the built-in stings.
"""

import array
import math
import os
import random
import sys

import pygame

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
LOW_W, LOW_H = 320, 180          # the game is drawn at this pixel resolution ...
SCALE = 4                         # ... then blown up 4x for chunky arcade pixels
WIN_W, WIN_H = LOW_W * SCALE, LOW_H * SCALE
FPS = 60
GROUND = 160
WALL_L, WALL_R = 14, LOW_W - 14
GRAVITY = 0.32
ROUND_TIME = 99

SPECIAL_COST = 30
ULT_COST = 100

KEYMAP = {
    1: dict(left=pygame.K_a, right=pygame.K_d, up=pygame.K_w, down=pygame.K_s,
            lp=pygame.K_f, hp=pygame.K_r, lk=pygame.K_g, hk=pygame.K_t, block=pygame.K_h,
            special=pygame.K_y, ult=pygame.K_u, throw=pygame.K_e, dodge=pygame.K_LSHIFT,
            confirm=pygame.K_f, back=pygame.K_ESCAPE),
    2: dict(left=pygame.K_LEFT, right=pygame.K_RIGHT, up=pygame.K_UP, down=pygame.K_DOWN,
            lp=pygame.K_COMMA, hp=pygame.K_k, lk=pygame.K_PERIOD, hk=pygame.K_l, block=pygame.K_SLASH,
            special=pygame.K_SEMICOLON, ult=pygame.K_QUOTE, throw=pygame.K_m, dodge=pygame.K_RSHIFT,
            confirm=pygame.K_COMMA, back=pygame.K_ESCAPE),
}


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def lerp(a, b, t):
    return a + (b - a) * t


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---------------------------------------------------------------------------
# 5x7 pixel font (crisp arcade text, no anti-aliasing)
# ---------------------------------------------------------------------------
_GLYPHS = {
    "A": [" ### ", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"],
    "B": ["#### ", "#   #", "#   #", "#### ", "#   #", "#   #", "#### "],
    "C": [" ####", "#    ", "#    ", "#    ", "#    ", "#    ", " ####"],
    "D": ["#### ", "#   #", "#   #", "#   #", "#   #", "#   #", "#### "],
    "E": ["#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#####"],
    "F": ["#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#    "],
    "G": [" ####", "#    ", "#    ", "#  ##", "#   #", "#   #", " ####"],
    "H": ["#   #", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"],
    "I": ["#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "#####"],
    "J": ["  ###", "   # ", "   # ", "   # ", "#  # ", "#  # ", " ##  "],
    "K": ["#   #", "#  # ", "# #  ", "##   ", "# #  ", "#  # ", "#   #"],
    "L": ["#    ", "#    ", "#    ", "#    ", "#    ", "#    ", "#####"],
    "M": ["#   #", "## ##", "# # #", "# # #", "#   #", "#   #", "#   #"],
    "N": ["#   #", "##  #", "# # #", "#  ##", "#   #", "#   #", "#   #"],
    "O": [" ### ", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "],
    "P": ["#### ", "#   #", "#   #", "#### ", "#    ", "#    ", "#    "],
    "Q": [" ### ", "#   #", "#   #", "#   #", "# # #", "#  # ", " ## #"],
    "R": ["#### ", "#   #", "#   #", "#### ", "# #  ", "#  # ", "#   #"],
    "S": [" ####", "#    ", "#    ", " ### ", "    #", "    #", "#### "],
    "T": ["#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  "],
    "U": ["#   #", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "],
    "V": ["#   #", "#   #", "#   #", "#   #", "#   #", " # # ", "  #  "],
    "W": ["#   #", "#   #", "#   #", "# # #", "# # #", "## ##", "#   #"],
    "X": ["#   #", "#   #", " # # ", "  #  ", " # # ", "#   #", "#   #"],
    "Y": ["#   #", "#   #", " # # ", "  #  ", "  #  ", "  #  ", "  #  "],
    "Z": ["#####", "    #", "   # ", "  #  ", " #   ", "#    ", "#####"],
    "0": [" ### ", "#   #", "#  ##", "# # #", "##  #", "#   #", " ### "],
    "1": ["  #  ", " ##  ", "  #  ", "  #  ", "  #  ", "  #  ", " ### "],
    "2": [" ### ", "#   #", "    #", "   # ", "  #  ", " #   ", "#####"],
    "3": ["#### ", "    #", "    #", " ### ", "    #", "    #", "#### "],
    "4": ["   # ", "  ## ", " # # ", "#  # ", "#####", "   # ", "   # "],
    "5": ["#####", "#    ", "#### ", "    #", "    #", "#   #", " ### "],
    "6": [" ### ", "#    ", "#    ", "#### ", "#   #", "#   #", " ### "],
    "7": ["#####", "    #", "   # ", "  #  ", " #   ", " #   ", " #   "],
    "8": [" ### ", "#   #", "#   #", " ### ", "#   #", "#   #", " ### "],
    "9": [" ### ", "#   #", "#   #", " ####", "    #", "    #", " ### "],
    "!": ["  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "     ", "  #  "],
    "?": [" ### ", "#   #", "    #", "   # ", "  #  ", "     ", "  #  "],
    ".": ["     ", "     ", "     ", "     ", "     ", "     ", "  #  "],
    ",": ["     ", "     ", "     ", "     ", "  #  ", "  #  ", " #   "],
    ":": ["     ", "  #  ", "     ", "     ", "     ", "  #  ", "     "],
    "'": ["  #  ", "  #  ", " #   ", "     ", "     ", "     ", "     "],
    '"': [" # # ", " # # ", "     ", "     ", "     ", "     ", "     "],
    "-": ["     ", "     ", "     ", "#####", "     ", "     ", "     "],
    "+": ["     ", "  #  ", "  #  ", "#####", "  #  ", "  #  ", "     "],
    "/": ["    #", "    #", "   # ", "  #  ", " #   ", "#    ", "#    "],
    "(": ["   # ", "  #  ", " #   ", " #   ", " #   ", "  #  ", "   # "],
    ")": [" #   ", "  #  ", "   # ", "   # ", "   # ", "  #  ", " #   "],
    "%": ["##  #", "##  #", "   # ", "  #  ", " #   ", "#  ##", "#  ##"],
    "<": ["   # ", "  #  ", " #   ", "#    ", " #   ", "  #  ", "   # "],
    ">": [" #   ", "  #  ", "   # ", "    #", "   # ", "  #  ", " #   "],
    "=": ["     ", "     ", "#####", "     ", "#####", "     ", "     "],
    "*": ["     ", " # # ", "  #  ", "#####", "  #  ", " # # ", "     "],
    "#": [" # # ", "#####", " # # ", " # # ", " # # ", "#####", " # # "],
    "_": ["     ", "     ", "     ", "     ", "     ", "     ", "#####"],
    " ": ["     "] * 7,
}
_glyph_cache = {}


def _glyph(ch, color, sc):
    key = (ch, color, sc)
    g = _glyph_cache.get(key)
    if g is None:
        rows = _GLYPHS.get(ch, _GLYPHS["?"])
        g = pygame.Surface((5 * sc, 7 * sc), pygame.SRCALPHA)
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                if c == "#":
                    g.fill(color, (x * sc, y * sc, sc, sc))
        _glyph_cache[key] = g
    return g


def text_w(s, sc=1):
    return len(s) * 6 * sc - sc


def text(surf, s, x, y, color=(255, 255, 255), sc=1, shadow=(0, 0, 0), center=False, right=False):
    s = str(s).upper()
    if center:
        x -= text_w(s, sc) // 2
    elif right:
        x -= text_w(s, sc)
    x, y = int(x), int(y)
    if shadow is not None:
        for i, ch in enumerate(s):
            surf.blit(_glyph(ch, shadow, sc), (x + i * 6 * sc + sc, y + sc))
    for i, ch in enumerate(s):
        surf.blit(_glyph(ch, tuple(color[:3]), sc), (x + i * 6 * sc, y))


def wrap(s, width_chars):
    words, lines, line = s.split(), [], ""
    for w in words:
        if len(line) + len(w) + (1 if line else 0) > width_chars:
            lines.append(line)
            line = w
        else:
            line = (line + " " + w).strip()
    if line:
        lines.append(line)
    return lines


# ---------------------------------------------------------------------------
# Audio: every sound and both music tracks are synthesized at startup
# ---------------------------------------------------------------------------
class Audio:
    def __init__(self):
        self.ok = bool(pygame.mixer.get_init())
        self.sfx = {}
        self.music = {}
        self.voice = {}
        self.music_on = True
        self.playing = None
        if not self.ok:
            return
        self.rate, _, self.ch = pygame.mixer.get_init()
        pygame.mixer.set_num_channels(24)
        self.music_channel = pygame.mixer.Channel(23)
        rng = random.Random(9)
        R = self.rate

        def snd(samples, vol=1.0):
            a = array.array("h")
            for v in samples:
                a.extend([int(clamp(v * vol, -1, 1) * 32000)] * self.ch)
            return pygame.mixer.Sound(buffer=a.tobytes())

        def noise(dur, smooth, decay=2.0):
            n, p, out = int(R * dur), 0.0, []
            for i in range(n):
                p = p * smooth + rng.uniform(-1, 1) * (1 - smooth)
                out.append(p * (1 - i / n) ** decay)
            return out

        def tone(f0, f1, dur, wave="sin", decay=1.5):
            n, ph, out = int(R * dur), 0.0, []
            for i in range(n):
                f = f0 + (f1 - f0) * i / n
                ph += f / R
                if wave == "sq":
                    v = 1.0 if (ph % 1) < 0.5 else -1.0
                elif wave == "saw":
                    v = 2 * (ph % 1) - 1
                else:
                    v = math.sin(ph * math.tau)
                out.append(v * (1 - i / n) ** decay)
            return out

        def add(*parts):
            n = max(len(p) for p in parts)
            return [sum(p[i] for p in parts if i < len(p)) for i in range(n)]

        def scale(p, k):
            return [v * k for v in p]

        self.sfx = {
            "whoosh": snd(noise(0.12, 0.6, 1.2), 0.35),
            "hit_l": snd(add(noise(0.08, 0.3), scale(tone(220, 90, 0.08), 0.6)), 0.6),
            "hit_h": snd(add(noise(0.18, 0.55), scale(tone(150, 50, 0.2), 0.8)), 0.8),
            "block": snd(add(tone(900, 700, 0.07, "sq"), scale(noise(0.05, 0.2), 0.5)), 0.25),
            "jump": snd(tone(300, 520, 0.08, "sq"), 0.12),
            "land": snd(noise(0.06, 0.8), 0.3),
            "throw": snd(add(noise(0.25, 0.7), scale(tone(120, 40, 0.3), 0.9)), 0.7),
            "special": snd(add(tone(200, 900, 0.25, "saw"), scale(noise(0.25, 0.5), 0.4)), 0.3),
            "proj": snd(add(noise(0.3, 0.85, 1.0), scale(tone(180, 120, 0.3), 0.5)), 0.5),
            "ult": snd(add(tone(80, 600, 0.7, "saw", 0.6), scale(noise(0.7, 0.8, 0.8), 0.6)), 0.4),
            "boom": snd(add(noise(0.7, 0.9, 1.3), scale(tone(90, 30, 0.7), 1.0)), 0.9),
            "ko": snd(add(noise(1.0, 0.93, 1.1), scale(tone(70, 25, 1.0), 1.0)), 1.0),
            "select": snd(tone(660, 660, 0.05, "sq"), 0.15),
            "confirm": snd(add(tone(523, 523, 0.08, "sq"), tone(784, 784, 0.16, "sq")), 0.15),
            "back": snd(tone(400, 250, 0.1, "sq"), 0.15),
            "gong": snd(add(tone(110, 108, 1.6, "sin", 0.8), scale(tone(221, 219, 1.4, "sin", 1.0), 0.5),
                            scale(tone(333, 330, 1.0, "sin", 1.2), 0.3)), 0.6),
            "clang": snd(add(tone(1200, 1150, 0.5, "sin", 1.0), scale(tone(1800, 1760, 0.4), 0.6), scale(noise(0.1, 0.1), 0.5)), 0.4),
            "zap": snd(add(tone(1500, 300, 0.2, "sq"), scale(noise(0.2, 0.4), 0.5)), 0.25),
            "freeze": snd(add(tone(2000, 2400, 0.3, "sin", 0.5), scale(noise(0.3, 0.2), 0.3)), 0.25),
            "counter": snd(add(tone(1000, 1000, 0.15, "sq"), tone(1500, 1500, 0.15, "sq")), 0.2),
        }
        self.music["menu"] = self.make_music(rng, bpm=96, root=45, minor=True, bars=8, drive=False)
        self.music["fight"] = self.make_music(rng, bpm=144, root=40, minor=True, bars=8, drive=True)
        folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds")
        for key in ("round1", "round2", "round3", "fight", "final_round", "ko", "perfect", "victory", "time"):
            path = os.path.join(folder, key + ".wav")
            if os.path.exists(path):
                try:
                    self.voice[key] = pygame.mixer.Sound(path)
                except Exception:
                    pass

    def make_music(self, rng, bpm, root, minor, bars, drive):
        R = self.rate
        beat = 60 / bpm
        step = beat / 4
        n_steps = bars * 16
        total = int(R * step * n_steps)
        buf = [0.0] * total
        scale_iv = [0, 2, 3, 5, 7, 8, 10] if minor else [0, 2, 4, 5, 7, 9, 11]
        prog = [0, 5, 3, 4] if minor else [0, 3, 4, 0]
        freq = lambda m: 440 * 2 ** ((m - 69) / 12)

        def put(start_s, dur_s, f, vol, wave):
            i0 = int(start_s * R)
            n = int(dur_s * R)
            ph = 0.0
            for i in range(n):
                j = i0 + i
                if j >= total:
                    break
                ph += f / R
                if wave == "sq":
                    v = 1.0 if (ph % 1) < 0.5 else -1.0
                elif wave == "tri":
                    v = 4 * abs((ph % 1) - 0.5) - 1
                else:
                    v = 2 * (ph % 1) - 1
                env = min(1, i / 200) * (1 - i / n) ** 0.6
                buf[j] += v * vol * env

        mel_rng = random.Random(4 if drive else 7)
        for bar in range(bars):
            deg = prog[bar % 4]
            chord_root = root + scale_iv[deg % 7]
            for s in range(16):
                t = (bar * 16 + s) * step
                if drive or s % 2 == 0:
                    if s % 4 != 3 or drive:
                        put(t, step * 0.9, freq(chord_root - 12 + (12 if (drive and s % 8 == 6) else 0)), 0.22, "tri")
                if s % 2 == 0:
                    arp = [0, 2, 4, 7][(s // 2) % 4]
                    m = root + 12 + scale_iv[(deg + arp) % 7] + (12 if (deg + arp) >= 7 else 0)
                    put(t, step * 1.6, freq(m), 0.05 if drive else 0.06, "sq")
                if s % 4 == 0 and mel_rng.random() < (0.75 if drive else 0.5):
                    m = root + 24 + scale_iv[mel_rng.randrange(7)]
                    put(t, step * (3 if drive else 4), freq(m), 0.045, "saw")
                if drive:   # drums
                    if s % 4 == 0:
                        i0 = int(t * R)
                        for i in range(int(0.12 * R)):
                            if i0 + i < total:
                                buf[i0 + i] += math.sin(2 * math.pi * (60 - i / 400) * i / R) * 0.5 * (1 - i / (0.12 * R))
                    if s % 8 == 4:
                        i0 = int(t * R)
                        for i in range(int(0.1 * R)):
                            if i0 + i < total:
                                buf[i0 + i] += rng.uniform(-1, 1) * 0.25 * (1 - i / (0.1 * R))
                    if s % 2 == 1:
                        i0 = int(t * R)
                        for i in range(int(0.03 * R)):
                            if i0 + i < total:
                                buf[i0 + i] += rng.uniform(-1, 1) * 0.07 * (1 - i / (0.03 * R))
        a = array.array("h")
        for v in buf:
            a.extend([int(clamp(v * 0.8, -1, 1) * 30000)] * self.ch)
        return pygame.mixer.Sound(buffer=a.tobytes())

    def play(self, name, vol=1.0):
        s = self.sfx.get(name)
        if s:
            ch = pygame.mixer.find_channel()
            if ch:
                ch.set_volume(vol)
                ch.play(s)

    def announce(self, key, fallback):
        if key in self.voice:
            self.voice[key].play()
        else:
            self.play(fallback)

    def set_music(self, name):
        if not self.ok or name == self.playing:
            return
        self.playing = name
        self.music_channel.stop()
        if name and self.music_on and name in self.music:
            self.music_channel.set_volume(0.55)
            self.music_channel.play(self.music[name], loops=-1)

    def toggle_music(self):
        self.music_on = not self.music_on
        cur, self.playing = self.playing, None
        if self.music_on:
            self.set_music(cur)
        elif self.ok:
            self.music_channel.stop()
            self.playing = cur


# ---------------------------------------------------------------------------
# ROSTER  -- add fighters here. Stats must add up to 15 (each 1-10).
#   special types : projectile, teleport, rush, launcher, counter, trap, powerup, grab
#   ultimate types: beatdown, earthquake, beam, skydrop, rage, summon
#   passives      : tough_skin, health_regen, energy_boost, quick_dodge, comeback, none
#   hair styles   : spiky, long, bald, ponytail, mohawk, hood, short
#   extra         : mask, headband, beard, scarf, glasses, none
# ---------------------------------------------------------------------------
FIGHTERS = [
    dict(key="razor", name="RAZOR", new=False, style="SPEEDSTER", build=0.95,
         bio="A rooftop ninja who strikes before you see her move.",
         colors=dict(skin=(232, 190, 150), hair=(25, 25, 32), top=(28, 130, 140), pants=(26, 32, 44),
                     accent=(235, 235, 240), shoe=(20, 20, 24), fx=(90, 240, 230)),
         hair="ponytail", extra="mask",
         stats=dict(power=2, speed=4, defense=2, health=2, agility=4, energy=1),
         special=dict(type="teleport", name="SHADOW STEP", desc="VANISH AND STRIKE FROM BEHIND"),
         ultimate=dict(type="beatdown", name="THOUSAND CUTS", desc="A BLINDING 7-HIT FLURRY"),
         passive="quick_dodge", line="TOO SLOW.",
         story=["RAZOR GUARDS THE CITY'S ROOFTOPS AT NIGHT. WORD SPREADS OF A TOURNAMENT RUN BY A SHADOW CALLED OBLIVION.",
                "SHE SPOTS MAGMA SMASHING HIS WAY THROUGH THE BRACKET. SPEED VERSUS STRENGTH - SHE LIKES HER ODDS.",
                "THE LIGHTS GO OUT. OBLIVION IS HERE.",
                "RAZOR VANISHES INTO THE NIGHT. THE CITY SLEEPS SAFE - AND NEVER KNOWS WHO TO THANK."],
         rival="magma"),
    dict(key="magma", name="MAGMA", new=False, style="BRAWLER", build=1.14,
         bio="A blacksmith with fists like hammers and a short fuse.",
         colors=dict(skin=(150, 96, 62), hair=(40, 28, 20), top=(170, 45, 30), pants=(60, 45, 40),
                     accent=(255, 160, 40), shoe=(35, 25, 20), fx=(255, 120, 30)),
         hair="bald", extra="beard",
         stats=dict(power=5, speed=1, defense=3, health=4, agility=1, energy=1),
         special=dict(type="projectile", name="LAVA BALL", desc="HURL A BALL OF MOLTEN ROCK"),
         ultimate=dict(type="earthquake", name="ERUPTION", desc="SLAM THE GROUND - EVERYTHING SHAKES"),
         passive="tough_skin", line="BURNED OUT.",
         story=["MAGMA'S FORGE WAS CRUSHED BY A STRANGE BLACK METEOR. INSIDE: AN INVITE TO OBLIVION'S TOURNAMENT.",
                "VOLT KEEPS ZIPPING AROUND HIS FORGE STEALING SPARKS. TIME TO GROUND HIM.",
                "THE METEOR'S OWNER STEPS OUT OF THE SMOKE.",
                "MAGMA MELTS DOWN OBLIVION'S METEOR AND FORGES IT INTO A TROPHY. IT'S VERY HEAVY."],
         rival="volt"),
    dict(key="volt", name="VOLT", new=False, style="TRICKSTER", build=1.0,
         bio="A street inventor powered by a stolen battery pack.",
         colors=dict(skin=(205, 160, 120), hair=(255, 220, 60), top=(40, 80, 200), pants=(30, 30, 40),
                     accent=(255, 230, 70), shoe=(240, 240, 240), fx=(255, 240, 90)),
         hair="spiky", extra="glasses",
         stats=dict(power=2, speed=3, defense=2, health=2, agility=2, energy=4),
         special=dict(type="rush", name="THUNDER DASH", desc="BLITZ ACROSS THE SCREEN"),
         ultimate=dict(type="beam", name="STORM CANNON", desc="A GIANT LIGHTNING BEAM"),
         passive="energy_boost", line="SHOCKING, RIGHT?",
         story=["VOLT'S BATTERY PACK IS DYING. OBLIVION'S TOURNAMENT PRIZE IS AN ENDLESS POWER CORE.",
                "FROSTBYTE FROZE HIS LAST BATTERY SOLID. PAYBACK TIME.",
                "THE POWER CORE IS GLOWING IN OBLIVION'S CHEST.",
                "VOLT PLUGS IN THE CORE AND LIGHTS UP THE WHOLE CITY. THE ELECTRIC BILL IS SOMEONE ELSE'S PROBLEM."],
         rival="frost"),
    dict(key="frost", name="FROSTBYTE", new=False, style="TANK", build=1.08,
         bio="An unmovable wall of ice from the frozen harbor.",
         colors=dict(skin=(225, 225, 235), hair=(240, 248, 255), top=(110, 180, 230), pants=(50, 80, 130),
                     accent=(200, 240, 255), shoe=(60, 90, 140), fx=(170, 230, 255)),
         hair="long", extra="scarf",
         stats=dict(power=2, speed=2, defense=4, health=5, agility=1, energy=1),
         special=dict(type="trap", name="ICE PATCH", desc="PLANT ICE THAT FREEZES ON CONTACT"),
         ultimate=dict(type="skydrop", name="HAILSTORM", desc="GIANT HAIL CRASHES FROM THE SKY"),
         passive="health_regen", line="STAY FROZEN.",
         story=["THE HARBOR IS MELTING. FROSTBYTE TRACES THE HEAT TO OBLIVION'S TOURNAMENT.",
                "VIPER HAS BEEN SNEAKING ONTO THE ICE TO SHOW OFF. ENOUGH.",
                "OBLIVION'S DARK FIRE IS WHAT'S MELTING THE WORLD.",
                "THE HARBOR FREEZES OVER AGAIN. FROSTBYTE BUILDS A VERY SERIOUS SNOWMAN TO CELEBRATE."],
         rival="viper"),
    dict(key="viper", name="VIPER", new=True, style="ACROBAT", build=0.92,
         bio="A flipping, wall-running street performer with a nasty bite.",
         colors=dict(skin=(175, 125, 85), hair=(60, 200, 90), top=(30, 30, 34), pants=(40, 110, 60),
                     accent=(120, 255, 120), shoe=(230, 230, 230), fx=(120, 255, 120)),
         hair="mohawk", extra="headband",
         stats=dict(power=3, speed=3, defense=2, health=2, agility=3, energy=2),
         special=dict(type="launcher", name="FANG RISE", desc="RISING FLIP-KICK THAT LAUNCHES"),
         ultimate=dict(type="rage", name="VENOM FRENZY", desc="BIG DAMAGE + ARMOR FOR 8 SECONDS"),
         passive="comeback", line="TOO EASY.",
         story=["VIPER WANTS ONE THING: THE BIGGEST CROWD EVER. OBLIVION'S TOURNAMENT IS LIVE EVERYWHERE.",
                "SAGE CALLS HER RECKLESS. SHE'LL PROVE HIM WRONG ON CAMERA.",
                "THE CROWD GOES SILENT. OBLIVION STEPS INTO THE SPOTLIGHT.",
                "VIPER'S FINAL FLIP BREAKS THE INTERNET. SHE SIGNS AUTOGRAPHS FOR A WEEK STRAIGHT."],
         rival="sage"),
    dict(key="sage", name="SAGE", new=True, style="ALL-ROUNDER", build=1.0,
         bio="A calm temple monk who turns your strength against you.",
         colors=dict(skin=(215, 170, 125), hair=(30, 25, 20), top=(230, 140, 40), pants=(160, 70, 30),
                     accent=(255, 220, 140), shoe=(90, 60, 40), fx=(255, 210, 120)),
         hair="short", extra="none",
         stats=dict(power=3, speed=3, defense=2, health=3, agility=2, energy=2),
         special=dict(type="counter", name="STILL WATER", desc="CATCH AN ATTACK AND STRIKE BACK"),
         ultimate=dict(type="summon", name="SPIRIT TWIN", desc="A SPIRIT COPY FIGHTS BESIDE YOU"),
         passive="energy_boost", line="BREATHE.",
         story=["THE TEMPLE BELLS RANG ON THEIR OWN. SAGE KNOWS WHAT THAT MEANS: OBLIVION HAS WOKEN.",
                "RAZOR MOVES WITH NO PATIENCE. SAGE WILL TEACH HER SOME.",
                "OBLIVION WAITS AT THE TOP OF THE TEMPLE STAIRS.",
                "SAGE RINGS THE BELL ONE LAST TIME. OBLIVION FADES. THE TEA IS STILL WARM."],
         rival="razor"),
]

BOSS = dict(key="oblivion", name="OBLIVION", new=False, style="BOSS", build=1.1, boss=True,
            bio="A shadow that feeds on fighting spirit.",
            colors=dict(skin=(70, 50, 90), hair=(30, 15, 45), top=(60, 20, 90), pants=(25, 15, 35),
                        accent=(200, 80, 255), shoe=(20, 10, 30), fx=(190, 80, 255)),
            hair="hood", extra="none",
            stats=dict(power=4, speed=3, defense=3, health=4, agility=2, energy=2),
            special=dict(type="projectile", name="VOID ORB", desc="A SPHERE OF DARKNESS"),
            ultimate=dict(type="skydrop", name="DARK RAIN", desc="SHADOWS FALL FROM ABOVE"),
            passive="health_regen", line="ALL FADES.", story=[], rival=None)

PASSIVE_TEXT = {"tough_skin": "TOUGH SKIN - LESS LIGHT DMG + ARMOR", "health_regen": "REGEN - SLOWLY HEALS",
                "energy_boost": "ENERGY BOOST - METER FILLS FASTER", "quick_dodge": "QUICK DODGE - LONGER, FASTER DODGES",
                "comeback": "COMEBACK - HITS HARDER WHEN LOW", "none": "NONE"}
STAT_ORDER = ["power", "speed", "defense", "health", "agility", "energy"]

for _f in FIGHTERS:
    assert sum(_f["stats"].values()) == 15, _f["name"] + " stats must add up to 15"


# ---------------------------------------------------------------------------
# POSES  (degrees. limbs: 0 = straight down, 90 = straight forward, 180 = up)
# ---------------------------------------------------------------------------
_BASE = dict(hip=25, lean=6, bth=-14, bsh=-6, fth=16, fsh=2, bua=35, bfa=140, fua=55, ffa=155)


def _P(base=None, **kw):
    d = dict(base or _BASE)
    d.update(kw)
    return d


POSES = {}
POSES["stance"] = _P()
POSES["stance2"] = _P(hip=24, lean=8, fua=58, bua=38)
POSES["walk_a"] = _P(fth=26, fsh=8, bth=-24, bsh=-16)
POSES["walk_b"] = _P(fth=-6, fsh=-18, bth=8, bsh=0)
POSES["crouch"] = _P(hip=15, lean=14, fth=78, fsh=-12, bth=40, bsh=-62, bua=40, bfa=150, fua=60, ffa=162)
POSES["jump"] = _P(hip=26, lean=0, fth=70, fsh=-40, bth=40, bsh=-60, bua=60, bfa=170, fua=80, ffa=170)
POSES["fall"] = _P(hip=26, lean=4, fth=30, fsh=8, bth=-10, bsh=-22, bua=60, bfa=160, fua=70, ffa=160)
POSES["lp"] = _P(lean=12, fua=90, ffa=90, bua=30, bfa=140)
POSES["hp_w"] = _P(lean=0, fua=20, ffa=120, bua=60, bfa=140)
POSES["hp"] = _P(lean=22, fua=92, ffa=92, bth=-32, bsh=-22, fth=30, fsh=10)
POSES["lk"] = _P(lean=-12, fth=92, fsh=92, bth=-8, bsh=-4)
POSES["hk_w"] = _P(lean=-6, fth=62, fsh=-20)
POSES["hk"] = _P(lean=-28, fth=125, fsh=125, bth=-8, bsh=-6)
POSES["low_jab"] = _P(POSES["crouch"], fua=90, ffa=90, lean=20)
POSES["low_kick"] = _P(POSES["crouch"], fth=92, fsh=92, lean=-4)
POSES["upper_w"] = _P(POSES["crouch"], fua=15, ffa=80)
POSES["upper"] = _P(hip=27, lean=-8, fua=170, ffa=176, fth=10, fsh=0, bth=-20, bsh=-12, bua=30, bfa=100)
POSES["sweep"] = _P(hip=10, lean=36, fth=96, fsh=96, bth=60, bsh=-72, bua=20, bfa=40, fua=40, ffa=60)
POSES["air_p"] = _P(POSES["jump"], fua=70, ffa=58, lean=10)
POSES["air_k"] = _P(hip=26, lean=-10, fth=58, fsh=105, bth=30, bsh=-50, bua=60, bfa=150, fua=60, ffa=150)
POSES["block"] = _P(lean=-6, fua=28, ffa=176, bua=40, bfa=172)
POSES["cblock"] = _P(POSES["crouch"], fua=28, ffa=176, bua=40, bfa=172, lean=6)
POSES["hit"] = _P(lean=-22, fua=10, ffa=60, bua=-20, bfa=20, fth=10, bsh=-10)
POSES["air_hit"] = _P(hip=24, lean=-50, fth=40, fsh=62, bth=20, bsh=40, fua=-40, ffa=-10, bua=150, bfa=170)
POSES["down"] = _P(hip=5, lean=-88, fth=88, fsh=92, bth=84, bsh=88, fua=-100, ffa=-120, bua=-80, bfa=-100)
POSES["grab"] = _P(lean=10, fua=90, ffa=70, bua=85, bfa=70)
POSES["toss"] = _P(lean=-15, fua=160, ffa=170, bua=150, bfa=170)
POSES["cast"] = _P(lean=14, fua=95, ffa=95, bua=85, bfa=92, fth=25, bth=-25)
POSES["charge"] = _P(lean=38, fua=100, ffa=95, bua=70, bfa=100, fth=40, fsh=-10, bth=-40, bsh=-40)
POSES["counter"] = _P(lean=-4, fua=100, ffa=20, bua=80, bfa=170, hip=23)
POSES["victory"] = _P(fua=175, ffa=178, bua=20, bfa=40, lean=-4)
POSES["taunt"] = _P(bua=160, bfa=120, fua=40, ffa=150, lean=-6)
POSES["dodge"] = _P(hip=18, lean=32, fth=50, fsh=-10, bth=-40, bsh=-52)
POSES["slam"] = _P(hip=11, lean=34, fua=8, ffa=8, bua=-4, bfa=6, fth=70, fsh=-10, bth=30, bsh=-60)
POSES["summon"] = _P(fua=120, ffa=135, bua=118, bfa=130, lean=-8)
POSES["flex"] = _P(fua=30, ffa=170, bua=30, bfa=170, lean=-10)


def mix_pose(a, b, t):
    return {k: a[k] + (b[k] - a[k]) * t for k in a}


# ---------------------------------------------------------------------------
# Pixel fighter renderer
# ---------------------------------------------------------------------------
TH, SH, TORSO, UA, FA = 12, 12, 17, 9, 9


def _seg(px, py, ang, length, facing):
    r = math.radians(ang)
    return px + math.sin(r) * length * facing, py + math.cos(r) * length


def draw_fighter(surf, F, pose, x, y, facing, s=None, flash=None, glow=None, alpha=255, ghost=None):
    """Draw fighter data F at feet position (x, y)."""
    s = s if s is not None else F["build"]
    c = F["colors"]
    target = surf
    if alpha < 255 or ghost:
        target = pygame.Surface((LOW_W, LOW_H), pygame.SRCALPHA)
    col = lambda k, dark=1.0: shade(c[k], dark) if flash is None else flash
    if ghost:
        col = lambda k, dark=1.0: shade(ghost, dark)
    hip = (x, y - pose["hip"] * s)
    rl = math.radians(pose["lean"])
    sh_pt = (hip[0] + math.sin(rl) * TORSO * s * facing, hip[1] - math.cos(rl) * TORSO * s)
    up = (math.sin(rl) * facing, -math.cos(rl))
    head = (sh_pt[0] + up[0] * 7 * s, sh_pt[1] + up[1] * 7 * s)
    lw, aw = max(2, int(4.4 * s)), max(2, int(3.4 * s))

    def leg(th, sh, dark):
        k = _seg(hip[0], hip[1], th, TH * s, facing)
        f = _seg(k[0], k[1], sh, SH * s, facing)
        pygame.draw.line(target, col("pants", dark), hip, k, lw)
        pygame.draw.line(target, col("pants", dark), k, f, lw)
        pygame.draw.circle(target, col("pants", dark), (int(k[0]), int(k[1])), lw // 2)
        pygame.draw.line(target, col("shoe", dark), (f[0] - facing, f[1]), (f[0] + facing * 3 * s, f[1]), max(2, int(3 * s)))

    def arm(ua, fa, dark, off):
        shp = (sh_pt[0] + off * facing, sh_pt[1] + 1)
        e = _seg(shp[0], shp[1], ua, UA * s, facing)
        h = _seg(e[0], e[1], fa, FA * s, facing)
        pygame.draw.line(target, col("top", dark), shp, e, aw + 1)
        pygame.draw.line(target, col("skin", dark), e, h, aw)
        pygame.draw.circle(target, col("skin", dark), (int(h[0]), int(h[1])), max(2, int(2.4 * s)))
        if F["extra"] == "headband" or F["style"] == "BRAWLER":
            pygame.draw.circle(target, col("accent", dark), (int(h[0]), int(h[1])), max(1, int(1.4 * s)))

    arm(pose["bua"], pose["bfa"], 0.72, -1.5)
    leg(pose["bth"], pose["bsh"], 0.72)
    # torso
    px, py = -up[1], up[0]
    hw, sw = 4.0 * s, 5.2 * s
    torso = [(hip[0] + px * hw, hip[1] + py * hw), (hip[0] - px * hw, hip[1] - py * hw),
             (sh_pt[0] - px * sw, sh_pt[1] - py * sw), (sh_pt[0] + px * sw, sh_pt[1] + py * sw)]
    pygame.draw.polygon(target, col("top"), torso)
    pygame.draw.line(target, col("accent"), (hip[0] + px * hw, hip[1] + py * hw), (hip[0] - px * hw, hip[1] - py * hw), max(1, int(2 * s)))
    if F["extra"] == "scarf":
        pygame.draw.line(target, col("accent"), (sh_pt[0] - px * 4 * s, sh_pt[1] - py * 4 * s), (sh_pt[0] + px * 4 * s, sh_pt[1] + py * 4 * s), max(2, int(3 * s)))
        pygame.draw.line(target, col("accent"), sh_pt, (sh_pt[0] - facing * 7 * s, sh_pt[1] + 5 * s), max(2, int(2 * s)))
    leg(pose["fth"], pose["fsh"], 1.0)
    # head
    hx, hy = head
    hr = pygame.Rect(0, 0, int(9 * s), int(10 * s))
    hr.center = (int(hx), int(hy))
    pygame.draw.ellipse(target, col("skin"), hr)
    hair = F["hair"]
    hc = col("hair")
    if hair == "spiky":
        for k in range(4):
            bx = hr.left + k * hr.w / 3.2
            pygame.draw.polygon(target, hc, [(bx, hr.top + 3), (bx + 2 * s, hr.top - 4 * s), (bx + 4 * s, hr.top + 3)])
        pygame.draw.rect(target, hc, (hr.left, hr.top, hr.w, int(3 * s)))
    elif hair == "long":
        pygame.draw.rect(target, hc, (hr.left - 1, hr.top - 1, hr.w + 2, int(4 * s)))
        bx = hr.left - 1 if facing > 0 else hr.right - int(3 * s)
        pygame.draw.rect(target, hc, (bx, hr.top, int(4 * s), int(13 * s)))
    elif hair == "ponytail":
        pygame.draw.rect(target, hc, (hr.left, hr.top - 1, hr.w, int(4 * s)))
        tx = hr.centerx - facing * 6 * s
        pygame.draw.line(target, hc, (hr.centerx - facing * 3 * s, hr.top + 2 * s), (tx, hr.top + 8 * s + math.sin(pygame.time.get_ticks() / 150) * 1.5), max(2, int(3 * s)))
    elif hair == "mohawk":
        pygame.draw.rect(target, hc, (hr.centerx - int(1.5 * s), hr.top - int(4 * s), int(3 * s), int(6 * s)))
    elif hair == "short":
        pygame.draw.rect(target, hc, (hr.left, hr.top - 1, hr.w, int(3 * s)))
    elif hair == "hood":
        pygame.draw.ellipse(target, hc, hr.inflate(int(4 * s), int(4 * s)))
        inner = hr.inflate(-int(2 * s), -int(3 * s))
        inner.x += int(facing * 1.5 * s)
        pygame.draw.ellipse(target, (10, 5, 15) if flash is None else flash, inner)
    if F["extra"] == "mask" and flash is None:
        pygame.draw.rect(target, c["top"], (hr.left, hr.centery, hr.w, hr.h // 2 + 1))
    if F["extra"] == "headband":
        pygame.draw.line(target, col("accent"), (hr.left, hr.top + 3 * s), (hr.right, hr.top + 3 * s), max(1, int(2 * s)))
        pygame.draw.line(target, col("accent"), (hr.centerx - facing * 4 * s, hr.top + 3 * s), (hr.centerx - facing * 8 * s, hr.top + 6 * s), 1)
    if F["extra"] == "beard" and flash is None:
        pygame.draw.rect(target, c["hair"], (hr.left + 1, hr.centery + 1, hr.w - 2, hr.h // 2))
    eye_x = hr.centerx + facing * 2.5 * s
    eye_c = (255, 255, 255) if hair == "hood" else (20, 20, 20)
    if hair == "hood" and flash is None:
        eye_c = c["accent"]
    if flash is None:
        pygame.draw.rect(target, eye_c, (int(eye_x), int(hr.top + 4 * s), max(1, int(s)), max(1, int(1.5 * s))))
        if F["extra"] == "glasses":
            pygame.draw.rect(target, (240, 240, 255), (int(eye_x - 2 * s), int(hr.top + 3.5 * s), int(4 * s), int(2.5 * s)), 1)
    arm(pose["fua"], pose["ffa"], 1.0, 1.5)
    if glow is not None:
        g = pygame.Surface((int(34 * s), int(64 * s)), pygame.SRCALPHA)
        pygame.draw.ellipse(g, (*glow, 55), g.get_rect())
        target.blit(g, (x - g.get_width() // 2, y - g.get_height()), special_flags=0)
    if target is not surf:
        target.set_alpha(alpha if not ghost else 150)
        surf.blit(target, (0, 0))


def make_portrait(F, size=40):
    s = pygame.Surface((70, 70), pygame.SRCALPHA)
    draw_fighter(s, F, POSES["stance"], 35, 132, 1, s=2.2)
    return pygame.transform.scale(s.subsurface((5, 0, 60, 60)), (size, size))


# ---------------------------------------------------------------------------
# COMBAT
# ---------------------------------------------------------------------------
class Intent:
    __slots__ = ("left", "right", "up", "down", "block", "press")

    def __init__(self):
        self.left = self.right = self.up = self.down = self.block = False
        self.press = set()


# su = startup frames, ac = active, re = recovery, hs = hitstun, bs = blockstun, kb = knockback
# box = hitbox (x0, x1, y0, y1) relative to the feet, facing right
MOVES = {
    "lp": dict(su=4, ac=3, re=7, dmg=30, hs=14, bs=9, kb=1.3, box=(6, 24, -47, -37), lvl="mid", w="light", pose="lp"),
    "lp2": dict(su=4, ac=3, re=8, dmg=32, hs=15, bs=9, kb=1.4, box=(6, 25, -45, -35), lvl="mid", w="light", pose="lp"),
    "hp": dict(su=8, ac=4, re=16, dmg=70, hs=20, bs=12, kb=3.2, box=(6, 28, -49, -37), lvl="mid", w="heavy", pose="hp", wind="hp_w"),
    "lk": dict(su=6, ac=3, re=10, dmg=40, hs=15, bs=10, kb=1.6, box=(6, 27, -33, -21), lvl="mid", w="light", pose="lk"),
    "hk": dict(su=11, ac=4, re=18, dmg=85, hs=22, bs=13, kb=4.0, box=(6, 31, -53, -36), lvl="mid", w="heavy", pose="hk", wind="hk_w", wall=True, kick=True),
    "low_jab": dict(su=5, ac=3, re=8, dmg=25, hs=13, bs=8, kb=1.0, box=(6, 22, -29, -18), lvl="low", w="light", pose="low_jab", crouch=True),
    "low_kick": dict(su=6, ac=3, re=10, dmg=35, hs=14, bs=9, kb=1.2, box=(6, 29, -10, -1), lvl="low", w="light", pose="low_kick", crouch=True, kick=True),
    "upper": dict(su=9, ac=5, re=22, dmg=85, hs=0, bs=14, kb=1.6, box=(0, 20, -68, -26), lvl="mid", w="heavy", pose="upper", wind="upper_w", launch=True, crouch=True),
    "sweep": dict(su=9, ac=4, re=20, dmg=55, hs=0, bs=12, kb=1.0, box=(6, 35, -9, 0), lvl="low", w="heavy", pose="sweep", wind="crouch", knock=True, crouch=True, kick=True),
    "air_p": dict(su=5, ac=8, re=6, dmg=45, hs=16, bs=10, kb=1.5, box=(2, 22, -42, -22), lvl="overhead", w="light", pose="air_p", air=True),
    "air_k": dict(su=6, ac=10, re=6, dmg=55, hs=18, bs=11, kb=2.0, box=(0, 26, -30, -8), lvl="overhead", w="heavy", pose="air_k", air=True, kick=True),
    # moves used by specials
    "rush": dict(su=6, ac=18, re=18, dmg=66, hs=0, bs=16, kb=4.0, box=(0, 22, -50, -10), lvl="mid", w="special", pose="charge", wind="crouch", knock=True, vx=5.2, stop=True, chip=0.15),
    "launcher": dict(su=4, ac=10, re=14, dmg=100, hs=0, bs=16, kb=1.2, box=(-2, 20, -72, -20), lvl="mid", w="special", pose="upper", wind="crouch", launch=True, vy=-6.4, inv=(0, 9), chip=0.15),
    "tele_strike": dict(su=3, ac=4, re=16, dmg=55, hs=22, bs=14, kb=3.0, box=(4, 27, -50, -28), lvl="mid", w="special", pose="hp", wind="hp_w", chip=0.15),
    "counter_hit": dict(su=1, ac=5, re=16, dmg=80, hs=0, bs=14, kb=3.5, box=(-4, 30, -56, -10), lvl="unblockable", w="special", pose="hp", knock=True),
}
CHAIN = {"lp": ["lp2", "hp", "lk", "hk", "upper", "sweep", "low_jab"], "lp2": ["hp", "hk", "upper", "sweep"],
         "lk": ["hk", "hp", "upper", "sweep"], "low_jab": ["low_kick", "sweep", "upper", "low_jab"],
         "low_kick": ["sweep", "upper"], "hp": [], "hk": [], "upper": [], "sweep": []}
SIMPLE_PUNCH = ["lp", "lp2", "hp"]
SIMPLE_KICK = ["lk", "hk"]
CONTROLLABLE = ("idle", "walk", "crouch", "block")


class Fighter:
    def __init__(self, F, side, match):
        self.F, self.side, self.m = F, side, match
        st = F["stats"]
        self.s = F["build"]
        self.max_hp = 740 + 50 * st["health"]
        self.power = 0.9 + 0.04 * st["power"]
        self.defmul = 1.10 - 0.045 * st["defense"]
        self.walk_spd = 0.8 + 0.22 * st["speed"]
        self.su_mul = 1.14 - 0.06 * st["speed"]
        self.stun_mul = 1.08 - 0.045 * st["agility"]
        self.jump_v = 4.8 + 0.3 * st["agility"]
        self.dodge_v = 2.6 + 0.3 * st["agility"]
        self.emul = 0.8 + 0.12 * st["energy"]
        self.passive = F["passive"]
        self.energy = 0.0
        self.hp = self.max_hp
        self.wins = 0
        self.opp = None
        self.reset_round(80 if side == 1 else 240)

    def reset_round(self, x, keep_hp=False):
        self.x, self.y, self.vx, self.vy = float(x), float(GROUND), 0.0, 0.0
        self.facing = 1 if self.side == 1 else -1
        if not keep_hp:
            self.hp = self.max_hp
        self.hp_trail = self.hp
        self.state, self.timer, self.t = "idle", 0, 0
        self.move, self.mname, self.move_t, self.su = None, None, 0, 0
        self.hit_done = self.connected = False
        self.combo, self.juggle = 0, 0
        self.invuln = 0
        self.buffs = {}
        self.flash = 0
        self.dodge_cd = 0
        self.no_hit_t = 0
        self.holding_back = False
        self.crouching = False
        self.down_held = False
        self.ko = False
        self.buf = {}
        self.sp = None          # current special / ult sub-state
        self.sp_t = 0
        self.lock_t = 0
        self.anim = random.uniform(0, 10)
        self.hide = False
        self.blocked_recent = 0

    # ---------------- helpers ----------------
    @property
    def grounded(self):
        return self.y >= GROUND - 0.5

    def dist(self):
        return abs(self.opp.x - self.x)

    def dmg_mul(self):
        m = self.power
        if "power" in self.buffs:
            m *= 1.3
        if "rage" in self.buffs:
            m *= 1.5
        if self.passive == "comeback" and self.hp < self.max_hp * 0.35:
            m *= 1.4
        return m

    def speed_mul(self):
        return (1.25 if "power" in self.buffs else 1.0) * (1.2 if "rage" in self.buffs else 1.0)

    def gain(self, amount):
        mul = self.emul * (1.4 if self.passive == "energy_boost" else 1.0)
        self.energy = min(ULT_COST, self.energy + amount * mul)

    def hurtbox(self):
        s = self.s
        if self.state in ("knockdown", "getup", "ko_down"):
            return pygame.Rect(self.x - 20 * s, self.y - 10 * s, 40 * s, 10 * s)
        low = self.crouching or (self.move and self.move.get("crouch") and self.state == "attack") or self.state == "dodge"
        h = 36 if low else 54
        return pygame.Rect(self.x - 8 * s, self.y - h * s, 16 * s, h * s)

    def hitbox(self, m):
        x0, x1, y0, y1 = m["box"]
        s = self.s
        sx = 1 + (s - 1) * 0.3     # bigger fighters get a little more reach, not a lot
        if self.facing > 0:
            l, r = self.x + x0 * sx, self.x + x1 * sx
        else:
            l, r = self.x - x1 * sx, self.x - x0 * sx
        return pygame.Rect(l, self.y + y0 * s, r - l, (y1 - y0) * s)

    # ---------------- starting actions ----------------
    def set_state(self, st, timer=0):
        self.state, self.timer, self.t = st, timer, 0

    def start_move(self, name):
        m = MOVES[name]
        self.move, self.mname = m, name
        self.move_t = 0
        self.su = max(1, round(m["su"] * self.su_mul / self.speed_mul()))
        self.hit_done = self.connected = False
        self.state = "attack"
        self.crouching = bool(m.get("crouch"))
        if not m.get("air") and not m.get("vy"):
            self.vx = 0
        self.m.audio.play("whoosh", 0.6)

    def try_throw(self):
        o = self.opp
        if (self.dist() < 30 * self.s and o.grounded and not o.invuln and o.state in CONTROLLABLE + ("blockstun", "attack", "special")
                and not (o.state == "attack" and o.move and o.move.get("air"))):
            self.set_state("throw")
            o.set_state("thrown_hold")
            o.hide = False
            o.vx = o.vy = 0
            self.m.audio.play("throw")
            return True
        self.set_state("whiff_grab")
        return False

    def start_special(self):
        sp = self.F["special"]["type"]
        if sp == "projectile" and any(p.owner is self and not p.big for p in self.m.projectiles):
            return False
        self.energy -= SPECIAL_COST
        self.m.audio.play("special")
        self.m.popup(self.F["special"]["name"], self.x, self.y - 70 * self.s, self.F["colors"]["fx"], small=True)
        if sp == "rush":
            self.start_move("rush")
        elif sp == "launcher":
            self.start_move("launcher")
        else:
            self.set_state("special")
            self.sp, self.sp_t = sp, 0
            if sp == "teleport":
                self.m.smoke(self.x, self.y - 25, self.F["colors"]["fx"])
        return True

    def start_ult(self):
        self.energy = 0
        self.set_state("ult")
        self.sp, self.sp_t = self.F["ultimate"]["type"], 0
        self.m.ult_freeze(self)
        self.m.audio.play("ult")

    def start_dodge(self, direction):
        quick = self.passive == "quick_dodge"
        self.set_state("dodge", 16)
        self.vx = direction * self.facing * self.dodge_v * (1.4 if quick else 1.0)
        self.invuln = 12
        self.dodge_cd = 15 if quick else 32
        self.m.audio.play("whoosh", 0.5)

    def jump(self, d):
        self.set_state("jump")
        self.vy = -self.jump_v
        self.vx = d * self.walk_spd * 1.35
        self.air_used = False
        self.m.audio.play("jump")

    # ---------------- input ----------------
    def pick_normal(self, press, crouch, fwd):
        close = self.dist() < 27 * self.s and self.opp.grounded and self.opp.state not in ("knockdown", "getup", "air_hit")
        if "punch" in press:
            if crouch:
                return "upper"
            if fwd and close:
                return "THROW"
            return "lp"
        if "kick" in press:
            return "sweep" if crouch else "lk"
        if crouch:
            for tok, mv in (("hp", "upper"), ("hk", "sweep"), ("lp", "low_jab"), ("lk", "low_kick")):
                if tok in press:
                    return mv
        if "hp" in press and fwd and close:
            return "THROW"
        for tok in ("hp", "hk", "lp", "lk"):
            if tok in press:
                return tok
        return None

    def control(self, it):
        fwd = it.right if self.facing > 0 else it.left
        back = it.left if self.facing > 0 else it.right
        self.holding_back = (back or it.block) and not fwd
        self.down_held = it.down
        p = self.buffered()
        if "ult" in p and self.energy >= ULT_COST:
            self.consume()
            return self.start_ult()
        if "special" in p and self.energy >= SPECIAL_COST:
            self.consume()
            if self.start_special():
                return
        if "dodge" in p and self.dodge_cd == 0:
            self.consume()
            return self.start_dodge(1 if fwd else -1)
        if "throw" in p:
            self.consume()
            return self.try_throw()
        if p & {"lp", "hp", "lk", "hk", "punch", "kick"}:
            name = self.pick_normal(p, it.down, fwd)
            self.consume()
            if name == "THROW":
                return self.try_throw()
            if name:
                return self.start_move(name)
        if it.up:
            return self.jump(1 if fwd else (-1 if back else 0))
        if it.down:
            self.state, self.crouching = "crouch", True
            self.vx = 0
            return
        self.crouching = False
        if it.block:
            self.state = "block"
            self.vx = 0
            return
        if fwd or back:
            self.state = "walk"
            self.vx = (self.walk_spd if fwd else -self.walk_spd * 0.85) * self.facing * self.speed_mul()
            self.x += self.vx
        else:
            self.state = "idle"
            self.vx = 0

    def buffered(self):
        return set(self.buf)

    def consume(self):
        self.buf.clear()

    # ---------------- per-frame update ----------------
    def update(self, it):
        self.anim += 1
        self.t += 1
        for tok in it.press:
            self.buf[tok] = 7
        for tok in list(self.buf):
            self.buf[tok] -= 1
            if self.buf[tok] <= 0:
                del self.buf[tok]
        self.invuln = max(0, self.invuln - 1)
        self.dodge_cd = max(0, self.dodge_cd - 1)
        self.flash = max(0, self.flash - 1)
        self.blocked_recent = max(0, self.blocked_recent - 1)
        for b in list(self.buffs):
            self.buffs[b] -= 1
            if self.buffs[b] <= 0:
                del self.buffs[b]
        self.no_hit_t += 1
        if self.passive == "health_regen" and self.no_hit_t > 120 and not self.ko and self.hp > 0:
            self.hp = min(self.max_hp, self.hp + 0.2)
        if self.passive == "energy_boost":
            self.gain(0.02)
        self.hp_trail = max(self.hp, self.hp_trail - 2.5) if self.hp_trail > self.hp else self.hp
        st = self.state

        if st in CONTROLLABLE:
            self.control(it)
        elif st in ("hitstun", "blockstun"):
            self.timer -= 1
            self.x += self.vx
            self.vx *= 0.85
            self.holding_back = True if st == "blockstun" else False
            if self.timer <= 0:
                self.state = "idle"
                self.opp.combo = 0 if st == "hitstun" else self.opp.combo
                self.juggle = 0
        elif st in ("air_hit", "jump"):
            self.vy += GRAVITY
            self.x += self.vx
            self.y += self.vy
            if st == "jump":
                p = self.buffered()
                if not self.air_used and p & {"lp", "hp", "punch", "lk", "hk", "kick"}:
                    self.consume()
                    self.air_used = True
                    self.start_move("air_k" if p & {"lk", "hk", "kick"} else "air_p")
            if self.y >= GROUND:
                self.y, self.vy = GROUND, 0
                if st == "air_hit":
                    self.vx *= 0.3
                    self.m.audio.play("land")
                    self.m.dust(self.x, self.y)
                    if self.ko:
                        self.set_state("ko_down")
                    else:
                        self.set_state("knockdown", int(46 * self.stun_mul) - 6)
                    self.juggle = 0
                    self.opp.combo = 0
                else:
                    self.state = "idle"
        elif st == "knockdown":
            self.timer -= 1
            self.x += self.vx
            self.vx *= 0.8
            if self.timer <= 0:
                self.set_state("getup", 16)
                self.invuln = 18
        elif st == "getup":
            self.timer -= 1
            if self.timer <= 0:
                self.state = "idle"
        elif st == "frozen":
            self.timer -= 1
            if self.timer <= 0:
                self.state = "idle"
        elif st == "dodge":
            self.timer -= 1
            self.x += self.vx
            self.vx *= 0.9
            if self.timer <= 0:
                self.state = "idle"
        elif st == "attack":
            self.update_attack(it)
        elif st == "throw":
            if self.t == 16:
                o = self.opp
                o.receive(self, 100, 0, 0, 0, "unblockable", {"throw": True}, src="throw")
                o.set_state("air_hit")
                o.vy, o.vx = -4.2, 2.4 * self.facing
                o.x = self.x + self.facing * 10
                self.m.shake = 6
            if self.t >= 34:
                self.state = "idle"
        elif st == "thrown_hold":
            self.x = self.opp.x + self.opp.facing * 16 * self.opp.s
            self.facing = -self.opp.facing
        elif st == "whiff_grab":
            if self.t >= 22:
                self.state = "idle"
        elif st == "special":
            self.update_special()
        elif st == "counter":
            self.update_special()
        elif st == "ult":
            self.update_ult()
        elif st == "locked":
            pass
        elif st in ("victory", "ko_down", "intro"):
            pass

        # landing from an air attack
        if self.state == "attack" and self.move.get("air") and self.grounded and self.move_t > 1:
            self.state = "idle"
            self.vx = 0
        self.x = clamp(self.x, WALL_L, WALL_R)

    def update_attack(self, it):
        m = self.move
        self.move_t += 1
        t = self.move_t
        su, ac, re = self.su, m["ac"], max(3, round(m["re"] * self.su_mul / self.speed_mul()))
        if m.get("inv") and m["inv"][0] <= t <= m["inv"][1]:
            self.invuln = 2
        if m.get("vy") and t == su:
            self.vy = m["vy"]
            self.vx = 0.8 * self.facing
            self.y -= 1
        if m.get("vx") and su <= t < su + ac and not (m.get("stop") and self.hit_done):
            self.vx = m["vx"] * self.facing
        elif m.get("stop") and self.hit_done:
            self.vx *= 0.5
        if not self.grounded or m.get("air") or m.get("vy"):
            self.vy += GRAVITY
            self.y += self.vy
            self.x += self.vx
            if self.y >= GROUND:
                self.y, self.vy = GROUND, 0
        else:
            self.x += self.vx
            if not m.get("vx"):
                self.vx *= 0.7
        # cancels (combos)
        if self.connected and t >= su:
            p = self.buffered()
            if "ult" in p and self.energy >= ULT_COST:
                self.consume()
                return self.start_ult()
            if "special" in p and self.energy >= SPECIAL_COST and m["w"] != "special":
                self.consume()
                if self.start_special():
                    return
            nxt = None
            if "punch" in p and self.mname in SIMPLE_PUNCH[:-1]:
                nxt = SIMPLE_PUNCH[SIMPLE_PUNCH.index(self.mname) + 1]
            elif "kick" in p and self.mname in ("lk", "lp", "lp2"):
                nxt = "hk" if self.mname == "lk" else "lk"
            else:
                cand = self.pick_normal(p, it.down, False) if p & {"lp", "hp", "lk", "hk"} else None
                if cand and cand in CHAIN.get(self.mname, []):
                    nxt = cand
            if nxt:
                self.consume()
                return self.start_move(nxt)
        if t >= su + ac + re:
            self.crouching = bool(m.get("crouch")) and it.down
            self.state = "crouch" if self.crouching else "idle"
            if not self.grounded:
                self.state = "jump"
                self.air_used = True

    def update_special(self):
        self.sp_t += 1
        t, sp, o = self.sp_t, self.sp, self.opp
        fx = self.F["colors"]["fx"]
        if sp == "projectile":
            if t == 12:
                kind = "void" if self.F.get("boss") else "fire"
                self.m.projectiles.append(Projectile(self, self.x + self.facing * 18 * self.s, self.y - 38 * self.s,
                                                     3.1 * self.facing, 60, kind, fx))
                self.m.audio.play("proj")
            if t >= 30:
                self.state = "idle"
        elif sp == "trap":
            if t == 14:
                self.m.traps = [tr for tr in self.m.traps if tr.owner is not self]
                self.m.traps.append(Trap(self, clamp(self.x + self.facing * 70, WALL_L + 10, WALL_R - 10)))
                self.m.audio.play("freeze")
            if t >= 28:
                self.state = "idle"
        elif sp == "powerup":
            if t == 10:
                self.buffs["power"] = 360
                self.m.ring(self.x, self.y - 30, fx)
            if t >= 22:
                self.state = "idle"
        elif sp == "teleport":
            self.hide = t < 12
            self.invuln = 3 if t < 14 else self.invuln
            if t == 12:
                nx = o.x - o.facing * 22
                if nx < WALL_L + 4 or nx > WALL_R - 4:
                    nx = o.x + o.facing * 22
                self.x = clamp(nx, WALL_L, WALL_R)
                self.y = GROUND
                self.facing = 1 if o.x > self.x else -1
                self.m.smoke(self.x, self.y - 25, fx)
                self.hide = False
                self.start_move("tele_strike")
        elif sp == "grab":
            if t < 16:
                self.vx = 3.4 * self.facing
                self.x += self.vx
                if t > 4 and self.dist() < 24 * self.s and o.grounded and not o.invuln and o.state not in ("knockdown", "getup", "ko_down"):
                    o.receive(self, 120, 0, 0, 0, "unblockable", {"throw": True}, src="special")
                    o.set_state("air_hit")
                    o.vy, o.vx = -4.5, 2.6 * self.facing
                    self.m.audio.play("throw")
                    self.m.shake = 8
                    self.sp_t = 40
            elif t >= 38:
                self.state = "idle"
        elif sp == "counter":
            self.state = "counter"
            if t >= 34:
                self.state = "idle"

    def counter_active(self):
        return self.state == "counter" and 2 <= self.sp_t <= 24

    def trigger_counter(self, attacker):
        self.m.audio.play("counter")
        self.m.popup("COUNTER!", self.x, self.y - 70 * self.s, (255, 230, 120))
        self.m.ring(self.x, self.y - 30, self.F["colors"]["fx"])
        if attacker is not None:
            self.x = clamp(attacker.x + attacker.facing * 18, WALL_L, WALL_R)
            self.facing = 1 if attacker.x > self.x else -1
            self.state = "idle"
            self.start_move("counter_hit")
            self.invuln = 8
        else:
            self.state = "idle"
            self.gain(20)

    def update_ult(self):
        if self.m.freeze > 0:
            return
        self.sp_t += 1
        t, sp, o = self.sp_t, self.sp, self.opp
        fx = self.F["colors"]["fx"]
        if sp == "beatdown":
            if self.lock_t == 0:
                if t < 30:
                    self.vx = 6.5 * self.facing
                    self.x += self.vx
                    if self.dist() < 26 * self.s and not o.invuln and o.state not in ("knockdown", "getup", "ko_down"):
                        self.lock_t = 1
                        o.set_state("locked")
                        o.vx = o.vy = 0
                elif t > 50:
                    self.state = "idle"
            else:
                self.lock_t += 1
                lt = self.lock_t
                o.x = clamp(self.x + self.facing * 18 * self.s, WALL_L, WALL_R)
                o.y = GROUND
                if lt % 10 == 0 and lt <= 60:
                    o.receive(self, 38, 0, 0, 0, "unblockable", {"lock": True}, src="ult")
                    self.m.spark(o.x, o.y - 35, fx, big=True)
                if lt == 72:
                    o.state = "hitstun"
                    o.receive(self, 90, 0, 0, 4, "unblockable", {"launch": True}, src="ult")
                    self.m.shake = 10
                if lt >= 80:
                    self.state = "idle"
                    self.lock_t = 0
        elif sp == "earthquake":
            if t == 1:
                self.vy = -4.5
            self.vy += GRAVITY
            self.y = min(GROUND, self.y + self.vy)
            if t > 3 and self.y >= GROUND and self.sp != "done":
                self.sp = "done"
                self.m.shake = 22
                self.m.audio.play("boom")
                for k in range(40):
                    self.m.particles.append([random.uniform(WALL_L, WALL_R), GROUND, random.uniform(-1, 1), random.uniform(-4, -1.5),
                                             random.uniform(30, 60), random.choice([fx, (120, 90, 70), (90, 70, 60)]), random.randint(1, 3)])
                if o.grounded and o.state not in ("knockdown", "getup", "ko_down") and not o.invuln:
                    o.receive(self, 200, 0, 0, 1.5, "unblockable", {"launch": True}, src="ult")
                self.sp_t = 100
        elif sp == "done":
            if self.sp_t > 125:
                self.state = "idle"
        elif sp == "beam":
            if t == 18:
                self.m.projectiles.append(Projectile(self, self.x + self.facing * 20 * self.s, self.y - 36 * self.s,
                                                     5.5 * self.facing, 250, "beam", fx, big=True))
                self.m.audio.play("zap")
                self.m.shake = 8
            if t >= 50:
                self.state = "idle"
        elif sp == "skydrop":
            if t in (10, 30, 50):
                kind = "dark" if self.F.get("boss") else "hail"
                self.m.projectiles.append(Projectile(self, o.x + random.uniform(-6, 6), -20, 0, 95, kind, fx, big=True, vy=4.5,
                                                     last=(t == 50)))
                self.m.audio.play("proj")
            if t >= 60:
                self.state = "idle"
        elif sp == "rage":
            if t == 10:
                self.buffs["rage"] = 480
                self.hp = min(self.max_hp, self.hp + 60)
                self.m.ring(self.x, self.y - 30, fx)
                self.m.audio.play("boom", 0.5)
            if t >= 30:
                self.state = "idle"
        elif sp == "summon":
            if t == 12:
                self.m.helpers.append(Helper(self))
                self.m.smoke(self.x - self.facing * 20, self.y - 20, fx)
            if t >= 30:
                self.state = "idle"

    # ---------------- getting hit ----------------
    def can_be_hit(self):
        if self.invuln > 0 or self.ko or self.hide:
            return False
        if self.state in ("knockdown", "getup", "ko_down", "thrown_hold"):
            return False
        if self.state == "air_hit" and self.juggle >= 4:
            return False
        return True

    def receive(self, att, dmg, hs, bs, kb, lvl, flags, src="melee", chip=0.0, w="light"):
        m = self.m
        if src not in ("throw", "ult") and not flags.get("lock") and not self.can_be_hit():
            return "miss"
        if self.counter_active() and src in ("melee", "special", "proj") and lvl != "unblockable":
            self.trigger_counter(att if src != "proj" else None)
            return "countered"
        blockable = lvl != "unblockable" and src != "throw"
        guarding = (self.state in ("idle", "walk", "crouch", "block", "blockstun") and self.grounded and self.holding_back)
        crouching = self.crouching or self.down_held
        if blockable and guarding:
            if (lvl == "low" and not crouching) or (lvl == "overhead" and crouching):
                guarding = False
        if blockable and guarding:
            chip_dmg = dmg * chip * att.dmg_mul() * self.defmul
            self.hp = max(1, self.hp - chip_dmg) if self.hp > 1 else self.hp
            self.state, self.timer = "blockstun", max(5, round(bs * self.stun_mul))
            self.vx = kb * 0.8 * att.facing
            self.gain(3)
            att.gain(2)
            self.blocked_recent = 90
            m.audio.play("block")
            m.spark(self.x + att.facing * -4, self.y - 36 * self.s, (180, 220, 255))
            m.hitstop = 3
            return "blocked"
        # it's a hit
        if self.state in ("hitstun", "air_hit", "locked") or flags.get("lock"):
            att.combo += 1
        else:
            att.combo = 1
        scale = max(0.5, 1 - 0.1 * (att.combo - 1)) if not flags.get("lock") else 1.0
        final = dmg * att.dmg_mul() * scale * self.defmul
        if self.passive == "tough_skin" and w == "light":
            final *= 0.8
        self.hp -= final
        self.no_hit_t = 0
        self.flash = 6
        self.gain(5)
        att.gain(8)
        att.hit_done = True
        att.connected = True
        heavy = final >= 60 or flags.get("launch") or flags.get("knock")
        m.audio.play("hit_h" if heavy else "hit_l")
        m.spark(self.x - att.facing * 3, self.y - 38 * self.s, att.F["colors"]["fx"] if src != "melee" else (255, 255, 200), big=heavy)
        m.hitstop = 7 if heavy else 4
        m.shake = max(m.shake, 6 if heavy else 2)
        if att.combo >= 2:
            m.combo_text(att)
        if self.hp <= 0:
            self.hp = 0
            self.ko = True
            self.set_state("air_hit")
            self.vy, self.vx = -4.5, 2.2 * att.facing
            self.y -= 1
            return "ko"
        if flags.get("lock"):
            return "hit"
        armor = False
        if not (flags.get("launch") or flags.get("knock") or flags.get("throw")):
            if (self.passive == "tough_skin" and w == "light" and self.state == "attack" and self.move
                    and self.move["w"] in ("heavy", "special")):
                armor = True
            if "rage" in self.buffs and w in ("light", "heavy") and self.grounded:
                armor = True
        if armor:
            m.popup("ARMOR", self.x, self.y - 64 * self.s, (255, 220, 150), small=True)
            return "hit"
        self.crouching = False
        if self.state in ("attack", "special", "counter", "dodge", "jump"):
            self.move = None
        if flags.get("launch") or (not self.grounded and not flags.get("throw")):
            self.set_state("air_hit")
            self.vy = -5.4 if flags.get("launch") else -3.2
            self.vx = 1.3 * att.facing
            self.y -= 1
            self.juggle += 1
        elif flags.get("knock"):
            self.set_state("air_hit")
            self.vy, self.vx = -2.6, 2.0 * att.facing
            self.y -= 1
        elif flags.get("throw"):
            pass
        else:
            self.state, self.timer = "hitstun", max(6, round(hs * self.stun_mul))
            self.vx = kb * att.facing
        if flags.get("wall") and (self.x < WALL_L + 24 or self.x > WALL_R - 24):
            self.set_state("air_hit")
            self.vy, self.vx = -3.6, -1.8 * att.facing
            self.y -= 1
            m.popup("WALL BOUNCE", self.x, self.y - 60, (255, 200, 120), small=True)
            m.shake = 8
        return "hit"

    # ---------------- drawing ----------------
    def current_pose(self):
        st, a = self.state, self.anim
        P = POSES
        if st in ("idle", "intro"):
            return mix_pose(P["stance"], P["stance2"], 0.5 + 0.5 * math.sin(a * 0.08))
        if st == "walk":
            return mix_pose(P["walk_a"], P["walk_b"], 0.5 + 0.5 * math.sin(a * 0.22))
        if st == "crouch":
            return P["crouch"]
        if st == "block" or (st == "blockstun" and not self.crouching):
            return P["block"] if not self.down_held else P["cblock"]
        if st == "blockstun":
            return P["cblock"]
        if st == "jump":
            return mix_pose(P["jump"], P["fall"], clamp((self.vy + 2) / 5, 0, 1))
        if st == "hitstun":
            return P["hit"]
        if st in ("air_hit", "thrown_hold"):
            return P["air_hit"]
        if st in ("knockdown", "ko_down"):
            return P["down"]
        if st == "getup":
            return mix_pose(P["down"], P["crouch"], self.t / 16)
        if st == "frozen":
            return P["hit"]
        if st == "locked":
            return P["hit"] if (self.anim // 5) % 2 else P["air_hit"]
        if st == "dodge":
            return P["dodge"]
        if st == "throw":
            return P["grab"] if self.t < 14 else P["toss"]
        if st == "whiff_grab":
            return P["grab"]
        if st == "victory":
            return mix_pose(P["victory"], P["taunt"], 0.5 + 0.5 * math.sin(a * 0.05)) if self.side == 1 else P["victory"]
        if st == "counter":
            return P["counter"]
        if st == "special":
            return {"projectile": P["cast"], "trap": P["slam"], "powerup": P["flex"], "teleport": P["dodge"], "grab": P["grab"]}.get(self.sp, P["cast"])
        if st == "ult":
            if self.sp == "beatdown":
                if self.lock_t:
                    return [P["lp"], P["hk"], P["hp"], P["lk"]][(self.lock_t // 5) % 4]
                return P["charge"]
            return {"earthquake": P["slam"] if self.grounded else P["jump"], "done": P["slam"], "beam": P["cast"],
                    "skydrop": P["summon"], "rage": P["flex"], "summon": P["summon"]}.get(self.sp, P["flex"])
        if st == "attack":
            m = self.move
            base = P["crouch"] if m.get("crouch") else (P["jump"] if m.get("air") else P["stance"])
            ext = P[m["pose"]]
            wind = P[m["wind"]] if m.get("wind") else base
            t, su, ac = self.move_t, self.su, m["ac"]
            if t < su:
                return mix_pose(base, wind, t / su) if m.get("wind") else mix_pose(base, ext, t / su * 0.6)
            if t < su + ac:
                return ext
            return mix_pose(ext, base, min(1, (t - su - ac) / max(1, m["re"])))
        return P["stance"]

    def draw(self, surf):
        if self.hide:
            return
        flash = (255, 255, 255) if self.flash > 3 else None
        if self.state == "frozen":
            flash = (190, 230, 255)
        glow = None
        if "rage" in self.buffs:
            glow = (255, 60, 60)
        elif "power" in self.buffs:
            glow = self.F["colors"]["fx"]
        elif self.state in ("ult", "counter"):
            glow = self.F["colors"]["fx"]
        if self.energy >= ULT_COST and (self.anim // 8) % 2 == 0:
            glow = glow or self.F["colors"]["fx"]
        alpha = 120 if (self.invuln > 0 and self.state == "dodge") else 255
        draw_fighter(surf, self.F, self.current_pose(), self.x, self.y, self.facing, self.s, flash, glow, alpha)
        if self.state == "frozen":
            r = pygame.Rect(0, 0, int(24 * self.s), int(58 * self.s))
            r.midbottom = (self.x, self.y)
            ice = pygame.Surface(r.size, pygame.SRCALPHA)
            ice.fill((170, 220, 255, 110))
            pygame.draw.rect(ice, (230, 250, 255, 200), ice.get_rect(), 1)
            surf.blit(ice, r)


class Projectile:
    def __init__(self, owner, x, y, vx, dmg, kind, color, big=False, vy=0.0, last=False):
        self.owner, self.x, self.y, self.vx, self.vy = owner, x, y, vx, vy
        self.dmg, self.kind, self.color, self.big, self.last = dmg, kind, color, big, last
        self.dead = False
        self.t = 0
        self.r = 14 if kind == "beam" else (9 if kind in ("hail", "dark") else 6)

    def rect(self):
        if self.kind == "beam":
            return pygame.Rect(self.x - 22, self.y - 12, 44, 24)
        return pygame.Rect(self.x - self.r, self.y - self.r, self.r * 2, self.r * 2)

    def update(self, m):
        self.t += 1
        self.x += self.vx
        self.y += self.vy
        if self.kind in ("hail", "dark"):
            self.vy += 0.15
            if self.y >= GROUND - 4:
                self.dead = True
                m.shake = 6
                m.audio.play("hit_h", 0.6)
                for k in range(12):
                    m.particles.append([self.x, GROUND - 2, random.uniform(-2, 2), random.uniform(-3, -0.5), 30, self.color, 2])
        if self.x < -40 or self.x > LOW_W + 40:
            self.dead = True
        if random.random() < 0.6:
            m.particles.append([self.x - self.vx * 2, self.y + random.uniform(-3, 3), -self.vx * 0.2, random.uniform(-0.4, 0.4),
                                12, self.color, 2 if not self.big else 3])
        tgt = self.owner.opp
        if not self.dead and self.rect().colliderect(tgt.hurtbox()):
            flags = {"knock": True} if (self.kind == "beam" or self.last) else {}
            res = tgt.receive(self.owner, self.dmg, 22, 18, 3.0, "overhead" if self.vy else "mid", flags, src="proj",
                              chip=0.25 if self.big else 0.15, w="special")
            if res != "miss":
                self.dead = True

    def draw(self, surf, t):
        x, y = int(self.x), int(self.y)
        c = self.color
        if self.kind == "beam":
            L = 40
            pygame.draw.rect(surf, shade(c, 0.6), (x - L, y - 11, L * 2, 22))
            pygame.draw.rect(surf, c, (x - L, y - 7, L * 2, 14))
            pygame.draw.rect(surf, (255, 255, 255), (x - L, y - 3, L * 2, 6))
            for k in range(6):
                zx = x - L + k * 14
                pygame.draw.line(surf, (255, 255, 255), (zx, y - 12 + (t + k) % 5), (zx + 7, y + 11 - (t * 2 + k) % 6), 1)
        elif self.kind in ("hail", "dark"):
            pygame.draw.circle(surf, shade(c, 0.6), (x, y), self.r + 1)
            pygame.draw.circle(surf, c, (x, y), self.r)
            pygame.draw.circle(surf, (255, 255, 255), (x - 3, y - 3), 3)
            pygame.draw.line(surf, c, (x, y - self.r), (x, y - self.r - 14), 3)
        else:
            pygame.draw.circle(surf, shade(c, 0.5), (x, y), self.r + 2)
            pygame.draw.circle(surf, c, (x, y), self.r)
            pygame.draw.circle(surf, (255, 255, 230), (x + (2 if self.vx > 0 else -2), y - 1), 3)


class Trap:
    def __init__(self, owner, x):
        self.owner, self.x, self.life, self.t = owner, x, 420, 0

    def update(self, m):
        self.t += 1
        self.life -= 1
        o = self.owner.opp
        if self.t > 10 and o.grounded and abs(o.x - self.x) < 13 and o.can_be_hit() and o.state != "frozen":
            o.receive(self.owner, 40, 0, 0, 0, "unblockable", {}, src="special")
            if not o.ko:
                o.set_state("frozen", 70)
                o.vx = 0
            m.audio.play("freeze")
            self.life = 0

    def draw(self, surf, t):
        c = self.owner.F["colors"]["fx"]
        pygame.draw.ellipse(surf, shade(c, 0.7), (self.x - 16, GROUND - 3, 32, 6))
        pygame.draw.ellipse(surf, c, (self.x - 13, GROUND - 2, 26, 4))
        if (t // 6) % 3 == 0:
            pygame.draw.circle(surf, (255, 255, 255), (int(self.x + math.sin(t) * 9), GROUND - 2), 1)


class Helper:
    """Summoned spirit twin: a smaller copy that runs in and throws punches."""

    def __init__(self, owner):
        self.owner = owner
        self.x = owner.x - owner.facing * 20
        self.y = GROUND
        self.life = 340
        self.cool = 30
        self.anim = 0
        self.attack_t = 0
        self.facing = owner.facing

    def update(self, m):
        self.life -= 1
        self.anim += 1
        o = self.owner.opp
        self.facing = 1 if o.x > self.x else -1
        d = abs(o.x - self.x)
        self.cool -= 1
        if self.attack_t:
            self.attack_t -= 1
        elif d > 20:
            self.x += 1.7 * self.facing
        elif self.cool <= 0:
            self.attack_t = 12
            self.cool = 50
            if o.can_be_hit():
                o.receive(self.owner, 24, 12, 8, 1.2, "mid", {}, src="special", chip=0.1)
        self.x = clamp(self.x, WALL_L, WALL_R)

    def draw(self, surf):
        F = self.owner.F
        pose = POSES["hp"] if self.attack_t > 6 else mix_pose(POSES["walk_a"], POSES["walk_b"], 0.5 + 0.5 * math.sin(self.anim * 0.25))
        draw_fighter(surf, F, pose, self.x, self.y, self.facing, F["build"] * 0.72, ghost=F["colors"]["fx"])


# ---------------------------------------------------------------------------
# ARENAS  -- add a subclass and put it in ARENAS to add a stage
# ---------------------------------------------------------------------------
class Prop:
    """Something in the arena you can kick into your opponent."""

    def __init__(self, kind, x):
        self.kind, self.home = kind, x
        self.reset()

    def reset(self):
        self.x, self.y = float(self.home), float(GROUND)
        self.vx = self.vy = 0.0
        self.state = "idle"
        self.owner = None
        self.respawn = 0
        self.spin = 0

    def rect(self):
        return pygame.Rect(self.x - 8, self.y - 16, 16, 16)

    def launch(self, f, m):
        if self.state != "idle":
            return
        self.state, self.owner = "fly", f
        self.vx, self.vy = 6.0 * f.facing, -2.0
        m.audio.play("hit_h", 0.5)
        m.popup("KICKED!", self.x, self.y - 26, (255, 230, 150), small=True)

    def update(self, m):
        if self.state == "gone":
            self.respawn -= 1
            if self.respawn <= 0:
                self.reset()
                m.smoke(self.x, self.y - 8, (220, 220, 220))
            return
        if self.state == "fly":
            self.spin += 0.4
            self.x += self.vx
            self.vy += 0.15
            self.y = min(GROUND, self.y + self.vy)
            tgt = self.owner.opp
            if self.rect().colliderect(tgt.hurtbox()) and tgt.can_be_hit():
                tgt.receive(self.owner, 70, 0, 14, 3, "mid", {"knock": True}, src="special", chip=0.1, w="special")
                self.smash(m)
            elif self.x < WALL_L - 4 or self.x > WALL_R + 4:
                self.smash(m)

    def smash(self, m):
        m.audio.play("boom", 0.4)
        for k in range(14):
            m.particles.append([self.x, self.y - 8, random.uniform(-2.5, 2.5), random.uniform(-3, -0.5), 35, self.color(), 2])
        self.state, self.respawn = "gone", 600

    def color(self):
        return {"crate": (160, 110, 60), "urn": (180, 80, 50), "barrel": (110, 70, 40), "ice": (180, 230, 255)}[self.kind]

    def draw(self, surf):
        if self.state == "gone":
            return
        r = self.rect()
        c = self.color()
        if self.kind == "crate":
            pygame.draw.rect(surf, c, r)
            pygame.draw.rect(surf, shade(c, 0.6), r, 1)
            pygame.draw.line(surf, shade(c, 0.6), r.topleft, r.bottomright, 1)
            pygame.draw.line(surf, shade(c, 0.6), r.topright, r.bottomleft, 1)
        elif self.kind == "urn":
            pygame.draw.ellipse(surf, c, r.inflate(2, 0))
            pygame.draw.rect(surf, c, (r.x + 4, r.y - 3, 8, 5))
            pygame.draw.line(surf, (240, 200, 90), (r.x + 1, r.centery), (r.right - 1, r.centery), 2)
        elif self.kind == "barrel":
            pygame.draw.rect(surf, c, r, border_radius=3)
            for yy in (r.y + 3, r.bottom - 4):
                pygame.draw.line(surf, (60, 60, 65), (r.x, yy), (r.right - 1, yy), 2)
            pygame.draw.circle(surf, (255, 140, 40), (r.centerx, r.y + 1), 3)
        else:
            pygame.draw.rect(surf, c, r)
            pygame.draw.rect(surf, (240, 250, 255), r, 1)
            pygame.draw.line(surf, (255, 255, 255), (r.x + 3, r.y + 3), (r.x + 7, r.y + 3), 1)


class Arena:
    name = "ARENA"
    prop = "crate"
    floor = (60, 60, 70)

    def __init__(self):
        self.bg = pygame.Surface((LOW_W, LOW_H))
        self.rng = random.Random(self.name)
        self.paint(self.bg)

    def sky(self, s, top, bottom, h=GROUND):
        for y in range(h):
            s.fill(mix(top, bottom, y / h), (0, y, LOW_W, 1))

    def paint(self, s):
        pass

    def dynamic(self, s, t):
        pass


class NeonRooftop(Arena):
    name = "NEON ROOFTOP"
    prop = "crate"

    def paint(self, s):
        r = self.rng
        self.sky(s, (14, 8, 36), (70, 30, 90))
        for _ in range(60):
            s.set_at((r.randrange(LOW_W), r.randrange(90)), (200, 200, 255))
        pygame.draw.circle(s, (240, 230, 200), (260, 30), 12)
        pygame.draw.circle(s, (210, 200, 180), (256, 27), 3)
        for layer, (col, base) in enumerate([((40, 25, 70), 110), ((25, 15, 45), 125)]):
            x = -10
            while x < LOW_W:
                w = r.randint(18, 40)
                h = r.randint(30, 75) - layer * 15
                pygame.draw.rect(s, col, (x, base - h, w, h + 40))
                for wy in range(base - h + 4, base + 30, 6):
                    for wx in range(x + 3, x + w - 3, 5):
                        if r.random() < 0.35:
                            s.set_at((wx, wy), (255, 220, 120) if r.random() < 0.7 else (120, 220, 255))
                x += w + r.randint(1, 6)
        pygame.draw.rect(s, (45, 45, 55), (0, GROUND, LOW_W, LOW_H - GROUND))
        for x in range(0, LOW_W, 16):
            pygame.draw.line(s, (60, 60, 72), (x, GROUND), (x - 8, LOW_H), 1)
        pygame.draw.line(s, (90, 90, 110), (0, GROUND), (LOW_W, GROUND), 2)
        for x in (30, 200):
            pygame.draw.rect(s, (70, 72, 85), (x, GROUND - 22, 30, 22))
            pygame.draw.rect(s, (50, 52, 60), (x + 3, GROUND - 19, 24, 10))
        pygame.draw.rect(s, (60, 60, 70), (0, GROUND - 6, LOW_W, 2))

    def dynamic(self, s, t):
        on = (t // 7) % 23 != 0
        col = (255, 60, 180) if on else (110, 40, 90)
        pygame.draw.rect(s, (30, 15, 40), (128, 38, 64, 22))
        pygame.draw.rect(s, col, (128, 38, 64, 22), 1)
        text(s, "ATHS", 160, 46, col, 1, None, center=True)


class TempleCourtyard(Arena):
    name = "TEMPLE COURTYARD"
    prop = "urn"

    def paint(self, s):
        r = self.rng
        self.sky(s, (255, 150, 90), (255, 210, 150))
        pygame.draw.circle(s, (255, 240, 200), (80, 70), 22)
        for i, col in enumerate([(200, 120, 120), (160, 90, 100)]):
            pts = [(0, 120)]
            for x in range(0, LOW_W + 20, 20):
                pts.append((x, 90 + i * 15 + r.randint(-15, 10)))
            pts += [(LOW_W, 140), (0, 140)]
            pygame.draw.polygon(s, col, pts)
        px = 220
        for k in range(4):
            w = 60 - k * 12
            y = 130 - k * 18
            pygame.draw.rect(s, (90, 40, 40), (px - w // 2 + 6, y - 14, w - 12, 14))
            pygame.draw.polygon(s, (60, 25, 30), [(px - w // 2 - 6, y - 12), (px + w // 2 + 6, y - 12), (px + w // 2 - 4, y - 18), (px - w // 2 + 4, y - 18)])
        pygame.draw.rect(s, (150, 130, 120), (0, GROUND, LOW_W, LOW_H - GROUND))
        for x in range(0, LOW_W, 20):
            for y in range(GROUND, LOW_H, 7):
                pygame.draw.rect(s, (130, 112, 104), (x + (y // 7 % 2) * 10, y, 20, 7), 1)
        pygame.draw.rect(s, (120, 60, 40), (12, 70, 6, 90))
        for k in range(30):
            pygame.draw.circle(s, (250, 170, 200), (15 + r.randint(-26, 26), 70 + r.randint(-18, 14)), r.randint(3, 6))

    def dynamic(self, s, t):
        for i, lx in enumerate((60, 260)):
            sw = math.sin(t * 0.04 + i) * 3
            pygame.draw.line(s, (60, 30, 30), (lx, 98), (lx + sw, 110), 1)
            fl = 1 + (t // 5 + i) % 2
            pygame.draw.rect(s, (230, 60, 40), (lx + sw - 4, 110, 8, 10))
            pygame.draw.rect(s, (255, 230, 120), (lx + sw - 2, 112, 4, 4 + fl))
        for k in range(8):
            x = (k * 47 + t * 0.6) % (LOW_W + 20) - 10
            y = (k * 31 + t * 0.4 + math.sin(t * 0.05 + k) * 5) % 100 + 60
            s.set_at((int(x), int(y)), (255, 190, 220))


class LavaForge(Arena):
    name = "LAVA FORGE"
    prop = "barrel"

    def paint(self, s):
        r = self.rng
        self.sky(s, (30, 8, 6), (90, 25, 10))
        for x in range(0, LOW_W, 6):
            h = r.randint(10, 40)
            pygame.draw.rect(s, (45, 18, 14), (x, 0, 6, h))
        for side in (0, 1):
            pts = [(0 if side == 0 else LOW_W, 0)]
            for y in range(0, GROUND + 1, 16):
                pts.append(((r.randint(20, 50)) if side == 0 else LOW_W - r.randint(20, 50), y))
            pts.append((0 if side == 0 else LOW_W, GROUND))
            pygame.draw.polygon(s, (35, 14, 12), pts)
        pygame.draw.rect(s, (40, 22, 18), (0, GROUND, LOW_W, LOW_H - GROUND))
        for _ in range(18):
            x, y = r.randint(0, LOW_W), r.randint(GROUND + 2, LOW_H - 2)
            pygame.draw.line(s, (255, 100, 20), (x, y), (x + r.randint(-14, 14), y + r.randint(-3, 3)), 1)
        pygame.draw.rect(s, (70, 40, 30), (130, 110, 60, 50))
        pygame.draw.rect(s, (255, 120, 30), (140, 120, 40, 18))

    def dynamic(self, s, t):
        for i, lx in enumerate((70, 250)):
            for y in range(0, GROUND, 3):
                c = (255, 120 + int(60 * math.sin((y - t * 2 + i * 7) * 0.3)), 20)
                pygame.draw.rect(s, c, (lx, y, 7, 3))
        for k in range(10):
            x = (k * 37 + math.sin(t * 0.03 + k) * 10) % LOW_W
            y = GROUND - (t * 0.7 + k * 23) % GROUND
            s.set_at((int(x), int(y)), (255, 180, 60))


class FrozenHarbor(Arena):
    name = "FROZEN HARBOR"
    prop = "ice"

    def paint(self, s):
        r = self.rng
        self.sky(s, (150, 190, 230), (225, 240, 250))
        pygame.draw.rect(s, (90, 130, 170), (0, 120, LOW_W, 40))
        pygame.draw.polygon(s, (60, 70, 90), [(180, 120), (290, 120), (280, 100), (190, 100)])
        pygame.draw.rect(s, (60, 70, 90), (215, 78, 8, 22))
        pygame.draw.rect(s, (60, 70, 90), (245, 84, 8, 16))
        for k in range(5):
            x = r.randint(0, 160)
            pygame.draw.polygon(s, (220, 240, 255), [(x, 122), (x + 12, 105 + r.randint(-6, 6)), (x + 26, 122)])
        pygame.draw.rect(s, (200, 225, 245), (0, GROUND, LOW_W, LOW_H - GROUND))
        for _ in range(30):
            x, y = r.randint(0, LOW_W), r.randint(GROUND + 2, LOW_H - 1)
            pygame.draw.line(s, (240, 250, 255), (x, y), (x + r.randint(4, 14), y), 1)
        pygame.draw.line(s, (160, 200, 230), (0, GROUND), (LOW_W, GROUND), 2)

    def dynamic(self, s, t):
        for k in range(40):
            x = (k * 53 + t * 0.3 + math.sin(t * 0.02 + k) * 8) % LOW_W
            y = (k * 29 + t * (0.5 + (k % 3) * 0.2)) % LOW_H
            s.set_at((int(x), int(y)), (255, 255, 255))


ARENAS = [NeonRooftop, TempleCourtyard, LavaForge, FrozenHarbor]


# ---------------------------------------------------------------------------
# CONTROLLERS
# ---------------------------------------------------------------------------
class KeyboardController:
    def __init__(self, side, scheme, game):
        self.side, self.scheme, self.game = side, scheme, game
        self.k = KEYMAP[side]

    def get(self, me, m):
        it = Intent()
        held, pressed, k = self.game.held, self.game.pressed, self.k
        it.left, it.right, it.up, it.down = held[k["left"]], held[k["right"]], held[k["up"]], held[k["down"]]
        it.block = held[k["block"]]
        if self.scheme == "SIMPLE":
            if k["lp"] in pressed:
                it.press.add("punch")
            if k["lk"] in pressed:
                it.press.add("kick")
        else:
            for tok in ("lp", "hp", "lk", "hk", "throw", "dodge"):
                if k[tok] in pressed:
                    it.press.add(tok)
        if k["special"] in pressed:
            it.press.add("special")
        if k["ult"] in pressed:
            it.press.add("ult")
        return it


class AIController:
    LEVELS = {
        "EASY": dict(think=22, react=30, block=0.12, read=0.1, combo=0.1, special=0.25, ult=0.3, antiair=0.05, throw=0.1, mistake=0.3, jumpin=0.05, dodge=0.0),
        "NORMAL": dict(think=14, react=18, block=0.38, read=0.3, combo=0.45, special=0.45, ult=0.6, antiair=0.3, throw=0.3, mistake=0.12, jumpin=0.08, dodge=0.1),
        "HARD": dict(think=8, react=11, block=0.62, read=0.6, combo=0.75, special=0.6, ult=0.85, antiair=0.55, throw=0.5, mistake=0.05, jumpin=0.08, dodge=0.25),
        "EXPERT": dict(think=5, react=6, block=0.84, read=0.85, combo=0.95, special=0.75, ult=0.95, antiair=0.8, throw=0.7, mistake=0.0, jumpin=0.06, dodge=0.4),
    }

    def __init__(self, level="NORMAL"):
        self.level = level
        self.p = self.LEVELS[level]
        self.t = 0
        self.next_think = 30
        self.walk = 0
        self.walk_until = 0
        self.down_until = 0
        self.block_from = self.block_until = 0
        self.block_low = False
        self.queue = []          # (frame, tokens, down)
        self.seen = set()
        self.combo_tried = None

    def schedule(self, delay, tokens, down=False):
        self.queue.append((self.t + delay, set(tokens), down))

    def get(self, me, m):
        it = Intent()
        self.t += 1
        P, o, t = self.p, me.opp, self.t
        dist = abs(o.x - me.x)
        fwd, back = ("right", "left") if me.facing > 0 else ("left", "right")
        rnd = random.random
        # --- perceive threats (with reaction delay) ---
        key = (o.state, o.mname if o.state == "attack" else o.sp, o.t // 4 if o.state != "attack" else o.move_t // 50)
        if o.state == "attack" and o.move_t == 1 and dist < 75:
            if rnd() < P["block"]:
                dur = o.su + o.move["ac"] + 6
                self.block_from, self.block_until = t + P["react"] // 2, t + P["react"] // 2 + dur
                self.block_low = o.move["lvl"] == "low" and rnd() < P["read"] + 0.15
                if o.move["lvl"] == "overhead":
                    self.block_low = False
            elif rnd() < P["dodge"] and me.dodge_cd == 0:
                self.schedule(P["react"] // 2, ["dodge"])
        for pr in m.projectiles:
            if pr.owner is o and id(pr) not in self.seen and (pr.vy or (pr.x - me.x) * pr.vx < 0) and abs(pr.x - me.x) < 120:
                self.seen.add(id(pr))
                r = rnd()
                if r < P["block"]:
                    self.block_from, self.block_until = t + P["react"], t + P["react"] + 40
                    self.block_low = False
                elif r < P["block"] + P["dodge"] * 0.5 and not pr.vy:
                    self.schedule(P["react"], ["jump"])
        if not o.grounded and o.state in ("jump", "attack") and o.vy > -1 and dist < 50 and rnd() < P["antiair"] * 0.15 and me.state in CONTROLLABLE:
            self.schedule(max(1, P["react"] // 3), ["hp"], down=True)
        # --- scheduled actions ---
        fire = [q for q in self.queue if q[0] <= t]
        self.queue = [q for q in self.queue if q[0] > t]
        for _, toks, dn in fire:
            if "jump" in toks:
                it.up = True
            it.press |= {x for x in toks if x != "jump"}
            if dn:
                it.down = True
                self.down_until = t + 3
        # --- blocking ---
        if self.block_from <= t < self.block_until and me.state in CONTROLLABLE + ("blockstun",):
            setattr(it, back, True)
            it.down = it.down or self.block_low
            return it
        # --- combos: keep pressing when an attack connects ---
        if me.state == "attack" and me.connected and self.combo_tried is not me.move:
            self.combo_tried = me.move
            if rnd() < P["combo"]:
                if me.energy >= SPECIAL_COST and rnd() < P["special"] * 0.6 and me.F["special"]["type"] in ("rush", "launcher", "teleport", "projectile"):
                    self.schedule(2, ["special"])
                elif me.energy >= ULT_COST and rnd() < P["ult"]:
                    self.schedule(2, ["ult"])
                else:
                    nxt = {"lp": random.choice(["lp", "hp", "lk"]), "lp2": random.choice(["hp", "hk"]), "lk": "hk",
                           "low_jab": "low_kick", "low_kick": "sweep"}.get(me.mname)
                    if nxt == "lp":
                        nxt = "lp"
                    if nxt:
                        crouch = nxt in ("low_kick", "sweep")
                        self.schedule(3, ["lk" if nxt == "low_kick" else ("hk" if nxt == "sweep" else nxt)], down=crouch)
        # --- thinking ---
        if t >= self.next_think and me.state in CONTROLLABLE:
            self.next_think = t + P["think"] + random.randint(0, P["think"])
            self.decide(me, o, m, dist)
        if t < self.walk_until:
            setattr(it, fwd if self.walk > 0 else back, True)
        if t < self.down_until:
            it.down = True
        return it

    def decide(self, me, o, m, dist):
        P = self.p
        rnd = random.random
        t = self.t
        sp = me.F["special"]["type"]
        ult = me.F["ultimate"]["type"]
        if rnd() < P["mistake"]:
            choice = random.choice(["walk_f", "walk_b", "jump", "lp", "hk", "idle", "crouch"])
            if choice == "walk_f":
                self.walk, self.walk_until = 1, t + 20
            elif choice == "walk_b":
                self.walk, self.walk_until = -1, t + 20
            elif choice == "jump":
                self.schedule(0, ["jump"])
            elif choice == "crouch":
                self.down_until = t + 20
            elif choice in ("lp", "hk"):
                self.schedule(0, [choice])
            return
        if me.energy >= ULT_COST and rnd() < P["ult"]:
            good = {"beatdown": dist < 110, "earthquake": o.grounded, "beam": True, "skydrop": True, "rage": dist < 120,
                    "summon": True}.get(ult, True)
            if good and o.state not in ("knockdown", "getup"):
                self.schedule(0, ["ult"])
                return
        if me.energy >= SPECIAL_COST and rnd() < P["special"] * 0.5:
            good = {"projectile": dist > 70, "trap": 40 < dist < 120, "powerup": True, "teleport": dist > 50,
                    "rush": 40 < dist < 140, "launcher": dist < 36, "counter": dist < 50 and o.state == "attack",
                    "grab": dist < 40}.get(sp, False)
            if good:
                self.schedule(0, ["special"])
                return
        if dist > 44:
            if rnd() < P["jumpin"] and dist < 120:
                self.walk, self.walk_until = 1, t + 30
                self.schedule(0, ["jump"])
            else:
                self.walk, self.walk_until = 1, t + P["think"] + 6
            return
        if o.state == "counter" and dist < 50:
            if rnd() < P["read"]:
                self.schedule(0, ["throw"] if dist < 30 else ["jump"])
                if dist >= 30:
                    self.walk, self.walk_until = -1, t + 15
                return
        if dist < 36:
            if o.blocked_recent and rnd() < P["throw"]:
                self.schedule(0, ["throw"])
                return
            if self.level == "EASY" and rnd() < 0.25:
                self.walk, self.walk_until = -1, t + 25
                return
            r = rnd()
            if r < 0.28:
                self.schedule(0, ["lp"])
            elif r < 0.48:
                self.schedule(0, ["lk"])
            elif r < 0.62:
                self.schedule(0, ["hp"])
            elif r < 0.74:
                self.schedule(0, ["hk"])
            elif r < 0.86:
                self.schedule(0, ["hk"], down=True)
            elif r < 0.93:
                self.schedule(0, ["lp"], down=True)
            else:
                self.walk, self.walk_until = -1, t + 12
            return
        if rnd() < 0.5:
            self.schedule(0, ["hk"])
        else:
            self.walk, self.walk_until = 1, t + 8


# ---------------------------------------------------------------------------
# MATCH  (rounds, timer, announcer, effects, HUD)
# ---------------------------------------------------------------------------
class Match:
    def __init__(self, game, F1, F2, c1, c2, arena_cls=None, rounds_to_win=2, p1_hp=None, labels=("P1", "P2")):
        self.game, self.audio = game, game.audio
        self.p1, self.p2 = Fighter(F1, 1, self), Fighter(F2, 2, self)
        self.p1.opp, self.p2.opp = self.p2, self.p1
        self.c1, self.c2 = c1, c2
        self.arena = (arena_cls or random.choice(ARENAS))()
        self.rounds_to_win = rounds_to_win
        self.labels = labels
        self.round = 1
        self.t = 0
        self.done = False
        self.winner = None
        self.carry_hp = p1_hp
        self.prop = Prop(self.arena.prop, 34 if random.random() < 0.5 else LOW_W - 34)
        self.start_round(first=True)

    def start_round(self, first=False):
        self.p1.reset_round(90)
        self.p2.reset_round(230)
        if first and self.carry_hp is not None:
            self.p1.hp = self.p1.hp_trail = min(self.p1.max_hp, self.carry_hp)
        self.projectiles, self.traps, self.helpers = [], [], []
        self.particles, self.sparks, self.rings, self.popups = [], [], [], []
        self.combo_show = {1: [0, 0], 2: [0, 0]}
        self.freeze, self.ult_owner, self.hitstop, self.shake = 0, None, 0, 0
        self.clock = ROUND_TIME * 60
        self.banner = None
        self.prop.reset()
        if first:
            self.phase, self.phase_t = "intro", 0
            for f in (self.p1, self.p2):
                f.y = -40
                f.state = "jump"
                f.air_used = True
        else:
            self.phase, self.phase_t = "call", 0

    # ----- effects API used by fighters -----
    def spark(self, x, y, color, big=False):
        self.sparks.append([x, y, color, 10 if big else 7, big])
        for k in range(8 if big else 4):
            self.particles.append([x, y, random.uniform(-2.5, 2.5), random.uniform(-2.5, 1), random.randint(8, 16), color, 1])

    def smoke(self, x, y, color):
        for k in range(16):
            self.particles.append([x + random.uniform(-6, 6), y + random.uniform(-14, 14), random.uniform(-1, 1), random.uniform(-1, 0.3),
                                   random.randint(15, 30), mix(color, (120, 120, 130), 0.4), 3])

    def dust(self, x, y):
        for k in range(6):
            self.particles.append([x + random.uniform(-8, 8), y - 1, random.uniform(-1, 1), random.uniform(-0.8, -0.2), 18, (200, 190, 170), 2])

    def ring(self, x, y, color):
        self.rings.append([x, y, 4, color, 18])

    def popup(self, txt, x, y, color, small=False):
        self.popups.append([txt, x, y, color, 50, small])

    def combo_text(self, att):
        self.combo_show[att.side] = [att.combo, 80]

    def ult_freeze(self, f):
        self.freeze, self.ult_owner = 55, f

    def banner_set(self, txt, color=(255, 220, 60), frames=60):
        self.banner = [txt, frames, frames, color]

    # ----- update -----
    def winner_of_round(self):
        a, b = self.p1, self.p2
        if a.ko and b.ko:
            return None
        if b.ko:
            return a
        if a.ko:
            return b
        ra, rb = a.hp / a.max_hp, b.hp / b.max_hp
        if abs(ra - rb) < 1e-6:
            return None
        return a if ra > rb else b

    def update(self):
        self.t += 1
        self.phase_t += 1
        if self.banner:
            self.banner[1] -= 1
            if self.banner[1] <= 0:
                self.banner = None
        e = Intent()
        ph = self.phase
        if ph == "intro":
            self.tick_fighters(e, e)
            if self.phase_t == 20:
                self.audio.play("land")
            if self.phase_t > 80:
                self.phase, self.phase_t = "call", 0
        elif ph == "call":
            self.tick_fighters(e, e)
            if self.phase_t == 1:
                final = self.p1.wins == self.rounds_to_win - 1 and self.p2.wins == self.rounds_to_win - 1
                if final:
                    self.banner_set("FINAL ROUND", (255, 80, 60), 70)
                    self.audio.announce("final_round", "gong")
                else:
                    self.banner_set("ROUND %d" % self.round, (255, 220, 60), 70)
                    self.audio.announce("round%d" % min(self.round, 3), "gong")
            if self.phase_t == 75:
                self.banner_set("FIGHT!", (255, 60, 40), 45)
                self.audio.announce("fight", "clang")
            if self.phase_t >= 90:
                self.phase, self.phase_t = "fight", 0
        elif ph == "fight":
            if self.freeze > 0:
                self.freeze -= 1
                self.tick_effects()
                return
            if self.hitstop > 0:
                self.hitstop -= 1
                self.tick_effects()
                return
            i1, i2 = self.c1.get(self.p1, self), self.c2.get(self.p2, self)
            self.tick_fighters(i1, i2)
            self.clock -= 1
            if self.p1.ko or self.p2.ko:
                self.phase, self.phase_t = "ko", 0
                self.banner_set("K.O.!", (255, 40, 40), 90)
                self.audio.announce("ko", "ko")
                self.shake = 16
            elif self.clock <= 0:
                self.phase, self.phase_t = "timeup", 0
                self.banner_set("TIME!", (255, 220, 60), 70)
                self.audio.announce("time", "gong")
        elif ph == "ko":
            if self.phase_t % 2 == 0 or self.phase_t > 60:
                self.tick_fighters(e, e)
            else:
                self.tick_effects()
            if self.phase_t > 110:
                self.end_round()
        elif ph == "timeup":
            self.tick_fighters(e, e)
            if self.phase_t > 75:
                self.end_round()
        elif ph == "roundend":
            self.tick_fighters(e, e)
            if self.phase_t == 50 and self.round_winner and self.round_winner.hp >= self.round_winner.max_hp - 0.5:
                self.banner_set("PERFECT!", (120, 255, 200), 60)
                self.audio.announce("perfect", "confirm")
            if self.phase_t > 150:
                if self.p1.wins >= self.rounds_to_win or self.p2.wins >= self.rounds_to_win:
                    self.phase, self.phase_t = "matchend", 0
                    self.winner = self.p1 if self.p1.wins >= self.rounds_to_win else self.p2
                    self.banner_set(self.winner.F["name"] + " WINS", self.winner.F["colors"]["fx"], 140)
                    self.audio.announce("victory", "gong")
                else:
                    self.round += 1
                    self.start_round()
        elif ph == "matchend":
            self.tick_fighters(e, e)
            if self.phase_t > 150:
                self.done = True

    def end_round(self):
        w = self.winner_of_round()
        self.round_winner = w
        if w:
            w.wins += 1
            if not w.ko:
                w.state = "victory"
            self.banner_set(w.F["name"] + " WINS", w.F["colors"]["fx"], 90)
        else:
            self.banner_set("DRAW", (220, 220, 220), 90)
        self.phase, self.phase_t = "roundend", 0

    def tick_fighters(self, i1, i2):
        a, b = self.p1, self.p2
        if self.phase != "fight":
            for f in (a, b):
                if f.state in CONTROLLABLE + ("blockstun", "hitstun", "attack"):
                    f.state = "victory" if (self.phase in ("roundend", "matchend") and getattr(self, "round_winner", None) is f) else "idle"
                    f.vx = 0
        a.update(i1)
        b.update(i2)
        for f in (a, b):
            if f.state in CONTROLLABLE and f.grounded:
                f.facing = 1 if f.opp.x > f.x else -1
        # melee hits
        for f in (a, b):
            mv = f.move
            if f.state == "attack" and mv and f.su <= f.move_t < f.su + mv["ac"] and not f.hit_done:
                box = f.hitbox(mv)
                if mv.get("kick") or mv["w"] == "heavy":
                    if self.prop.state == "idle" and box.colliderect(self.prop.rect()):
                        self.prop.launch(f, self)
                if box.colliderect(f.opp.hurtbox()):
                    flags = {k: True for k in ("launch", "knock", "wall") if mv.get(k)}
                    res = f.opp.receive(f, mv["dmg"], mv["hs"], mv["bs"], mv["kb"], mv["lvl"], flags,
                                        src="special" if mv["w"] == "special" else "melee", chip=mv.get("chip", 0), w=mv["w"])
                    if res in ("hit", "blocked", "ko"):
                        f.hit_done = True
                        f.connected = True
                    elif res == "countered":
                        f.hit_done = True
        # body push
        if a.grounded and b.grounded and not (a.hide or b.hide) and "thrown_hold" not in (a.state, b.state) and "locked" not in (a.state, b.state):
            dx = b.x - a.x
            minw = 15 * (a.s + b.s) / 2
            if abs(dx) < minw:
                push = (minw - abs(dx)) / 2
                sgn = 1 if dx >= 0 else -1
                a.x -= push * sgn
                b.x += push * sgn
                for f in (a, b):
                    f.x = clamp(f.x, WALL_L, WALL_R)
        for p in self.projectiles:
            p.update(self)
        # projectiles cancel each other
        for p in self.projectiles:
            for q in self.projectiles:
                if p is not q and p.owner is not q.owner and not p.dead and not q.dead and p.rect().colliderect(q.rect()):
                    if p.big and not q.big:
                        q.dead = True
                    elif q.big and not p.big:
                        p.dead = True
                    else:
                        p.dead = q.dead = True
                    self.spark((p.x + q.x) / 2, p.y, (255, 255, 255), True)
        self.projectiles = [p for p in self.projectiles if not p.dead]
        for tr in self.traps:
            tr.update(self)
        self.traps = [tr for tr in self.traps if tr.life > 0]
        for h in self.helpers:
            h.update(self)
        self.helpers = [h for h in self.helpers if h.life > 0]
        self.prop.update(self)
        self.tick_effects()

    def tick_effects(self):
        self.shake = max(0, self.shake - 1)
        for p in self.particles:
            p[0] += p[2]
            p[1] += p[3]
            p[3] += 0.12
            p[4] -= 1
        self.particles = [p for p in self.particles if p[4] > 0][-400:]
        for s in self.sparks:
            s[3] -= 1
        self.sparks = [s for s in self.sparks if s[3] > 0]
        for r in self.rings:
            r[2] += 2
            r[4] -= 1
        self.rings = [r for r in self.rings if r[4] > 0]
        for p in self.popups:
            p[2] -= 0.5
            p[4] -= 1
        self.popups = [p for p in self.popups if p[4] > 0]
        for side in (1, 2):
            if self.combo_show[side][1] > 0:
                self.combo_show[side][1] -= 1

    # ----- draw -----
    def draw(self, surf):
        ox = random.randint(-self.shake, self.shake) // 2 if self.shake else 0
        oy = random.randint(-self.shake, self.shake) // 3 if self.shake else 0
        world = self.game.world
        world.blit(self.arena.bg, (0, 0))
        self.arena.dynamic(world, self.t)
        for tr in self.traps:
            tr.draw(world, self.t)
        self.prop.draw(world)
        for f in (self.p1, self.p2):   # shadows
            w = int(26 * f.s * (1 - min(0.6, (GROUND - f.y) / 120)))
            pygame.draw.ellipse(world, (0, 0, 0), (f.x - w // 2, GROUND - 2, w, 4))
        for h in self.helpers:
            h.draw(world)
        order = sorted((self.p1, self.p2), key=lambda f: f.state in ("attack", "ult", "throw", "special"))
        for f in order:
            f.draw(world)
        for p in self.projectiles:
            p.draw(world, self.t)
        for p in self.particles:
            world.fill(p[5], (int(p[0]), int(p[1]), p[6], p[6]))
        for x, y, c, life, big in self.sparks:
            r = (12 if big else 7) * (1 - life / 12) + 3
            for k in range(6):
                a = k * math.pi / 3 + life
                pygame.draw.line(world, c, (x, y), (x + math.cos(a) * r, y + math.sin(a) * r), 1)
            pygame.draw.circle(world, (255, 255, 255), (int(x), int(y)), 2 if big else 1)
        for x, y, r, c, life in self.rings:
            pygame.draw.circle(world, c, (int(x), int(y)), int(r), 1)
        for txt, x, y, c, life, small in self.popups:
            text(world, txt, x, y, c, 1, center=True)
        if self.freeze > 0 and self.ult_owner:
            f = self.ult_owner
            dark = pygame.Surface((LOW_W, LOW_H), pygame.SRCALPHA)
            dark.fill((0, 0, 0, 150))
            world.blit(dark, (0, 0))
            f.draw(world)
            k = 1 - self.freeze / 55
            bx = int(-LOW_W + LOW_W * min(1, k * 7))
            pygame.draw.rect(world, shade(f.F["colors"]["fx"], 0.5), (bx, 64, LOW_W, 32))
            pygame.draw.rect(world, f.F["colors"]["fx"], (bx, 66, LOW_W, 28), 1)
            text(world, f.F["ultimate"]["name"], bx + LOW_W // 2, 70, (255, 255, 255), 2, center=True)
            text(world, "ULTIMATE", bx + LOW_W // 2, 86, f.F["colors"]["fx"], 1, center=True)
        self.draw_hud(world)
        if self.banner:
            txt, life, total, c = self.banner
            k = min(1, (total - life) / 8)
            sc = 4 if len(txt) <= 10 else 3
            y = LOW_H // 2 - 20
            if k < 1:
                sc = max(1, int(sc * (2 - k)))
            text(world, txt, LOW_W // 2, y, c, sc, shadow=(0, 0, 0), center=True)
        surf.blit(world, (ox, oy))

    def draw_hud(self, s):
        for f, left in ((self.p1, True), (self.p2, False)):
            bw = 130
            x = 10 if left else LOW_W - 10 - bw
            pygame.draw.rect(s, (20, 10, 10), (x - 1, 7, bw + 2, 10))
            pygame.draw.rect(s, (120, 20, 20), (x, 8, bw, 8))
            tw = int(bw * f.hp_trail / f.max_hp)
            hw = int(bw * f.hp / f.max_hp)
            ratio = f.hp / f.max_hp
            col = (90, 220, 90) if ratio > 0.5 else ((240, 200, 50) if ratio > 0.25 else (240, 70, 50))
            if left:
                pygame.draw.rect(s, (255, 240, 200), (x + bw - tw, 8, tw, 8))
                pygame.draw.rect(s, col, (x + bw - hw, 8, hw, 8))
            else:
                pygame.draw.rect(s, (255, 240, 200), (x, 8, tw, 8))
                pygame.draw.rect(s, col, (x, 8, hw, 8))
            pygame.draw.rect(s, (255, 255, 255), (x - 1, 7, bw + 2, 10), 1)
            nm = f.F["name"]
            text(s, nm, x if left else x + bw, 20, (255, 255, 255), 1, right=not left)
            for k in range(self.rounds_to_win):
                cx = (x + text_w(nm) + 8 + k * 9) if left else (x + bw - text_w(nm) - 10 - k * 9)
                pygame.draw.circle(s, (255, 210, 60) if k < f.wins else (60, 60, 60), (cx, 23), 3)
                pygame.draw.circle(s, (0, 0, 0), (cx, 23), 3, 1)
            # energy
            ew = 100
            ex = 10 if left else LOW_W - 10 - ew
            pygame.draw.rect(s, (10, 10, 20), (ex - 1, LOW_H - 13, ew + 2, 7))
            fill = int(ew * f.energy / ULT_COST)
            full = f.energy >= ULT_COST
            ecol = f.F["colors"]["fx"] if not full else ((255, 255, 255) if (self.t // 6) % 2 else f.F["colors"]["fx"])
            if left:
                pygame.draw.rect(s, ecol, (ex, LOW_H - 12, fill, 5))
            else:
                pygame.draw.rect(s, ecol, (ex + ew - fill, LOW_H - 12, fill, 5))
            for mk in range(SPECIAL_COST, ULT_COST, SPECIAL_COST):
                mx = ex + int(ew * mk / ULT_COST) if left else ex + ew - int(ew * mk / ULT_COST)
                pygame.draw.line(s, (0, 0, 0), (mx, LOW_H - 12), (mx, LOW_H - 8), 1)
            pygame.draw.rect(s, (200, 200, 220), (ex - 1, LOW_H - 13, ew + 2, 7), 1)
            label = "ULTIMATE READY!" if full else "ENERGY"
            text(s, label, ex if left else ex + ew, LOW_H - 22, ecol if full else (170, 170, 190), 1, right=not left)
            n, life = self.combo_show[f.side]
            if life > 0 and n >= 2:
                text(s, "%d HITS" % n, 12 if left else LOW_W - 12, 42, (255, 200, 60), 2, right=not left)
        secs = max(0, math.ceil(self.clock / 60))
        text(s, "%02d" % secs, LOW_W // 2, 6, (255, 255, 255) if secs > 10 else (255, 80, 60), 2, center=True)
        text(s, self.labels[0], 10, 28, (150, 200, 255), 1)
        text(s, self.labels[1], LOW_W - 10, 28, (255, 160, 150), 1, right=True)


# ---------------------------------------------------------------------------
# SCENES  (menus, select, fights).  Each scene sets .done and .result.
# ---------------------------------------------------------------------------
UP_KEYS = (pygame.K_w, pygame.K_UP)
DOWN_KEYS = (pygame.K_s, pygame.K_DOWN)
LEFT_KEYS = (pygame.K_a, pygame.K_LEFT)
RIGHT_KEYS = (pygame.K_d, pygame.K_RIGHT)
OK_KEYS = (pygame.K_RETURN, pygame.K_SPACE, pygame.K_f, pygame.K_KP_ENTER)
BACK_KEYS = (pygame.K_ESCAPE, pygame.K_BACKSPACE)


def hit(pressed, keys):
    return any(k in pressed for k in keys)


def menu_backdrop(s, t, color=(40, 10, 30)):
    s.fill(color)
    for k in range(14):
        y = (k * 17 + t * 0.4) % (LOW_H + 20) - 10
        pygame.draw.line(s, shade(color, 1.6), (0, y), (LOW_W, y - 40), 1)
    for k in range(20):
        x = (k * 61 + t * (0.2 + k % 3 * 0.1)) % LOW_W
        y = (k * 37) % LOW_H
        s.set_at((int(x), int(y)), (255, 120, 80))


class Scene:
    music = "menu"

    def __init__(self):
        self.done = False
        self.result = None
        self.t = 0

    def finish(self, result=None):
        self.done, self.result = True, result

    def update(self, g):
        self.t += 1

    def draw(self, s):
        pass


class TitleScene(Scene):
    def update(self, g):
        super().update(g)
        if g.pressed and self.t > 20:
            g.audio.play("confirm")
            self.finish()

    def draw(self, s):
        menu_backdrop(s, self.t, (30, 6, 12))
        for k in range(3):
            pygame.draw.circle(s, (120 - k * 30, 20, 20), (LOW_W // 2, 70), 70 - k * 18, 2)
        text(s, "ATHS", LOW_W // 2 + 2, 34, (120, 0, 0), 5, None, center=True)
        text(s, "ATHS", LOW_W // 2, 32, (255, 210, 60), 5, (90, 20, 0), center=True)
        text(s, "FIGHTS", LOW_W // 2, 78, (255, 70, 40), 4, (60, 0, 0), center=True)
        for i, F in enumerate(FIGHTERS[:6]):
            x = 30 + i * 52
            draw_fighter(s, F, mix_pose(POSES["stance"], POSES["stance2"], 0.5 + 0.5 * math.sin(self.t * 0.08 + i)), x, 168,
                         1 if i < 3 else -1, F["build"] * 0.8)
        if (self.t // 30) % 2 == 0:
            text(s, "PRESS ANY KEY", LOW_W // 2, 122, (255, 255, 255), 1, center=True)


class MenuScene(Scene):
    def __init__(self, title, items, sub=None, default=None, backable=True, color=(40, 10, 30)):
        super().__init__()
        self.title, self.items, self.sub, self.backable, self.color = title, items, sub, backable, color
        self.i = items.index(default) if default in items else 0

    def update(self, g):
        super().update(g)
        p = g.pressed
        if hit(p, UP_KEYS):
            self.i = (self.i - 1) % len(self.items)
            g.audio.play("select")
        if hit(p, DOWN_KEYS):
            self.i = (self.i + 1) % len(self.items)
            g.audio.play("select")
        if hit(p, OK_KEYS) and self.t > 5:
            g.audio.play("confirm")
            self.finish(self.items[self.i])
        if hit(p, BACK_KEYS) and self.backable:
            g.audio.play("back")
            self.finish(None)

    def draw(self, s):
        menu_backdrop(s, self.t, self.color)
        text(s, self.title, LOW_W // 2, 18, (255, 210, 60), 2, center=True)
        if self.sub:
            for k, ln in enumerate(wrap(self.sub, 50)):
                text(s, ln, LOW_W // 2, 38 + k * 9, (220, 200, 220), 1, center=True)
        y0 = 62 if self.sub else 50
        for k, it in enumerate(self.items):
            sel = k == self.i
            y = y0 + k * 14
            if sel:
                pygame.draw.rect(s, (180, 40, 40), (LOW_W // 2 - 70, y - 3, 140, 12))
                text(s, ">", LOW_W // 2 - 64, y, (255, 230, 120), 1)
            text(s, it, LOW_W // 2, y, (255, 255, 255) if sel else (190, 170, 190), 1, center=True)
        text(s, "W/S TO MOVE   ENTER TO PICK" + ("   ESC BACK" if self.backable else ""), LOW_W // 2, LOW_H - 10, (150, 130, 150), 1, center=True)


class OptionsScene(Scene):
    def __init__(self, g):
        super().__init__()
        self.i = 0

    def rows(self, g):
        o = g.options
        return [("PLAYER 1 CONTROLS", o["p1_scheme"]), ("PLAYER 2 CONTROLS", o["p2_scheme"]),
                ("DEFAULT CPU LEVEL", o["difficulty"]), ("ROUNDS TO WIN", str(o["rounds"])),
                ("MUSIC", "ON" if g.audio.music_on else "OFF"), ("BACK", "")]

    def update(self, g):
        super().update(g)
        p, o = g.pressed, g.options
        n = len(self.rows(g))
        if hit(p, UP_KEYS):
            self.i = (self.i - 1) % n
            g.audio.play("select")
        if hit(p, DOWN_KEYS):
            self.i = (self.i + 1) % n
            g.audio.play("select")
        if hit(p, LEFT_KEYS + RIGHT_KEYS + OK_KEYS):
            g.audio.play("select")
            if self.i == 0:
                o["p1_scheme"] = "ADVANCED" if o["p1_scheme"] == "SIMPLE" else "SIMPLE"
            elif self.i == 1:
                o["p2_scheme"] = "ADVANCED" if o["p2_scheme"] == "SIMPLE" else "SIMPLE"
            elif self.i == 2:
                lv = list(AIController.LEVELS)
                o["difficulty"] = lv[(lv.index(o["difficulty"]) + (1 if not hit(p, LEFT_KEYS) else -1)) % 4]
            elif self.i == 3:
                o["rounds"] = {1: 2, 2: 3, 3: 1}[o["rounds"]]
            elif self.i == 4:
                g.audio.toggle_music()
            elif self.i == 5 and hit(p, OK_KEYS):
                self.finish()
        if hit(p, BACK_KEYS):
            g.audio.play("back")
            self.finish()

    def draw(self, s):
        menu_backdrop(s, self.t)
        text(s, "OPTIONS", LOW_W // 2, 16, (255, 210, 60), 2, center=True)
        g = self.g_ref
        for k, (lab, val) in enumerate(self.rows(g)):
            y = 50 + k * 16
            sel = k == self.i
            if sel:
                pygame.draw.rect(s, (180, 40, 40), (40, y - 4, 240, 13))
            text(s, lab, 50, y, (255, 255, 255) if sel else (190, 170, 190), 1)
            if val:
                text(s, "< " + val + " >", 270, y, (255, 230, 120), 1, right=True)
        text(s, "SIMPLE: 1 PUNCH + 1 KICK BUTTON, AUTO COMBOS", LOW_W // 2, 150, (170, 200, 255), 1, center=True)
        text(s, "ADVANCED: LIGHT/HEAVY, THROW + DODGE BUTTONS", LOW_W // 2, 160, (170, 200, 255), 1, center=True)


class HowToScene(Scene):
    PAGES = [
        ("PLAYER 1 CONTROLS", ["MOVE / JUMP / CROUCH ..... W A S D", "", "SIMPLE:", " PUNCH F    KICK G    BLOCK H", " SPECIAL Y  ULTIMATE U",
                               " THROW: TOWARD + PUNCH UP CLOSE", "", "ADVANCED:", " LIGHT PUNCH F   HEAVY PUNCH R", " LIGHT KICK G    HEAVY KICK T",
                               " BLOCK H  THROW E  DODGE L-SHIFT", " SPECIAL Y  ULTIMATE U"]),
        ("PLAYER 2 CONTROLS", ["MOVE / JUMP / CROUCH ..... ARROWS", "", "SIMPLE:", " PUNCH ,    KICK .    BLOCK /", " SPECIAL ;  ULTIMATE '",
                               " THROW: TOWARD + PUNCH UP CLOSE", "", "ADVANCED:", " LIGHT PUNCH ,   HEAVY PUNCH K", " LIGHT KICK .    HEAVY KICK L",
                               " BLOCK /  THROW M  DODGE R-SHIFT", " SPECIAL ;  ULTIMATE '"]),
        ("HOW TO FIGHT", ["HOLD BACK OR BLOCK TO GUARD.", "CROUCH-BLOCK LOW ATTACKS (SWEEPS).", "STAND-BLOCK JUMP ATTACKS.",
                          "THROWS BEAT BLOCKING.", "", "CROUCH + PUNCH = UPPERCUT (LAUNCH!)", "CROUCH + KICK = SWEEP",
                          "HIT THEM IN THE AIR FOR JUGGLES.", "", "PRESS ATTACKS AS YOUR HITS LAND", "TO CHAIN COMBOS. SPECIALS CAN",
                          "CANCEL A COMBO TOO."]),
        ("ENERGY + ULTIMATES", ["THE ENERGY BAR FILLS WHEN YOU HIT,", "GET HIT OR BLOCK.", "", "SPECIAL MOVE = 30 ENERGY",
                                "ULTIMATE     = FULL BAR (100)", "", "KICK THE CRATE / URN / BARREL", "INTO YOUR OPPONENT!",
                                "HEAVY HITS NEAR A WALL BOUNCE.", "", "FIRST TO 2 ROUNDS WINS."]),
    ]

    def __init__(self):
        super().__init__()
        self.page = 0

    def update(self, g):
        super().update(g)
        p = g.pressed
        if hit(p, RIGHT_KEYS + OK_KEYS):
            self.page += 1
            g.audio.play("select")
            if self.page >= len(self.PAGES):
                self.finish()
        if hit(p, LEFT_KEYS):
            self.page = max(0, self.page - 1)
        if hit(p, BACK_KEYS):
            self.finish()

    def draw(self, s):
        menu_backdrop(s, self.t, (15, 20, 45))
        title, lines = self.PAGES[min(self.page, len(self.PAGES) - 1)]
        text(s, title, LOW_W // 2, 10, (255, 210, 60), 2, center=True)
        for k, ln in enumerate(lines):
            text(s, ln, 40, 34 + k * 10, (230, 230, 255), 1)
        text(s, "PAGE %d/%d   D/ENTER NEXT   A BACK   ESC EXIT" % (self.page + 1, len(self.PAGES)), LOW_W // 2, LOW_H - 10,
             (150, 150, 190), 1, center=True)


def stat_bars(s, F, x, y, w=60):
    for k, st in enumerate(STAT_ORDER):
        v = F["stats"][st]
        yy = y + k * 8
        text(s, st[:3], x, yy, (190, 190, 210), 1)
        pygame.draw.rect(s, (40, 35, 55), (x + 20, yy, w - 30, 6))
        pygame.draw.rect(s, mix((255, 160, 60), (255, 60, 60), min(1, v / 6)), (x + 20, yy, int((w - 30) * min(1, v / 6)), 6))
        text(s, str(v), x + w - 6, yy, (255, 255, 255), 1)


def fighter_panel(s, F, x, w, t, side_color, label, locked):
    pygame.draw.rect(s, (18, 14, 26), (x, 14, w, 164))
    pygame.draw.rect(s, side_color, (x, 14, w, 164), 1)
    text(s, label, x + 3, 17, side_color, 1)
    if locked:
        text(s, "READY", x + w - 3, 17, (120, 255, 120), 1, right=True)
    if F is None:
        text(s, "?", x + w // 2, 50, (120, 110, 140), 4, center=True)
        return
    pose = POSES["victory"] if locked else mix_pose(POSES["stance"], POSES["stance2"], 0.5 + 0.5 * math.sin(t * 0.08))
    draw_fighter(s, F, pose, x + w // 2, 84, 1 if x < LOW_W // 2 else -1, F["build"] * 1.05)
    text(s, F["name"], x + w // 2, 88, (255, 230, 120), 1, center=True)
    text(s, F["style"], x + w // 2, 97, F["colors"]["fx"], 1, center=True)
    stat_bars(s, F, x + 3, 107, w - 6)
    yy = 157
    for ln in wrap("SP: " + F["special"]["name"], (w - 4) // 6)[:1]:
        text(s, ln, x + 3, yy, (255, 170, 120), 1)
        yy += 8
    for ln in wrap("UL: " + F["ultimate"]["name"], (w - 4) // 6)[:1]:
        text(s, ln, x + 3, yy, (255, 230, 120), 1)


class SelectScene(Scene):
    COLS = 4

    def __init__(self, g, two, title):
        super().__init__()
        self.two, self.title = two, title
        self.cur = [0, min(1, len(FIGHTERS) - 1)]
        self.lock = [False, not two]
        self.slots = max(8, ((len(FIGHTERS) + 3) // 4) * 4)

    def move(self, side, dx, dy, g):
        if self.lock[side]:
            return
        c = self.cur[side]
        col, row = c % self.COLS, c // self.COLS
        col = (col + dx) % self.COLS
        row = (row + dy) % (self.slots // self.COLS)
        n = row * self.COLS + col
        if n < len(FIGHTERS):
            self.cur[side] = n
            g.audio.play("select")

    def update(self, g):
        super().update(g)
        p = g.pressed
        k1, k2 = KEYMAP[1], KEYMAP[2]
        if k1["left"] in p: self.move(0, -1, 0, g)
        if k1["right"] in p: self.move(0, 1, 0, g)
        if k1["up"] in p: self.move(0, 0, -1, g)
        if k1["down"] in p: self.move(0, 0, 1, g)
        p1_ok = any(k in p for k in (pygame.K_f, pygame.K_SPACE)) or (not self.two and any(k in p for k in (pygame.K_RETURN, pygame.K_KP_ENTER)))
        if p1_ok and self.t > 5:
            self.lock[0] = not self.lock[0] if self.two else True
            g.audio.play("confirm")
        if self.two:
            if pygame.K_LEFT in p: self.move(1, -1, 0, g)
            if pygame.K_RIGHT in p: self.move(1, 1, 0, g)
            if pygame.K_UP in p: self.move(1, 0, -1, g)
            if pygame.K_DOWN in p: self.move(1, 0, 1, g)
            if any(k in p for k in (pygame.K_COMMA, pygame.K_RETURN, pygame.K_KP_ENTER)) and self.t > 5:
                self.lock[1] = not self.lock[1]
                g.audio.play("confirm")
        else:
            if pygame.K_LEFT in p: self.move(0, -1, 0, g)
            if pygame.K_RIGHT in p: self.move(0, 1, 0, g)
            if pygame.K_UP in p: self.move(0, 0, -1, g)
            if pygame.K_DOWN in p: self.move(0, 0, 1, g)
        if hit(p, BACK_KEYS):
            g.audio.play("back")
            self.finish(None)
        if all(self.lock):
            self.ready = getattr(self, "ready", 0) + 1
            if self.ready > 30:
                self.finish((FIGHTERS[self.cur[0]], FIGHTERS[self.cur[1]] if self.two else None))
        else:
            self.ready = 0

    def draw(self, s):
        g = self.g_ref
        menu_backdrop(s, self.t, (20, 8, 30))
        text(s, self.title, LOW_W // 2, 3, (255, 210, 60), 1, center=True)
        fighter_panel(s, FIGHTERS[self.cur[0]], 2, 86, self.t, (110, 170, 255), "P1", self.lock[0])
        if self.two:
            fighter_panel(s, FIGHTERS[self.cur[1]], LOW_W - 88, 86, self.t, (255, 120, 110), "P2", self.lock[1])
        else:
            fighter_panel(s, None, LOW_W - 88, 86, self.t, (255, 120, 110), "CPU", False)
        gx, gy, cs = 94, 16, 32
        for n in range(self.slots):
            col, row = n % self.COLS, n // self.COLS
            r = pygame.Rect(gx + col * (cs + 2), gy + row * (cs + 2), cs, cs)
            pygame.draw.rect(s, (30, 24, 44), r)
            if n < len(FIGHTERS):
                F = FIGHTERS[n]
                s.blit(g.portraits[F["key"]], r.topleft)
                if F.get("new") and (self.t // 20) % 2 == 0:
                    text(s, "NEW", r.right - 1, r.y + 1, (255, 255, 120), 1, right=True)
            else:
                text(s, "?", r.centerx, r.centery - 3, (80, 70, 100), 1, center=True)
            pygame.draw.rect(s, (70, 60, 90), r, 1)
        for side, col in ((0, (110, 170, 255)), (1, (255, 120, 110))):
            if side == 1 and not self.two:
                continue
            n = self.cur[side]
            r = pygame.Rect(gx + (n % self.COLS) * (cs + 2) - 1, gy + (n // self.COLS) * (cs + 2) - 1, cs + 2, cs + 2)
            if (self.t // 8) % 2 == 0 or self.lock[side]:
                pygame.draw.rect(s, col, r, 2 if not self.lock[side] else 3)
            text(s, "P%d" % (side + 1), r.x + 2 + side * 14, r.bottom - 8, col, 1)
        # NEW FIGHTERS section
        nb = pygame.Rect(gx, 88, 4 * (cs + 2) - 2, 70)
        pygame.draw.rect(s, (40, 14, 20), nb)
        pygame.draw.rect(s, (255, 90, 60), nb, 1)
        text(s, "NEW FIGHTERS", nb.centerx, nb.y + 3, (255, 120, 80), 1, center=True)
        text(s, "UPDATE 1.1", nb.centerx, nb.bottom - 9, (200, 120, 100), 1, center=True)
        new = [F for F in FIGHTERS if F.get("new")]
        for k, F in enumerate(new[:3]):
            y = nb.y + 13 + k * 18
            s.blit(pygame.transform.scale(g.portraits[F["key"]], (16, 16)), (nb.x + 3, y))
            text(s, F["name"], nb.x + 22, y + 1, (255, 255, 255), 1)
            text(s, F["style"], nb.x + 22, y + 9, F["colors"]["fx"], 1)
        if not new:
            text(s, "COMING SOON", nb.centerx, nb.y + 30, (160, 140, 160), 1, center=True)
        F = FIGHTERS[self.cur[0]]
        text(s, "PASSIVE: " + PASSIVE_TEXT[F["passive"]].split(" - ")[0], gx, 162, (170, 230, 170), 1)
        hint = "P1 WASD+F  P2 ARROWS+," if self.two else "PICK: WASD + F/ENTER"
        text(s, hint, LOW_W // 2, 171, (150, 140, 170), 1, center=True)


class VersusScene(Scene):
    def __init__(self, F1, F2, sub=""):
        super().__init__()
        self.F1, self.F2, self.sub = F1, F2, sub

    def update(self, g):
        super().update(g)
        if self.t == 1:
            g.audio.play("gong")
        if self.t > 150 or (self.t > 30 and hit(g.pressed, OK_KEYS)):
            self.finish()

    def draw(self, s):
        k = min(1, self.t / 20)
        s.fill((0, 0, 0))
        pygame.draw.polygon(s, shade(self.F1["colors"]["fx"], 0.35), [(0, 0), (LOW_W // 2 + 20, 0), (LOW_W // 2 - 20, LOW_H), (0, LOW_H)])
        pygame.draw.polygon(s, shade(self.F2["colors"]["fx"], 0.35), [(LOW_W, 0), (LOW_W // 2 + 22, 0), (LOW_W // 2 - 18, LOW_H), (LOW_W, LOW_H)])
        draw_fighter(s, self.F1, POSES["stance"], int(lerp(-40, 80, k)), 150, 1, 1.7)
        draw_fighter(s, self.F2, POSES["stance"], int(lerp(LOW_W + 40, 240, k)), 150, -1, 1.7)
        text(s, self.F1["name"], 80, 156, (255, 255, 255), 2, center=True)
        text(s, self.F2["name"], 240, 156, (255, 255, 255), 2, center=True)
        sc = 4 if (self.t // 6) % 2 or self.t > 30 else 5
        text(s, "VS", LOW_W // 2, 60, (255, 220, 60), sc, (120, 0, 0), center=True)
        if self.sub:
            text(s, self.sub, LOW_W // 2, 10, (255, 200, 150), 1, center=True)


class TextScene(Scene):
    def __init__(self, title, body, F=None, color=(255, 210, 60)):
        super().__init__()
        self.title, self.body, self.F, self.color = title, body, F, color

    def update(self, g):
        super().update(g)
        if self.t > 20 and hit(g.pressed, OK_KEYS + BACK_KEYS):
            g.audio.play("confirm")
            self.finish()

    def draw(self, s):
        menu_backdrop(s, self.t, (12, 12, 24))
        text(s, self.title, LOW_W // 2, 14, self.color, 2, center=True)
        x = 20
        if self.F:
            draw_fighter(s, self.F, POSES["victory"] if "CHAMP" in self.title or "ENDING" in self.title else POSES["stance"], 50, 160, 1, 1.6)
            x = 100
        lines = []
        for para in (self.body if isinstance(self.body, list) else [self.body]):
            lines += wrap(para, (LOW_W - x - 10) // 6) + [""]
        shown = int(self.t * 1.5)
        y = 44
        for ln in lines:
            text(s, ln[:max(0, shown)], x, y, (235, 235, 245), 1)
            shown -= len(ln)
            y += 10
        if self.t > 20 and (self.t // 30) % 2 == 0:
            text(s, "PRESS ENTER", LOW_W - 10, LOW_H - 10, (160, 160, 190), 1, right=True)


class LadderScene(Scene):
    def __init__(self, F1, ladder, idx, title="TOURNAMENT"):
        super().__init__()
        self.F1, self.ladder, self.idx, self.title = F1, ladder, idx, title

    def update(self, g):
        super().update(g)
        if self.t > 30 and hit(g.pressed, OK_KEYS):
            g.audio.play("confirm")
            self.finish()

    def draw(self, s):
        g = self.g_ref
        menu_backdrop(s, self.t, (30, 14, 6))
        text(s, self.title, LOW_W // 2, 6, (255, 210, 60), 2, center=True)
        n = len(self.ladder)
        for k, F in enumerate(self.ladder):
            y = 160 - (k + 1) * (130 // n)
            x = LOW_W // 2 - 50
            beaten = k < self.idx
            cur = k == self.idx
            r = pygame.Rect(x, y, 100, 18)
            pygame.draw.rect(s, (60, 30, 20) if not cur else (160, 50, 30), r)
            pygame.draw.rect(s, (255, 200, 120) if cur else (120, 80, 60), r, 1)
            s.blit(pygame.transform.scale(g.portraits[F["key"]], (16, 16)), (x + 1, y + 1))
            text(s, F["name"], x + 22, y + 6, (120, 120, 120) if beaten else (255, 255, 255), 1)
            if beaten:
                pygame.draw.line(s, (255, 80, 60), (x + 20, y + 9), (x + 96, y + 9), 1)
        draw_fighter(s, self.F1, POSES["stance"], 40, 165, 1, 1.4)
        text(s, "FIGHT %d OF %d" % (self.idx + 1, n), 40, 30, (255, 255, 255), 1, center=True)
        if (self.t // 30) % 2 == 0:
            text(s, "ENTER TO FIGHT", LOW_W - 10, LOW_H - 10, (255, 220, 160), 1, right=True)


class FightScene(Scene):
    music = "fight"

    def __init__(self, match):
        super().__init__()
        self.m = match
        self.paused = False
        self.pi = 0
        self.movelist = False

    def update(self, g):
        super().update(g)
        p = g.pressed
        if self.movelist:
            if hit(p, OK_KEYS + BACK_KEYS):
                self.movelist = False
            return
        if self.paused:
            if hit(p, UP_KEYS):
                self.pi = (self.pi - 1) % 3
            if hit(p, DOWN_KEYS):
                self.pi = (self.pi + 1) % 3
            if hit(p, BACK_KEYS):
                self.paused = False
            if hit(p, (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER)):
                g.audio.play("confirm")
                if self.pi == 0:
                    self.paused = False
                elif self.pi == 1:
                    self.movelist = True
                else:
                    self.finish(None)
            return
        if pygame.K_ESCAPE in p:
            self.paused = True
            self.pi = 0
            g.audio.play("back")
            return
        self.m.update()
        if self.m.done:
            self.finish(dict(winner=self.m.winner.side, p1_hp=self.m.p1.hp, p1_max=self.m.p1.max_hp))

    def draw(self, s):
        self.m.draw(s)
        if self.paused or self.movelist:
            ov = pygame.Surface((LOW_W, LOW_H), pygame.SRCALPHA)
            ov.fill((0, 0, 0, 170))
            s.blit(ov, (0, 0))
        if self.movelist:
            for col, f in enumerate((self.m.p1, self.m.p2)):
                x = 10 + col * 160
                F = f.F
                text(s, F["name"], x, 20, F["colors"]["fx"], 2)
                lines = ["SPECIAL (30 ENERGY):", " " + F["special"]["name"], " " + F["special"]["desc"][:24], "",
                         "ULTIMATE (FULL BAR):", " " + F["ultimate"]["name"], " " + F["ultimate"]["desc"][:24], "",
                         "PASSIVE:", " " + PASSIVE_TEXT[F["passive"]][:24], "", "CROUCH+PUNCH: UPPERCUT", "CROUCH+KICK: SWEEP"]
                for k, ln in enumerate(lines):
                    text(s, ln, x, 42 + k * 9, (230, 230, 240), 1)
            text(s, "ENTER TO RETURN", LOW_W // 2, LOW_H - 10, (180, 180, 200), 1, center=True)
        elif self.paused:
            text(s, "PAUSED", LOW_W // 2, 50, (255, 210, 60), 3, center=True)
            for k, it in enumerate(["RESUME", "MOVE LIST", "QUIT FIGHT"]):
                y = 90 + k * 14
                if k == self.pi:
                    pygame.draw.rect(s, (180, 40, 40), (LOW_W // 2 - 50, y - 3, 100, 12))
                text(s, it, LOW_W // 2, y, (255, 255, 255), 1, center=True)


# ---------------------------------------------------------------------------
# GAME MODES (each one is a generator that yields scenes)
# ---------------------------------------------------------------------------
def pick_difficulty(g):
    d = yield MenuScene("CPU DIFFICULTY", list(AIController.LEVELS), "HIGHER LEVELS BLOCK, REACT AND COMBO BETTER - NOT MORE HEALTH.",
                        default=g.options["difficulty"])
    return d


def kb(g, side):
    return KeyboardController(side, g.options["p%d_scheme" % side], g)


def single_flow(g):
    sel = yield SelectScene(g, False, "SINGLE PLAYER - CHOOSE YOUR FIGHTER")
    if not sel:
        return
    F1 = sel[0]
    diff = yield from pick_difficulty(g)
    if not diff:
        return
    F2 = random.choice([f for f in FIGHTERS if f is not F1] or FIGHTERS)
    while True:
        yield VersusScene(F1, F2, "CPU - " + diff)
        res = yield FightScene(Match(g, F1, F2, kb(g, 1), AIController(diff), rounds_to_win=g.options["rounds"], labels=("P1", "CPU " + diff)))
        if res is None:
            return
        won = res["winner"] == 1
        ch = yield MenuScene("YOU WIN!" if won else "YOU LOSE...", ["NEXT OPPONENT", "REMATCH", "CHARACTER SELECT", "MAIN MENU"],
                             backable=False)
        if ch == "NEXT OPPONENT":
            F2 = random.choice([f for f in FIGHTERS if f is not F1] or FIGHTERS)
        elif ch == "CHARACTER SELECT":
            yield from single_flow(g)
            return
        elif ch == "MAIN MENU":
            return


def versus_flow(g):
    sel = yield SelectScene(g, True, "TWO PLAYER - CHOOSE YOUR FIGHTERS")
    if not sel:
        return
    F1, F2 = sel
    while True:
        yield VersusScene(F1, F2, "PLAYER 1 VS PLAYER 2")
        res = yield FightScene(Match(g, F1, F2, kb(g, 1), kb(g, 2), rounds_to_win=g.options["rounds"]))
        if res is None:
            return
        ch = yield MenuScene("PLAYER %d WINS!" % res["winner"], ["REMATCH", "CHARACTER SELECT", "MAIN MENU"], backable=False)
        if ch == "CHARACTER SELECT":
            yield from versus_flow(g)
            return
        if ch == "MAIN MENU":
            return


def tournament_flow(g):
    sel = yield SelectScene(g, False, "TOURNAMENT - CHOOSE YOUR FIGHTER")
    if not sel:
        return
    F1 = sel[0]
    diff = yield from pick_difficulty(g)
    if not diff:
        return
    ladder = [f for f in FIGHTERS if f is not F1]
    random.shuffle(ladder)
    i = 0
    while i < len(ladder):
        yield LadderScene(F1, ladder, i)
        opp = ladder[i]
        yield VersusScene(F1, opp, "TOURNAMENT FIGHT %d/%d" % (i + 1, len(ladder)))
        res = yield FightScene(Match(g, F1, opp, kb(g, 1), AIController(diff), rounds_to_win=g.options["rounds"], labels=("P1", "CPU " + diff)))
        if res is None:
            return
        if res["winner"] == 1:
            i += 1
        else:
            ch = yield MenuScene("ELIMINATED!", ["TRY AGAIN", "GIVE UP"], "%s KNOCKED YOU OUT OF THE TOURNAMENT." % opp["name"], backable=False)
            if ch == "GIVE UP":
                return
    g.audio.play("gong")
    yield TextScene("CHAMPION!", ["%s BEAT EVERY FIGHTER IN THE TOURNAMENT ON %s." % (F1["name"], diff),
                                  "THE TROPHY IS YOURS.", '"' + F1["line"] + '"'], F1)


def survival_flow(g):
    sel = yield SelectScene(g, False, "SURVIVAL - CHOOSE YOUR FIGHTER")
    if not sel:
        return
    F1 = sel[0]
    diff = yield from pick_difficulty(g)
    if not diff:
        return
    wins, hp = 0, None
    while True:
        opp = random.choice([f for f in FIGHTERS if f is not F1] or FIGHTERS)
        yield VersusScene(F1, opp, "SURVIVAL - STREAK %d" % wins)
        res = yield FightScene(Match(g, F1, opp, kb(g, 1), AIController(diff), rounds_to_win=1, p1_hp=hp,
                                     labels=("STREAK %d" % wins, "CPU " + diff)))
        if res is None:
            return
        if res["winner"] != 1:
            g.best_survival = max(g.best_survival, wins)
            yield TextScene("SURVIVAL OVER", ["YOU SURVIVED %d FIGHT%s." % (wins, "" if wins == 1 else "S"),
                                              "BEST THIS SESSION: %d" % g.best_survival], F1, (255, 90, 60))
            return
        wins += 1
        hp = min(res["p1_max"], res["p1_hp"] + res["p1_max"] * 0.25)
        yield TextScene("STREAK %d!" % wins, ["HEALTH RESTORED BY 25%.", "HEALTH NOW %d%%." % int(100 * hp / res["p1_max"]),
                                              "NEXT CHALLENGER INCOMING..."], F1, (120, 255, 160))


def story_flow(g):
    sel = yield SelectScene(g, False, "STORY MODE - CHOOSE YOUR FIGHTER")
    if not sel:
        return
    F1 = sel[0]
    diff = yield from pick_difficulty(g)
    if not diff:
        return
    st = F1["story"]
    rival = next((f for f in FIGHTERS if f["key"] == F1["rival"]), None) or random.choice([f for f in FIGHTERS if f is not F1])
    first = random.choice([f for f in FIGHTERS if f is not F1 and f is not rival] or [rival])
    chapters = [(st[0], first, "CHAPTER 1"), (st[1], rival, "CHAPTER 2 - RIVAL"), (st[2], BOSS, "FINAL CHAPTER")]
    for body, opp, label in chapters:
        yield TextScene(label, [body], F1)
        while True:
            yield VersusScene(F1, opp, label)
            res = yield FightScene(Match(g, F1, opp, kb(g, 1), AIController(diff if opp is not BOSS else
                                                                             {"EASY": "NORMAL", "NORMAL": "HARD"}.get(diff, "EXPERT")),
                                         rounds_to_win=2, labels=("P1", label)))
            if res is None:
                return
            if res["winner"] == 1:
                break
            ch = yield MenuScene("DEFEATED", ["TRY AGAIN", "QUIT STORY"], backable=False)
            if ch == "QUIT STORY":
                return
    g.audio.play("gong")
    yield TextScene("ENDING", [st[3], '"' + F1["line"] + '"'], F1)


def main_flow(g):
    yield TitleScene()
    while True:
        ch = yield MenuScene("ATHS FIGHTS", ["SINGLE PLAYER", "TWO PLAYER", "TOURNAMENT", "SURVIVAL", "STORY MODE",
                                             "HOW TO PLAY", "OPTIONS", "QUIT"], backable=False)
        if ch == "SINGLE PLAYER":
            yield from single_flow(g)
        elif ch == "TWO PLAYER":
            yield from versus_flow(g)
        elif ch == "TOURNAMENT":
            yield from tournament_flow(g)
        elif ch == "SURVIVAL":
            yield from survival_flow(g)
        elif ch == "STORY MODE":
            yield from story_flow(g)
        elif ch == "HOW TO PLAY":
            yield HowToScene()
        elif ch == "OPTIONS":
            yield OptionsScene(g)
        elif ch == "QUIT":
            g.running = False
            yield TextScene("BYE!", ["THANKS FOR PLAYING."])


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------
class Game:
    def __init__(self, screen):
        self.screen = screen
        self.low = pygame.Surface((LOW_W, LOW_H))
        self.world = pygame.Surface((LOW_W, LOW_H))
        self.clock = pygame.time.Clock()
        self.low.fill((0, 0, 0))
        text(self.low, "LOADING...", LOW_W // 2, LOW_H // 2, (255, 210, 60), 2, center=True)
        self.present()
        self.audio = Audio()
        self.portraits = {F["key"]: make_portrait(F, 32) for F in FIGHTERS + [BOSS]}
        self.options = dict(p1_scheme="SIMPLE", p2_scheme="SIMPLE", difficulty="NORMAL", rounds=2)
        self.best_survival = 0
        self.running = True
        self.held = pygame.key.get_pressed()
        self.pressed = set()
        self.flow = main_flow(self)
        self.set_scene(next(self.flow))

    def set_scene(self, sc):
        self.scene = sc
        sc.g_ref = self
        self.audio.set_music(sc.music)

    def advance(self):
        try:
            self.set_scene(self.flow.send(self.scene.result))
        except StopIteration:
            self.flow = main_flow(self)
            next(self.flow)
            self.set_scene(self.flow.send(None))

    def present(self):
        pygame.transform.scale(self.low, (WIN_W, WIN_H), self.screen)
        pygame.display.flip()

    def frame(self, events):
        self.pressed = {e.key for e in events if e.type == pygame.KEYDOWN}
        self.held = pygame.key.get_pressed()
        self.scene.update(self)
        if self.scene.done:
            self.advance()
        self.scene.draw(self.low)

    def run(self):
        while self.running:
            self.clock.tick(FPS)
            events = pygame.event.get()
            for e in events:
                if e.type == pygame.QUIT:
                    self.running = False
            self.frame(events)
            self.present()


def main():
    pygame.mixer.pre_init(22050, -16, 2, 512)
    pygame.init()
    pygame.display.set_caption("Aths Fights")
    screen = pygame.display.set_mode((WIN_W, WIN_H))
    Game(screen).run()
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
