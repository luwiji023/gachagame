import pygame
import random
import sys
import math
from config import RARITY_TIERS, ITEMS_BY_RARITY, WHITE, BLACK, UI_BG, WIDTH, HEIGHT, FPS
from gachatest import GRAY

def get_rarity_info(rarity_name):
    """Helper to get rarity details by name."""
    return next((t for t in RARITY_TIERS if t['name'] == rarity_name), None)

def get_base_dps_for_rarity(rarity_name):
    dps_map = {"Common": 1, "Uncommon": 3, "Rare": 10, "Epic": 30, "Legendary": 100, "Mythical": 300, "Hidden": 1000}
    return dps_map.get(rarity_name, 1)

def get_base_cost_for_rarity(rarity_name):
    cost_map = {"Common": 10, "Uncommon": 50, "Rare": 250, "Epic": 1000, "Legendary": 5000, "Mythical": 20000, "Hidden": 100000}
    return cost_map.get(rarity_name, 10)

class Hero:
    """Represents a single hero/unit that provides DPS."""
    def __init__(self, name, rarity, base_dps, base_cost):
        self.name = name
        self.rarity = rarity
        self.level = 0
        self.base_dps = base_dps
        self.base_cost = base_cost

    @property
    def current_dps(self):
        # DPS increases more significantly at higher levels
        return self.base_dps * self.level * (1.05 ** self.level)

    @property
    def next_level_cost(self):
        return int(self.base_cost * (1.15 ** self.level))

class ClickerGame:
    """Manages the clicker game logic and drawing."""
    def __init__(self, screen, font):
        self.screen = screen
        self.font = font
        self.small_font = pygame.font.SysFont("Arial", 14, bold=True)

        # --- Player Data ---
        self.player_gold = 0
        self.player_gems = 0
        self.player_base_damage = 1
        self.player_base_damage_level = 1
        self.player_damage = self.player_base_damage
        self.player_crit_chance_level = 1
        self.player_crit_chance = 0.0 # Will be calculated
        self.player_crit_damage_multiplier = 2.0


        # --- Monster ---
        self.monster_health = 10
        self.monster_max_health = 10
        self.monster_level = 1
        self.is_boss = False
        # Generate both normal and boss-sized images
        self.monster_images_normal = self.generate_monster_images(is_boss=False)
        self.monster_images_boss = self.generate_monster_images(is_boss=True)
        self.monster_image_idle, self.monster_image_hit = self.monster_images_normal
        self.current_monster_image = self.monster_image_idle
        self.monster_rect = self.current_monster_image.get_rect(center=(WIDTH // 2, 175))

        # --- Effects ---
        self.click_effect_timer = 0
        self.click_effect_duration = 10 # frames

        # --- Boss Warning ---
        self.show_boss_warning = False
        self.boss_warning_timer = 0
        self.boss_warning_duration = 180 # 3 seconds

        # --- Skill: Judgement ---
        self.skill_cooldown_duration = 45 * FPS # 45 seconds
        self.skill_cooldown_timer = 0
        self.skill_active = False
        self.skill_effect_timer = 0
        self.skill_effect_duration = 2 * FPS # Explosion effect duration
        self.skill_button_rect = pygame.Rect(10, HEIGHT // 2 - 30, 60, 60)

        # --- Sounds ---
        try:
            self.spawn_sound = pygame.mixer.Sound('finals-game/assets/Cat meow sound effect.mp3')
            self.hit_sound = pygame.mixer.Sound('finals-game/assets/Cat meow sound effect-[AudioTrimmer.com].mp3')
            self.spawn_sound.set_volume(0.6) # Adjust volume if needed
            self.hit_sound.set_volume(0.3)
        except pygame.error as e:
            print(f"Error loading clicker game sounds: {e}")
            self.spawn_sound = None
            self.hit_sound = None

        # --- Hero Management ---
        self.heroes = {}
        self._init_heroes()
        self.total_dps = 0

        # --- Debug Toggles ---
        self.one_hit_mode = False
        self.unlock_all_mode = False # Placeholder for if you want to make this a toggle too
        self.no_cooldown_mode = False
        self.show_debug_menu = False

        # --- Debug Menu ---
        self.debug_menu_toggle_rect = pygame.Rect(WIDTH - 160, HEIGHT - 40, 150, 30)
        self.debug_money_btn_rect = pygame.Rect(WIDTH - 160, HEIGHT - 280, 150, 30)
        self.debug_gems_btn_rect = pygame.Rect(WIDTH - 160, HEIGHT - 240, 150, 30)
        self.debug_one_hit_btn_rect = pygame.Rect(WIDTH - 160, HEIGHT - 200, 150, 30)
        self.debug_unlock_btn_rect = pygame.Rect(WIDTH - 160, HEIGHT - 160, 150, 30)
        self.debug_upgrade_all_btn_rect = pygame.Rect(WIDTH - 160, HEIGHT - 120, 150, 30)
        self.debug_no_cooldown_btn_rect = pygame.Rect(WIDTH - 160, HEIGHT - 80, 150, 30)

    def get_click_upgrade_cost(self):
        """Calculates the gem cost to upgrade base click damage."""
        return 1 + (self.player_base_damage_level - 1)

    def get_crit_upgrade_cost(self):
        """Calculates the gem cost to upgrade crit chance."""
        return 2 + (self.player_crit_chance_level - 1) * 2
        
    def _init_heroes(self):
        """
        Create Hero objects for ALL items in the database, but initialize them at level 0.
        They will only become visible/active in the clicker game once their level > 0.
        """
        for rarity, items in ITEMS_BY_RARITY.items():
            for item_dict in items:
                item_name = item_dict['name']
                base_dps = get_base_dps_for_rarity(rarity)
                base_cost = get_base_cost_for_rarity(rarity)
                self.heroes[item_name] = Hero(name=item_name, rarity=rarity, base_dps=base_dps, base_cost=base_cost)

    def generate_monster_images(self, is_boss=False):
        """Loads and scales the monster images from asset files. Can generate a larger 'boss' version."""
        try:
            idle_img = pygame.image.load('finals-game/assets/enemycat.jpg').convert()
            idle_img.set_colorkey(WHITE) # Make the white background transparent
            hit_img = pygame.image.load('finals-game/assets/cathurt.png').convert_alpha() # Use convert_alpha for transparency
        except pygame.error as e:
            print(f"Error loading monster images: {e}")
            # Fallback to simple squares if images are missing
            idle_img = pygame.Surface((150, 150)); idle_img.fill((200, 100, 100))
            hit_img = pygame.Surface((150, 150)); hit_img.fill((255, 120, 120))
        
        size = 220 if is_boss else 150
            
        idle_surf = pygame.transform.scale(idle_img, (size, size))
        hit_surf = pygame.transform.scale(hit_img, (size, size))
        return idle_surf, hit_surf

    def take_damage(self, amount, from_click=False):
        is_crit = False
        if from_click:
            # Check for critical hit
            if random.random() < self.player_crit_chance / 100.0:
                amount *= self.player_crit_damage_multiplier
                is_crit = True
                print(f"CRITICAL HIT! Dealt {amount} damage.")

        self.monster_health -= amount
        
        if from_click:
            self.current_monster_image = self.monster_image_hit
            self.click_effect_timer = self.click_effect_duration
            # Play hit sound
            if self.hit_sound:
                self.hit_sound.play()
            # TODO: Add a visual effect for crits
            if is_crit:
                pass # e.g., self.crit_effect_timer = 30

        if self.monster_health <= 0:
            self.defeat_monster()

    def defeat_monster(self):
        # Award currency
        if self.is_boss:
            gems_reward = (self.monster_level // 10) # Bosses give guaranteed gems
            self.player_gems += gems_reward
            print(f"Defeated BOSS level {self.monster_level}! Gained {gems_reward} gems.")
        else:
            # Normal monsters now instantly drop 1 gem
            self.player_gems += 1
            print(f"Monster defeated! Dropped 1 Gem!")
        
        gold_reward = self.monster_level * 2 * (3 if self.is_boss else 1)
        self.player_gold += gold_reward
        print(f"Defeated monster level {self.monster_level}! Gained {gold_reward} gold.")

        # Check for upcoming boss
        if (self.monster_level + 1) % 10 == 0:
            self.show_boss_warning = True
            self.boss_warning_timer = self.boss_warning_duration
        else:
            self.spawn_next_monster()

    def spawn_next_monster(self):
        """Sets up the next monster's stats and appearance."""
        self.monster_level += 1
        self.is_boss = self.monster_level % 10 == 0

        self.monster_max_health = int(10 * (1.25 ** (self.monster_level - 1)))
        if self.is_boss:
            self.monster_max_health *= 2

        self.monster_health = self.monster_max_health
        self.monster_image_idle, self.monster_image_hit = self.monster_images_boss if self.is_boss else self.monster_images_normal
        self.current_monster_image = self.monster_image_idle # Reset to idle

        # Play spawn sound
        if self.spawn_sound:
            self.spawn_sound.play()

    def handle_input(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = pygame.mouse.get_pos()
            # Check for monster click
            if self.monster_rect.collidepoint(mx, my):
                damage_to_deal = self.monster_health if self.one_hit_mode else self.player_damage
                self.take_damage(damage_to_deal, from_click=True)

            # Check for skill button click
            if self.skill_button_rect.collidepoint(mx, my):
                if self.skill_cooldown_timer == 0:
                    print("SKILL: Judgement activated!")
                    self.take_damage(self.player_damage * 4, from_click=True)
                    self.skill_cooldown_timer = 0 if self.no_cooldown_mode else self.skill_cooldown_duration
                    self.skill_effect_timer = self.skill_effect_duration

            # Handle Debug Menu Toggle
            if self.debug_menu_toggle_rect.collidepoint(mx, my):
                self.show_debug_menu = not self.show_debug_menu

            # Check for other debug button clicks ONLY if the menu is visible
            if self.show_debug_menu:
                if self.debug_money_btn_rect.collidepoint(mx, my):
                    print("DEBUG: Setting gold to 999,999,999")
                    self.player_gold = 999999999
                elif self.debug_gems_btn_rect.collidepoint(mx, my):
                    print("DEBUG: Setting gems to 999,999")
                    self.player_gems = 999999
                elif self.debug_one_hit_btn_rect.collidepoint(mx, my):
                    self.one_hit_mode = not self.one_hit_mode
                    print(f"DEBUG: One Hit mode is now {'ON' if self.one_hit_mode else 'OFF'}")
                elif self.debug_unlock_btn_rect.collidepoint(mx, my):
                    print("DEBUG: Unlocking all heroes (Level 1)")
                    for hero in self.heroes.values():
                        hero.level = max(1, hero.level)
                elif self.debug_upgrade_all_btn_rect.collidepoint(mx, my):
                    print("DEBUG: Upgrading all UNLOCKED heroes by 1 level")
                    for hero in self.heroes.values():
                        if hero.level > 0:
                            hero.level += 1
                elif self.debug_no_cooldown_btn_rect.collidepoint(mx, my):
                    self.no_cooldown_mode = not self.no_cooldown_mode
                    print(f"DEBUG: No Cooldown mode is now {'ON' if self.no_cooldown_mode else 'OFF'}")

    def update(self):
        if self.show_boss_warning:
            self.boss_warning_timer -= 1
            if self.boss_warning_timer <= 0:
                self.show_boss_warning = False
                self.spawn_next_monster()
            return # Pause game logic during warning

        if self.skill_cooldown_timer > 0:
            self.skill_cooldown_timer -= 1

        if self.skill_effect_timer > 0:
            self.skill_effect_timer -= 1

        if self.click_effect_timer > 0:
            self.click_effect_timer -= 1
            if self.click_effect_timer == 0:
                self.current_monster_image = self.monster_image_idle # Revert to idle image
        
        # Separate heroes by their effect (DPS vs. Click Damage)
        dps_heroes = [h for h in self.heroes.values() if h.rarity != "Mythical" and h.level > 0]
        click_heroes = [h for h in self.heroes.values() if h.rarity == "Mythical" and h.level > 0]

        # Calculate total passive DPS from non-Mythical heroes
        self.total_dps = sum(hero.current_dps for hero in dps_heroes)
        if self.total_dps > 0:
            self.take_damage(self.total_dps / FPS)

        # Calculate total bonus click damage from Mythical heroes
        # We can reuse the `current_dps` formula as a basis for click damage scaling
        base_damage_bonus = self.player_base_damage_level * (self.player_base_damage_level - 1)
        total_click_bonus = sum(hero.current_dps for hero in click_heroes)
        self.player_damage = self.player_base_damage + base_damage_bonus + total_click_bonus

        # Calculate crit chance (e.g., 0.5% per level, max of 50%)
        self.player_crit_chance = min(50.0, (self.player_crit_chance_level -1) * 0.5)

    def draw(self):
        # This method is now called on top of the existing gacha machine background
        # We only need to draw the monster, its UI, and the hero panel.
        self.monster_rect = self.current_monster_image.get_rect(center=(WIDTH // 2, 175))

        # --- Draw Monster and its UI ---
        monster_draw_pos = self.monster_rect.topleft
        
        # Calculate idle animation offset
        idle_offset_x = math.sin(pygame.time.get_ticks() * 0.002) * 5 # Speed and amplitude
        
        # Apply offsets
        final_draw_pos = [monster_draw_pos[0] + idle_offset_x, monster_draw_pos[1]]
        if self.click_effect_timer > 0:
            final_draw_pos[0] += random.randint(-2, 2)
            final_draw_pos[1] += random.randint(-2, 2)
        self.screen.blit(self.current_monster_image, final_draw_pos)

        # --- Draw Skill Explosion Effect ---
        if self.skill_effect_timer > 0:
            progress = self.skill_effect_timer / self.skill_effect_duration
            radius = (1 - progress) * 200 # Expands outwards
            alpha = progress * 255 # Fades out
            
            explosion_surf = pygame.Surface((radius*2, radius*2), pygame.SRCALPHA)
            pygame.draw.circle(explosion_surf, (255, 200, 0, alpha), (radius, radius), radius)
            self.screen.blit(explosion_surf, explosion_surf.get_rect(center=self.monster_rect.center))

        bar_width = 100
        bar_height = 10
        bar_x = self.monster_rect.centerx - bar_width // 2
        bar_y = self.monster_rect.top - 20
        health_ratio = max(0, self.monster_health / self.monster_max_health) if self.monster_max_health > 0 else 0
        pygame.draw.rect(self.screen, (255, 0, 0), (bar_x, bar_y, bar_width, bar_height))
        pygame.draw.rect(self.screen, (0, 255, 0), (bar_x, bar_y, bar_width * health_ratio, bar_height))
        pygame.draw.rect(self.screen, BLACK, (bar_x - 1, bar_y - 1, bar_width + 2, bar_height + 2), 1)

        # --- Draw Level Text and Boss Skull ---
        level_text_str = f"Level: {self.monster_level}"
        level_text = self.font.render(level_text_str, True, WHITE)
        level_rect = level_text.get_rect(center=(WIDTH // 2, 30))
        self.screen.blit(level_text, level_rect)

        if self.is_boss:
            skull_x = bar_x + bar_width + 15
            skull_y = bar_y - 5
            # Simple skull drawing
            pygame.draw.rect(self.screen, WHITE, (skull_x - 5, skull_y + 5, 10, 10), border_radius=2) # Jaw
            pygame.draw.circle(self.screen, WHITE, (skull_x, skull_y), 7) # Head
            pygame.draw.circle(self.screen, BLACK, (skull_x - 3, skull_y - 2), 2) # Eye
            pygame.draw.circle(self.screen, BLACK, (skull_x + 3, skull_y - 2), 2) # Eye

        # Draw player stats
        gold_text = self.font.render(f"Gold: {self.player_gold}", True, (255, 215, 0))
        self.screen.blit(gold_text, (20, 20))

        # Draw gems
        gem_text = self.font.render(f": {self.player_gems}", True, (0, 255, 255))
        self.draw_gem_icon((25, 55))
        self.screen.blit(gem_text, (45, 50))

        dps_text = self.font.render(f"DPS: {self.total_dps:.1f}", True, WHITE)
        self.screen.blit(dps_text, (20, 80))

        damage_text = self.font.render(f"Click Damage: {self.player_damage:.1f}", True, WHITE)
        self.screen.blit(damage_text, (20, 110))

        # --- Draw Boss Warning ---
        if self.show_boss_warning:
            # Pulsing "WARNING!" text
            alpha = (math.sin(pygame.time.get_ticks() * 0.01) + 1) / 2 * 255
            warning_font = pygame.font.SysFont("Arial", 72, bold=True)
            warning_text = warning_font.render("WARNING!", True, (255, 0, 0))
            warning_text.set_alpha(alpha)
            text_rect = warning_text.get_rect(center=(WIDTH // 2, HEIGHT // 2))
            self.screen.blit(warning_text, text_rect)

        self.draw_skill_button()
        self.draw_debug_menu()

    def draw_gem_icon(self, pos):
        """Draws a cyan diamond shape for the gem currency."""
        x, y = pos
        points = [
            (x, y + 10),      # Top point
            (x + 8, y + 20),  # Right point
            (x, y + 30),      # Bottom point
            (x - 8, y + 20)   # Left point
        ]
        pygame.draw.polygon(self.screen, (0, 200, 200), points) # Base color
        # Simple gradient by drawing a lighter triangle on the right
        gradient_points = [
            (x, y + 10),
            (x + 8, y + 20),
            (x, y + 30)
        ]
        pygame.draw.polygon(self.screen, (100, 255, 255), gradient_points)

    def draw_skill_button(self):
        """Draws the 'Judgement!' skill button on the middle left."""
        mouse_pos = pygame.mouse.get_pos()
        is_hovering = self.skill_button_rect.collidepoint(mouse_pos)
        
        # Cooldown logic
        cooldown_active = self.skill_cooldown_timer > 0
        
        # Button color
        if cooldown_active:
            btn_color = GRAY
        elif is_hovering:
            btn_color = (255, 220, 100)
        else:
            btn_color = (255, 215, 0)
            
        pygame.draw.rect(self.screen, btn_color, self.skill_button_rect, border_radius=10)
        pygame.draw.rect(self.screen, WHITE, self.skill_button_rect, 2, border_radius=10)
        
        # Draw cooldown overlay
        if cooldown_active:
            cooldown_ratio = self.skill_cooldown_timer / self.skill_cooldown_duration
            overlay_height = self.skill_button_rect.height * cooldown_ratio
            overlay_rect = pygame.Rect(self.skill_button_rect.x, self.skill_button_rect.y, self.skill_button_rect.width, overlay_height)
            pygame.draw.rect(self.screen, (0, 0, 0, 150), overlay_rect, border_top_left_radius=10, border_top_right_radius=10)

    def draw_debug_menu(self):
        # --- Draw Debug Menu ---
        mouse_pos = pygame.mouse.get_pos()
        
        # Draw the main toggle button
        toggle_hover = self.debug_menu_toggle_rect.collidepoint(mouse_pos)
        toggle_color = (100, 100, 120) if toggle_hover else (80, 80, 90)
        pygame.draw.rect(self.screen, toggle_color, self.debug_menu_toggle_rect, border_radius=5)
        toggle_text = self.small_font.render("Debug Menu", True, WHITE)
        self.screen.blit(toggle_text, toggle_text.get_rect(center=self.debug_menu_toggle_rect.center))

        if self.show_debug_menu:
            # Unlimited Money Button
            money_hover = self.debug_money_btn_rect.collidepoint(mouse_pos)
            money_color = (200, 200, 0) if money_hover else (150, 150, 0)
            pygame.draw.rect(self.screen, money_color, self.debug_money_btn_rect, border_radius=5)
            money_text = self.small_font.render("Unlimited Money", True, BLACK)
            self.screen.blit(money_text, money_text.get_rect(center=self.debug_money_btn_rect.center))

            # Unlimited Gems Button
            gems_hover = self.debug_gems_btn_rect.collidepoint(mouse_pos)
            gems_color = (100, 255, 255) if gems_hover else (80, 200, 200)
            pygame.draw.rect(self.screen, gems_color, self.debug_gems_btn_rect, border_radius=5)
            gems_text = self.small_font.render("Unlimited Gems", True, BLACK)
            self.screen.blit(gems_text, gems_text.get_rect(center=self.debug_gems_btn_rect.center))

            # One Hit Button
            one_hit_hover = self.debug_one_hit_btn_rect.collidepoint(mouse_pos)
            base_one_hit_color = (200, 50, 50) if self.one_hit_mode else (150, 20, 20)
            one_hit_color = (220, 70, 70) if one_hit_hover else base_one_hit_color
            pygame.draw.rect(self.screen, one_hit_color, self.debug_one_hit_btn_rect, border_radius=5)
            one_hit_text_str = f"One Hit: {'ON' if self.one_hit_mode else 'OFF'}"
            one_hit_text = self.small_font.render(one_hit_text_str, True, WHITE)
            self.screen.blit(one_hit_text, one_hit_text.get_rect(center=self.debug_one_hit_btn_rect.center))

            # Unlock All Heroes Button
            unlock_hover = self.debug_unlock_btn_rect.collidepoint(mouse_pos)
            unlock_color = (50, 50, 200) if unlock_hover else (20, 20, 150)
            pygame.draw.rect(self.screen, unlock_color, self.debug_unlock_btn_rect, border_radius=5)
            unlock_text = self.small_font.render("Unlock All Heroes", True, WHITE)
            self.screen.blit(unlock_text, unlock_text.get_rect(center=self.debug_unlock_btn_rect.center))

            # Upgrade All Heroes Button
            upgrade_all_hover = self.debug_upgrade_all_btn_rect.collidepoint(mouse_pos)
            upgrade_all_color = (50, 200, 50) if upgrade_all_hover else (20, 150, 20)
            pygame.draw.rect(self.screen, upgrade_all_color, self.debug_upgrade_all_btn_rect, border_radius=5)
            upgrade_all_text = self.small_font.render("Upgrade All Heroes +1", True, WHITE)
            self.screen.blit(upgrade_all_text, upgrade_all_text.get_rect(center=self.debug_upgrade_all_btn_rect.center))

            # No Cooldown Button
            no_cd_hover = self.debug_no_cooldown_btn_rect.collidepoint(mouse_pos)
            base_no_cd_color = (150, 100, 255) if self.no_cooldown_mode else (100, 50, 200)
            no_cd_color = (170, 120, 255) if no_cd_hover else base_no_cd_color
            pygame.draw.rect(self.screen, no_cd_color, self.debug_no_cooldown_btn_rect, border_radius=5)
            no_cd_text_str = f"No Cooldown: {'ON' if self.no_cooldown_mode else 'OFF'}"
            no_cd_text = self.small_font.render(no_cd_text_str, True, WHITE)
            self.screen.blit(no_cd_text, no_cd_text.get_rect(center=self.debug_no_cooldown_btn_rect.center))




def main():
    """Main function to run the standalone clicker game."""
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("RPG Clicker")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("Arial", 24, bold=True)

    game = ClickerGame(screen, font)

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            game.handle_input(event)

        game.update()

        screen.fill(UI_BG)
        game.draw()
        pygame.display.flip()

        clock.tick(FPS)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()