import pygame
import sys
import os
from gachatest import GachaponGame
from config import GRAY, WIDTH, HEIGHT, WHITE, BLACK, UI_BG, FPS
from credits import CreditsScreen


class MainMenu:
    """
    Handles the main menu screen, which is the entry point of the application.
    """
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Gachapon Simulator")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("Arial", 24, bold=True)
        self.title_font = pygame.font.SysFont("Arial", 48, bold=True)

        # --- Settings ---
        self.settings_open = False
        self.dragging_volume = False
        self.dragging_brightness = False
        self.volume = 0.5  # Default volume
        self.brightness = 1.0 # Default brightness (1.0 = full, 0.0 = black)
        self.brightness_overlay = pygame.Surface((WIDTH, HEIGHT))
        self.brightness_overlay.fill(BLACK)

        # UI Rects for Settings
        self.settings_icon_rect = pygame.Rect(15, 15, 40, 40)
        panel_width, panel_height = 350, 220
        self.settings_panel_rect = pygame.Rect(WIDTH // 2 - panel_width // 2, HEIGHT // 2 - panel_height // 2, panel_width, panel_height)
        
        # Slider components
        slider_w, slider_h = 250, 20
        self.volume_slider_bg_rect = pygame.Rect(self.settings_panel_rect.x + 80, self.settings_panel_rect.y + 60, slider_w, slider_h)
        self.volume_slider_handle_rect = pygame.Rect(0, 0, 12, 30) # Positioned dynamically
        self.brightness_slider_bg_rect = pygame.Rect(self.settings_panel_rect.x + 80, self.settings_panel_rect.y + 130, slider_w, slider_h)
        self.brightness_slider_handle_rect = pygame.Rect(0, 0, 12, 30) # Positioned dynamically

        # Load background image
        try:
            self.background_image = pygame.image.load('finals-game/assets/background.jpg').convert()
            self.background_image = pygame.transform.scale(self.background_image, (WIDTH, HEIGHT))
        except pygame.error as e:
            print(f"Error loading menu background image: {e}")
            self.background_image = None

        # Music
        self.menu_music_path = "finals-game/assets/The Heros Rising  16-Bit Arcade No Copyright Music.mp3"
        try:
            print(f"Found menu music at: {self.menu_music_path}")
        except Exception as e:
            print(f"Could not find menu music: {e}")

        # Button rectangles
        self.gacha_btn_rect = pygame.Rect(WIDTH // 2 - 125, 190, 250, 60)
        self.clicker_btn_rect = pygame.Rect(WIDTH // 2 - 125, 270, 250, 60)
        self.reset_btn_rect = pygame.Rect(WIDTH // 2 - 125, 350, 250, 60)
        self.credits_btn_rect = pygame.Rect(WIDTH // 2 - 125, 430, 250, 60)
        self.exit_btn_rect = pygame.Rect(WIDTH // 2 - 125, 510, 250, 60)

    def draw_settings_panel(self):
        """Draws the settings pop-up panel with sliders."""
        # Draw a semi-transparent overlay behind the panel
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))

        # Draw panel background
        pygame.draw.rect(self.screen, UI_BG, self.settings_panel_rect, border_radius=15)
        pygame.draw.rect(self.screen, WHITE, self.settings_panel_rect, 2, border_radius=15)

        # Title
        title = self.font.render("Settings", True, WHITE)
        self.screen.blit(title, title.get_rect(center=(self.settings_panel_rect.centerx, self.settings_panel_rect.y + 30)))

        # --- Volume Slider ---
        vol_label = self.font.render("Music", True, WHITE)
        self.screen.blit(vol_label, (self.settings_panel_rect.x + 15, self.volume_slider_bg_rect.centery - 15))
        pygame.draw.rect(self.screen, BLACK, self.volume_slider_bg_rect, border_radius=10)
        # Handle position based on volume
        handle_x = self.volume_slider_bg_rect.x + (self.volume * (self.volume_slider_bg_rect.width - self.volume_slider_handle_rect.width))
        self.volume_slider_handle_rect.center = (handle_x + self.volume_slider_handle_rect.width / 2, self.volume_slider_bg_rect.centery)
        pygame.draw.rect(self.screen, (255, 150, 0), self.volume_slider_handle_rect, border_radius=5)

        # --- Brightness Slider ---
        bright_label = self.font.render("Screen", True, WHITE)
        self.screen.blit(bright_label, (self.settings_panel_rect.x + 15, self.brightness_slider_bg_rect.centery - 15))
        pygame.draw.rect(self.screen, BLACK, self.brightness_slider_bg_rect, border_radius=10)
        # Handle position based on brightness
        handle_x = self.brightness_slider_bg_rect.x + (self.brightness * (self.brightness_slider_bg_rect.width - self.brightness_slider_handle_rect.width))
        self.brightness_slider_handle_rect.center = (handle_x + self.brightness_slider_handle_rect.width / 2, self.brightness_slider_bg_rect.centery)
        pygame.draw.rect(self.screen, (255, 255, 0), self.brightness_slider_handle_rect, border_radius=5)

        # Close button text
        close_text = self.font.render("Click anywhere to close", True, GRAY)
        self.screen.blit(close_text, close_text.get_rect(center=(self.settings_panel_rect.centerx, self.settings_panel_rect.bottom - 20)))

    def draw_settings_icon(self):
        """Draws the settings gear icon in the top left."""
        center = self.settings_icon_rect.center
        radius = self.settings_icon_rect.width // 3
        
        # Simple gear shape
        pygame.draw.circle(self.screen, WHITE, center, radius, 3)
        pygame.draw.circle(self.screen, UI_BG, center, radius - 5)
        for i in range(8):
            angle = i * (360 / 8)
            start_pos = (center[0] + radius * pygame.math.Vector2(1, 0).rotate(angle).x,
                         center[1] + radius * pygame.math.Vector2(1, 0).rotate(angle).y)
            end_pos = (center[0] + (radius + 5) * pygame.math.Vector2(1, 0).rotate(angle).x,
                       center[1] + (radius + 5) * pygame.math.Vector2(1, 0).rotate(angle).y)
            pygame.draw.line(self.screen, WHITE, start_pos, end_pos, 4)

    def apply_brightness(self):
        """Applies the brightness overlay to the screen."""
        if self.brightness < 1.0:
            # Alpha is inverse of brightness (0 brightness = 255 alpha)
            alpha = (1.0 - self.brightness) * 255
            self.brightness_overlay.set_alpha(alpha)
            self.screen.blit(self.brightness_overlay, (0, 0))

    def draw(self):
        """Draws the main menu buttons and title."""
        if self.background_image:
            self.screen.blit(self.background_image, (0, 0))
        else:
            self.screen.fill(UI_BG)

        mouse_pos = pygame.mouse.get_pos()

        # Draw Title
        title = self.title_font.render("GACHAPON SIMULATOR", True, WHITE)
        title_rect = title.get_rect(center=(WIDTH // 2, HEIGHT // 4))
        title_shadow = self.title_font.render("GACHAPON SIMULATOR", True, BLACK)
        self.screen.blit(title_shadow, (title_rect.x + 3, title_rect.y + 3))
        self.screen.blit(title, title_rect)

        # Gacha Game Button
        gacha_hover = self.gacha_btn_rect.collidepoint(mouse_pos)
        gacha_color = (255, 150, 0) if gacha_hover else (200, 100, 0)
        pygame.draw.rect(self.screen, gacha_color, self.gacha_btn_rect, border_radius=15)
        pygame.draw.rect(self.screen, WHITE, self.gacha_btn_rect, 3, border_radius=15)
        gacha_text = self.font.render("Gacha Game", True, WHITE)
        self.screen.blit(gacha_text, gacha_text.get_rect(center=self.gacha_btn_rect.center))

        # Clicker Game Button
        clicker_hover = self.clicker_btn_rect.collidepoint(mouse_pos)
        clicker_color = (0, 150, 150) if clicker_hover else (0, 100, 100)
        pygame.draw.rect(self.screen, clicker_color, self.clicker_btn_rect, border_radius=15)
        pygame.draw.rect(self.screen, WHITE, self.clicker_btn_rect, 3, border_radius=15)
        clicker_text = self.font.render("Clicker Game", True, WHITE)
        self.screen.blit(clicker_text, clicker_text.get_rect(center=self.clicker_btn_rect.center))
        
        # Reset Button
        reset_hover = self.reset_btn_rect.collidepoint(mouse_pos)
        reset_color = (200, 200, 0) if reset_hover else (150, 150, 0)
        pygame.draw.rect(self.screen, reset_color, self.reset_btn_rect, border_radius=15)
        pygame.draw.rect(self.screen, WHITE, self.reset_btn_rect, 3, border_radius=15)
        reset_text = self.font.render("Reset Progress", True, BLACK)
        self.screen.blit(reset_text, reset_text.get_rect(center=self.reset_btn_rect.center))

        # Credits Button
        credits_hover = self.credits_btn_rect.collidepoint(mouse_pos)
        credits_color = (100, 100, 100) if credits_hover else (60, 60, 60)
        pygame.draw.rect(self.screen, credits_color, self.credits_btn_rect, border_radius=15)
        pygame.draw.rect(self.screen, WHITE, self.credits_btn_rect, 3, border_radius=15)
        credits_text = self.font.render("Credits", True, WHITE)
        self.screen.blit(credits_text, credits_text.get_rect(center=self.credits_btn_rect.center))

        # Exit Button
        exit_hover = self.exit_btn_rect.collidepoint(mouse_pos)
        exit_color = (180, 0, 0) if exit_hover else (120, 0, 0)
        pygame.draw.rect(self.screen, exit_color, self.exit_btn_rect, border_radius=15)
        pygame.draw.rect(self.screen, WHITE, self.exit_btn_rect, 3, border_radius=15)
        exit_text = self.font.render("Exit", True, WHITE)
        self.screen.blit(exit_text, exit_text.get_rect(center=self.exit_btn_rect.center))

        # --- Overlays (Brightness and Settings) ---
        # Apply brightness overlay first
        self.apply_brightness()
        
        # Draw the settings icon on top
        self.draw_settings_icon()

        # If the settings panel is open, draw it on top of everything
        if self.settings_open:
            self.draw_settings_panel()

        # A single flip at the end of all drawing operations prevents flickering
        pygame.display.flip()

    def run(self):
        """The main loop for the menu."""
        # --- Play Menu Music ---
        try:
            pygame.mixer.music.load(self.menu_music_path)
            pygame.mixer.music.set_volume(self.volume)
            pygame.mixer.music.play(-1)
        except pygame.error as e:
            print(f"Could not play menu music: {e}")

        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                mx, my = pygame.mouse.get_pos()

                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.settings_open:
                        # Check for slider interaction first
                        if self.volume_slider_handle_rect.collidepoint(mx, my):
                            self.dragging_volume = True
                        elif self.brightness_slider_handle_rect.collidepoint(mx, my):
                            self.dragging_brightness = True
                        # If clicking outside the panel, close it
                        elif not self.settings_panel_rect.collidepoint(mx, my):
                            self.settings_open = False
                    
                    elif self.settings_icon_rect.collidepoint(mx, my):
                        self.settings_open = True
                    else:
                        # Handle main menu buttons only if settings is closed
                        should_restart_music = False
                        if self.gacha_btn_rect.collidepoint(mx, my):
                            pygame.mixer.music.stop()
                            game = GachaponGame(starting_state="GACHA_MENU")
                            game.run()
                            should_restart_music = True
                        elif self.clicker_btn_rect.collidepoint(mx, my):
                            game = GachaponGame(starting_state="CLICKER_GAME")
                            if game.clicker_music_path:
                                try:
                                    pygame.mixer.music.load(game.clicker_music_path)
                                    pygame.mixer.music.set_volume(self.volume)
                                    pygame.mixer.music.play(-1)
                                except pygame.error as e:
                                    print(f"Could not play music on start: {e}")
                            game.run()
                            should_restart_music = True
                        elif self.reset_btn_rect.collidepoint(mx, my):
                            try:
                                os.remove("savegame.json")
                                print("Save data reset successfully.")
                            except FileNotFoundError:
                                print("No save data to reset.")
                        elif self.credits_btn_rect.collidepoint(mx, my):
                            credits_screen = CreditsScreen()
                            credits_screen.run()
                        elif self.exit_btn_rect.collidepoint(mx, my):
                            pygame.quit()
                            sys.exit()
                        
                        if should_restart_music:
                            try:
                                pygame.mixer.music.load(self.menu_music_path)
                                pygame.mixer.music.set_volume(self.volume)
                                pygame.mixer.music.play(-1)
                            except pygame.error as e:
                                print(f"Could not restart menu music: {e}")

                if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    self.dragging_volume = False
                    self.dragging_brightness = False

                if event.type == pygame.MOUSEMOTION:
                    if self.dragging_volume:
                        # Calculate volume based on mouse position relative to slider
                        handle_min_x = self.volume_slider_bg_rect.x
                        handle_max_x = self.volume_slider_bg_rect.right - self.volume_slider_handle_rect.width
                        # Clamp mouse position to slider bounds
                        clamped_mx = max(handle_min_x, min(mx, handle_max_x))
                        self.volume = (clamped_mx - handle_min_x) / (handle_max_x - handle_min_x)
                        pygame.mixer.music.set_volume(self.volume)
                    
                    if self.dragging_brightness:
                        handle_min_x = self.brightness_slider_bg_rect.x
                        handle_max_x = self.brightness_slider_bg_rect.right - self.brightness_slider_handle_rect.width
                        clamped_mx = max(handle_min_x, min(mx, handle_max_x))
                        self.brightness = (clamped_mx - handle_min_x) / (handle_max_x - handle_min_x)

                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    pass # This is now handled above

            self.draw()
            self.clock.tick(FPS)

if __name__ == "__main__":
    main_menu = MainMenu()
    main_menu.run()