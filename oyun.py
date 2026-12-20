import tkinter as tk
import math
import random
import os
import json

try:
    import winsound
    HAS_WINSOUND = True
except Exception:
    HAS_WINSOUND = False

WIN_W = 900
WIN_H = 520
TILE = 36
FPS = 60
GRAVITY = 0.60
MAX_FALL = 14.5
SAVE_FILE = "save_data.json"

CHARACTERS = [
    {
        "id": "kizil",
        "name": "Kızıl Şimşek",
        "nickname": "Rüzgarın Efendisi",
        "color": "#e63946",
        "hat": "#c1121f",
        "speed": 5.6,
        "jump": -11.8,
        "price": 0,
        "img": "assets/characters/kizil.png",
        "desc": "Yüksek koşu hızı"
    },
    {
        "id": "zumrut",
        "name": "Zümrüt Yay",
        "nickname": "Bulutlara Zıplayan",
        "color": "#2a9d8f",
        "hat": "#1b4332",
        "speed": 4.9,
        "jump": -13.2,
        "price": 15,
        "img": "assets/characters/zumrut.png",
        "desc": "Daha yüksek zıplama"
    },
    {
        "id": "altin",
        "name": "Altın Alev",
        "nickname": "Ateşin Çocuğu",
        "color": "#f4a261",
        "hat": "#e76f51",
        "speed": 5.2,
        "jump": -12.1,
        "price": 30,
        "img": "assets/characters/altin.png",
        "desc": "Çevik ve dengeli hız"
    },
    {
        "id": "celik",
        "name": "Çelik Gölge",
        "nickname": "Yıkılmaz Muhafız",
        "color": "#457b9d",
        "hat": "#1d3557",
        "speed": 4.7,
        "jump": -11.6,
        "price": 45,
        "img": "assets/characters/celik.png",
        "desc": "+1 Ekstra can ile başlar"
    },
]

WORLDS = {
    1: {
        "name": "Çayır",
        "bg": "#5c94fc",
        "hill": "#38b000",
        "ground": "#6c462f",
        "top": "#52b788",
        "brick": "#b05e26",
    },
    2: {
        "name": "Mağara",
        "bg": "#1b1f3b",
        "hill": "#2b2d42",
        "ground": "#3d405b",
        "top": "#5c6b73",
        "brick": "#4a4e69",
    },
    3: {
        "name": "Kale",
        "bg": "#2b0f14",
        "hill": "#4a151b",
        "ground": "#3a3a3a",
        "top": "#6c757d",
        "brick": "#590d22",
    },
}

CONFETTI_COLORS = ["#ffd166", "#e63946", "#06d6a0", "#118ab2", "#ff9f1c", "#f72585", "#ffffff"]


class SoundFX:
    def __init__(self):
        self.tones = {
            "jump": (520, 55),
            "coin": (980, 65),
            "stomp": (260, 65),
            "powerup": (700, 110),
            "fire": (440, 45),
            "hit": (160, 120),
            "gameover": (140, 240),
            "win": (880, 180),
        }

    def play(self, name):
        if HAS_WINSOUND and name in self.tones:
            freq, dur = self.tones[name]
            try:
                winsound.Beep(int(freq), int(dur))
            except Exception:
                pass


class MarioGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Süper Macera - Python & Tkinter")
        self.root.geometry(f"{WIN_W}x{WIN_H}")
        self.root.resizable(False, False)

        self.canvas = tk.Canvas(root, width=WIN_W, height=WIN_H, bg="#111111", highlightthickness=0)
        self.canvas.pack()

        self.sound = SoundFX()
        self.keys = set()
        self.custom_images = {}
        self.load_custom_images()

        self.state = "MENU"
        self.selected_char_idx = 0
        self.char = CHARACTERS[0]
        self.anim_tick = 0.0

        self.best_score = 0
        self.total_coins = 0
        self.unlocked = self.load_progress()
        self.unlocked_chars = self.load_unlocked_chars()

        self.world = 1
        self.level = 1
        self.score = 0
        self.coins = int(self.total_coins)
        self.lives = 3
        self.time_left = 180.0
        self.boss_confetti_timer = 0.0
        self.boss_confetti_center = (0.0, 0.0)

        self.player = self._make_player(WIN_H - TILE * 2)
        self.cam_x = 0.0

        self.tiles = []
        self.blocks = []
        self.moving_plats = []
        self.spikes = []
        self.coin_items = []
        self.heart_items = []
        self.powerups = []
        self.fireballs = []
        self.enemies = []
        self.boss = None
        self.particles = []
        self.goal = {"x": 0.0, "y": 0.0, "w": 36.0, "h": float(TILE * 4), "type": "flag"}

        self.clickable_areas = []
        self.after_id = None
        self.running = True

        self.root.protocol("WM_DELETE_WINDOW", self.quit_game)
        self.root.bind("<KeyPress>", self.on_key_down)
        self.root.bind("<KeyRelease>", self.on_key_up)
        self.root.bind("<Button-1>", self.on_click)

        self.loop()

    def _default_unlocked(self):
        data = {}
        for w in (1, 2, 3):
            for lv in range(1, 11):
                data[f"{w}-{lv}"] = (w == 1 and lv == 1)
        return data

    def _default_unlocked_chars(self):
        return {str(ch["id"]): (int(ch["price"]) == 0) for ch in CHARACTERS}

    def load_progress(self):
        unlocked = self._default_unlocked()
        self.best_score = 0
        self.total_coins = 0
        if os.path.exists(SAVE_FILE):
            try:
                with open(SAVE_FILE, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                saved_u = raw.get("unlocked", {})
                if isinstance(saved_u, dict):
                    for key in list(unlocked.keys()):
                        if key in saved_u:
                            unlocked[key] = bool(saved_u[key])
                unlocked["1-1"] = True
                self.best_score = int(raw.get("best_score", 0))
                self.total_coins = int(raw.get("total_coins", 0))
            except Exception:
                pass
        return unlocked

    def load_unlocked_chars(self):
        chars_map = self._default_unlocked_chars()
        if os.path.exists(SAVE_FILE):
            try:
                with open(SAVE_FILE, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                saved_c = raw.get("unlocked_chars", {})
                if isinstance(saved_c, dict):
                    for cid in list(chars_map.keys()):
                        if cid in saved_c:
                            chars_map[cid] = bool(saved_c[cid])
                chars_map["kizil"] = True
            except Exception:
                pass
        return chars_map

    def save_progress(self):
        if self.score > self.best_score:
            self.best_score = int(self.score)
        if self.coins > self.total_coins:
            self.total_coins = int(self.coins)
        payload = {
            "unlocked": self.unlocked,
            "unlocked_chars": self.unlocked_chars,
            "best_score": int(self.best_score),
            "total_coins": int(self.total_coins),
        }
        try:
            with open(SAVE_FILE, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def reset_progress(self):
        self.unlocked = self._default_unlocked()
        self.unlocked_chars = self._default_unlocked_chars()
        self.selected_char_idx = 0
        self.char = CHARACTERS[0]
        self.best_score = 0
        self.total_coins = 0
        self.coins = 0
        self.score = 0
        self.save_progress()

    def is_level_unlocked(self, world, level):
        return bool(self.unlocked.get(f"{int(world)}-{int(level)}", False))

    def unlock_level(self, world, level):
        key = f"{int(world)}-{int(level)}"
        if key in self.unlocked:
            self.unlocked[key] = True
            self.save_progress()

    def is_char_unlocked(self, ch):
        return bool(self.unlocked_chars.get(str(ch["id"]), int(ch["price"]) == 0))

    def select_or_buy_character(self, idx):
        idx = int(idx) % len(CHARACTERS)
        ch = CHARACTERS[idx]
        cid = str(ch["id"])
        price = int(ch["price"])
        if self.is_char_unlocked(ch):
            self.selected_char_idx = idx
            self.char = CHARACTERS[idx]
            self.sound.play("coin")
        elif self.coins >= price:
            self.coins -= price
            self.total_coins = int(self.coins)
            self.unlocked_chars[cid] = True
            self.selected_char_idx = idx
            self.char = CHARACTERS[idx]
            self.save_progress()
            self.sound.play("powerup")
        else:
            self.sound.play("hit")

    def _make_player(self, ground_y):
        return {
            "x": 70.0,
            "y": float(ground_y - 42),
            "w": 28.0,
            "h": 36.0,
            "vx": 0.0,
            "vy": 0.0,
            "on_ground": False,
            "facing": 1,
            "big": False,
            "fire": False,
            "invuln": 0.0,
            "jump_hold": 0.0,
        }

    def quit_game(self):
        self.save_progress()
        self.running = False
        if self.after_id is not None:
            try:
                self.root.after_cancel(self.after_id)
            except Exception:
                pass
            self.after_id = None
        try:
            self.root.destroy()
        except Exception:
            pass

    def load_custom_images(self):
        for ch in CHARACTERS:
            path = str(ch["img"])
            if os.path.exists(path):
                try:
                    self.custom_images[str(ch["id"])] = tk.PhotoImage(file=path)
                except Exception:
                    pass

    def set_state(self, new_state):
        self.state = str(new_state)

    def restart_current_level(self):
        self.keys.clear()
        self.load_level(self.world, self.level)
        self.state = "PLAYING"

    def start_specific_level(self, world, level):
        w = int(world)
        lv = int(level)
        if not self.is_level_unlocked(w, lv):
            return
        self.char = CHARACTERS[self.selected_char_idx]
        if self.lives <= 0:
            self.lives = 4 if self.char["id"] == "celik" else 3
        self.keys.clear()
        self.load_level(w, lv)
        self.state = "PLAYING"

    def on_key_down(self, event):
        key = str(event.keysym).lower()
        self.keys.add(key)

        if key in ("p", "escape") and self.state in ("PLAYING", "PAUSED"):
            self.state = "PAUSED" if self.state == "PLAYING" else "PLAYING"
            return

        if self.state == "PLAYING" and key in ("f", "x", "control_l"):
            self.shoot_fireball()

        if self.state == "CHAR_SELECT":
            if key == "left":
                self.select_or_buy_character(self.selected_char_idx - 1)
            elif key == "right":
                self.select_or_buy_character(self.selected_char_idx + 1)
            elif key in ("return", "space"):
                self.start_new_game()

    def on_key_up(self, event):
        key = str(event.keysym).lower()
        self.keys.discard(key)
        if self.state == "PLAYING" and key in ("space", "up", "w"):
            vy = float(self.player.get("vy", 0.0))
            if vy < -5.0:
                self.player["vy"] = vy * 0.55

    def on_click(self, event):
        ex = float(event.x)
        ey = float(event.y)
        for item in list(self.clickable_areas):
            x1, y1, x2, y2, action = item
            if x1 <= ex <= x2 and y1 <= ey <= y2:
                action()
                break

    def start_new_game(self):
        if not self.is_char_unlocked(CHARACTERS[self.selected_char_idx]):
            self.selected_char_idx = 0
        self.char = CHARACTERS[self.selected_char_idx]
        self.world = 1
        self.level = 1
        self.score = 0
        self.coins = int(self.total_coins)
        self.lives = 4 if self.char["id"] == "celik" else 3
        self.keys.clear()
        self.load_level(self.world, self.level)
        self.state = "PLAYING"

    def load_level(self, world, level):
        self.world = max(1, min(3, int(world)))
        self.level = max(1, min(10, int(level)))
        self.cam_x = 0.0
        self.time_left = 180.0 if self.level < 10 else 240.0
        self.boss_confetti_timer = 0.0

        self.tiles = []
        self.blocks = []
        self.moving_plats = []
        self.spikes = []
        self.coin_items = []
        self.heart_items = []
        self.powerups = []
        self.fireballs = []
        self.enemies = []
        self.particles = []
        self.boss = None

        rng = random.Random(self.world * 100 + self.level)
        level_len = 46 + self.level * 4 if self.level < 10 else 28
        ground_y = float(WIN_H - TILE * 2)

        self.player = self._make_player(ground_y)

        q_count = rng.choice([3, 4])
        min_qx = 8
        max_qx = max(min_qx + q_count * 4, level_len - 10)
        span = max(q_count, max_qx - min_qx)
        q_positions = []
        for idx in range(q_count):
            base_x = min_qx + int((idx * span) / q_count) + rng.randint(0, max(0, span // q_count - 2))
            q_positions.append(min(max_qx, max(min_qx, base_x)))
        q_set = set(q_positions)

        ground_xs = []

        x = 0
        while x < level_len:
            if self.level == 10 or x < 6 or x > level_len - 8:
                self.tiles.append((float(x * TILE), ground_y, float(TILE), float(TILE * 2), "ground"))
                if x >= 6:
                    ground_xs.append(x)
                x += 1
                continue

            if x in q_set:
                self.tiles.append((float(x * TILE), ground_y, float(TILE), float(TILE * 2), "ground"))
                ground_xs.append(x)
                by = float(ground_y - TILE * rng.choice([3, 4]))
                self.blocks.append({
                    "x": float(x * TILE),
                    "y": by,
                    "w": float(TILE),
                    "h": float(TILE),
                    "kind": "surprise",
                    "used": False,
                    "bump": 0,
                })
                x += 1
                continue

            if rng.random() < (0.08 + self.world * 0.02):
                gap = rng.choice([2, 3])
                if gap == 3 or rng.random() < 0.55:
                    self.moving_plats.append({
                        "x": float(x * TILE),
                        "y": float(ground_y - TILE * rng.choice([1, 2])),
                        "w": float(TILE * 2),
                        "h": 14.0,
                        "min_x": float((x - 1) * TILE),
                        "max_x": float((x + gap - 1) * TILE),
                        "vx": float(1.7 + self.world * 0.25),
                    })
                x += gap
            else:
                self.tiles.append((float(x * TILE), ground_y, float(TILE), float(TILE * 2), "ground"))
                ground_xs.append(x)
                if rng.random() < (0.05 + self.world * 0.015) and x > 10:
                    self.spikes.append((float(x * TILE + 4), float(ground_y - 18), float(TILE - 8), 18.0))
                if rng.random() < 0.10 and x > 7:
                    by = float(ground_y - TILE * rng.choice([3, 4]))
                    self.blocks.append({
                        "x": float(x * TILE),
                        "y": by,
                        "w": float(TILE),
                        "h": float(TILE),
                        "kind": "brick",
                        "used": False,
                        "bump": 0,
                    })
                if rng.random() < (0.10 + self.world * 0.02 + self.level * 0.005) and x > 8:
                    etype = rng.choice(["goomba", "hopper", "flyer"])
                    self.enemies.append({
                        "type": etype,
                        "x": float(x * TILE),
                        "y": float(ground_y - 28 if etype != "flyer" else ground_y - TILE * 3),
                        "base_y": float(ground_y - TILE * 3),
                        "w": 30.0,
                        "h": 28.0,
                        "vx": float(-1.4 - self.world * 0.3),
                        "vy": 0.0,
                        "alive": True,
                        "anim": float(rng.random() * 6.28),
                    })
                if rng.random() < 0.16:
                    self.coin_items.append({
                        "x": float(x * TILE + TILE // 2),
                        "y": float(ground_y - TILE * rng.choice([1, 2]) - 8),
                        "collected": False,
                    })
                x += 1

        if ground_xs:
            hx_tile = rng.choice(ground_xs)
            self.heart_items.append({
                "x": float(hx_tile * TILE + TILE // 2),
                "y": float(ground_y - TILE * rng.choice([1, 2]) - 10),
                "collected": False,
            })

        gx = float((level_len - 4) * TILE)
        self.goal = {
            "x": gx,
            "y": float(ground_y - TILE * 4),
            "w": 36.0,
            "h": float(TILE * 4),
            "type": "door" if self.world == 3 else "flag",
        }

        if self.level == 10:
            arena_left = float(max(180, (level_len - 15) * TILE))
            arena_right = float((level_len - 5) * TILE)
            max_hp = int(3 + self.world * 2)
            self.boss = {
                "x": float((level_len - 7) * TILE),
                "y": float(ground_y - 76),
                "w": 66.0,
                "h": 76.0,
                "vx": float(-2.1 - self.world * 0.35),
                "vy": 0.0,
                "min_x": arena_left,
                "max_x": arena_right,
                "hp": max_hp,
                "max_hp": max_hp,
                "alive": True,
                "hurt_timer": 0.0,
                "jump_timer": 2.0,
            }

    def next_level(self):
        self.sound.play("win")
        self.score += 500
        self.save_progress()
        if self.level < 10:
            next_w, next_lv = self.world, self.level + 1
            self.unlock_level(next_w, next_lv)
            self.load_level(next_w, next_lv)
            self.state = "PLAYING"
        elif self.world < 3:
            next_w, next_lv = self.world + 1, 1
            self.unlock_level(next_w, next_lv)
            self.load_level(next_w, next_lv)
            self.state = "PLAYING"
        else:
            self.save_progress()
            self.state = "WIN_GAME"

    def loop(self):
        if not self.running:
            return
        self.anim_tick += 1.0 / FPS
        if self.state == "PLAYING":
            self.update()
        self.render()
        self.after_id = self.root.after(1000 // FPS, self.loop)

    def spawn_particles(self, x, y, color, count=8):
        for _ in range(int(count)):
            ang = random.random() * math.pi * 2.0
            spd = random.uniform(1.8, 5.2)
            self.particles.append({
                "x": float(x),
                "y": float(y),
                "vx": float(math.cos(ang) * spd),
                "vy": float(math.sin(ang) * spd - 2.0),
                "life": int(random.randint(15, 28)),
                "color": str(color),
                "size": float(random.randint(3, 7)),
            })

    def trigger_boss_win_confetti(self, cx, cy):
        self.sound.play("win")
        self.boss_confetti_timer = 1.6
        self.boss_confetti_center = (float(cx), float(cy))
        for _ in range(48):
            col = random.choice(CONFETTI_COLORS)
            ang = random.uniform(-math.pi * 0.92, -math.pi * 0.08)
            spd = random.uniform(2.5, 8.2)
            self.particles.append({
                "x": float(cx) + random.uniform(-24.0, 24.0),
                "y": float(cy) + random.uniform(-20.0, 12.0),
                "vx": float(math.cos(ang) * spd),
                "vy": float(math.sin(ang) * spd - 2.2),
                "life": int(random.randint(36, 68)),
                "color": col,
                "size": float(random.randint(5, 10)),
            })

    def shoot_fireball(self):
        if not self.player.get("fire"):
            return
        if len(self.fireballs) >= 4:
            return
        self.sound.play("fire")
        facing = int(self.player.get("facing", 1))
        self.fireballs.append({
            "x": float(self.player["x"] + self.player["w"] / 2.0),
            "y": float(self.player["y"] + self.player["h"] / 2.0),
            "vx": float(8.5 * facing),
            "vy": -2.8,
            "r": 7.0,
            "alive": True,
        })

    def grow_player(self, with_fire=False):
        p = self.player
        prev_bottom = float(p["y"] + p["h"])
        p["big"] = True
        if with_fire:
            p["fire"] = True
        p["h"] = 48.0
        p["y"] = prev_bottom - p["h"]

    def _find_safe_respawn_x(self):
        ground_y = float(WIN_H - TILE * 2)
        cur_x = float(self.player["x"])
        for tx, ty, tw, th, _ in reversed(self.tiles):
            if tx <= cur_x and float(ty) <= ground_y + 1.0:
                return max(40.0, float(tx))
        for tx, ty, tw, th, _ in self.tiles:
            if float(ty) <= ground_y + 1.0:
                return max(40.0, float(tx))
        return 70.0

    def hurt_player(self, fell_into_pit=False):
        p = self.player
        if float(p["invuln"]) > 0.0 and not fell_into_pit:
            return

        self.sound.play("hit")
        self.lives -= 1
        self.spawn_particles(p["x"] + p["w"] / 2.0, p["y"] + p["h"] / 2.0, "#e63946", 12)

        if self.lives <= 0:
            self.lives = 0
            self.sound.play("gameover")
            self.save_progress()
            self.start_new_game()
            return

        ground_y = float(WIN_H - TILE * 2)
        if fell_into_pit:
            p["x"] = self._find_safe_respawn_x()
            p["y"] = float(ground_y - p["h"] - 8.0)
            p["vx"] = 0.0
            p["vy"] = 0.0
            self.time_left = max(30.0, float(self.time_left))
        else:
            if bool(p["big"]) or bool(p["fire"]):
                prev_bottom = float(p["y"] + p["h"])
                p["big"] = False
                p["fire"] = False
                p["h"] = 36.0
                p["y"] = prev_bottom - p["h"]

        p["invuln"] = 1.6

    def rects_overlap(self, ax, ay, aw, ah, bx, by, bw, bh):
        return (ax < bx + bw) and (ax + aw > bx) and (ay < by + bh) and (ay + ah > by)

    def update(self):
        p = self.player
        dt = 1.0 / FPS
        ground_y = float(WIN_H - TILE * 2)

        self.time_left -= dt
        if self.time_left <= 0.0:
            self.time_left = 180.0
            self.hurt_player(fell_into_pit=False)
            return

        if float(p["invuln"]) > 0.0:
            p["invuln"] = max(0.0, float(p["invuln"]) - dt)

        if self.boss_confetti_timer > 0.0:
            self.boss_confetti_timer = max(0.0, self.boss_confetti_timer - dt)
            if random.random() < 0.55:
                bcx, bcy = self.boss_confetti_center
                self.particles.append({
                    "x": float(bcx) + random.uniform(-60.0, 60.0),
                    "y": float(bcy) + random.uniform(-45.0, 15.0),
                    "vx": random.uniform(-4.5, 4.5),
                    "vy": random.uniform(-6.5, -1.5),
                    "life": int(random.randint(30, 55)),
                    "color": random.choice(CONFETTI_COLORS),
                    "size": float(random.randint(5, 9)),
                })

        move = 0
        if "left" in self.keys or "a" in self.keys:
            move -= 1
        if "right" in self.keys or "d" in self.keys:
            move += 1

        p["vx"] = float(move) * float(self.char["speed"])
        if move != 0:
            p["facing"] = move

        jump_pressed = ("space" in self.keys or "up" in self.keys or "w" in self.keys)
        if jump_pressed and bool(p["on_ground"]):
            p["vy"] = float(self.char["jump"])
            p["on_ground"] = False
            p["jump_hold"] = 0.22
            self.sound.play("jump")
            self.spawn_particles(p["x"] + p["w"] / 2.0, p["y"] + p["h"], "#ffffff", 5)
        elif jump_pressed and float(p["jump_hold"]) > 0.0 and float(p["vy"]) < 0.0:
            p["vy"] = float(p["vy"]) - 0.36
            p["jump_hold"] = float(p["jump_hold"]) - dt
        else:
            p["jump_hold"] = 0.0

        p["vy"] = min(MAX_FALL, float(p["vy"]) + GRAVITY)

        for mp in self.moving_plats:
            mp["x"] = float(mp["x"]) + float(mp["vx"])
            if float(mp["x"]) <= float(mp["min_x"]):
                mp["x"] = float(mp["min_x"])
                mp["vx"] = abs(float(mp["vx"]))
            elif float(mp["x"]) >= float(mp["max_x"]):
                mp["x"] = float(mp["max_x"])
                mp["vx"] = -abs(float(mp["vx"]))

        solids = [(tx, ty, tw, th) for (tx, ty, tw, th, _) in self.tiles]
        for b in self.blocks:
            solids.append((b["x"], b["y"], b["w"], b["h"]))

        p["x"] = float(p["x"]) + float(p["vx"])
        if float(p["x"]) < 0.0:
            p["x"] = 0.0
        for (sx, sy, sw, sh) in solids:
            if self.rects_overlap(p["x"], p["y"], p["w"], p["h"], sx, sy, sw, sh):
                if float(p["vx"]) > 0.0:
                    p["x"] = sx - p["w"]
                elif float(p["vx"]) < 0.0:
                    p["x"] = sx + sw

        p["y"] = float(p["y"]) + float(p["vy"])
        p["on_ground"] = False

        for b in self.blocks:
            if int(b["bump"]) > 0:
                b["bump"] = int(b["bump"]) - 1
            if self.rects_overlap(p["x"], p["y"], p["w"], p["h"], b["x"], b["y"], b["w"], b["h"]):
                if float(p["vy"]) > 0.0:
                    p["y"] = b["y"] - p["h"]
                    p["vy"] = 0.0
                    p["on_ground"] = True
                elif float(p["vy"]) < 0.0:
                    p["y"] = b["y"] + b["h"]
                    p["vy"] = 1.0
                    b["bump"] = 7
                    if not bool(b["used"]) and b["kind"] == "surprise":
                        b["used"] = True
                        roll = random.random()
                        if roll < 0.42:
                            self.coins += 1
                            self.total_coins = int(self.coins)
                            self.score += 100
                            self.sound.play("coin")
                            self.spawn_particles(b["x"] + TILE / 2.0, b["y"], "#ffd166", 10)
                        elif roll < 0.72:
                            self.sound.play("powerup")
                            self.powerups.append({
                                "x": float(b["x"] + 5.0),
                                "y": float(b["y"] - 28.0),
                                "w": 26.0,
                                "h": 26.0,
                                "vx": 1.7,
                                "vy": -3.6,
                                "type": "mushroom",
                                "alive": True,
                            })
                        else:
                            self.sound.play("powerup")
                            self.powerups.append({
                                "x": float(b["x"] + 5.0),
                                "y": float(b["y"] - 28.0),
                                "w": 26.0,
                                "h": 26.0,
                                "vx": 1.4,
                                "vy": -3.6,
                                "type": "flower",
                                "alive": True,
                            })

        for (sx, sy, sw, sh, _) in self.tiles:
            if self.rects_overlap(p["x"], p["y"], p["w"], p["h"], sx, sy, sw, sh):
                if float(p["vy"]) > 0.0:
                    p["y"] = sy - p["h"]
                    p["vy"] = 0.0
                    p["on_ground"] = True
                elif float(p["vy"]) < 0.0:
                    p["y"] = sy + sh
                    p["vy"] = 0.0

        for mp in self.moving_plats:
            if self.rects_overlap(p["x"], p["y"], p["w"], p["h"], mp["x"], mp["y"], mp["w"], mp["h"]):
                if float(p["vy"]) >= 0.0 and (p["y"] + p["h"] - p["vy"]) <= mp["y"] + 12.0:
                    p["y"] = mp["y"] - p["h"]
                    p["vy"] = 0.0
                    p["on_ground"] = True
                    p["x"] = float(p["x"]) + float(mp["vx"])

        if float(p["y"]) > float(WIN_H + 80):
            self.hurt_player(fell_into_pit=True)
            return

        for (sx, sy, sw, sh) in self.spikes:
            if self.rects_overlap(p["x"], p["y"], p["w"], p["h"], sx, sy, sw, sh):
                self.hurt_player(fell_into_pit=False)
                return

        for c in self.coin_items:
            if not bool(c["collected"]):
                if self.rects_overlap(p["x"], p["y"], p["w"], p["h"], c["x"] - 11.0, c["y"] - 11.0, 22.0, 22.0):
                    c["collected"] = True
                    self.coins += 1
                    self.total_coins = int(self.coins)
                    self.score += 50
                    self.sound.play("coin")
                    self.spawn_particles(c["x"], c["y"], "#ffd166", 6)

        for hr in self.heart_items:
            if not bool(hr["collected"]):
                if self.rects_overlap(p["x"], p["y"], p["w"], p["h"], hr["x"] - 13.0, hr["y"] - 13.0, 26.0, 26.0):
                    hr["collected"] = True
                    self.lives += 1
                    self.score += 150
                    self.sound.play("powerup")
                    self.spawn_particles(hr["x"], hr["y"], "#e63946", 12)

        for pw in self.powerups:
            if not bool(pw["alive"]):
                continue
            pw["x"] = float(pw["x"]) + float(pw["vx"])
            pw["vy"] = min(MAX_FALL, float(pw["vy"]) + GRAVITY * 0.6)
            pw["y"] = float(pw["y"]) + float(pw["vy"])
            for (sx, sy, sw, sh, _) in self.tiles:
                if self.rects_overlap(pw["x"], pw["y"], pw["w"], pw["h"], sx, sy, sw, sh):
                    if float(pw["vy"]) > 0.0:
                        pw["y"] = sy - pw["h"]
                        pw["vy"] = 0.0
            if self.rects_overlap(p["x"], p["y"], p["w"], p["h"], pw["x"], pw["y"], pw["w"], pw["h"]):
                pw["alive"] = False
                self.sound.play("powerup")
                self.score += 200
                self.grow_player(with_fire=(pw["type"] == "flower"))
                self.spawn_particles(pw["x"], pw["y"], "#ff9f1c", 10)

        for fb in self.fireballs:
            if not bool(fb["alive"]):
                continue
            fb["x"] = float(fb["x"]) + float(fb["vx"])
            fb["vy"] = float(fb["vy"]) + GRAVITY * 0.5
            fb["y"] = float(fb["y"]) + float(fb["vy"])
            if float(fb["y"]) > ground_y - float(fb["r"]):
                fb["y"] = ground_y - float(fb["r"])
                fb["vy"] = -5.8
            if abs(float(fb["x"]) - float(p["x"])) > float(WIN_W):
                fb["alive"] = False
            for en in self.enemies:
                if bool(en["alive"]) and self.rects_overlap(
                    fb["x"] - 7.0, fb["y"] - 7.0, 14.0, 14.0, en["x"], en["y"], en["w"], en["h"]
                ):
                    en["alive"] = False
                    fb["alive"] = False
                    self.score += 150
                    self.sound.play("stomp")
                    self.spawn_particles(en["x"] + 15.0, en["y"] + 14.0, "#ff595e", 9)
            if self.boss is not None and bool(self.boss["alive"]):
                b = self.boss
                if self.rects_overlap(fb["x"] - 7.0, fb["y"] - 7.0, 14.0, 14.0, b["x"], b["y"], b["w"], b["h"]):
                    fb["alive"] = False
                    b["hp"] = int(b["hp"]) - 1
                    b["hurt_timer"] = 0.25
                    self.sound.play("stomp")
                    self.spawn_particles(fb["x"], fb["y"], "#ff595e", 9)
                    if int(b["hp"]) <= 0:
                        b["alive"] = False
                        self.score += 2000
                        self.trigger_boss_win_confetti(b["x"] + b["w"] / 2.0, b["y"] + b["h"] / 2.0)

        self.fireballs = [f for f in self.fireballs if bool(f["alive"])]

        for en in self.enemies:
            if not bool(en["alive"]):
                continue
            en["anim"] = float(en["anim"]) + 0.14
            en["x"] = float(en["x"]) + float(en["vx"])
            if float(en["x"]) < 0.0:
                en["x"] = 0.0
                en["vx"] = abs(float(en["vx"]))
            if en["type"] == "flyer":
                en["y"] = float(en["base_y"]) + math.sin(float(en["anim"]) * 0.7) * 30.0
            elif en["type"] == "hopper":
                en["vy"] = min(MAX_FALL, float(en["vy"]) + GRAVITY * 0.6)
                en["y"] = float(en["y"]) + float(en["vy"])
                if float(en["y"]) + float(en["h"]) >= ground_y:
                    en["y"] = ground_y - float(en["h"])
                    en["vy"] = -8.2

            if self.rects_overlap(p["x"], p["y"], p["w"], p["h"], en["x"], en["y"], en["w"], en["h"]):
                if float(p["vy"]) > 0.0 and (p["y"] + p["h"] - p["vy"]) <= en["y"] + 16.0:
                    en["alive"] = False
                    p["vy"] = -9.2
                    self.score += 100
                    self.sound.play("stomp")
                    self.spawn_particles(en["x"] + 15.0, en["y"] + 14.0, "#ffd166", 9)
                else:
                    self.hurt_player(fell_into_pit=False)
                    return

        if self.boss is not None and bool(self.boss["alive"]):
            b = self.boss
            if float(b["hurt_timer"]) > 0.0:
                b["hurt_timer"] = max(0.0, float(b["hurt_timer"]) - dt)
            b["x"] = float(b["x"]) + float(b["vx"])
            if float(b["x"]) <= float(b["min_x"]):
                b["x"] = float(b["min_x"])
                b["vx"] = abs(float(b["vx"]))
            elif float(b["x"]) + float(b["w"]) >= float(b["max_x"]):
                b["x"] = float(b["max_x"]) - float(b["w"])
                b["vx"] = -abs(float(b["vx"]))

            b["jump_timer"] = float(b["jump_timer"]) - dt
            if float(b["jump_timer"]) <= 0.0:
                b["vy"] = -10.0
                b["jump_timer"] = 2.4

            b["vy"] = min(MAX_FALL, float(b["vy"]) + GRAVITY * 0.7)
            b["y"] = float(b["y"]) + float(b["vy"])
            if float(b["y"]) + float(b["h"]) >= ground_y:
                b["y"] = ground_y - float(b["h"])
                b["vy"] = 0.0

            if self.rects_overlap(p["x"], p["y"], p["w"], p["h"], b["x"], b["y"], b["w"], b["h"]):
                if float(p["vy"]) > 0.0 and (p["y"] + p["h"] - p["vy"]) <= b["y"] + 22.0:
                    b["hp"] = int(b["hp"]) - 1
                    b["hurt_timer"] = 0.3
                    p["vy"] = -10.5
                    self.sound.play("stomp")
                    self.spawn_particles(b["x"] + 33.0, b["y"], "#ff595e", 12)
                    if int(b["hp"]) <= 0:
                        b["alive"] = False
                        self.score += 2000
                        self.trigger_boss_win_confetti(b["x"] + b["w"] / 2.0, b["y"] + b["h"] / 2.0)
                else:
                    self.hurt_player(fell_into_pit=False)
                    return

        g = self.goal
        boss_alive = (self.boss is not None and bool(self.boss["alive"]))
        if not boss_alive and self.rects_overlap(p["x"], p["y"], p["w"], p["h"], g["x"], g["y"], g["w"], g["h"]):
            self.next_level()
            return

        for pt in self.particles:
            pt["x"] = float(pt["x"]) + float(pt["vx"])
            pt["y"] = float(pt["y"]) + float(pt["vy"])
            pt["vy"] = float(pt["vy"]) + 0.22
            pt["life"] = int(pt["life"]) - 1
        self.particles = [pt for pt in self.particles if int(pt["life"]) > 0]

        target_cam = float(p["x"]) - float(WIN_W) * 0.35
        self.cam_x = max(0.0, target_cam)

    def draw_btn(self, cx, cy, w, h, text, bg, action, font_size=14):
        x1 = float(cx) - float(w) / 2.0
        y1 = float(cy) - float(h) / 2.0
        x2 = float(cx) + float(w) / 2.0
        y2 = float(cy) + float(h) / 2.0
        self.canvas.create_rectangle(x1 + 2.0, y1 + 3.0, x2 + 2.0, y2 + 3.0, fill="#090c14", outline="")
        self.canvas.create_rectangle(x1, y1, x2, y2, fill=bg, outline="#ffffff", width=2)
        self.canvas.create_text(float(cx), float(cy), text=str(text), fill="#ffffff", font=("Arial", int(font_size), "bold"))
        self.clickable_areas.append((x1, y1, x2, y2, action))

    def render(self):
        self.canvas.delete("all")
        self.clickable_areas = []

        if self.state == "MENU":
            self.render_menu()
        elif self.state == "CHAR_SELECT":
            self.render_char_select()
        elif self.state == "LEVEL_SELECT":
            self.render_level_select()
        elif self.state == "PLAYING":
            self.render_world()
            self.render_hud()
        elif self.state == "PAUSED":
            self.render_world()
            self.render_hud()
            self.render_overlay(
                "DURAKLATILDI",
                "Devam etmek için ESC/P veya butona tıkla",
                [
                    ("DEVAM ET", "#2a9d8f", lambda: self.set_state("PLAYING")),
                    ("YENİDEN BAŞLA", "#00b4d8", self.restart_current_level),
                    ("SEVİYELER", "#f4a261", lambda: self.set_state("LEVEL_SELECT")),
                    ("ÇIKIŞ (ANA MENÜ)", "#e63946", lambda: self.set_state("MENU")),
                ],
            )
        elif self.state == "GAMEOVER":
            self.render_world()
            self.render_overlay(
                "GAME OVER",
                f"Skor: {self.score}  |  Rekor: {self.best_score}  |  Toplam Jeton: {self.total_coins}",
                [
                    ("TEKRAR OYNA", "#e63946", self.start_new_game),
                    ("SEVİYELER", "#f4a261", lambda: self.set_state("LEVEL_SELECT")),
                    ("ANA MENÜ", "#457b9d", lambda: self.set_state("MENU")),
                ],
            )
        elif self.state == "WIN_GAME":
            self.render_overlay(
                "TEBRİKLER! OYUNU BİTİRDİN!",
                f"Skor: {self.score} (Rekor: {self.best_score})  |  Birikmiş Jeton: {self.total_coins}",
                [
                    ("TEKRAR OYNA", "#2a9d8f", self.start_new_game),
                    ("SEVİYELER", "#f4a261", lambda: self.set_state("LEVEL_SELECT")),
                    ("ANA MENÜ", "#457b9d", lambda: self.set_state("MENU")),
                ],
            )

    def _draw_cloud(self, x, y, scale=1.0, color="#f8f9fa"):
        r = 14.0 * scale
        self.canvas.create_oval(x, y, x + r * 2.2, y + r * 1.4, fill=color, outline="")
        self.canvas.create_oval(x + r * 0.9, y - r * 0.6, x + r * 2.7, y + r * 1.2, fill=color, outline="")
        self.canvas.create_oval(x + r * 1.8, y, x + r * 3.8, y + r * 1.4, fill=color, outline="")

    def _draw_heart(self, cx, cy, size=11.0):
        r = size * 0.55
        self.canvas.create_oval(cx - r * 1.6, cy - r * 0.9, cx, cy + r * 0.5, fill="#e63946", outline="#ffffff", width=1)
        self.canvas.create_oval(cx, cy - r * 0.9, cx + r * 1.6, cy + r * 0.5, fill="#e63946", outline="#ffffff", width=1)
        self.canvas.create_polygon(cx - r * 1.5, cy + r * 0.1, cx + r * 1.5, cy + r * 0.1, cx, cy + r * 1.9, fill="#e63946", outline="#ffffff", width=1)

    def _draw_background_scenery(self, cx, ground_y):
        if self.world == 1:
            mtn_col = "#3a86a8"
            for i in range(-1, 7):
                mx = i * 240.0 - (cx * 0.12) % 240.0
                self.canvas.create_polygon(
                    mx, ground_y,
                    mx + 120.0, ground_y - 165.0,
                    mx + 240.0, ground_y,
                    fill=mtn_col, outline=""
                )
                self.canvas.create_polygon(
                    mx + 84.0, ground_y - 116.0,
                    mx + 120.0, ground_y - 165.0,
                    mx + 156.0, ground_y - 116.0,
                    fill="#f1faee", outline=""
                )
        elif self.world == 2:
            for i in range(-1, 7):
                mx = i * 210.0 - (cx * 0.12) % 210.0
                self.canvas.create_polygon(
                    mx, ground_y,
                    mx + 60.0, ground_y - 130.0,
                    mx + 115.0, ground_y - 75.0,
                    mx + 165.0, ground_y - 145.0,
                    mx + 210.0, ground_y,
                    fill="#26294a", outline=""
                )
        else:
            for i in range(-1, 6):
                tx = i * 260.0 - (cx * 0.12) % 260.0
                self.canvas.create_rectangle(tx + 40.0, ground_y - 150.0, tx + 110.0, ground_y, fill="#3c1518", outline="")
                for b in range(3):
                    bx = tx + 40.0 + b * 26.0
                    self.canvas.create_rectangle(bx, ground_y - 164.0, bx + 18.0, ground_y - 150.0, fill="#3c1518", outline="")

        for i in range(-1, 9):
            px = i * 190.0 - (cx * 0.45) % 190.0
            if self.world == 1:
                self.canvas.create_rectangle(px + 22.0, ground_y - 52.0, px + 34.0, ground_y, fill="#6c462f", outline="")
                self.canvas.create_oval(px + 4.0, ground_y - 96.0, px + 52.0, ground_y - 46.0, fill="#2d6a4f", outline="")
                self.canvas.create_oval(px + 10.0, ground_y - 110.0, px + 46.0, ground_y - 68.0, fill="#40916c", outline="")
                self.canvas.create_oval(px + 95.0, ground_y - 24.0, px + 135.0, ground_y + 4.0, fill="#52b788", outline="")
                self.canvas.create_oval(px + 118.0, ground_y - 30.0, px + 158.0, ground_y + 4.0, fill="#40916c", outline="")
            elif self.world == 2:
                self.canvas.create_polygon(
                    px + 40.0, ground_y,
                    px + 50.0, ground_y - 42.0,
                    px + 60.0, ground_y,
                    fill="#48cae4", outline="#ade8f4"
                )
                self.canvas.create_polygon(
                    px + 58.0, ground_y,
                    px + 66.0, ground_y - 28.0,
                    px + 74.0, ground_y,
                    fill="#00b4d8", outline="#90e0ef"
                )
            else:
                self.canvas.create_rectangle(px + 52.0, ground_y - 46.0, px + 60.0, ground_y, fill="#495057", outline="")
                flicker = math.sin(self.anim_tick * 10.0 + i) * 3.0
                self.canvas.create_oval(
                    px + 47.0, ground_y - 62.0 + flicker,
                    px + 65.0, ground_y - 44.0,
                    fill="#ff6b00", outline="#ffd166"
                )

    def _draw_bird_enemy(self, sx, sy, ew, eh, vx, anim):
        facing = -1.0 if float(vx) < 0.0 else 1.0
        wing_lift = math.sin(float(anim) * 2.2) * 9.0

        self.canvas.create_oval(sx + 2.0, sy + 5.0, sx + ew - 2.0, sy + eh - 4.0, fill="#00bbf9", outline="#111111", width=2)

        if facing < 0:
            self.canvas.create_polygon(sx + 2.0, sy + 11.0, sx - 7.0, sy + 14.0, sx + 2.0, sy + 17.0, fill="#ffd166", outline="#111111")
            eye_x = sx + 8.0
        else:
            self.canvas.create_polygon(sx + ew - 2.0, sy + 11.0, sx + ew + 7.0, sy + 14.0, sx + ew - 2.0, sy + 17.0, fill="#ffd166", outline="#111111")
            eye_x = sx + ew - 12.0

        self.canvas.create_oval(eye_x, sy + 8.0, eye_x + 5.0, sy + 13.0, fill="#ffffff", outline="#111111")
        self.canvas.create_oval(eye_x + 2.0, sy + 9.0, eye_x + 4.0, sy + 12.0, fill="#111111")

        wing_cx = sx + ew * 0.52
        wing_cy = sy + 12.0
        self.canvas.create_polygon(
            wing_cx - 6.0, wing_cy,
            wing_cx + 2.0, wing_cy - 10.0 + wing_lift,
            wing_cx + 10.0, wing_cy + 2.0,
            fill="#f8f9fa", outline="#111111", width=2
        )

    def _draw_ground_enemy(self, sx, sy, ew, eh, etype, vx, anim):
        col = "#8d5524" if etype == "goomba" else "#9b5de5"
        shift = -2.0 if float(vx) < 0.0 else 2.0

        spike_col = "#dee2e6"
        self.canvas.create_polygon(sx - 5.0, sy + 9.0, sx + 2.0, sy + 5.0, sx + 2.0, sy + 13.0, fill=spike_col, outline="#111111")
        self.canvas.create_polygon(sx - 5.0, sy + eh - 7.0, sx + 2.0, sy + eh - 11.0, sx + 2.0, sy + eh - 3.0, fill=spike_col, outline="#111111")
        self.canvas.create_polygon(sx + ew + 5.0, sy + 9.0, sx + ew - 2.0, sy + 5.0, sx + ew - 2.0, sy + 13.0, fill=spike_col, outline="#111111")
        self.canvas.create_polygon(sx + ew + 5.0, sy + eh - 7.0, sx + ew - 2.0, sy + eh - 11.0, sx + ew - 2.0, sy + eh - 3.0, fill=spike_col, outline="#111111")

        self.canvas.create_oval(sx, sy, sx + ew, sy + eh, fill=col, outline="#111111", width=2)

        le_x = sx + 6.0 + shift
        re_x = sx + ew - 12.0 + shift
        self.canvas.create_oval(le_x, sy + 6.0, le_x + 6.0, sy + 12.0, fill="#ffffff", outline="#111111")
        self.canvas.create_oval(re_x, sy + 6.0, re_x + 6.0, sy + 12.0, fill="#ffffff", outline="#111111")
        self.canvas.create_oval(le_x + 2.0, sy + 8.0, le_x + 4.0, sy + 11.0, fill="#111111")
        self.canvas.create_oval(re_x + 2.0, sy + 8.0, re_x + 4.0, sy + 11.0, fill="#111111")

        mouth_open = 3.0 + abs(math.sin(float(anim) * 1.5)) * 2.5
        mx1 = sx + ew * 0.32 + shift * 0.6
        mx2 = sx + ew * 0.68 + shift * 0.6
        my1 = sy + eh * 0.62
        my2 = my1 + mouth_open
        self.canvas.create_rectangle(mx1, my1, mx2, my2, fill="#2b0000", outline="#111111")

    def render_menu(self):
        self.canvas.create_rectangle(0, 0, WIN_W, WIN_H, fill="#1d3557")
        self.canvas.create_rectangle(0, 0, WIN_W, WIN_H * 0.66, fill="#2b59c3", outline="")

        for i in range(6):
            cx = ((i * 190.0 + self.anim_tick * 18.0) % (WIN_W + 140.0)) - 90.0
            cy = 52.0 + (i % 2) * 32.0
            self._draw_cloud(cx, cy, 0.85 + (i % 2) * 0.2)

        for i in range(-1, 8):
            hx = i * 170.0
            self.canvas.create_oval(hx, WIN_H - 135.0, hx + 210.0, WIN_H + 35.0, fill="#2a9d8f", outline="")

        self.canvas.create_rectangle(0, WIN_H - 42.0, WIN_W, WIN_H, fill="#6c462f", outline="")
        self.canvas.create_rectangle(0, WIN_H - 42.0, WIN_W, WIN_H - 32.0, fill="#52b788", outline="")

        box_w = 520.0
        box_x1 = (WIN_W - box_w) / 2.0
        self.canvas.create_rectangle(box_x1, 34.0, box_x1 + box_w, 136.0, fill="#0d1b2a", outline="#ffd166", width=3)
        pulse = math.sin(self.anim_tick * 4.0) * 2.0
        self.canvas.create_text(WIN_W / 2.0, 68.0 + pulse, text="SÜPER MACERA", fill="#ffd166", font=("Arial", 36, "bold"))
        self.canvas.create_text(
            WIN_W / 2.0, 108.0,
            text=f"Jeton: {self.total_coins}  •  Rekor: {self.best_score}",
            fill="#f1faee", font=("Arial", 12, "bold")
        )

        active_ch = CHARACTERS[self.selected_char_idx]
        self.canvas.create_rectangle(56.0, 165.0, 276.0, 395.0, fill="#0d1b2a", outline="#90e0ef", width=2)
        bob = math.sin(self.anim_tick * 5.0) * 5.0
        cid = str(active_ch["id"])
        if cid in self.custom_images:
            self.canvas.create_image(166.0, 232.0 + bob, image=self.custom_images[cid])
        else:
            self.draw_pixel_char(146.0, 204.0 + bob, 40.0, 50.0, str(active_ch["color"]), str(active_ch["hat"]), 1)
        self.canvas.create_text(166.0, 282.0, text=str(active_ch["name"]), fill="#ffffff", font=("Arial", 13, "bold"))
        self.canvas.create_text(166.0, 305.0, text=f'"{active_ch["nickname"]}"', fill="#ffd166", font=("Arial", 10, "italic"))
        self.canvas.create_text(166.0, 332.0, text=str(active_ch["desc"]), fill="#caf0f8", font=("Arial", 10))
        self.canvas.create_text(
            166.0, 358.0,
            text=f"Hız: {active_ch['speed']}  |  Zıplama: {abs(float(active_ch['jump']))}",
            fill="#a8dadc", font=("Arial", 9, "bold")
        )

        btn_x = 585.0
        self.draw_btn(btn_x, 192.0, 250.0, 44.0, "BAŞLA", "#2a9d8f", lambda: self.set_state("CHAR_SELECT"))
        self.draw_btn(btn_x, 248.0, 250.0, 44.0, "SEVİYELER", "#f4a261", lambda: self.set_state("LEVEL_SELECT"))
        self.draw_btn(btn_x, 304.0, 250.0, 44.0, "KARAKTER SEÇ", "#e76f51", lambda: self.set_state("CHAR_SELECT"))
        self.draw_btn(btn_x, 360.0, 250.0, 44.0, "ÇIKIŞ", "#e63946", self.quit_game)

        self.canvas.create_text(
            WIN_W / 2.0, 435.0,
            text="Ok Tuşları / WASD: Hareket & Zıpla   •   F / X: Ateş Topu   •   P / ESC: Duraklat",
            fill="#ffffff", font=("Arial", 10, "bold")
        )

    def render_level_select(self):
        self.canvas.create_rectangle(0, 0, WIN_W, WIN_H, fill="#14213d")
        self.canvas.create_text(WIN_W / 2.0, 42.0, text="SEVİYELER TABLOSU", fill="#ffd166", font=("Arial", 24, "bold"))

        row_y_start = 105.0
        row_gap = 96.0
        btn_w = 56.0
        btn_h = 40.0
        col_gap = 10.0
        start_x = 175.0

        for w_idx in (1, 2, 3):
            y = row_y_start + (w_idx - 1) * row_gap
            wname = str(WORLDS[w_idx]["name"]).upper()
            wcol = str(WORLDS[w_idx]["top"])
            self.canvas.create_rectangle(36.0, y - 22.0, 152.0, y + 22.0, fill=wcol, outline="#ffffff", width=2)
            self.canvas.create_text(94.0, y, text=wname, fill="#ffffff", font=("Arial", 13, "bold"))

            for lv in range(1, 11):
                cx = start_x + (lv - 1) * (btn_w + col_gap) + btn_w / 2.0
                unlocked = self.is_level_unlocked(w_idx, lv)
                if unlocked:
                    label = f"{lv}" if lv < 10 else "BOSS"
                    bg = "#9d0208" if lv == 10 else "#2a9d8f"
                    self.draw_btn(
                        cx, y, btn_w, btn_h, label, bg,
                        lambda w=w_idx, l=lv: self.start_specific_level(w, l),
                        font_size=10 if lv == 10 else 13,
                    )
                else:
                    x1 = cx - btn_w / 2.0
                    y1 = y - btn_h / 2.0
                    x2 = cx + btn_w / 2.0
                    y2 = y + btn_h / 2.0
                    self.canvas.create_rectangle(x1, y1, x2, y2, fill="#2b2d42", outline="#6c757d", width=2)
                    self.canvas.create_text(cx, y, text="🔒", fill="#adb5bd", font=("Arial", 12))

        self.draw_btn(WIN_W / 2.0 - 125.0, float(WIN_H - 52), 205.0, 42.0, "ANA MENÜ", "#457b9d", lambda: self.set_state("MENU"))
        self.draw_btn(WIN_W / 2.0 + 125.0, float(WIN_H - 52), 205.0, 42.0, "İLERLEMEYİ SIFIRLA", "#e63946", self.reset_progress, font_size=11)

    def render_char_select(self):
        self.canvas.create_rectangle(0, 0, WIN_W, WIN_H, fill="#14213d")
        self.canvas.create_text(WIN_W / 2.0, 38.0, text="KARAKTERİNİ SEÇ / SATIN AL", fill="#ffd166", font=("Arial", 24, "bold"))
        self.canvas.create_text(WIN_W / 2.0, 68.0, text=f"Mevcut Jeton: {self.coins}", fill="#90e0ef", font=("Arial", 13, "bold"))

        card_w = 186.0
        gap = 18.0
        total_w = len(CHARACTERS) * card_w + (len(CHARACTERS) - 1) * gap
        start_x = (float(WIN_W) - total_w) / 2.0

        for i, ch in enumerate(CHARACTERS):
            x = start_x + i * (card_w + gap)
            y = 95.0
            unlocked = self.is_char_unlocked(ch)
            selected = (i == self.selected_char_idx and unlocked)
            outline = "#ffd166" if selected else ("#2a9d8f" if unlocked else "#6c757d")
            fill_col = "#1b263b" if unlocked else "#252938"

            self.canvas.create_rectangle(
                x, y, x + card_w, y + 262.0,
                fill=fill_col, outline=outline, width=4 if selected else 2
            )

            cid = str(ch["id"])
            if cid in self.custom_images:
                self.canvas.create_image(x + card_w / 2.0, y + 62.0, image=self.custom_images[cid])
            else:
                self.draw_pixel_char(x + card_w / 2.0 - 16.0, y + 34.0, 32.0, 42.0, str(ch["color"]), str(ch["hat"]), 1)

            self.canvas.create_text(x + card_w / 2.0, y + 106.0, text=str(ch["name"]), fill="#ffffff", font=("Arial", 13, "bold"))
            self.canvas.create_text(x + card_w / 2.0, y + 128.0, text=f'"{ch["nickname"]}"', fill="#ffd166", font=("Arial", 9, "italic"))
            self.canvas.create_text(x + card_w / 2.0, y + 154.0, text=str(ch["desc"]), fill="#e0e1dd", font=("Arial", 10))
            self.canvas.create_text(
                x + card_w / 2.0, y + 178.0,
                text=f"Hız: {ch['speed']}  Zıplama: {abs(float(ch['jump']))}",
                fill="#a8dadc", font=("Arial", 9)
            )

            price = int(ch["price"])
            if unlocked:
                status_txt = "SEÇİLDİ" if selected else "AÇIK (SEÇ)"
                status_bg = "#2a9d8f" if selected else "#457b9d"
            else:
                can_buy = self.coins >= price
                status_txt = f"🔒 {price} JETON AL"
                status_bg = "#f4a261" if can_buy else "#495057"

            self.canvas.create_rectangle(x + 16.0, y + 204.0, x + card_w - 16.0, y + 242.0, fill=status_bg, outline="#ffffff", width=1)
            self.canvas.create_text(x + card_w / 2.0, y + 223.0, text=status_txt, fill="#ffffff", font=("Arial", 10, "bold"))

            self.clickable_areas.append((x, y, x + card_w, y + 262.0, lambda idx=i: self.select_or_buy_character(idx)))

        self.draw_btn(WIN_W / 2.0 - 120.0, 412.0, 200.0, 44.0, "OYUNA BAŞLA", "#2a9d8f", self.start_new_game)
        self.draw_btn(WIN_W / 2.0 + 120.0, 412.0, 200.0, 44.0, "SEVİYELER", "#f4a261", lambda: self.set_state("LEVEL_SELECT"))
        self.canvas.create_text(
            WIN_W / 2.0, 475.0,
            text="Kontroller: Ok Tuşları/WASD = Hareket & Zıpla  |  F/X = Ateş Topu  |  P/ESC = Duraklat",
            fill="#a8dadc", font=("Arial", 10)
        )

    def draw_pixel_char(self, x, y, w, h, color, hat, facing):
        self.canvas.create_rectangle(x, y, x + w, y + h * 0.28, fill=hat, outline="#111111")
        self.canvas.create_rectangle(x + w * 0.1, y + h * 0.28, x + w * 0.9, y + h * 0.56, fill="#ffcdb2", outline="#111111")
        ex = x + w * 0.65 if facing > 0 else x + w * 0.25
        self.canvas.create_rectangle(ex, y + h * 0.35, ex + 4.0, y + h * 0.45, fill="#111111")
        self.canvas.create_rectangle(x + w * 0.08, y + h * 0.56, x + w * 0.92, y + h * 0.85, fill=color, outline="#111111")
        self.canvas.create_rectangle(x + w * 0.05, y + h * 0.85, x + w * 0.45, y + h, fill="#3d2c2e", outline="#111111")
        self.canvas.create_rectangle(x + w * 0.55, y + h * 0.85, x + w * 0.95, y + h, fill="#3d2c2e", outline="#111111")

    def draw_boss(self, b, sx):
        col = "#ffffff" if float(b["hurt_timer"]) > 0.0 else "#9d0208"
        w = float(b["w"])
        h = float(b["h"])
        y = float(b["y"])

        spike_col = "#dee2e6"
        self.canvas.create_polygon(sx - 8.0, y + 18.0, sx, y + 11.0, sx, y + 25.0, fill=spike_col, outline="#111111")
        self.canvas.create_polygon(sx - 8.0, y + h - 18.0, sx, y + h - 25.0, sx, y + h - 11.0, fill=spike_col, outline="#111111")
        self.canvas.create_polygon(sx + w + 8.0, y + 18.0, sx + w, y + 11.0, sx + w, y + 25.0, fill=spike_col, outline="#111111")
        self.canvas.create_polygon(sx + w + 8.0, y + h - 18.0, sx + w, y + h - 25.0, sx + w, y + h - 11.0, fill=spike_col, outline="#111111")

        self.canvas.create_polygon(sx + 8.0, y + 6.0, sx + 16.0, y - 12.0, sx + 24.0, y + 6.0, fill="#ffd166", outline="#111111")
        self.canvas.create_polygon(sx + w - 24.0, y + 6.0, sx + w - 16.0, y - 12.0, sx + w - 8.0, y + 6.0, fill="#ffd166", outline="#111111")

        self.canvas.create_rectangle(sx, y, sx + w, y + h, fill=col, outline="#ffd166", width=3)

        look_dir = -1.0 if float(b["vx"]) < 0.0 else 1.0
        eye_shift = look_dir * 5.0
        left_eye_x = sx + 13.0 + eye_shift
        right_eye_x = sx + w - 25.0 + eye_shift
        eye_y = y + 17.0

        self.canvas.create_rectangle(left_eye_x, eye_y, left_eye_x + 12.0, eye_y + 12.0, fill="#ffffff", outline="#111111")
        self.canvas.create_rectangle(right_eye_x, eye_y, right_eye_x + 12.0, eye_y + 12.0, fill="#ffffff", outline="#111111")
        self.canvas.create_rectangle(left_eye_x + 4.0, eye_y + 3.0, left_eye_x + 9.0, eye_y + 9.0, fill="#e63946")
        self.canvas.create_rectangle(right_eye_x + 4.0, eye_y + 3.0, right_eye_x + 9.0, eye_y + 9.0, fill="#e63946")

        self.canvas.create_line(left_eye_x - 2.0, eye_y - 4.0, left_eye_x + 14.0, eye_y + 1.0, fill="#111111", width=3)
        self.canvas.create_line(right_eye_x - 2.0, eye_y + 1.0, right_eye_x + 14.0, eye_y - 4.0, fill="#111111", width=3)

        mouth_x1 = sx + 11.0 + eye_shift * 0.5
        mouth_x2 = sx + w - 11.0 + eye_shift * 0.5
        mouth_y1 = y + 42.0
        mouth_y2 = y + 61.0
        self.canvas.create_rectangle(mouth_x1, mouth_y1, mouth_x2, mouth_y2, fill="#2b0000", outline="#111111", width=2)

        tooth_w = (mouth_x2 - mouth_x1) / 4.0
        for idx in range(4):
            tx = mouth_x1 + idx * tooth_w
            if idx % 2 == 0:
                self.canvas.create_polygon(tx + 2.0, mouth_y1, tx + tooth_w / 2.0, mouth_y1 + 7.0, tx + tooth_w - 2.0, mouth_y1, fill="#ffffff")
            else:
                self.canvas.create_polygon(tx + 2.0, mouth_y2, tx + tooth_w / 2.0, mouth_y2 - 7.0, tx + tooth_w - 2.0, mouth_y2, fill="#ffffff")

        bw = 72.0
        self.canvas.create_rectangle(sx - 3.0, y - 21.0, sx - 3.0 + bw, y - 12.0, fill="#222222")
        ratio = max(0.0, float(b["hp"]) / max(1.0, float(b["max_hp"])))
        self.canvas.create_rectangle(sx - 3.0, y - 21.0, sx - 3.0 + bw * ratio, y - 12.0, fill="#e63946")

    def render_world(self):
        th = WORLDS[self.world]
        cx = float(self.cam_x)
        ground_y = float(WIN_H - TILE * 2)
        self.canvas.create_rectangle(0, 0, WIN_W, WIN_H, fill=str(th["bg"]))

        if self.world == 1:
            self.canvas.create_oval(WIN_W - 125.0, 62.0, WIN_W - 75.0, 112.0, fill="#ffd166", outline="#f4a261", width=2)
            cloud_col = "#f8f9fa"
        elif self.world == 2:
            self.canvas.create_oval(WIN_W - 120.0, 66.0, WIN_W - 80.0, 106.0, fill="#90e0ef", outline="")
            cloud_col = "#4a4e69"
        else:
            self.canvas.create_oval(WIN_W - 122.0, 64.0, WIN_W - 82.0, 104.0, fill="#f1faee", outline="")
            cloud_col = "#6c757d"

        for i in range(6):
            clx = ((i * 185.0 + self.anim_tick * 16.0 - cx * 0.15) % (WIN_W + 150.0)) - 95.0
            cly = 68.0 + (i % 2) * 34.0
            self._draw_cloud(clx, cly, 0.8 + (i % 2) * 0.18, cloud_col)

        self._draw_background_scenery(cx, ground_y)

        for (tx, ty, tw, thh, _) in self.tiles:
            sx = tx - cx
            if -TILE <= sx <= WIN_W + TILE:
                self.canvas.create_rectangle(sx, ty, sx + tw, ty + thh, fill=str(th["ground"]), outline="#222222")
                self.canvas.create_rectangle(sx, ty, sx + tw, ty + 9.0, fill=str(th["top"]), outline="")

        for mp in self.moving_plats:
            sx = float(mp["x"]) - cx
            self.canvas.create_rectangle(sx, float(mp["y"]), sx + float(mp["w"]), float(mp["y"]) + float(mp["h"]), fill="#f4a261", outline="#111111", width=2)

        for b in self.blocks:
            sx = float(b["x"]) - cx
            sy = float(b["y"]) - float(b["bump"])
            if -TILE <= sx <= WIN_W + TILE:
                if b["kind"] == "surprise":
                    col = "#6c757d" if bool(b["used"]) else "#ffd166"
                    self.canvas.create_rectangle(sx, sy, sx + float(b["w"]), sy + float(b["h"]), fill=col, outline="#111111", width=2)
                    if not bool(b["used"]):
                        self.canvas.create_text(sx + TILE / 2.0, sy + TILE / 2.0, text="?", fill="#7f4f24", font=("Arial", 16, "bold"))
                else:
                    self.canvas.create_rectangle(sx, sy, sx + float(b["w"]), sy + float(b["h"]), fill=str(th["brick"]), outline="#111111", width=2)

        for (sx, sy, sw, sh) in self.spikes:
            dx = sx - cx
            self.canvas.create_polygon(dx, sy + sh, dx + sw / 2.0, sy, dx + sw, sy + sh, fill="#dee2e6", outline="#111111")

        for c in self.coin_items:
            if not bool(c["collected"]):
                sx = float(c["x"]) - cx
                cy = float(c["y"])
                self.canvas.create_oval(sx - 8.0, cy - 11.0, sx + 8.0, cy + 11.0, fill="#ffd166", outline="#b58900", width=2)

        for hr in self.heart_items:
            if not bool(hr["collected"]):
                sx = float(hr["x"]) - cx
                cy = float(hr["y"]) + math.sin(self.anim_tick * 5.0) * 3.0
                self._draw_heart(sx, cy, size=12.0)

        for pw in self.powerups:
            if bool(pw["alive"]):
                sx = float(pw["x"]) - cx
                sy = float(pw["y"])
                col = "#e63946" if pw["type"] == "mushroom" else "#ff9f1c"
                self.canvas.create_oval(sx, sy, sx + float(pw["w"]), sy + float(pw["h"]), fill=col, outline="#ffffff", width=2)

        g = self.goal
        gx = float(g["x"]) - cx
        gy = float(g["y"])
        gh = float(g["h"])
        if g["type"] == "flag":
            self.canvas.create_rectangle(gx + 5.0, gy, gx + 11.0, gy + gh, fill="#dee2e6", outline="#111111")
            self.canvas.create_polygon(gx + 11.0, gy + 5.0, gx + 52.0, gy + 20.0, gx + 11.0, gy + 35.0, fill="#e63946", outline="#111111")
        else:
            self.canvas.create_rectangle(gx, gy + 36.0, gx + 48.0, gy + gh, fill="#6f1d1b", outline="#ffd166", width=3)

        for en in self.enemies:
            if bool(en["alive"]):
                sx = float(en["x"]) - cx
                sy = float(en["y"])
                ew = float(en["w"])
                eh = float(en["h"])
                etype = str(en["type"])
                if etype == "flyer":
                    self._draw_bird_enemy(sx, sy, ew, eh, float(en["vx"]), float(en["anim"]))
                else:
                    self._draw_ground_enemy(sx, sy, ew, eh, etype, float(en["vx"]), float(en["anim"]))

        if self.boss is not None and bool(self.boss["alive"]):
            self.draw_boss(self.boss, float(self.boss["x"]) - cx)

        for fb in self.fireballs:
            if bool(fb["alive"]):
                sx = float(fb["x"]) - cx
                sy = float(fb["y"])
                r = float(fb["r"])
                self.canvas.create_oval(sx - r, sy - r, sx + r, sy + r, fill="#ff6b00", outline="#ffd166", width=2)

        p = self.player
        if int(float(p["invuln"]) * 12.0) % 2 == 0:
            px = float(p["x"]) - cx
            py = float(p["y"])
            pw_box = float(p["w"])
            ph_box = float(p["h"])
            cid = str(self.char["id"])
            if cid in self.custom_images:
                self.canvas.create_image(px + pw_box / 2.0, py + ph_box / 2.0, image=self.custom_images[cid])
            else:
                col = "#ff9f1c" if bool(p["fire"]) else str(self.char["color"])
                self.draw_pixel_char(px, py, pw_box, ph_box, col, str(self.char["hat"]), int(p["facing"]))

        for pt in self.particles:
            sx = float(pt["x"]) - cx
            sy = float(pt["y"])
            s = float(pt["size"])
            self.canvas.create_rectangle(sx, sy, sx + s, sy + s, fill=str(pt["color"]), outline="")

        if self.boss_confetti_timer > 0.0:
            self.canvas.create_text(
                WIN_W / 2.0, 105.0,
                text="BOSS YENİLDİ! ZAFER!",
                fill="#ffd166", font=("Arial", 24, "bold")
            )

    def render_hud(self):
        self.canvas.create_rectangle(0, 0, WIN_W, 44.0, fill="#111111", outline="#333333")
        wname = str(WORLDS[self.world]["name"]).upper()
        hearts = "♥" * max(0, int(self.lives))
        hud_left = f"SKOR: {self.score}  JETON: {self.coins}  CAN: {hearts}"
        hud_mid = f"{wname} {self.world}-{self.level} | SÜRE: {int(max(0.0, self.time_left))}"
        self.canvas.create_text(12.0, 22.0, text=hud_left, anchor="w", fill="#ffffff", font=("Arial", 11, "bold"))
        self.canvas.create_text(WIN_W / 2.0 - 15.0, 22.0, text=hud_mid, fill="#ffd166", font=("Arial", 11, "bold"))

        self.draw_btn(WIN_W - 228.0, 22.0, 82.0, 28.0, "YENİDEN", "#00b4d8", self.restart_current_level, font_size=9)
        self.draw_btn(WIN_W - 140.0, 22.0, 84.0, 28.0, "SEVİYELER", "#f4a261", lambda: self.set_state("LEVEL_SELECT"), font_size=9)
        self.draw_btn(WIN_W - 52.0, 22.0, 78.0, 28.0, "ÇIKIŞ", "#e63946", lambda: self.set_state("MENU"), font_size=9)

    def render_overlay(self, title, subtitle, buttons):
        self.canvas.create_rectangle(0, 0, WIN_W, WIN_H, fill="#111111")
        self.canvas.create_text(WIN_W / 2.0, 145.0, text=str(title), fill="#ffd166", font=("Arial", 32, "bold"))
        self.canvas.create_text(WIN_W / 2.0, 192.0, text=str(subtitle), fill="#ffffff", font=("Arial", 14))
        y = 255.0
        for (txt, col, act) in buttons:
            self.draw_btn(WIN_W / 2.0, y, 210.0, 44.0, txt, col, act)
            y += 56.0


if __name__ == "__main__":
    root = tk.Tk()
    MarioGame(root)
    root.mainloop()
