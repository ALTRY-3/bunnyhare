import tkinter as tk
from PIL import Image, ImageTk, ImageOps
import random
import os
import tkinter.font as tkFont
# --- SOUND SUPPORT ---
try:
    import pygame
    # only initialize the mixer to avoid initializing pygame's display subsystem
    pygame.mixer.init()
    SOUND_ENABLED = True
except Exception as e:
    print(f"⚠ Sound disabled: {e}")
    SOUND_ENABLED = False

# Quick test toggle: set to True to disable all sound-related code (helps debug GUI issues)
TEST_DISABLE_SOUND = False
if TEST_DISABLE_SOUND:
    SOUND_ENABLED = False

# === CONFIG ===
GOAL = 100
TURTLE_SPEED = 3
BUNNY_SPEED = 5
FONT_PATH = "arcadeclassic/ARCADECLASSIC.TTF"

class RaceGame:
    def __init__(self, root):
        self.root = root
        self.root.title("🐢 TURTLE vs 🐇 BUNNY RACE")
        self.root.geometry("650x350+0+0")
        self.root.configure(bg="#000000")
        self.root.resizable(False, False)
        # --- SOUND FILES ---
        self.sounds = {}
        if SOUND_ENABLED:
            self.sounds = {
                "run": self.load_sound("run.wav"),
                "bump": self.load_sound("bump.wav"),
                "win": self.load_sound("win.wav"),
                "button": self.load_sound("button_click.wav"),
                "bgm": self.load_sound("background_music.mp3", music=True),
                "countdown": self.load_sound("countdown.mp3")
            }
            self.play_bgm()
        # === FONT SETUP ===
        self.has_custom_font = False
        if os.path.exists(FONT_PATH):
            try:
                from ctypes import windll
                FR_PRIVATE = 0x10
                FR_NOT_ENUM = 0x20
                windll.gdi32.AddFontResourceExW(FONT_PATH, FR_PRIVATE, 0)
                self.has_custom_font = True
                self.arcade_font = ("ArcadeClassic", 15)
                self.title_font = ("ArcadeClassic", 18, "bold")
            except Exception as e:
                print(f"⚠ Failed to load custom font: {e}")
                self.arcade_font = ("Arial", 14)
                self.title_font = ("Arial", 18, "bold")
        else:
            print("⚠ Font file not found:", FONT_PATH)
            self.arcade_font = ("Arial", 14)
            self.title_font = ("Arial", 18, "bold")

        if self.has_custom_font:
            self.finish_font = ("ArcadeClassic", 28, "bold")
        else:
            self.finish_font = ("Arial", 24, "bold")
        # === CANVAS ===
        self.canvas_width = 650
        self.canvas_height = 350
        self.canvas = tk.Canvas(root, width=self.canvas_width, height=self.canvas_height,
                                highlightthickness=0, bd=0, bg="#000000")
        self.canvas.pack(fill="both", expand=True)

        # === BACKGROUND ===
        try:
            bg_image = Image.open("bg.png")
            canvas_width, canvas_height = self.canvas_width, self.canvas_height
            bg_ratio = bg_image.width / bg_image.height
            canvas_ratio = canvas_width / canvas_height

            if bg_ratio > canvas_ratio:
                new_height = canvas_height
                new_width = int(bg_ratio * new_height)
            else:
                new_width = canvas_width
                new_height = int(new_width / bg_ratio)

            bg_image = bg_image.resize((new_width, new_height))
            left = (new_width - canvas_width) / 2
            top = (new_height - canvas_height) / 2
            right = left + canvas_width
            bottom = top + canvas_height
            bg_image = bg_image.crop((left, top, right, bottom))

            self.bg_photo = ImageTk.PhotoImage(bg_image)
            self.canvas.create_image(0, 0, image=self.bg_photo, anchor="nw")
        except Exception as e:
            print("⚠ Could not load bg.png:", e)

        # === FRAME BORDER ===
        try:
            frame_img = Image.open("border.png").resize((self.canvas_width, self.canvas_height))
            self.frame_photo = ImageTk.PhotoImage(frame_img)
            self.canvas.create_image(0, 0, image=self.frame_photo, anchor="nw")
        except Exception as e:
            print("⚠ Could not load border.png:", e)

        # === TEXT HELPERS ===
        def create_text_with_stroke_obj(x, y, text, font, fill, outline, stroke_width=2):
            stroke_ids = []
            for dx in range(-stroke_width, stroke_width + 1):
                for dy in range(-stroke_width, stroke_width + 1):
                    if dx != 0 or dy != 0:
                        sid = self.canvas.create_text(x + dx, y + dy, text=text, font=font, fill=outline)
                        stroke_ids.append(sid)
            main_id = self.canvas.create_text(x, y, text=text, font=font, fill=fill)
            return {"main": main_id, "strokes": stroke_ids}

        def update_text_obj(text_obj, new_text):
            for sid in text_obj["strokes"]:
                self.canvas.itemconfig(sid, text=new_text)
            self.canvas.itemconfig(text_obj["main"], text=new_text)

        self.create_text_with_stroke_obj = create_text_with_stroke_obj
        self.update_text_obj = update_text_obj

        # === SCOREBOARD ===
        try:
            scoreboard_img = Image.open("scoreboard.png").resize((400, 150))
            self.scoreboard_photo = ImageTk.PhotoImage(scoreboard_img)
            self.canvas.create_image(325, -50, image=self.scoreboard_photo, anchor="n")
        except Exception as e:
            print("⚠ Could not load scoreboard.png:", e)

        # === TITLE ===
        self.title_bunny = create_text_with_stroke_obj(240, 23, "BUNNY", self.title_font, fill="#ebe691", outline="#383722")
        self.title_vs = create_text_with_stroke_obj(310, 23, "VS", self.title_font, fill="#ebe691", outline="#383722")
        self.title_turtle = create_text_with_stroke_obj(415, 23, "TURTLE", self.title_font, fill="#ebe691", outline="#383722")

        # === RACERS ===
        try:
            turtle_img = Image.open("turtlr.png").resize((55, 55)).transpose(Image.FLIP_LEFT_RIGHT)
            self.turtle_photo = ImageTk.PhotoImage(turtle_img)
        except:
            self.turtle_photo = None

        try:
            bunny_img = Image.open("rabbit.png").resize((55, 55))
            self.bunny_photo = ImageTk.PhotoImage(bunny_img)
        except:
            self.bunny_photo = None

        if self.turtle_photo:
            self.turtle_icon = self.canvas.create_image(50, 250, image=self.turtle_photo)
        else:
            self.turtle_icon = self.canvas.create_oval(50, 250, 105, 305, fill="green")
        if self.bunny_photo:
            self.bunny_icon = self.canvas.create_image(50, 270, image=self.bunny_photo)
        else:
            self.bunny_icon = self.canvas.create_oval(50, 270, 105, 325, fill="white")

        # === REALISTIC FINISH LINE (Left pole higher, Right pole lower) ===
        finish_line_path = "finished-line.png"
        if os.path.exists(finish_line_path):
            line_img = Image.open(finish_line_path)

            max_height = 230
            scale_ratio = max_height / line_img.height
            new_width = int(line_img.width * scale_ratio)
            new_height = int(line_img.height * scale_ratio)
            line_img = line_img.resize((new_width, new_height), Image.Resampling.LANCZOS)

            # Perspective tilt: makes right pole lower
            perspective_data = (1, 0, 0, 0.0600, 1, 0.0012, 0, 0)
            line_img = line_img.transform(
                (new_width, new_height + 80),
                Image.PERSPECTIVE,
                perspective_data,
                resample=Image.Resampling.BICUBIC
            )

            self.line_photo = ImageTk.PhotoImage(line_img)

            # Align realistically — right pole near ground, left pole higher
            x_pos = self.canvas_width - new_width + 200
            y_pos = self.canvas_height - new_height - 90
            self.finish_line_id = self.canvas.create_image(x_pos, y_pos, image=self.line_photo, anchor="nw")
            self.canvas.tag_raise(self.finish_line_id)
        else:
            print("⚠️ Finish line image not found! Place 'finished-line.png' in folder.")

        # === INFO TEXT ===
        self.info_obj = create_text_with_stroke_obj(325, 100, "Click 'PLAY' to begin!", self.arcade_font, fill="#ebe691", outline="#383722")

        # === FINISH BANNER ===
        self.finish_banner = create_text_with_stroke_obj(325, 180, "", self.finish_font, fill="#ebe691", outline="#383722")
        self.hide_banner()

        # === BUTTONS ===
        self.buttons = []
        self.make_buttons()

        # === INITIAL VALUES ===
        self.turtle_pos = 0
        self.bunny_pos = 0
        self.running = False
        self.bunny_wins = 0
        self.turtle_wins = 0
    def load_sound(self, filename, music=False):
        path = os.path.join(os.getcwd(), filename)
        if not os.path.exists(path):
            print(f"⚠ Sound file missing: {filename}")
            return None
        try:
            if music:
                return path
            return pygame.mixer.Sound(path)
        except Exception as e:
            print(f"⚠ Could not load sound {filename}: {e}")
            return None

    def play_sound(self, key):
        if SOUND_ENABLED and key in self.sounds and self.sounds[key]:
            try:
                self.sounds[key].play()
            except Exception as e:
                print(f"⚠ Could not play sound {key}: {e}")

    def play_bgm(self):
        if SOUND_ENABLED and "bgm" in self.sounds and self.sounds["bgm"]:
            try:
                pygame.mixer.music.load(self.sounds["bgm"])
                pygame.mixer.music.set_volume(0.3)
                pygame.mixer.music.play(-1)  # Loop
            except Exception as e:
                print(f"⚠ Could not play background music: {e}")
        
        # play_bgm is only responsible for audio playback
        

    # === BUTTON MAKER ===
    def make_buttons(self):
        def make_canvas_button(x, y, img_path, command, target_height=100):
            if not os.path.exists(img_path):
                print(f"❌ Missing button image: {img_path}")
                return None
            # support an optional fixed target size (width, height) via target_height tuple
            img = Image.open(img_path).convert("RGBA")
            if isinstance(target_height, tuple) and len(target_height) == 2:
                target_w, target_h = target_height
                # maintain aspect ratio and fit within target box
                iw, ih = img.size
                scale = min(target_w / iw, target_h / ih)
                new_w = max(1, int(iw * scale))
                new_h = max(1, int(ih * scale))
                img_resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
                # paste centered onto transparent background of target size
                canvas_img = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
                paste_x = (target_w - new_w) // 2
                paste_y = (target_h - new_h) // 2
                canvas_img.paste(img_resized, (paste_x, paste_y), img_resized)
                photo = ImageTk.PhotoImage(canvas_img)
            else:
                # legacy path: single height provided, scale by height preserving aspect
                iw, ih = img.size
                scale = float(target_height) / ih
                img = img.resize((int(iw * scale), int(ih * scale)), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(img)
            img_id = self.canvas.create_image(x, y, image=photo, anchor="center")
            def on_click(e):
                self.play_sound("button")
                command()
            self.canvas.tag_bind(img_id, "<Button-1>", on_click)
            self.buttons.append((img_id, photo))
            return img_id

        center_x = self.canvas_width // 2
        y = 320
        spacing = 200
        # Use a fixed target size for consistency so buttons appear the same size
        btn_size = (240, 70)
        self.play_btn = make_canvas_button(center_x - spacing // 2, y, "Play_button.png", self.start_race, target_height=btn_size)
        self.play_again_btn = make_canvas_button(center_x - spacing // 2, y, "Play_again_button.png", self.start_race, target_height=btn_size)
        self.reset_btn = make_canvas_button(center_x + spacing // 2, y, "Reset_button.png", self.reset_game, target_height=btn_size)
        self.exit_btn = make_canvas_button(center_x + spacing // 2, y, "Exit_button.png", self.root.destroy, target_height=btn_size)
        if self.play_again_btn: self.canvas.itemconfigure(self.play_again_btn, state="hidden")
        if self.exit_btn: self.canvas.itemconfigure(self.exit_btn, state="hidden")

    # === TEXT HANDLERS ===
    def hide_banner(self):
        for sid in self.finish_banner["strokes"] + [self.finish_banner["main"]]:
            self.canvas.itemconfigure(sid, state="hidden")

    def show_banner(self, text):
        for sid in self.info_obj["strokes"] + [self.info_obj["main"]]:
            self.canvas.itemconfigure(sid, state="hidden")
        self.update_text_obj(self.finish_banner, text)
        for sid in self.finish_banner["strokes"] + [self.finish_banner["main"]]:
            self.canvas.itemconfigure(sid, state="normal")

    def update_text_obj(self, text_obj, new_text):
        for sid in text_obj["strokes"]:
            self.canvas.itemconfig(sid, text=new_text)
        self.canvas.itemconfig(text_obj["main"], text=new_text)

    # === GAME LOGIC ===
    def start_race(self):
        if not self.running:
            self.hide_banner()
            self.running = True
            # Hide controls while the race (and countdown) is in progress.
            # Keep `reset` available so the user can stop the race mid-way if needed.
            if self.play_btn:
                self.canvas.itemconfigure(self.play_btn, state="hidden")
            if self.play_again_btn:
                self.canvas.itemconfigure(self.play_again_btn, state="hidden")
            if self.exit_btn:
                self.canvas.itemconfigure(self.exit_btn, state="hidden")
            self.turtle_pos = 0
            self.bunny_pos = 0
            self.canvas.coords(self.turtle_icon, 50, 250)
            self.canvas.coords(self.bunny_icon, 50, 270)
            # Ensure the info text is visible (it may have been hidden by show_banner)
            try:
                for sid in self.info_obj["strokes"] + [self.info_obj["main"]]:
                    self.canvas.itemconfigure(sid, state="normal")
            except Exception:
                pass
            # Pause bgm so countdown audio (single 4s clip) plays clearly
            self._bgm_paused = False
            if SOUND_ENABLED:
                try:
                    if pygame.mixer.music.get_busy():
                        pygame.mixer.music.pause()
                        self._bgm_paused = True
                except Exception:
                    self._bgm_paused = False
            # Start countdown (displayed steps) — countdown audio is a single 4s file
            self.race_countdown(["3", "2", "1", "GO!"])

    def race_countdown(self, steps, idx=0):
        # if the game was reset/cancelled, stop the countdown
        if not getattr(self, "running", False):
            return

        if idx < len(steps):
            self.update_text_obj(self.info_obj, steps[idx])
            # Play countdown sound once at the first step (the file contains the whole 4s countdown)
            if idx == 0 and SOUND_ENABLED and "countdown" in self.sounds and self.sounds["countdown"]:
                try:
                    self.sounds["countdown"].play()
                except Exception as e:
                    print(f"⚠ Could not play countdown sound: {e}")
            self.root.after(1000, lambda: self.race_countdown(steps, idx + 1))
        else:
            self.update_text_obj(self.info_obj, "🐢 TURTLE vs 🐇 BUNNY RACE START!")
            # Resume bgm if it was paused
            if SOUND_ENABLED and getattr(self, '_bgm_paused', False):
                try:
                    pygame.mixer.music.unpause()
                except Exception:
                    pass
            # debug info to help diagnose rendering issues
            try:
                print("DEBUG: starting race | bg_photo:", bool(getattr(self, 'bg_photo', None)),
                      "turtle_photo:", bool(getattr(self, 'turtle_photo', None)),
                      "bunny_photo:", bool(getattr(self, 'bunny_photo', None)),
                      "canvas_items:", len(self.canvas.find_all()))
            except Exception:
                pass
            self.animate_race()

    def animate_race(self):
        # stop animating if game not running (allows Reset to immediately halt the loop)
        if not getattr(self, "running", False):
            return

        if self.turtle_pos < GOAL and self.bunny_pos < GOAL:
            self.turtle_pos += TURTLE_SPEED + random.choice([0, 1])
            if random.random() < 0.4:
                self.update_text_obj(self.info_obj, "🐇 Bunny stopped to rest...")
            else:
                self.bunny_pos += BUNNY_SPEED
                self.update_text_obj(self.info_obj, "🐇 Bunny is running!")
                self.play_sound("run")

            self.canvas.coords(self.turtle_icon, 50 + self.turtle_pos * 5, 250)
            self.canvas.coords(self.bunny_icon, 50 + self.bunny_pos * 5, 270)

            if abs(self.turtle_pos - self.bunny_pos) <= 1 and self.turtle_pos > 0:
                self.update_text_obj(self.info_obj, "💥 They bumped into each other!")
                self.play_sound("bump")

            self.root.after(400, self.animate_race)
        else:
            self.finish_race()

    def finish_race(self):
        self.running = False
        if self.turtle_pos >= GOAL and self.bunny_pos >= GOAL:
            text = "🤝 IT'S A TIE!"
        elif self.turtle_pos >= GOAL:
            text = "🎉 🐢 TURTLE WINS!"
            self.turtle_wins += 1
            self.play_sound("win")
        else:
            text = "🎉 🐇 BUNNY WINS!"
            self.bunny_wins += 1
            self.play_sound("win")
        self.show_banner(text)
        # Hide the original Play button and show Play Again + Exit now that the race ended
        if self.play_btn:
            self.canvas.itemconfigure(self.play_btn, state="hidden")
        if self.play_again_btn:
            self.canvas.itemconfigure(self.play_again_btn, state="normal")
        if self.exit_btn:
            self.canvas.itemconfigure(self.exit_btn, state="normal")

    def reset_game(self):
        self.running = False
        self.canvas.coords(self.turtle_icon, 50, 250)
        self.canvas.coords(self.bunny_icon, 50, 270)
        self.hide_banner()
        self.update_text_obj(self.info_obj, "Click 'PLAY' to begin again!")
        if self.play_btn: self.canvas.itemconfigure(self.play_btn, state="normal")
        if self.play_again_btn: self.canvas.itemconfigure(self.play_again_btn, state="hidden")

# === MAIN ===
if __name__ == "__main__":
    root = tk.Tk()
    RaceGame(root)
    root.mainloop()
