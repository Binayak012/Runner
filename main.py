from dataclasses import dataclass
from pathlib import Path
import random

import pygame


TARGET_FPS = 60
GAME_TITLE = "AagoRunner"
MAX_HEALTH = 3
DISTANCE_THRESHOLD = 1500
PLAYER_SPEED = 320.0
BACKGROUND_SCROLL_SPEED = 150.0
PLAYER_ANIMATION_FPS = 12.0
HIT_INVULN_MS = 450

FIREBALL_BASE_SPEED = 360.0
FIREBALL_BASE_SPAWN_MS = 1850
FIREBALL_MIN_SPAWN_MS = 1100
FIREBALL_SIZE = (84, 84)
FIREBALL_MAX_ON_SCREEN = 3

COLOR_WHITE = (255, 255, 255)
COLOR_BLACK = (0, 0, 0)
COLOR_RED = (255, 49, 49)
COLOR_GREEN = (57, 255, 20)
COLOR_YELLOW = (255, 220, 0)
COLOR_CYAN = (78, 224, 255)
COLOR_ORANGE = (255, 154, 61)


@dataclass
class Fireball:
    rect: pygame.Rect
    speed: float
    image: pygame.Surface

    def update(self, dt: float) -> None:
        self.rect.x -= int(self.speed * dt)

    def draw(self, screen: pygame.Surface) -> None:
        screen.blit(self.image, self.rect)


class Game:
    def __init__(self) -> None:
        pygame.init()
        try:
            pygame.mixer.init()
        except pygame.error:
            pass

        self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        self.width, self.height = self.screen.get_size()
        pygame.display.set_caption(GAME_TITLE)

        self.clock = pygame.time.Clock()
        self.title_font = self._build_font(
            ["impact", "rockwell", "arial black"], max(76, int(self.height * 0.11)), bold=True
        )
        self.menu_font = self._build_font(["trebuchetms", "verdana", "arial"], 40, bold=True)
        self.menu_hint_font = self._build_font(["consolas", "couriernew", "arial"], 28, bold=True)
        self.hud_label_font = self._build_font(["segoeui", "arial", "verdana"], 28, bold=True)
        self.hud_value_font = self._build_font(["consolas", "couriernew", "arial"], 46, bold=True)
        self.big_font = self._build_font(["impact", "rockwell", "arial black"], 98, bold=True)
        self.small_font = self._build_font(["trebuchetms", "verdana", "arial"], 36)

        self.assets_dir = Path(__file__).resolve().parent
        self.high_score_path = self.assets_dir / "highest_score.txt"

        self.background_pairs = self._load_backgrounds()
        self.loading_screen = self._load_image("bgload.png", (self.width, self.height))
        self.player_frames_right, self.player_frames_left = self._load_player_frames()
        self.current_player_frames = self.player_frames_right
        self.player_frame_index = 0
        self.player_anim_timer = 0.0

        self.player_rect = self.player_frames_right[0].get_rect()
        self.player_bounds = pygame.Rect(
            0,
            int(self.height * 0.2),
            int(self.width * 0.9),
            int(self.height * 0.55),
        )

        self.fireball_image = self._load_image("fireball.png", FIREBALL_SIZE, alpha=True)
        self.hit_sound = self._load_sound("hit.wav")

        self.highest_score = self._load_high_score()
        self.state = "menu"
        self._start_music()
        self._reset_round()

    def _build_font(
        self, candidates: list[str], size: int, bold: bool = False, italic: bool = False
    ) -> pygame.font.Font:
        for name in candidates:
            path = pygame.font.match_font(name, bold=bold, italic=italic)
            if path:
                return pygame.font.Font(path, size)
        return pygame.font.SysFont("arial", size, bold=bold, italic=italic)

    def _load_image(
        self, filename: str, size: tuple[int, int] | None = None, alpha: bool = False
    ) -> pygame.Surface:
        path = self.assets_dir / filename
        if not path.exists():
            raise RuntimeError(f"Missing asset: {path.name}")

        image = pygame.image.load(str(path))
        image = image.convert_alpha() if alpha else image.convert()
        if size is not None:
            image = pygame.transform.smoothscale(image, size)
        return image

    def _load_backgrounds(self) -> list[tuple[pygame.Surface, pygame.Surface]]:
        pairs: list[tuple[pygame.Surface, pygame.Surface]] = []
        for filename in ("bg1.png", "bg2.png", "bg3.png", "bg4.png"):
            bg = self._load_image(filename, (self.width, self.height))
            pairs.append((bg, pygame.transform.flip(bg, True, False)))
        return pairs

    def _load_player_frames(self) -> tuple[list[pygame.Surface], list[pygame.Surface]]:
        sheet = self._load_image("walk.png", (1800, 250), alpha=True)
        sheet_width, sheet_height = sheet.get_size()
        frame_width = sheet_width // 8

        target_height = max(110, int(self.height * 0.24))
        target_width = int(frame_width * (target_height / sheet_height))

        frames_right: list[pygame.Surface] = []
        for i in range(8):
            frame = sheet.subsurface(pygame.Rect(i * frame_width, 0, frame_width, sheet_height))
            frame = pygame.transform.smoothscale(frame, (target_width, target_height))
            frames_right.append(frame)

        frames_left = [pygame.transform.flip(frame, True, False) for frame in frames_right]
        return frames_right, frames_left

    def _load_sound(self, filename: str) -> pygame.mixer.Sound | None:
        if not pygame.mixer.get_init():
            return None
        try:
            return pygame.mixer.Sound(str(self.assets_dir / filename))
        except (pygame.error, FileNotFoundError):
            return None

    def _start_music(self) -> None:
        if not pygame.mixer.get_init():
            return
        music_path = self.assets_dir / "bgm.wav"
        if not music_path.exists():
            return
        try:
            pygame.mixer.music.load(str(music_path))
            pygame.mixer.music.set_volume(0.35)
            pygame.mixer.music.play(-1)
        except pygame.error:
            pass

    def _load_high_score(self) -> int:
        try:
            raw = self.high_score_path.read_text(encoding="utf-8").strip()
            return max(0, int(raw)) if raw else 0
        except (OSError, ValueError):
            return 0

    def _save_high_score(self) -> None:
        try:
            self.high_score_path.write_text(str(self.highest_score), encoding="utf-8")
        except OSError:
            pass

    def _reset_round(self) -> None:
        self.player_health = MAX_HEALTH
        self.score = 0
        self.player_distance = 0.0
        self.current_background = 0

        self.bg_x1 = 0.0
        self.bg_x2 = float(self.width)
        self.fireballs: list[Fireball] = []
        self.last_hit_ms = -HIT_INVULN_MS
        self.next_fireball_spawn_ms = pygame.time.get_ticks() + 1200

        self.current_player_frames = self.player_frames_right
        self.player_frame_index = 0
        self.player_anim_timer = 0.0

        self.player_rect.midbottom = (
            int(self.width * 0.35),
            self.player_bounds.bottom,
        )
        self.player_x = float(self.player_rect.x)
        self.player_y = float(self.player_rect.y)

    def _spawn_interval_ms(self) -> int:
        reduction = min(340, (self.score // 950) * 14)
        return max(FIREBALL_MIN_SPAWN_MS, FIREBALL_BASE_SPAWN_MS - reduction)

    def _spawn_fireball(self) -> None:
        y_min = self.player_bounds.top
        y_max = self.player_bounds.bottom - self.fireball_image.get_height()
        spawn_y_max = max(y_min, y_max)
        spawn_y = random.randint(y_min, spawn_y_max)

        # Avoid stacking incoming fireballs at similar heights near the spawn edge.
        nearby_centers = [
            fireball.rect.centery for fireball in self.fireballs if fireball.rect.x > int(self.width * 0.55)
        ]
        if nearby_centers:
            min_gap = int(self.fireball_image.get_height() * 0.8)
            for _ in range(10):
                candidate = random.randint(y_min, spawn_y_max)
                candidate_center = candidate + self.fireball_image.get_height() // 2
                if all(abs(candidate_center - center_y) >= min_gap for center_y in nearby_centers):
                    spawn_y = candidate
                    break

        speed_boost = min(260.0, self.score * 0.04)
        speed = FIREBALL_BASE_SPEED + speed_boost

        rect = self.fireball_image.get_rect(topleft=(self.width + 20, spawn_y))
        self.fireballs.append(Fireball(rect=rect, speed=speed, image=self.fireball_image))

    def _update_player(self, dt: float) -> None:
        keys = pygame.key.get_pressed()
        move_x = 0.0
        move_y = 0.0

        if keys[pygame.K_LEFT]:
            move_x -= PLAYER_SPEED * dt
        if keys[pygame.K_RIGHT]:
            move_x += PLAYER_SPEED * dt
        if keys[pygame.K_UP]:
            move_y -= PLAYER_SPEED * dt
        if keys[pygame.K_DOWN]:
            move_y += PLAYER_SPEED * dt

        old_x = int(self.player_x)
        self.player_x += move_x
        self.player_y += move_y

        min_x = float(self.player_bounds.left)
        max_x = float(self.player_bounds.right - self.player_rect.width)
        min_y = float(self.player_bounds.top)
        max_y = float(self.player_bounds.bottom - self.player_rect.height)

        self.player_x = min(max(self.player_x, min_x), max_x)
        self.player_y = min(max(self.player_y, min_y), max_y)

        new_x = int(self.player_x)
        self.player_rect.x = new_x
        self.player_rect.y = int(self.player_y)
        real_dx = new_x - old_x

        if real_dx < 0:
            self.current_player_frames = self.player_frames_left
        elif real_dx > 0:
            self.current_player_frames = self.player_frames_right
            self.player_distance += float(real_dx)
            self.score += real_dx
            self._scroll_background(BACKGROUND_SCROLL_SPEED * dt)

        if real_dx != 0:
            frame_duration = 1.0 / PLAYER_ANIMATION_FPS
            self.player_anim_timer += dt
            while self.player_anim_timer >= frame_duration:
                self.player_anim_timer -= frame_duration
                self.player_frame_index = (self.player_frame_index + 1) % len(
                    self.current_player_frames
                )
        else:
            self.player_frame_index = 0
            self.player_anim_timer = 0.0

    def _scroll_background(self, amount: float) -> None:
        self.bg_x1 -= amount
        self.bg_x2 -= amount
        if self.bg_x1 <= -self.width:
            self.bg_x1 = self.bg_x2 + self.width
        if self.bg_x2 <= -self.width:
            self.bg_x2 = self.bg_x1 + self.width

    def _update_fireballs(self, dt: float) -> None:
        now_ms = pygame.time.get_ticks()
        if now_ms >= self.next_fireball_spawn_ms and len(self.fireballs) < FIREBALL_MAX_ON_SCREEN:
            self._spawn_fireball()
            jitter = random.randint(140, 360)
            self.next_fireball_spawn_ms = now_ms + self._spawn_interval_ms() + jitter

        for fireball in self.fireballs:
            fireball.update(dt)

        self.fireballs = [fireball for fireball in self.fireballs if fireball.rect.right > -10]

    def _check_collisions(self) -> None:
        now_ms = pygame.time.get_ticks()
        if now_ms - self.last_hit_ms < HIT_INVULN_MS:
            return

        hitbox = self.player_rect.inflate(-24, -18)
        for index, fireball in enumerate(self.fireballs):
            if fireball.rect.colliderect(hitbox):
                self.player_health -= 1
                self.last_hit_ms = now_ms
                self.fireballs.pop(index)
                if self.hit_sound is not None:
                    self.hit_sound.play()
                break

    def _advance_background_if_needed(self) -> None:
        if self.player_distance < DISTANCE_THRESHOLD:
            return

        self.screen.blit(self.loading_screen, (0, 0))
        self._draw_text_with_shadow(
            "Entering next area...",
            self.small_font,
            COLOR_WHITE,
            (self.width // 2 - 140, self.height - 70),
        )
        pygame.display.flip()
        pygame.time.delay(500)

        self.current_background = (self.current_background + 1) % len(self.background_pairs)
        self.player_distance = 0.0

    def _draw_text_with_shadow(
        self,
        text: str,
        font: pygame.font.Font,
        color: tuple[int, int, int],
        pos: tuple[int, int],
    ) -> None:
        shadow = font.render(text, True, COLOR_BLACK)
        main = font.render(text, True, color)
        self.screen.blit(shadow, (pos[0] + 2, pos[1] + 2))
        self.screen.blit(main, pos)

    def _draw_hud(self) -> None:
        hud_width = self.width - 30
        hud_height = 92
        hud_x = 15
        hud_y = 10

        hud = pygame.Surface((hud_width, hud_height), pygame.SRCALPHA)
        hud.fill((10, 15, 32, 165))
        self.screen.blit(hud, (hud_x, hud_y))
        pygame.draw.rect(self.screen, (90, 145, 225), (hud_x, hud_y, hud_width, hud_height), 2, 12)

        hp_x = int(hud_x + hud_width * 0.14)
        best_x = int(hud_x + hud_width * 0.50)
        score_x = int(hud_x + hud_width * 0.86)
        label_y = hud_y + 8
        value_y = hud_y + 36

        hp_label = self.hud_label_font.render("HP", True, COLOR_ORANGE)
        hp_label_rect = hp_label.get_rect(midtop=(hp_x, label_y))
        self._draw_text_with_shadow("HP", self.hud_label_font, COLOR_ORANGE, hp_label_rect.topleft)
        hp_value = self.hud_value_font.render(f"{self.player_health}/{MAX_HEALTH}", True, COLOR_WHITE)
        hp_value_rect = hp_value.get_rect(midtop=(hp_x, value_y))
        self.screen.blit(hp_value, hp_value_rect)

        best_label = self.hud_label_font.render("BEST", True, COLOR_YELLOW)
        best_label_rect = best_label.get_rect(midtop=(best_x, label_y))
        self._draw_text_with_shadow("BEST", self.hud_label_font, COLOR_YELLOW, best_label_rect.topleft)
        best_value = self.hud_value_font.render(f"{self.highest_score:06d}", True, COLOR_YELLOW)
        best_rect = best_value.get_rect(midtop=(best_x, value_y))
        self.screen.blit(best_value, best_rect)

        score_label = self.hud_label_font.render("SCORE", True, COLOR_CYAN)
        score_label_rect = score_label.get_rect(midtop=(score_x, label_y))
        self._draw_text_with_shadow("SCORE", self.hud_label_font, COLOR_CYAN, score_label_rect.topleft)
        score_text = f"{self.score:07d}"
        score_shadow = self.hud_value_font.render(score_text, True, COLOR_BLACK)
        score_glow = self.hud_value_font.render(score_text, True, (40, 140, 255))
        score_main = self.hud_value_font.render(score_text, True, COLOR_CYAN)
        score_rect = score_main.get_rect(midtop=(score_x, value_y))
        self.screen.blit(score_shadow, (score_rect.x + 3, score_rect.y + 3))
        self.screen.blit(score_glow, (score_rect.x + 1, score_rect.y + 1))
        self.screen.blit(score_main, score_rect)

    def _draw_home_menu(self) -> None:
        bg, _ = self.background_pairs[0]
        self.screen.blit(bg, (0, 0))

        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((7, 10, 22, 190))
        self.screen.blit(overlay, (0, 0))

        frame_margin = 46
        panel_rect = pygame.Rect(
            frame_margin,
            frame_margin,
            self.width - frame_margin * 2,
            self.height - frame_margin * 2,
        )

        panel_surface = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        panel_surface.fill((10, 16, 34, 210))
        self.screen.blit(panel_surface, panel_rect.topleft)
        pygame.draw.rect(self.screen, (88, 138, 230), panel_rect, 3, 18)
        pygame.draw.line(
            self.screen,
            (52, 86, 166),
            (panel_rect.left + 24, panel_rect.top + 24),
            (panel_rect.right - 24, panel_rect.top + 24),
            2,
        )

        inner = panel_rect.inflate(-46, -48)
        gutter = 22
        left_width = int(inner.width * 0.56)
        left_rect = pygame.Rect(inner.left, inner.top, left_width, inner.height)
        right_rect = pygame.Rect(
            left_rect.right + gutter,
            inner.top,
            inner.width - left_width - gutter,
            inner.height,
        )

        left_card = pygame.Surface(left_rect.size, pygame.SRCALPHA)
        left_card.fill((15, 23, 46, 225))
        self.screen.blit(left_card, left_rect.topleft)
        pygame.draw.rect(self.screen, (72, 112, 198), left_rect, 2, 16)

        right_card = pygame.Surface(right_rect.size, pygame.SRCALPHA)
        right_card.fill((13, 20, 42, 225))
        self.screen.blit(right_card, right_rect.topleft)
        pygame.draw.rect(self.screen, (72, 112, 198), right_rect, 2, 16)

        left_pad = 26
        title = self.title_font.render(GAME_TITLE, True, COLOR_WHITE)
        title_rect = title.get_rect(topleft=(left_rect.left + left_pad, left_rect.top + 22))
        self.screen.blit(title, title_rect)

        subtitle = self.menu_hint_font.render(
            "Outrun the storm. Dodge every fire sprite.", True, COLOR_CYAN
        )
        subtitle_rect = subtitle.get_rect(topleft=(left_rect.left + left_pad, title_rect.bottom + 8))
        self.screen.blit(subtitle, subtitle_rect)

        score_label = self.menu_hint_font.render("HIGH SCORE", True, COLOR_YELLOW)
        score_label_rect = score_label.get_rect(topleft=(left_rect.left + left_pad, subtitle_rect.bottom + 34))
        self.screen.blit(score_label, score_label_rect)

        score_value = self.big_font.render(f"{self.highest_score:07d}", True, COLOR_YELLOW)
        score_value_rect = score_value.get_rect(
            topleft=(left_rect.left + left_pad - 2, score_label_rect.bottom + 2)
        )
        self.screen.blit(score_value, score_value_rect)

        hint = self.menu_hint_font.render("Fullscreen mode active", True, COLOR_WHITE)
        hint_rect = hint.get_rect(topleft=(left_rect.left + left_pad, score_value_rect.bottom + 10))
        self.screen.blit(hint, hint_rect)

        button_rect = pygame.Rect(0, 0, left_rect.width - left_pad * 2, 72)
        button_rect.left = left_rect.left + left_pad
        button_rect.bottom = left_rect.bottom - 24
        pulse = (pygame.time.get_ticks() // 280) % 2 == 0
        button_color = (255, 158, 58) if pulse else (238, 142, 48)
        pygame.draw.rect(self.screen, button_color, button_rect, border_radius=14)
        pygame.draw.rect(self.screen, (255, 215, 130), button_rect, 2, 14)

        start_font = self.menu_font
        preview = start_font.render("PRESS ENTER TO START", True, (24, 20, 16))
        if preview.get_width() > button_rect.width - 22:
            start_font = self.menu_hint_font
        start_text = start_font.render("PRESS ENTER TO START", True, (24, 20, 16))
        start_rect = start_text.get_rect(center=button_rect.center)
        self.screen.blit(start_text, start_rect)

        help_title = self.menu_font.render("HOW TO PLAY", True, COLOR_WHITE)
        help_title_rect = help_title.get_rect(midtop=(right_rect.centerx, right_rect.top + 26))
        self.screen.blit(help_title, help_title_rect)

        pygame.draw.line(
            self.screen,
            (69, 114, 205),
            (right_rect.left + 26, help_title_rect.bottom + 12),
            (right_rect.right - 26, help_title_rect.bottom + 12),
            2,
        )

        tips = [
            ("MOVE", "Arrow keys"),
            ("SURVIVE", "Avoid incoming fireballs"),
            ("RETRY", "R after game over"),
            ("MENU", "Esc during run"),
            ("QUIT", "Esc from menu"),
        ]
        line_y = help_title_rect.bottom + 34
        line_gap = 52
        for label, value in tips:
            pygame.draw.circle(self.screen, (255, 162, 78), (right_rect.left + 28, line_y + 11), 6)
            label_text = self.menu_hint_font.render(label, True, COLOR_ORANGE)
            value_text = self.menu_hint_font.render(value, True, COLOR_WHITE)
            self.screen.blit(label_text, (right_rect.left + 44, line_y - 4))
            value_rect = value_text.get_rect(topright=(right_rect.right - 26, line_y - 4))
            self.screen.blit(value_text, value_rect)
            line_y += line_gap

    def _draw_scene(self) -> None:
        bg, bg_flipped = self.background_pairs[self.current_background]
        self.screen.blit(bg, (int(self.bg_x1), 0))
        self.screen.blit(bg_flipped, (int(self.bg_x2), 0))

        blink_on = (pygame.time.get_ticks() // 80) % 2 == 0
        invulnerable = pygame.time.get_ticks() - self.last_hit_ms < HIT_INVULN_MS
        if not invulnerable or blink_on:
            frame = self.current_player_frames[self.player_frame_index]
            self.screen.blit(frame, self.player_rect.topleft)

        for fireball in self.fireballs:
            fireball.draw(self.screen)

        self._draw_hud()

    def _draw_game_over_overlay(self) -> None:
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((25, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))

        game_over_text = self.big_font.render("GAME OVER", True, COLOR_WHITE)
        game_over_rect = game_over_text.get_rect(center=(self.width // 2, self.height // 2 - 80))
        self.screen.blit(game_over_text, game_over_rect)

        details_text = self.small_font.render(
            f"Score: {self.score:07d}   Highest: {self.highest_score:07d}", True, COLOR_WHITE
        )
        details_rect = details_text.get_rect(center=(self.width // 2, self.height // 2))
        self.screen.blit(details_text, details_rect)

        hint_text = self.small_font.render(
            "Press R to restart, M for menu, Q or Esc to quit", True, COLOR_WHITE
        )
        hint_rect = hint_text.get_rect(center=(self.width // 2, self.height // 2 + 70))
        self.screen.blit(hint_text, hint_rect)

    def _handle_round_end(self) -> None:
        if self.score > self.highest_score:
            self.highest_score = self.score
            self._save_high_score()

    def run(self) -> None:
        running = True

        while running:
            dt = self.clock.tick(TARGET_FPS) / 1000.0

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if self.state == "menu":
                        if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                            self._reset_round()
                            self.state = "playing"
                        elif event.key == pygame.K_ESCAPE:
                            running = False
                    elif self.state == "playing":
                        if event.key == pygame.K_ESCAPE:
                            self.state = "menu"
                    elif self.state == "game_over":
                        if event.key in (pygame.K_r, pygame.K_RETURN):
                            self._reset_round()
                            self.state = "playing"
                        elif event.key == pygame.K_m:
                            self.state = "menu"
                        elif event.key in (pygame.K_q, pygame.K_ESCAPE):
                            running = False
                    elif event.key == pygame.K_ESCAPE:
                        running = False

            if not running:
                break

            if self.state == "playing":
                self._update_player(dt)
                self._update_fireballs(dt)
                self._check_collisions()
                self._advance_background_if_needed()

                if self.player_health <= 0:
                    self._handle_round_end()
                    self.state = "game_over"

            if self.state == "menu":
                self._draw_home_menu()
            else:
                self._draw_scene()

            if self.state == "game_over":
                self._draw_game_over_overlay()

            pygame.display.flip()

    def shutdown(self) -> None:
        self._save_high_score()
        if pygame.mixer.get_init():
            pygame.mixer.music.stop()
        pygame.quit()


def main() -> None:
    try:
        game = Game()
    except RuntimeError as exc:
        pygame.quit()
        raise SystemExit(f"Unable to start game: {exc}")

    try:
        game.run()
    finally:
        game.shutdown()


if __name__ == "__main__":
    main()
