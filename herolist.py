import pygame
import sys
import math
from config import GRAY, RARITY_TIERS, ITEMS_BY_RARITY, WHITE, BLACK, UI_BG, WIDTH, HEIGHT, FPS

def get_rarity_info(rarity_name):
    """Helper to get rarity details by name."""
    return next((t for t in RARITY_TIERS if t['name'] == rarity_name), None)

def get_base_cost_for_rarity(rarity_name):
    cost_map = {"Common": 10, "Uncommon": 50, "Rare": 250, "Epic": 1000, "Legendary": 5000, "Mythical": 20000, "Hidden": 100000}
    return cost_map.get(rarity_name, 10)

def format_large_number(num):
    """Formats a number into a shortened string (e.g., 1.5M, 250K)."""
    if num < 1000:
        return f"{num:.1f}" if isinstance(num, float) and num % 1 != 0 else str(int(num))
    elif num < 1_000_000:
        return f"{num/1000:.1f}K"
    elif num < 1_000_000_000:
        return f"{num/1_000_000:.1f}M"
    elif num < 1_000_000_000_000:
        return f"{num/1_000_000_000:.1f}B"
    else:
        return f"{num/1_000_000_000_000:.1f}T"

class HeroListView:
    """A dedicated full-screen view for listing and upgrading heroes in a two-column layout."""
    def __init__(self, screen, font, clicker_game_instance):
        self.screen = screen
        self.font = font
        self.title_font = pygame.font.SysFont("Arial", 40, bold=True)
        self.small_font = pygame.font.SysFont("Arial", 18)
        self.clicker_game = clicker_game_instance 

        self.hero_ui_rects = {}
        self.scroll_offset = 0

    def handle_input(self, event):
        if event.type == pygame.MOUSEWHEEL:
            self.scroll_offset += event.y * 30
            self.scroll_offset = min(0, self.scroll_offset)

        if event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = pygame.mouse.get_pos()
            for hero_name, rect in self.hero_ui_rects.items():
                if rect.collidepoint(mx, my):
                    hero = self.clicker_game.heroes[hero_name]
                    cost = hero.next_level_cost
                    if self.clicker_game.player_gold >= cost:
                        self.clicker_game.player_gold -= cost
                        hero.level += 1
                    return 

    def draw(self):
        """Draws the hero list screen to match the reference image layout."""
        self.screen.fill(UI_BG)
        self.hero_ui_rects.clear()
        
        # --- Header ---
        gold_text = self.font.render(f"Gold: {format_large_number(self.clicker_game.player_gold)}", True, (255, 215, 0))
        self.screen.blit(gold_text, (20, 20))

        title_text = self.title_font.render("Hero Upgrades", True, WHITE)
        title_rect = title_text.get_rect(center=(self.screen.get_width() // 2, 40))
        self.screen.blit(title_text, title_rect)

        # Draw a separator line
        pygame.draw.line(self.screen, GRAY, (20, 75), (self.screen.get_width() - 20, 75), 2)

        # --- Grid Config ---
        y_start = 100
        column_width = self.screen.get_width() // 2
        row_height = 50
        
        # Filter only heroes that have been pulled (Lv > 0)
        visible_heroes = [h for h in self.clicker_game.heroes.values() if h.level > 0]
        # Sort by rarity cost
        sorted_heroes = sorted(visible_heroes, key=lambda h: get_base_cost_for_rarity(h.rarity))

        for i, hero in enumerate(sorted_heroes):
            # Calculate grid position (2 columns)
            col = i % 2
            row = i // 2
            
            x_base = col * column_width
            y_pos = y_start + (row * row_height) + self.scroll_offset

            # Skip drawing if off-screen (basic clipping)
            if y_pos < 60 or y_pos > self.screen.get_height():
                continue

            rarity_info = get_rarity_info(hero.rarity)
            rarity_color = rarity_info['color'] if rarity_info else WHITE

            # 1. Hero Name/Level
            name_str = f"Lv. {hero.level} {hero.name}"
            name_surf = self.small_font.render(name_str, True, rarity_color)
            self.screen.blit(name_surf, (x_base + 20, y_pos))

            # 2. DPS Label
            effect_label = "Click:" if hero.rarity == "Mythical" else "DPS:"
            label_surf = self.small_font.render(effect_label, True, WHITE)
            self.screen.blit(label_surf, (x_base + 200, y_pos))

            # 3. DPS Value
            val_str = format_large_number(hero.current_dps)
            val_surf = self.small_font.render(val_str, True, WHITE)
            self.screen.blit(val_surf, (x_base + 260, y_pos))

            # 4. Cost Button (Green for affordable, Dark Red for too expensive)
            cost = hero.next_level_cost
            can_afford = self.clicker_game.player_gold >= cost
            
            # Colors matching the reference image
            btn_color = (20, 120, 20) if can_afford else (120, 30, 30)
            
            btn_rect = pygame.Rect(x_base + 350, y_pos - 5, 140, 32)
            pygame.draw.rect(self.screen, btn_color, btn_rect, border_radius=4)
            
            # Button Content
            cost_label = self.small_font.render("Cost:", True, WHITE)
            cost_val = self.small_font.render(format_large_number(cost), True, WHITE)
            
            self.screen.blit(cost_label, (btn_rect.x + 8, btn_rect.y + 5))
            self.screen.blit(cost_val, (btn_rect.right - cost_val.get_width() - 8, btn_rect.y + 5))

            self.hero_ui_rects[hero.name] = btn_rect