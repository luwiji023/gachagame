import pygame
import sys
from config import WIDTH, HEIGHT, WHITE, BLACK, UI_BG, FPS, GRAY

def format_large_number(num):
    """Formats a number into a shortened string (e.g., 1.5M, 250K)."""
    if num < 1_000:
        return str(int(num))
    elif num < 1_000_000:
        return f"{num/1000:.1f}K"
    elif num < 1_000_000_000:
        return f"{num/1_000_000:.1f}M"
    elif num < 1_000_000_000_000:
        return f"{num/1_000_000_000:.1f}B"
    else:
        return f"{num/1_000_000_000_000:.1f}T"

class PermanentUpgradesScreen:
    """
    A screen for purchasing permanent upgrades with gems.
    """
    def __init__(self, screen, clicker_game_instance):
        self.screen = screen
        self.clicker_game = clicker_game_instance
        self.font = pygame.font.SysFont("Arial", 24, bold=True)
        self.title_font = pygame.font.SysFont("Arial", 40, bold=True)
        self.small_font = pygame.font.SysFont("Arial", 18)

        # --- UI Rects ---
        self.back_btn_rect = pygame.Rect(WIDTH - 140, 10, 120, 35)
        self.upgrade_click_btn_rect = pygame.Rect(WIDTH // 2 - 250, 150, 500, 60)
        self.upgrade_crit_btn_rect = pygame.Rect(WIDTH // 2 - 250, 230, 500, 60)

    def handle_input(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = pygame.mouse.get_pos()
            if self.back_btn_rect.collidepoint(mx, my):
                return "BACK" # Signal to go back

            # Handle Click Damage Upgrade
            if self.upgrade_click_btn_rect.collidepoint(mx, my):
                cost = self.clicker_game.get_click_upgrade_cost()
                if self.clicker_game.player_gems >= cost:
                    self.clicker_game.player_gems -= cost
                    self.clicker_game.player_base_damage_level += 1
                    print(f"Upgraded base click damage! New level: {self.clicker_game.player_base_damage_level}")
            
            # Handle Crit Chance Upgrade
            if self.upgrade_crit_btn_rect.collidepoint(mx, my):
                cost = self.clicker_game.get_crit_upgrade_cost()
                if self.clicker_game.player_gems >= cost:
                    self.clicker_game.player_gems -= cost
                    self.clicker_game.player_crit_chance_level += 1
                    print(f"Upgraded crit chance! New level: {self.clicker_game.player_crit_chance_level}")
        return None

    def draw(self):
        self.screen.fill(UI_BG)
        mouse_pos = pygame.mouse.get_pos()

        # --- Header ---
        title_text = self.title_font.render("Permanent Upgrades", True, WHITE)
        self.screen.blit(title_text, title_text.get_rect(center=(WIDTH // 2, 50)))

        # --- Gem Display ---
        gem_text = self.font.render(f"Gems: {self.clicker_game.player_gems}", True, (0, 255, 255))
        self.screen.blit(gem_text, (20, 20))

        # --- Back Button ---
        back_hover = self.back_btn_rect.collidepoint(mouse_pos)
        back_color = (0, 150, 150) if back_hover else (0, 100, 100)
        pygame.draw.rect(self.screen, back_color, self.back_btn_rect, border_radius=8)
        pygame.draw.rect(self.screen, WHITE, self.back_btn_rect, 2, border_radius=8)
        back_text = self.font.render("Back", True, WHITE)
        self.screen.blit(back_text, back_text.get_rect(center=self.back_btn_rect.center))

        # --- Click Damage Upgrade Button ---
        cost = self.clicker_game.get_click_upgrade_cost()
        can_afford = self.clicker_game.player_gems >= cost

        click_btn_hover = self.upgrade_click_btn_rect.collidepoint(mouse_pos)
        click_btn_color = (80, 0, 120) if click_btn_hover else (50, 0, 80)
        if not can_afford:
            click_btn_color = (60, 60, 60) # Disabled color

        pygame.draw.rect(self.screen, click_btn_color, self.upgrade_click_btn_rect, border_radius=10)
        pygame.draw.rect(self.screen, WHITE, self.upgrade_click_btn_rect, 2, border_radius=10)

        # Button Text
        level_text = self.font.render(f"Click Damage Lv. {self.clicker_game.player_base_damage_level}", True, WHITE)
        self.screen.blit(level_text, (self.upgrade_click_btn_rect.x + 15, self.upgrade_click_btn_rect.y + 18))

        cost_text_str = f"Cost: {format_large_number(cost)} Gems"
        cost_color = (0, 255, 255) if can_afford else (255, 80, 80)
        cost_text = self.small_font.render(cost_text_str, True, cost_color)
        self.screen.blit(cost_text, (self.upgrade_click_btn_rect.right - cost_text.get_width() - 15, self.upgrade_click_btn_rect.y + 22))

        # --- Crit Chance Upgrade Button ---
        crit_cost = self.clicker_game.get_crit_upgrade_cost()
        crit_can_afford = self.clicker_game.player_gems >= crit_cost

        crit_btn_hover = self.upgrade_crit_btn_rect.collidepoint(mouse_pos)
        crit_btn_color = (80, 0, 120) if crit_btn_hover else (50, 0, 80)
        if not crit_can_afford:
            crit_btn_color = (60, 60, 60)

        pygame.draw.rect(self.screen, crit_btn_color, self.upgrade_crit_btn_rect, border_radius=10)
        pygame.draw.rect(self.screen, WHITE, self.upgrade_crit_btn_rect, 2, border_radius=10)

        # Button Text
        crit_level_text = self.font.render(f"Crit Chance Lv. {self.clicker_game.player_crit_chance_level}", True, WHITE)
        self.screen.blit(crit_level_text, (self.upgrade_crit_btn_rect.x + 15, self.upgrade_crit_btn_rect.y + 8))
        crit_chance_text = self.small_font.render(f"({self.clicker_game.player_crit_chance:.1f}% chance for 2x damage)", True, GRAY)
        self.screen.blit(crit_chance_text, (self.upgrade_crit_btn_rect.x + 15, self.upgrade_crit_btn_rect.y + 35))

        crit_cost_text_str = f"Cost: {format_large_number(crit_cost)} Gems"
        crit_cost_color = (0, 255, 255) if crit_can_afford else (255, 80, 80)
        crit_cost_text = self.small_font.render(crit_cost_text_str, True, crit_cost_color)
        self.screen.blit(crit_cost_text, (self.upgrade_crit_btn_rect.right - crit_cost_text.get_width() - 15, self.upgrade_crit_btn_rect.y + 22))