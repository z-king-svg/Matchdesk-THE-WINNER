import math
import random
import logging
import sys
import tkinter as tk
from settings import (
    ACCENT,
    APP_VERSION,
    BG,
    CARD_ALT,
    MUTED,
    TEXT,
    get_script_dir,
)


class SplashScreen(tk.Toplevel):
    def __init__(self, parent, on_complete):
        super().__init__(parent)
        self.on_complete = on_complete

        self.overrideredirect(True)
        self.configure(bg=BG)

        self.width = self.winfo_screenwidth()
        self.height = self.winfo_screenheight()
        self.geometry(f"{self.width}x{self.height}+0+0")

        self.scale = min(self.width, self.height) / 900.0

        self.canvas = tk.Canvas(
            self,
            width=self.width,
            height=self.height,
            bg=BG,
            highlightthickness=0,
        )
        self.canvas.pack(fill="both", expand=True)

        self.bind("<Button-1>", lambda e: self.finish())
        self.bind("<Key>", lambda e: self.finish())

        self.players_dir = get_script_dir() / "players"
        self.sound_playing = False
        self.bg_photos = []
        self._load_background_photos()

        self.frame = 0
        self.impact_frame = 10
        self.total_frames = 125
        self.running = True

        self.sparks = []
        self.shockwaves = []
        self.shake_energy = 0.0

        self._play_intro()
        self.animate()

    def _load_background_photos(self):
        directory = self.players_dir
        logging.info("Папка фотографий: %s", directory)
        try:
            from PIL import Image, ImageTk
            files = [p for p in directory.iterdir() if p.is_file()
                     and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".tif", ".tiff"}]
        except (ImportError, OSError) as exc:
            logging.warning("Загружено 0 фото: %s", exc)
            return
        random.shuffle(files)

        quadrants = [
            (-self.width * 0.33, -self.height * 0.22, -4.5, 0.22),
            (self.width * 0.33, -self.height * 0.22, 4.0, 0.22),
            (-self.width * 0.32, self.height * 0.24, 3.5, 0.20),
            (self.width * 0.32, self.height * 0.24, -4.0, 0.20),
        ]

        resample_filter = getattr(Image, "Resampling", Image).LANCZOS if hasattr(Image, "Resampling") else getattr(Image, "LANCZOS", 1)

        for fpath in files:
            idx = len(self.bg_photos)
            if idx == len(quadrants):
                break
            try:
                with Image.open(fpath) as img:
                    img = img.convert("RGBA")
                    target_w = int(random.uniform(360, 440) * self.scale)
                    img.thumbnail((target_w, target_w), resample_filter)

                    ox, oy, base_angle, alpha_pct = quadrants[idx]
                    angle = base_angle + random.uniform(-1.5, 1.5)

                    try:
                        bicubic = getattr(Image, "Resampling", Image).BICUBIC if hasattr(Image, "Resampling") else getattr(Image, "BICUBIC", 3)
                        img = img.rotate(angle, expand=True, resample=bicubic)
                    except Exception:
                        img = img.rotate(angle, expand=True)

                    r, g, b, a = img.split()
                    a = a.point(lambda p: int(p * alpha_pct))
                    img.putalpha(a)

                    photo = ImageTk.PhotoImage(img)
                    self.bg_photos.append({
                        "photo": photo,
                        "ox": ox,
                        "oy": oy
                    })
            except (OSError, ValueError, tk.TclError, Image.DecompressionBombError) as exc:
                logging.warning("Пропущено фото %s: %s", fpath, exc)
        logging.info("Загружено фото: %d", len(self.bg_photos))

    def _play_intro(self):
        if sys.platform == "win32":
            import winsound
            sound = self.players_dir / "intro.wav"
            if sound.is_file():
                try:
                    winsound.PlaySound(str(sound), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
                    self.sound_playing = True
                except RuntimeError as exc:
                    logging.warning("Ошибка звука %s: %s", sound, exc)
            else:
                logging.info("Звук отсутствует: %s", sound)

    def animate(self):
        if not self.running or not self.winfo_exists():
            return

        self.canvas.delete("all")

        shake_x, shake_y = 0.0, 0.0
        if self.shake_energy > 0.1:
            shake_x = random.uniform(-self.shake_energy, self.shake_energy)
            shake_y = random.uniform(-self.shake_energy, self.shake_energy)
            self.shake_energy *= 0.72

        cx = self.width / 2 + shake_x
        cy = (self.height / 2 - 40 * self.scale) + shake_y

        for item in self.bg_photos:
            px = cx + item["ox"]
            py = cy + item["oy"]
            self.canvas.create_image(px, py, image=item["photo"], anchor="center")

        if self.frame < self.impact_frame:
            prog = self.frame / float(self.impact_frame)
            offset_x = math.pow(1.0 - prog, 2.5) * (450.0 * self.scale)

            trail_len = (1.0 - prog) * (70.0 * self.scale)
            for i in range(1, 4):
                t_off = offset_x + i * trail_len * 0.35
                self._draw_cup_half(cx - t_off, cy, side=-1, mode="trail")
                self._draw_cup_half(cx + t_off, cy, side=1, mode="trail")

            self._draw_cup_half(cx - offset_x, cy, side=-1, mode="steel")
            self._draw_cup_half(cx + offset_x, cy, side=1, mode="steel")

            if random.random() < 0.7:
                self.sparks.append({
                    "x": cx - offset_x + random.uniform(-15, 15),
                    "y": cy + random.uniform(-50, 50),
                    "vx": random.uniform(-8, -3),
                    "vy": random.uniform(-3, 3),
                    "life": 16, "max_life": 16,
                    "color": ACCENT, "size": 2.5 * self.scale, "drag": 0.9, "gravity": 0.1
                })
                self.sparks.append({
                    "x": cx + offset_x + random.uniform(-15, 15),
                    "y": cy + random.uniform(-50, 50),
                    "vx": random.uniform(3, 8),
                    "vy": random.uniform(-3, 3),
                    "life": 16, "max_life": 16,
                    "color": ACCENT, "size": 2.5 * self.scale, "drag": 0.9, "gravity": 0.1
                })

        elif self.frame == self.impact_frame:
            offset_x = 0.0
            self.shake_energy = 22.0 * self.scale

            for _ in range(110):
                angle = random.uniform(0, math.pi * 2)
                speed = random.uniform(6.0, 32.0) * self.scale
                color = random.choice(["#FFFFFF", "#FEF08A", "#FF462D", "#F59E0B", "#FF6B4A", "#FFFFFF"])
                self.sparks.append({
                    "x": cx,
                    "y": cy + random.uniform(-80, 70),
                    "vx": math.cos(angle) * speed,
                    "vy": math.sin(angle) * speed - random.uniform(2, 6) * self.scale,
                    "life": random.randint(25, 50),
                    "max_life": 50,
                    "color": color,
                    "size": random.uniform(2.5, 5.0) * self.scale,
                    "drag": random.uniform(0.92, 0.96),
                    "gravity": 0.4 * self.scale
                })

            self.shockwaves.append({"radius": 10.0, "max": 380.0 * self.scale, "color": "#FFFFFF", "width": 5})
            self.shockwaves.append({"radius": 4.0, "max": 280.0 * self.scale, "color": ACCENT, "width": 8})

            seam_h = 220 * self.scale
            self.canvas.create_line(cx, cy - seam_h, cx, cy + seam_h, fill="#FFFFFF", width=int(12 * self.scale))
            self.canvas.create_oval(cx - 50 * self.scale, cy - 50 * self.scale, cx + 50 * self.scale, cy + 50 * self.scale, fill="#FFFFFF", outline=ACCENT, width=4)

            self._draw_cup_half(cx, cy, side=-1, mode="gold")
            self._draw_cup_half(cx, cy, side=1, mode="gold")

        else:
            post_prog = min(1.0, (self.frame - self.impact_frame) / 20.0)
            self._draw_cup_half(cx, cy, side=-1, mode="gold", shine=post_prog)
            self._draw_cup_half(cx, cy, side=1, mode="gold", shine=post_prog)

            if self.frame - self.impact_frame < 12:
                fade = 1.0 - (self.frame - self.impact_frame) / 12.0
                h = 180 * self.scale * fade
                self.canvas.create_line(cx, cy - h, cx, cy + h, fill="#FFFFFF", width=int(5 * self.scale * fade) or 1)

        for sw in list(self.shockwaves):
            sw["radius"] += (sw["max"] - sw["radius"]) * 0.18
            alpha = max(0, 1.0 - sw["radius"] / sw["max"])
            if alpha <= 0.04:
                self.shockwaves.remove(sw)
                continue
            r = sw["radius"]
            w = max(1, int(sw["width"] * alpha))
            self.canvas.create_oval(cx - r, cy - r * 0.65, cx + r, cy + r * 0.65, outline=sw["color"], width=w)

        for p in list(self.sparks):
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["vx"] *= p["drag"]
            p["vy"] += p["gravity"]
            p["life"] -= 1

            if p["life"] <= 0:
                self.sparks.remove(p)
                continue

            streak_len = 1.8
            tail_x = p["x"] - p["vx"] * streak_len
            tail_y = p["y"] - p["vy"] * streak_len
            thickness = max(1, int(p["size"] * (p["life"] / float(p["max_life"]))))
            self.canvas.create_line(p["x"], p["y"], tail_x, tail_y, fill=p["color"], width=thickness)

        if self.frame > 22:
            txt_alpha = min(1.0, (self.frame - 22) / 20.0)
            txt_color = TEXT if txt_alpha > 0.8 else MUTED

            text_y = cy + 130 * self.scale
            sub_y = cy + 165 * self.scale

            self.canvas.create_text(
                cx, text_y,
                text="CYBERSPORT.KING",
                fill=txt_color,
                font=("Segoe UI", int(22 * self.scale), "bold"),
            )
            self.canvas.create_text(
                cx, sub_y,
                text=f"ТУРНИРНЫЙ ГЕНЕРАТОР СЕТОК • v{APP_VERSION}",
                fill=ACCENT,
                font=("Consolas", int(11 * self.scale)),
            )

            bar_w = int(380 * self.scale)
            bar_h = int(4 * self.scale)
            bx = cx - bar_w / 2
            by = cy + 205 * self.scale

            self.canvas.create_rectangle(bx, by, bx + bar_w, by + bar_h, fill=CARD_ALT, outline="")
            load_prog = min(1.0, (self.frame - 22) / float(self.total_frames - 22))
            self.canvas.create_rectangle(bx, by, bx + bar_w * load_prog, by + bar_h, fill=ACCENT, outline="")

            status_msg = "ИНИЦИАЛИЗАЦИЯ ТУРНИРНОЙ СИСТЕМЫ..." if self.frame < 55 else "ЗАГРУЗКА ПРЕСЕТОВ И ФОРМАТОВ..." if self.frame < 95 else "ГОТОВО К СТАРТУ"
            self.canvas.create_text(
                cx, cy + 230 * self.scale,
                text=status_msg,
                fill=MUTED,
                font=("Consolas", int(9 * self.scale)),
            )

        self.frame += 1
        if self.frame >= self.total_frames:
            self.after(200, self.finish)
        else:
            self.after(20, self.animate)

    def _draw_cup_half(self, cx, cy, side=1, mode="gold", shine=1.0):
        s = side
        sc = self.scale

        if mode == "trail":
            c_base, c_body, c_light, c_rim, c_handle, outline_c = "#0F131C", "#141926", "#1B2335", "#242E45", "#141926", "#1B2233"
        elif mode == "steel":
            c_base, c_body, c_light, c_rim, c_handle, outline_c = "#1C202C", "#313849", "#5A657D", "#8E9BB5", "#414B60", ACCENT
        else:
            c_base, c_body, c_light, c_rim, c_handle, outline_c = "#181B24", "#B45309", "#F59E0B", "#FEF08A", "#D97706", "#FDE68A"

        handle_poly = [
            cx + s * (42 * sc), cy - (44 * sc),
            cx + s * (72 * sc), cy - (54 * sc),
            cx + s * (88 * sc), cy - (36 * sc),
            cx + s * (90 * sc), cy - (8 * sc),
            cx + s * (82 * sc), cy + (20 * sc),
            cx + s * (64 * sc), cy + (38 * sc),
            cx + s * (34 * sc), cy + (30 * sc),
            cx + s * (32 * sc), cy + (24 * sc),
            cx + s * (58 * sc), cy + (30 * sc),
            cx + s * (74 * sc), cy + (14 * sc),
            cx + s * (78 * sc), cy - (8 * sc),
            cx + s * (76 * sc), cy - (28 * sc),
            cx + s * (62 * sc), cy - (44 * sc),
            cx + s * (42 * sc), cy - (36 * sc),
        ]
        self.canvas.create_polygon(handle_poly, fill=c_handle, outline=outline_c, width=max(1, int(1.5 * sc)))

        plinth_pts = [
            cx, cy + (68 * sc),
            cx + s * (46 * sc), cy + (68 * sc),
            cx + s * (50 * sc), cy + (86 * sc),
            cx, cy + (86 * sc),
        ]
        self.canvas.create_polygon(plinth_pts, fill=c_base, outline="#333A4A", width=max(1, int(2 * sc)))

        if mode == "gold":
            plate_pts = [
                cx, cy + (72 * sc),
                cx + s * (44 * sc), cy + (72 * sc),
                cx + s * (46 * sc), cy + (82 * sc),
                cx, cy + (82 * sc),
            ]
            self.canvas.create_polygon(plate_pts, fill="#D97706", outline=outline_c, width=max(1, int(sc)))

        foot_pts = [
            cx, cy + (56 * sc),
            cx + s * (24 * sc), cy + (56 * sc),
            cx + s * (36 * sc), cy + (68 * sc),
            cx, cy + (68 * sc),
        ]
        self.canvas.create_polygon(foot_pts, fill=c_body, outline=outline_c, width=max(1, int(sc)))

        chalice_pts = [
            cx, cy - (52 * sc),
            cx + s * (52 * sc), cy - (52 * sc),
            cx + s * (53 * sc), cy - (40 * sc),
            cx + s * (50 * sc), cy - (18 * sc),
            cx + s * (44 * sc), cy + (4 * sc),
            cx + s * (34 * sc), cy + (24 * sc),
            cx + s * (22 * sc), cy + (38 * sc),
            cx + s * (13 * sc), cy + (46 * sc),
            cx + s * (11 * sc), cy + (50 * sc),
            cx + s * (13 * sc), cy + (56 * sc),
            cx, cy + (56 * sc),
        ]
        self.canvas.create_polygon(chalice_pts, fill=c_body, outline=outline_c, width=max(1, int(2 * sc)))

        lustre_pts = [
            cx, cy - (50 * sc),
            cx + s * (32 * sc), cy - (50 * sc),
            cx + s * (31 * sc), cy - (22 * sc),
            cx + s * (24 * sc), cy + (6 * sc),
            cx + s * (14 * sc), cy + (26 * sc),
            cx + s * (8 * sc), cy + (44 * sc),
            cx, cy + (48 * sc),
        ]
        self.canvas.create_polygon(lustre_pts, fill=c_light, outline="")

        if mode == "gold":
            glint_pts = [
                cx, cy - (48 * sc),
                cx + s * (14 * sc), cy - (48 * sc),
                cx + s * (13 * sc), cy - (18 * sc),
                cx + s * (9 * sc), cy + (10 * sc),
                cx, cy + (32 * sc),
            ]
            self.canvas.create_polygon(glint_pts, fill="#FEF08A", outline="")

        rim_band = [
            cx, cy - (56 * sc),
            cx + s * (52 * sc), cy - (56 * sc),
            cx + s * (52 * sc), cy - (50 * sc),
            cx, cy - (50 * sc),
        ]
        self.canvas.create_polygon(rim_band, fill=c_rim, outline=outline_c, width=max(1, int(sc)))

        cavity_pts = [
            cx, cy - (54 * sc),
            cx + s * (46 * sc), cy - (54 * sc),
            cx + s * (38 * sc), cy - (50 * sc),
            cx, cy - (50 * sc),
        ]
        self.canvas.create_polygon(cavity_pts, fill="#78350F" if mode == "gold" else "#0F172A", outline="")

    def finish(self):
        if not self.running:
            return
        self.running = False
        if self.sound_playing:
            import winsound
            winsound.PlaySound(None, 0)
        self.destroy()
        self.on_complete()
