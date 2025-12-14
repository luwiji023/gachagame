import pygame
import sys
import random
from PIL import Image, ImageDraw, ImageFilter, ImageOps
import json
import time # For offline progress calculation
from config import *
from clickergame import ClickerGame
from herolist import HeroListView

# --- Gacha Costs ---
NORMAL_PULL_COST = 100
NORMAL_MULTI_PULL_COST = 1000
PREMIUM_PULL_COST = 500
PREMIUM_MULTI_PULL_COST = 5000

# --- Gem Costs ---
PREMIUM_PULL_GEM_COST = 1
PREMIUM_MULTI_PULL_GEM_COST = 10


# --- PILLOW ASSET GENERATION ---
def create_shiny_ball_texture(rarity_color, image_path=None, size=300):
    """
    Uses Pillow to create a circular 'photo' with a shiny outline.
    Returns a Pygame Surface.
    """
    # 1. Create a blank RGBA image
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    
    radius = (size // 2) - 10 # Leave room for border
    try:
        char_image = Image.open(image_path).convert("RGBA")
        # Resize the image to fit inside the circle
        char_image = ImageOps.fit(char_image, (radius * 2, radius * 2), Image.LANCZOS)
        
        # Create a circular mask
        mask = Image.new("L", char_image.size, 0)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.ellipse((0, 0, char_image.width, char_image.height), fill=255)
        
        # Paste the character image using the mask
        image.paste(char_image, (10, 10), mask)

    except (FileNotFoundError, TypeError, AttributeError, ValueError):
        print(f"Image not found for '{image_path}'. Drawing placeholder.")
        # Fallback to a random pattern if image is not found
        pattern_color = (random.randint(50, 200), random.randint(50, 200), random.randint(50, 200))
        draw.ellipse((10, 10, size-10, size-10), fill=pattern_color)

    # 3. Create the Shiny Outline (The Rarity Border)
    # We draw a thick stroke
    stroke_width = 15
    draw.ellipse((10, 10, size-10, size-10), outline=rarity_color, width=stroke_width)
    
    # 4. Add the "Shiny" Glare (Gloss effect)
    # A semi-transparent white oval on the top left
    gloss_w = size // 2
    gloss_h = size // 3
    gloss_layer = Image.new("RGBA", (size, size), (0,0,0,0))
    gloss_draw = ImageDraw.Draw(gloss_layer)
    gloss_draw.ellipse((40, 20, 40+gloss_w, 20+gloss_h), fill=(255, 255, 255, 120))
    
    # Rotate gloss slightly for style
    gloss_layer = gloss_layer.rotate(15, center=(size//2, size//2))
    
    # Composite the gloss onto the main image
    image = Image.alpha_composite(image, gloss_layer)

    # 5. Convert PIL Image to Pygame Surface
    mode = image.mode
    data = image.tobytes()
    py_image = pygame.image.fromstring(data, image.size, mode)
    return py_image

class BouncingBall:
    """A simple class to manage a bouncing ball's state and physics."""
    def __init__(self, x, y, radius, color, bounds):
        self.x = float(x)
        self.y = float(y)
        self.radius = radius
        self.color = color
        self.bounds = bounds  # (x_min, x_max, y_min, y_max)
        self.vx = random.uniform(-1, 1) * 1.5  # Horizontal velocity
        self.vy = random.uniform(-1, 1) * 1.5  # Vertical velocity

    def update(self):
        """Update ball position and handle collisions with bounds."""
        self.x += self.vx
        self.y += self.vy

        # Bounce off horizontal walls
        if self.x - self.radius < self.bounds[0]:
            self.vx *= -1
            self.x = self.bounds[0] + self.radius
        elif self.x + self.radius > self.bounds[1]:
            self.vx *= -1
            self.x = self.bounds[1] - self.radius

        # Bounce off vertical walls
        if self.y - self.radius < self.bounds[2]:
            self.vy *= -1
            self.y = self.bounds[2] + self.radius
        elif self.y + self.radius > self.bounds[3]:
            self.vy *= -1
            self.y = self.bounds[3] - self.radius

    def draw(self, surface):
        """Draw the ball and its shine."""
        pos = (int(self.x), int(self.y))
        pygame.draw.circle(surface, self.color, pos, self.radius)
        # Simple shine effect
        shine_pos = (int(self.x - self.radius * 0.25), int(self.y - self.radius * 0.25))
        pygame.draw.circle(surface, (255, 255, 255, 150), shine_pos, int(self.radius * 0.3))

class RevealOrb:
    """Represents a single clickable orb in the 10-pull reveal screen."""
    def __init__(self, result, rect):
        self.result = result
        self.rect = rect
        self.state = "UNCLEAVED"  # UNCLEAVED, CLEAVING, CLEAVED
        self.animation_timer = 0
        self.animation_duration = 30  # 0.5 seconds

    def cleave(self):
        if self.state == "UNCLEAVED":
            self.state = "CLEAVING"
            self.animation_timer = self.animation_duration

    def update(self):
        if self.state == "CLEAVING":
            self.animation_timer -= 1
            if self.animation_timer <= 0:
                self.state = "CLEAVED"

    def is_cleaved(self):
        return self.state == "CLEAVED"
# --- GAME ENGINE ---

class GachaponGame:
    def __init__(self, starting_state="GACHA_MENU"):
        pygame.init()
        pygame.mixer.init() # Initialize sound mixer
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT)) # Start in default landscape mode
        pygame.display.set_caption("Gacha Simulator")
        self.clock = pygame.time.Clock()
        self.recalculate_fonts() # Initialize fonts

        self.running = False
        # Game State
        self.state = "LOADING" # Start in a loading state to handle offline progress
        self.roll_timer = 0 
        self.current_result_image = None
        self.current_rarity_info = None
        self.multi_roll_results = [] # For the 10-pull results
        self.result_animation_timer = 0
        self.result_animation_duration = 30 # 0.5 seconds at 60 FPS
        self.viewing_collection_tier = None # e.g., "Legendary"
        self.reveal_orbs = []
        self.gacha_mode = "NORMAL" # "NORMAL" or "PREMIUM"
        self.initial_state = starting_state # The state to go to after loading

        # --- Integrated Clicker Game ---
        # This also opens the permanent upgrades screen
        # ClickerGame now manages all player data (heroes, levels, gold)
        self.clicker_game = ClickerGame(self.screen, self.font)
        self.hero_list_view = HeroListView(self.screen, self.font, self.clicker_game)

        # --- Music ---
        self.clicker_music_path = "finals-game/assets/Battle Arcade  16-Bit Arcade No Copyright Music.mp3"
        self.gacha_music_path = "finals-game/assets/Merchants And Innkeepers  16-Bit Arcade No Copyright Music.mp3"
        try:
            print(f"Found gacha music at: {self.gacha_music_path}")
        except Exception as e:
            print(f"Could not find gacha music: {e}")
            self.gacha_music_path = None

        try:
            # We don't load it here, just check the path. It will be loaded on demand.
            print(f"Found clicker music at: {self.clicker_music_path}")
        except Exception as e:
            print(f"Could not find clicker music: {e}")
            self.clicker_music_path = None


        # --- Load Background Image ---
        try:
            self.background_image = pygame.image.load('finals-game/assets/background.jpg').convert()
            self.background_image = pygame.transform.scale(self.background_image, (WIDTH, HEIGHT))
        except pygame.error as e:
            print(f"Error loading background image: {e}")
            self.background_image = None

        # --- Offline Progress ---
        self.offline_report = None # To store the results of offline calculation

        # Load game progress from file, which will trigger offline calculation
        self.load_game()

        self.pity_counter = 0 # Pity counter is also player-specific
        self.current_normal_rates = [] # To store dynamically calculated rates
        self.update_dynamic_rates() # Initial calculation
        self.premium_pity_counter = 0 # Separate pity for premium gacha

        self.stats_menu_expanded_width = 220
        self.stats_menu_collapsed_width = 40
        self.stats_menu_rect = pygame.Rect(WIDTH - self.stats_menu_collapsed_width, 0, self.stats_menu_expanded_width, HEIGHT)
        self.stats_menu_tier_rects = {} # To store clickable rects for the stats menu

        self.rarity_menu_expanded_width = 180
        self.rarity_menu_collapsed_width = 40
        self.rarity_menu_rect = pygame.Rect(0, 0, self.rarity_menu_collapsed_width, HEIGHT)

        self.skip_button_rect = pygame.Rect(WIDTH - 160, HEIGHT - 70, 150, 50)
        
        # Load Sound (Placeholder)
        # self.roll_sound = pygame.mixer.Sound("your_sound_file.wav") 
        
        # Pre-generate or load UI assets and initial state
        # --- Music ---
        self.clicker_music_path = "finals-game/assets/Battle Arcade  16-Bit Arcade No Copyright Music.mp3"
        self.gacha_music_path = "finals-game/assets/Merchants And Innkeepers  16-Bit Arcade No Copyright Music.mp3"
        try:
            print(f"Found gacha music at: {self.gacha_music_path}")
        except Exception as e:
            print(f"Could not find gacha music: {e}")
            self.gacha_music_path = None

        try:
            # We don't load it here, just check the path. It will be loaded on demand.
            print(f"Found clicker music at: {self.clicker_music_path}")
        except Exception as e:
            print(f"Could not find clicker music: {e}")
            self.clicker_music_path = None
        self.bouncing_balls = []
        self.machine_surface = self.draw_machine_bg()
        self.reset_bouncing_balls() # Initialize balls for the default "NORMAL" mode

    def update_dynamic_rates(self):
        """
        Calculates the soft pity rates for the normal gacha and stores them.
        This is the single source of truth for current normal rates.
        """
        import copy
        dynamic_tiers = copy.deepcopy(RARITY_TIERS)

        # The amount of "luck" to add to higher tiers
        luck_increase_per_tier = 0.1 * self.pity_counter
        total_luck_increase = 0

        high_tiers = ['Epic', 'Legendary', 'Mythical', 'Hidden']
        for tier in dynamic_tiers:
            if tier['name'] in high_tiers:
                tier['weight'] += luck_increase_per_tier
                total_luck_increase += luck_increase_per_tier
        
        # Remove the added luck from the 'Common' pool to keep it balanced
        for tier in dynamic_tiers:
            if tier['name'] == 'Common':
                tier['weight'] = max(0, tier['weight'] - total_luck_increase)
        
        self.current_normal_rates = dynamic_tiers

    def recalculate_fonts(self):
        """Recalculates font sizes based on the current scale factor."""
        self.font = pygame.font.SysFont("Arial", 24, bold=True)
        self.title_font = pygame.font.SysFont("Arial", 48, bold=True)
        self.rarity_menu_font = pygame.font.SysFont("Arial", 20, bold=True)
        self.rarity_menu_small_font = pygame.font.SysFont("Arial", 16)
        self.stats_menu_small_font = pygame.font.SysFont("Arial", 18)
        self.small_button_font = pygame.font.SysFont("Arial", 18, bold=True)

    # No handle_resize method needed as window is not resizable

    def reset_bouncing_balls(self):
        """Creates/resets the list of bouncing balls based on the current gacha mode."""
        self.bouncing_balls = []
        ball_radius = 20
        # Define the area where balls can bounce
        machine_w, machine_h = 400, 400
        machine_x = (WIDTH - machine_w) // 2
        machine_y = (HEIGHT - machine_h) // 2
        glass_x, glass_y = machine_x + 20, machine_y + 20 
        glass_w, glass_h = 360, 250
        scaled_radius = ball_radius
        bounds = (glass_x + scaled_radius, glass_x + glass_w - scaled_radius, glass_y + scaled_radius, glass_y + glass_h - scaled_radius)

        if self.gacha_mode == "NORMAL":
            color_pool = [tier['color'] for tier in RARITY_TIERS]
        else: # PREMIUM mode
            color_pool = [(255, 215, 0)] # Only gold

        for _ in range(15):
            x = random.randint(int(bounds[0]), int(bounds[1]))
            y = random.randint(int(bounds[2]), int(bounds[3]))
            color = random.choice(color_pool)
            ball = BouncingBall(x, y, ball_radius, color, bounds)
            self.bouncing_balls.append(ball)

    def draw_machine_bg(self):
        """Draws a vector-style Gachapon machine to use as background."""
        # Create a surface with per-pixel alpha for transparency
        surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        
        # The main body is now drawn separately to allow for color animation.
        # We only draw the static parts here.
        
        # Draw Glass Window (Blue-ish)
        machine_w, machine_h = 400, 400
        machine_x = (WIDTH - machine_w) // 2
        machine_y = (HEIGHT - machine_h) // 2
        glass_rect = pygame.Rect(machine_x + 20, machine_y + 20, 360, 250)
        pygame.draw.rect(surf, (200, 230, 255), glass_rect, border_radius=10)

        # Draw Output Hole
        output_rect = pygame.Rect(machine_x + 125, machine_y + 320, 150, 60)
        pygame.draw.rect(surf, (30, 30, 30), output_rect)
        
        return surf

    def draw_knob(self, surface, angle):
        """Draws the gachapon knob at a specific angle."""
        import math
        machine_w, machine_h = 400, 400
        machine_x = (WIDTH - machine_w) // 2
        machine_y = (HEIGHT - machine_h) // 2
        knob_center = (int(machine_x + 200), int(machine_y + 350))
        knob_radius = 25
        # 1. Draw the static circular part of the knob
        pygame.draw.circle(surface, (220, 220, 220), knob_center, knob_radius) # Base circle
        pygame.draw.circle(surface, (180, 180, 180), knob_center, knob_radius, 2) # Border for depth

        # 2. Calculate two endpoints for a line that passes through the center
        handle_radius = 20
        start_x = knob_center[0] - handle_radius * math.cos(math.radians(angle))
        start_y = knob_center[1] - handle_radius * math.sin(math.radians(angle))
        end_x = knob_center[0] + handle_radius * math.cos(math.radians(angle))
        end_y = knob_center[1] + handle_radius * math.sin(math.radians(angle))
        
        pygame.draw.line(surface, (150, 150, 150), (start_x, start_y), (end_x, end_y), 10)

    def _set_pity_counter(self, val):
        self.pity_counter = val

    def _get_pity_counter(self):
        return self.pity_counter

    def perform_gacha_pull(self, is_premium=False):
        """Logic to determine rarity based on percentages."""
        if is_premium:
            self.premium_pity_counter += 1
            current_pity = self.premium_pity_counter
            pity_threshold = PREMIUM_PITY_THRESHOLD
            base_tiers = PREMIUM_RARITY_TIERS
            pity_tiers = PREMIUM_PITY_RARITY_TIERS
        else:
            self.pity_counter += 1
            self.update_dynamic_rates() # Recalculate rates with new pity
            current_pity = self.pity_counter
            pity_threshold = PITY_THRESHOLD
            base_tiers = self.current_normal_rates # Use the calculated dynamic rates
            pity_tiers = PITY_RARITY_TIERS
            print(f"Pity Counter: {current_pity}/{pity_threshold}")

        tiers_to_use = base_tiers

        # Check if max pity is active for the corresponding gacha type
        if current_pity >= pity_threshold:
            print("MAX PITY RATES ARE ACTIVE!")
            tiers_to_use = pity_tiers

        weights = [tier['weight'] for tier in tiers_to_use]
        
        # random.choices returns a list, we take the first item
        rarity_selection = random.choices(tiers_to_use, weights=weights, k=1)[0]

        # Now, select a random item from that rarity tier
        possible_items = ITEMS_BY_RARITY.get(rarity_selection['name'], [])
        if not possible_items:
            print(f"Warning: No items found for rarity '{rarity_selection['name']}'. Defaulting to Common.")
            item_dict = random.choice(ITEMS_BY_RARITY["Common"])
            rarity_selection = next(t for t in RARITY_TIERS if t['name'] == 'Common')
        else:
            item_dict = random.choice(possible_items)

        # The final result is an object containing both item and rarity info
        # Ensure item_dict is a dictionary before proceeding
        result = {"name": item_dict.get('name'), "image": item_dict.get('image'), "rarity": rarity_selection}
        
        item_name = item_dict['name']
        # Reset pity if a high-tier item is received
        if is_premium:
            # Premium pity resets on Legendary or higher
            if rarity_selection['name'] in ['Legendary', 'Mythical', 'Hidden']:
                print(f"High rarity item '{item_name}' received! Premium pity counter reset.")
                self.premium_pity_counter = 0
        else:
            if rarity_selection['name'] in ['Legendary', 'Mythical', 'Hidden']:
                print(f"High rarity item '{item_name}' received! Pity counter reset.")
                self.pity_counter = 0
                self.update_dynamic_rates() # Recalculate rates after pity reset

        # --- INTEGRATION LOGIC ---
        # Instead of a separate collection, we update the ClickerGame's hero data.
        if item_name in self.clicker_game.heroes:
            # It's a duplicate, so level up the hero
            self.clicker_game.heroes[item_name].level += 1
            print(f"Pulled a duplicate '{item_name}'. Hero is now level {self.clicker_game.heroes[item_name].level}!")
        else:
            # This should not happen if clickergame initializes all heroes at level 0
            # But as a fallback, we can handle it.
            print(f"Error: Hero '{item_name}' not found in clicker game heroes.")
            
        return result

    def start_roll(self, is_premium=False):
        if is_premium:
            if self.clicker_game.player_gems >= PREMIUM_PULL_GEM_COST:
                self.clicker_game.player_gems -= PREMIUM_PULL_GEM_COST
                print(f"Spent {PREMIUM_PULL_GEM_COST} gems.")
            elif self.clicker_game.player_gold >= PREMIUM_PULL_COST:
                self.clicker_game.player_gold -= PREMIUM_PULL_COST
                print(f"Spent {PREMIUM_PULL_COST} gold.")
            else:
                print("Not enough currency for a premium pull.")
                return
        else: # Normal pull
            if self.clicker_game.player_gold < NORMAL_PULL_COST:
                print(f"Not enough gold! Need {NORMAL_PULL_COST}, have {self.clicker_game.player_gold}.")
                return
            self.clicker_game.player_gold -= NORMAL_PULL_COST
            print(f"Spent {NORMAL_PULL_COST} gold. Remaining gold: {self.clicker_game.player_gold}")
        self.state = "ROLLING" 
        self.roll_timer = 60 # Frames to animate (approx 1 second)
        self.current_rarity_info = None # Reset for new roll
        
        # TODO: Play music/sound here
        # pygame.mixer.music.load("gacha_roll.mp3")
        # pygame.mixer.music.play()
        self.current_roll_is_premium = is_premium
        print("Music Playing: *Crank sound* *Music*")

    def start_multi_roll(self):
        """Performs 10 gacha pulls and prepares the multi-result screen."""
        cost = NORMAL_MULTI_PULL_COST
        if self.clicker_game.player_gold < cost:
            print(f"Not enough gold for a 10-pull! Need {cost}, have {self.clicker_game.player_gold}.")
            return

        self.clicker_game.player_gold -= cost
        print(f"Spent {cost} gold. Remaining gold: {self.clicker_game.player_gold}")
        self.multi_roll_results.clear()
        print("Starting a 10-pull!")
        for i in range(10):
            print(f"Pulling item {i+1}/10...")
            result = self.perform_gacha_pull()
            self.multi_roll_results.append(result)

        # --- Set up the reveal orbs ---
        self.reveal_orbs = []
        items_per_row = 5
        padding = 20
        grid_width = WIDTH - 100
        orb_size = (grid_width - (items_per_row - 1) * padding) // items_per_row
        start_x = (WIDTH - grid_width) // 2
        start_y = 120
        for i, result in enumerate(self.multi_roll_results):
            row = i // items_per_row
            col = i % items_per_row
            x = start_x + col * (orb_size + padding)
            y = start_y + row * (orb_size + padding + 40) # Extra space for text
            rect = pygame.Rect(x, y, orb_size, orb_size)
            self.reveal_orbs.append(RevealOrb(result, rect))
        self.state = "MULTI_REVEAL"

    def start_multi_premium_roll(self):
        """Performs 10 premium gacha pulls and prepares the multi-result screen."""
        if self.clicker_game.player_gems >= PREMIUM_MULTI_PULL_GEM_COST:
            self.clicker_game.player_gems -= PREMIUM_MULTI_PULL_GEM_COST
            print(f"Spent {PREMIUM_MULTI_PULL_GEM_COST} gems for a 10-pull.")
        elif self.clicker_game.player_gold >= PREMIUM_MULTI_PULL_COST:
            self.clicker_game.player_gold -= PREMIUM_MULTI_PULL_COST
            print(f"Spent {PREMIUM_MULTI_PULL_COST} gold for a 10-pull.")
        else:
            print("Not enough currency for a premium 10-pull.")
            return
            
        self.multi_roll_results.clear()
        print("Starting a 10-pull (Premium)!")
        for i in range(10):
            print(f"Pulling premium item {i+1}/10...")
            result = self.perform_gacha_pull(is_premium=True)
            self.multi_roll_results.append(result)

        # --- Set up the reveal orbs ---
        self.reveal_orbs = []
        items_per_row = 5
        padding = 20
        grid_width = WIDTH - 100
        orb_size = (grid_width - (items_per_row - 1) * padding) // items_per_row
        start_x = (WIDTH - grid_width) // 2
        start_y = 120
        for i, result in enumerate(self.multi_roll_results):
            row = i // items_per_row
            col = i % items_per_row
            x = start_x + col * (orb_size + padding)
            y = start_y + row * (orb_size + padding + 40) # Extra space for text
            rect = pygame.Rect(x, y, orb_size, orb_size)
            self.reveal_orbs.append(RevealOrb(result, rect))
        self.state = "MULTI_REVEAL"

    def handle_input(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                # Instead of quitting, we stop the game loop to return to the menu.
                self.running = False
                return
            
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1: # Left click
                mx, my = pygame.mouse.get_pos()
                
                exit_to_menu_rect = pygame.Rect(WIDTH - 140, HEIGHT - 55, 120, 35)
                if self.state == "GACHA_MENU":
                    is_hovering_ui = self.stats_menu_rect.collidepoint(mx, my) or self.rarity_menu_rect.collidepoint(mx, my)

                    # --- Check for UI Switch Clicks ---
                    clicker_game_btn_rect = pygame.Rect(WIDTH // 2 - 90, 20, 180, 50)
                    switch_normal_rect = pygame.Rect(WIDTH // 2 - 190, 450, 180, 50)
                    switch_premium_rect = pygame.Rect(WIDTH // 2 + 10, 450, 180, 50)
                    if switch_normal_rect.collidepoint(mx, my):
                        if self.gacha_mode != "NORMAL":
                            self.gacha_mode = "NORMAL"
                            self.reset_bouncing_balls()
                        return
                    elif switch_premium_rect.collidepoint(mx, my):
                        if self.gacha_mode != "PREMIUM":
                            self.gacha_mode = "PREMIUM"
                            self.reset_bouncing_balls()
                        return
                    elif clicker_game_btn_rect.collidepoint(mx, my):
                        print("Switching to Clicker Game view...")
                        # --- Play Clicker Music ---
                        if self.clicker_music_path and not pygame.mixer.music.get_busy():
                            try:
                                pygame.mixer.music.load(self.clicker_music_path)
                                pygame.mixer.music.set_volume(0.5)
                                pygame.mixer.music.play(-1) # Loop indefinitely
                            except pygame.error as e:
                                print(f"Could not play music when switching to clicker: {e}")
                        self.state = "CLICKER_GAME"
                        return
                    elif exit_to_menu_rect.collidepoint(mx, my):
                        print("Returning to Main Menu...")
                        pygame.mixer.music.stop()
                        self.running = False
                        return

                    # --- Check for Pull Button Clicks ---
                    btn_x1_rect = pygame.Rect(WIDTH // 2 - 190, 520, 180, 60)
                    btn_x10_rect = pygame.Rect(WIDTH // 2 + 10, 520, 180, 60)

                    is_premium = self.gacha_mode == "PREMIUM"

                    if btn_x1_rect.collidepoint(mx, my) and not is_hovering_ui:
                        self.start_roll(is_premium=is_premium)
                        return
                    elif btn_x10_rect.collidepoint(mx, my) and not is_hovering_ui:
                        if is_premium:
                            self.start_multi_premium_roll()
                        else:
                            self.start_multi_roll()
                        return
                    
                    # Check for clicks on the stats panel tiers
                    for tier_name, rect in self.stats_menu_tier_rects.items():
                        if rect.collidepoint(mx, my):
                            self.viewing_collection_tier = tier_name
                            self.state = "COLLECTION"
                            return
                
                elif self.state == "OFFLINE_PROGRESS":
                    self.state = self.initial_state # Go to the intended starting screen
                    self.offline_report = None # Clear the report
                
                elif self.state == "RESULT":
                    self.current_rarity_info = None 
                    self.state = "GACHA_MENU"
                elif self.state == "MULTI_RESULT":
                    self.state = "GACHA_MENU"
                elif self.state == "COLLECTION": # This state is for viewing the collection, not the clicker game
                    self.state = "GACHA_MENU"
                elif self.state == "MULTI_REVEAL":
                    # Check if all orbs are cleaved
                    all_cleaved = all(orb.is_cleaved() for orb in self.reveal_orbs)
                    if all_cleaved:
                        # If all are revealed, any click goes to the summary screen
                        self.state = "MULTI_RESULT"
                    else:
                        # Otherwise, check for clicks on individual orbs
                        for orb in self.reveal_orbs:
                            if orb.rect.collidepoint(mx, my):
                                orb.cleave()
                        # Check for skip button click
                        if self.skip_button_rect.collidepoint(mx, my):
                            print("Skip button clicked. Revealing all.")
                            self.state = "MULTI_RESULT"
                elif self.state == "CLICKER_GAME":
                    # Pass input to the clicker game, but check for an exit condition
                    exit_to_menu_rect = pygame.Rect(WIDTH - 140, 10, 120, 35) # Back to Menu button
                    gacha_game_btn_rect = pygame.Rect(WIDTH - 275, 10, 120, 35) # Gacha Game button
                    upgrade_heroes_btn_rect = pygame.Rect(WIDTH // 2 - 100, HEIGHT - 70, 200, 50)
                    perm_upgrade_btn_rect = pygame.Rect(WIDTH // 2 - 320, HEIGHT - 70, 200, 50)

                    if exit_to_menu_rect.collidepoint(mx, my):
                        print("Returning to Main Menu...")
                        pygame.mixer.music.stop() # Stop music on exit
                        self.running = False
                        # Save progress when exiting to menu
                        self.save_game()
                    elif gacha_game_btn_rect.collidepoint(mx, my):
                        print("Switching to Gacha Game view...")
                        pygame.mixer.music.stop() # Stop clicker music
                        # --- Play Gacha Music ---
                        if self.gacha_music_path:
                            try:
                                pygame.mixer.music.load(self.gacha_music_path)
                                pygame.mixer.music.play(-1)
                            except pygame.error as e:
                                print(f"Could not play gacha music: {e}")
                        self.state = "GACHA_MENU"
                        # No save here, just switching views
                    elif upgrade_heroes_btn_rect.collidepoint(mx, my):
                        print("Opening Hero Upgrade screen...")
                        # --- Resize window for Hero List ---
                        self.screen = pygame.display.set_mode((1024, 768))
                        self.hero_list_view.screen = self.screen # Update screen reference
                        self.state = "HERO_LIST_VIEW"
                    elif perm_upgrade_btn_rect.collidepoint(mx, my):
                        print("Opening Permanent Upgrades screen...")
                        from permanent_upgrades import PermanentUpgradesScreen
                        self.perm_upgrades_view = PermanentUpgradesScreen(self.screen, self.clicker_game)
                        # This was a bug, it should go to the new view, not hero list
                        self.state = "PERM_UPGRADE_VIEW"
                    else:
                        self.clicker_game.handle_input(event)
                elif self.state == "HERO_LIST_VIEW":
                    back_to_clicker_rect = pygame.Rect(1024 - 140, 10, 120, 35)
                    exit_to_menu_rect = pygame.Rect(1024 - 275, 10, 120, 35)

                    if back_to_clicker_rect.collidepoint(mx, my):
                        print("Returning to Clicker Game view...")
                        # --- Resize window back to Landscape ---
                        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
                        self.clicker_game.screen = self.screen # Update screen reference
                        pygame.mixer.music.play(-1) # Resume looping music
                        self.hero_list_view.screen = self.screen # Also update for consistency
                        self.state = "CLICKER_GAME"
                    elif exit_to_menu_rect.collidepoint(mx, my):
                        print("Returning to Main Menu...")
                        # --- Resize window back to Landscape BEFORE exiting ---
                        pygame.mixer.music.stop() # Stop music on exit
                        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
                        pygame.mixer.music.stop() # Stop music on exit
                        self.save_game()
                        self.running = False
                    else:
                        self.hero_list_view.handle_input(event)
                elif self.state == "PERM_UPGRADE_VIEW":
                    result = self.perm_upgrades_view.handle_input(event)
                    if result == "BACK":
                        pygame.mixer.music.play(-1) # Resume looping music
                        self.state = "CLICKER_GAME"
                        # self.perm_upgrades_view = None # This is already here, but good to note
                        self.perm_upgrades_view = None # Clean up

            
            if event.type == pygame.KEYDOWN:
                if self.state == "GACHA_MENU":
                    if event.key == pygame.K_e:
                        self.start_roll()
                    elif event.key == pygame.K_q: 
                        self.start_multi_roll()

    def save_game(self):
        """Saves the current game state to a JSON file."""
        print("Saving game progress...")
        hero_levels = {name: hero.level for name, hero in self.clicker_game.heroes.items()}
        

        save_data = {
            "player_gold": self.clicker_game.player_gold,
            "player_gems": self.clicker_game.player_gems,
            "player_base_damage_level": self.clicker_game.player_base_damage_level,
            "player_crit_chance_level": self.clicker_game.player_crit_chance_level,
            "monster_level": self.clicker_game.monster_level,
            "pity_counter": self.pity_counter,
            "premium_pity_counter": self.premium_pity_counter,
            "hero_levels": hero_levels,
            "last_save_time": time.time(),
            "total_dps_on_save": self.clicker_game.total_dps
        }

        try:
            with open("savegame.json", "w") as f:
                json.dump(save_data, f, indent=4)
            print("Game saved successfully.")
        except IOError as e:
            print(f"Error saving game: {e}")

    def load_game(self):
        """Loads the game state from a JSON file if it exists."""
        try:
            with open("savegame.json", "r") as f:
                save_data = json.load(f)
                
                self.clicker_game.player_gold = save_data.get("player_gold", 0)
                self.clicker_game.player_gems = save_data.get("player_gems", 0)
                self.clicker_game.monster_level = save_data.get("monster_level", 1)
                self.clicker_game.player_base_damage_level = save_data.get("player_base_damage_level", 1)
                self.clicker_game.player_crit_chance_level = save_data.get("player_crit_chance_level", 1)
                self.pity_counter = save_data.get("pity_counter", 0)
                self.premium_pity_counter = save_data.get("premium_pity_counter", 0)
                
                hero_levels = save_data.get("hero_levels", {})
                for name, level in hero_levels.items():
                    if name in self.clicker_game.heroes:
                        self.clicker_game.heroes[name].level = level
                
                # After loading levels, spawn the correct monster
                self.clicker_game.spawn_next_monster()
                print("Game progress loaded.")

                # --- Calculate Offline Progress ---
                last_save_time = save_data.get("last_save_time")
                if last_save_time:
                    offline_seconds = time.time() - last_save_time
                    dps_on_save = save_data.get("total_dps_on_save", 0)
                    self.calculate_offline_progress(offline_seconds, dps_on_save)
                else:
                    # No previous save time, so just go to the game
                    self.state = self.initial_state

        except FileNotFoundError:
            print("No save file found. Starting a new game.")
            self.state = self.initial_state # Go directly to the game
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error loading save file: {e}. Starting a new game.")
            self.state = self.initial_state # Go directly to the game

        # --- Start Initial Music based on state ---
        if self.state == "GACHA_MENU" and self.gacha_music_path:
            try:
                print("Playing initial Gacha music.")
                pygame.mixer.music.load(self.gacha_music_path)
                pygame.mixer.music.play(-1)
            except pygame.error as e:
                print(f"Could not play initial gacha music: {e}")

    def calculate_offline_progress(self, offline_seconds, dps):
        """Calculates gold earned and monsters defeated while offline."""
        if dps <= 0 or offline_seconds <= 10:
            self.state = self.initial_state
            return

        # Cap offline time to 8 hours for balance
        max_offline_seconds = 8 * 60 * 60 
        capped_seconds = min(offline_seconds, max_offline_seconds)

        total_damage_dealt = dps * capped_seconds
        
        # Simulate the kills
        gold_earned = 0
        monsters_defeated = 0
        
        # Use copies of monster stats to simulate
        temp_monster_health = int(10 * (1.25 ** (self.clicker_game.monster_level - 1)))
        temp_monster_level = self.clicker_game.monster_level

        while total_damage_dealt > temp_monster_health:
            total_damage_dealt -= temp_monster_health
            gold_earned += temp_monster_level * 5
            monsters_defeated += 1
            temp_monster_level += 1
            temp_monster_health = int(10 * (1.25 ** (temp_monster_level - 1)))

        # Apply the results
        self.clicker_game.player_gold += gold_earned
        self.clicker_game.monster_level += monsters_defeated
        
        # Create a report to show the player
        self.offline_report = (capped_seconds, gold_earned, monsters_defeated)
        self.state = "OFFLINE_PROGRESS"

    def update(self):
        if self.state == "ROLLING":
            self.roll_timer -= 1

            if self.roll_timer <= 0:
                # Check if we've already determined the result (for the dramatic pause)
                if self.current_rarity_info is None:
                    # First, determine the result of the pull
                    self.current_rarity_info = self.perform_gacha_pull(getattr(self, 'current_roll_is_premium', False))

                    # If it's a high-tier item, add a dramatic pause!
                    if self.current_rarity_info['rarity']['name'] in ['Legendary', 'Mythical', 'Hidden']:
                        print("DRAMATIC PAUSE! High rarity item incoming...")
                        self.roll_timer = 120 # Add 2 extra seconds of shaking
                        return # Exit update for this frame to let the timer count down

                # --- This part runs after the timer is finished (including any dramatic pause) ---
                
                # Create the result image
                self.current_result_image = create_shiny_ball_texture(self.current_rarity_info['rarity']['color'], image_path=self.current_rarity_info.get('image'))
                
                # Transition to the internal result screen
                self.result_animation_timer = 0 # Reset pop-in animation
                self.current_roll_is_premium = False # Reset the flag
                self.state = "RESULT"

        elif self.state == "RESULT":
            if self.result_animation_timer < self.result_animation_duration:
                self.result_animation_timer += 1
        
        # Always update the balls if we are in the menu
        if self.state == "GACHA_MENU":
            for ball in self.bouncing_balls:
                ball.update()
        elif self.state == "MULTI_REVEAL":
            for orb in self.reveal_orbs:
                orb.update()
        elif self.state == "CLICKER_GAME":
            self.clicker_game.update()


    def draw_menu_ui(self):
        mouse_pos = pygame.mouse.get_pos()
        
        # --- Pity Counter Display ---
        # Positioned next to the collapsed rarity menu
        pity_x = self.rarity_menu_collapsed_width + 15
        pity_text_str = f"Pity: {self.pity_counter} / {PITY_THRESHOLD}"
        
        # Draw shadow for readability
        pity_shadow = self.font.render(pity_text_str, True, BLACK)
        self.screen.blit(pity_shadow, (pity_x + 2, 17))
        # Draw main text
        pity_text = self.font.render(pity_text_str, True, WHITE)
        self.screen.blit(pity_text, (pity_x, 15))

        # --- Premium Pity Counter Display ---
        pity_text_str = f"Premium Pity: {self.premium_pity_counter} / {PREMIUM_PITY_THRESHOLD}"
        pity_shadow = self.font.render(pity_text_str, True, BLACK)
        self.screen.blit(pity_shadow, (pity_x + 2, 47))
        pity_text = self.font.render(pity_text_str, True, WHITE)
        self.screen.blit(pity_text, (pity_x, 45))

        # --- Gacha Mode Switch UI ---
        switch_normal_rect = pygame.Rect(WIDTH // 2 - 190, 450, 180, 50)
        switch_premium_rect = pygame.Rect(WIDTH // 2 + 10, 450, 180, 50)

        # Draw Normal Switch
        is_normal_active = self.gacha_mode == "NORMAL"
        normal_color = (255, 200, 0) if is_normal_active else (50, 50, 60)
        pygame.draw.rect(self.screen, normal_color, switch_normal_rect, border_radius=10)
        pygame.draw.rect(self.screen, WHITE, switch_normal_rect, 2 if is_normal_active else 1, border_radius=10)
        normal_text = self.font.render("Normal", True, BLACK if is_normal_active else GRAY)
        self.screen.blit(normal_text, normal_text.get_rect(center=switch_normal_rect.center))

        # Draw Premium Switch
        is_premium_active = self.gacha_mode == "PREMIUM"
        premium_color = (255, 100, 255) if is_premium_active else (50, 50, 60)
        pygame.draw.rect(self.screen, premium_color, switch_premium_rect, border_radius=10)
        pygame.draw.rect(self.screen, WHITE, switch_premium_rect, 2 if is_premium_active else 1, border_radius=10)
        premium_text = self.font.render("Premium", True, BLACK if is_premium_active else GRAY)
        self.screen.blit(premium_text, premium_text.get_rect(center=switch_premium_rect.center))


        # --- Dynamic Pull Buttons ---
        btn_x1_rect = pygame.Rect(WIDTH // 2 - 190, 520, 180, 60)
        btn_x10_rect = pygame.Rect(WIDTH // 2 + 10, 520, 180, 60)

        is_premium_mode = self.gacha_mode == "PREMIUM"
        base_color = (200, 80, 200) if is_premium_mode else (200, 150, 0)
        hover_color = (255, 100, 255) if is_premium_mode else (255, 200, 0)
        cost_x1 = PREMIUM_PULL_COST if is_premium_mode else NORMAL_PULL_COST
        cost_x10 = PREMIUM_MULTI_PULL_COST if is_premium_mode else NORMAL_MULTI_PULL_COST
        can_afford_x1 = self.clicker_game.player_gold >= cost_x1 or (is_premium_mode and self.clicker_game.player_gems >= PREMIUM_PULL_GEM_COST)
        can_afford_x10 = self.clicker_game.player_gold >= cost_x10 or (is_premium_mode and self.clicker_game.player_gems >= PREMIUM_MULTI_PULL_GEM_COST)

        # Draw "PULL x1" Button
        color_x1 = hover_color if btn_x1_rect.collidepoint(mouse_pos) else base_color
        pygame.draw.rect(self.screen, color_x1, btn_x1_rect, border_radius=15)
        pygame.draw.rect(self.screen, WHITE, btn_x1_rect, 3, border_radius=15)
        text_x1 = self.font.render("PULL x1", True, BLACK)
        self.screen.blit(text_x1, text_x1.get_rect(center=btn_x1_rect.center))
        # Draw cost text
        cost_text_color = WHITE if can_afford_x1 else (255, 80, 80)
        cost_str_x1 = f"{cost_x1} Gold"
        if is_premium_mode:
            cost_str_x1 += f" / {PREMIUM_PULL_GEM_COST} Gem"
        cost_text_x1 = self.small_button_font.render(cost_str_x1, True, cost_text_color)
        cost_rect_x1 = cost_text_x1.get_rect(center=(btn_x1_rect.centerx, btn_x1_rect.bottom + 15))
        self.screen.blit(cost_text_x1, cost_rect_x1)

        # Draw "PULL x10" Button
        color_x10 = hover_color if btn_x10_rect.collidepoint(mouse_pos) else base_color
        pygame.draw.rect(self.screen, color_x10, btn_x10_rect, border_radius=15)
        pygame.draw.rect(self.screen, WHITE, btn_x10_rect, 3, border_radius=15)
        text_x10 = self.font.render("PULL x10", True, BLACK)
        self.screen.blit(text_x10, text_x10.get_rect(center=btn_x10_rect.center))
        # Draw cost text
        cost_text_color = WHITE if can_afford_x10 else (255, 80, 80)
        cost_str_x10 = f"{cost_x10} Gold"
        if is_premium_mode:
            cost_str_x10 += f" / {PREMIUM_MULTI_PULL_GEM_COST} Gems"
        cost_text_x10 = self.small_button_font.render(cost_str_x10, True, cost_text_color)
        cost_rect_x10 = cost_text_x10.get_rect(center=(btn_x10_rect.centerx, btn_x10_rect.bottom + 15))
        self.screen.blit(cost_text_x10, cost_rect_x10)
        
        # Title
        title = self.title_font.render("GACHAPON SIMULATOR", True, WHITE)
        title_rect = title.get_rect(center=(WIDTH//2, 80))
        # Shadow
        title_shadow = self.title_font.render("GACHAPON SIMULATOR", True, BLACK)
        self.screen.blit(title_shadow, (title_rect.x + 3, title_rect.y + 3))
        self.screen.blit(title, title_rect)

        # --- Button to switch to Clicker Game (at the top) ---
        clicker_game_btn_rect = pygame.Rect(WIDTH // 2 - 90, 20, 180, 50)
        is_hovering_clicker = clicker_game_btn_rect.collidepoint(mouse_pos)
        btn_color = (0, 150, 150) if is_hovering_clicker else (0, 100, 100)
        pygame.draw.rect(self.screen, btn_color, clicker_game_btn_rect, border_radius=10)
        pygame.draw.rect(self.screen, WHITE, clicker_game_btn_rect, 2, border_radius=10)
        btn_text = self.font.render("Hero Game", True, WHITE)
        self.screen.blit(btn_text, btn_text.get_rect(center=clicker_game_btn_rect.center))

        # --- Button to Exit to Main Menu ---
        exit_to_menu_rect = pygame.Rect(WIDTH - 140, HEIGHT - 55, 120, 35)
        is_hovering_exit = exit_to_menu_rect.collidepoint(mouse_pos)
        exit_btn_color = (180, 50, 50) if is_hovering_exit else (120, 30, 30)
        pygame.draw.rect(self.screen, exit_btn_color, exit_to_menu_rect, border_radius=8)
        pygame.draw.rect(self.screen, WHITE, exit_to_menu_rect, 2, border_radius=8)
        exit_btn_text = self.small_button_font.render("Back to Menu", True, WHITE)
        self.screen.blit(exit_btn_text, exit_btn_text.get_rect(center=exit_to_menu_rect.center))

        # --- Gold Display ---
        gold_text_str = f"Gold: {self.clicker_game.player_gold}"
        gold_shadow = self.font.render(gold_text_str, True, BLACK)
        self.screen.blit(gold_shadow, (self.rarity_menu_collapsed_width + 17, 77))
        gold_text = self.font.render(gold_text_str, True, (255, 215, 0))
        self.screen.blit(gold_text, (self.rarity_menu_collapsed_width + 15, 75))

        # --- Gem Display ---
        self.clicker_game.draw_gem_icon((self.rarity_menu_collapsed_width + 15, 110))
        gem_text_str = f": {self.clicker_game.player_gems}"
        gem_shadow = self.font.render(gem_text_str, True, BLACK)
        self.screen.blit(gem_shadow, (self.rarity_menu_collapsed_width + 37, 107))
        gem_text = self.font.render(gem_text_str, True, (0, 255, 255))
        self.screen.blit(gem_text, (self.rarity_menu_collapsed_width + 35, 105))
        # Draw the static knob
        # self.draw_knob(self.screen, 0) # Knob is drawn as part of the machine now

    def draw_stats_menu(self):
        # ... (rest of the function is unchanged)
        pass

    def draw_offline_progress_screen(self):
        """Draws a screen summarizing offline gains."""
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(240)
        overlay.fill(UI_BG)
        self.screen.blit(overlay, (0, 0))

        if not self.offline_report:
            return

        seconds, gold, monsters = self.offline_report
        minutes = seconds / 60
        hours = minutes / 60

        time_str = f"{int(hours)}h {int(minutes % 60)}m"

        title_text = self.title_font.render("Welcome Back!", True, WHITE)
        self.screen.blit(title_text, title_text.get_rect(center=(WIDTH // 2, 150)))

        line1 = self.font.render(f"While you were away for {time_str}:", True, WHITE)
        line2 = self.font.render(f"You defeated {monsters} monsters", True, WHITE)
        line3 = self.font.render(f"and earned {gold} gold!", True, (255, 215, 0))
        
        self.screen.blit(line1, line1.get_rect(center=(WIDTH // 2, 250)))
        self.screen.blit(line2, line2.get_rect(center=(WIDTH // 2, 300)))
        self.screen.blit(line3, line3.get_rect(center=(WIDTH // 2, 350)))

        cont_text = self.font.render("Click to Continue", True, WHITE)
        self.screen.blit(cont_text, cont_text.get_rect(center=(WIDTH // 2, HEIGHT - 100)))

    def draw_stats_menu(self):
        """Draws a hoverable menu on the right to show pull statistics."""
        mouse_pos = pygame.mouse.get_pos()
        is_hovering = self.stats_menu_rect.collidepoint(mouse_pos)

        # Determine current width based on hover state
        target_x = WIDTH - self.stats_menu_expanded_width if is_hovering else WIDTH - self.stats_menu_collapsed_width
        
        # Smoothly animate the menu position
        # Move 10% of the distance to the target each frame for a smooth slide
        self.stats_menu_rect.x += (target_x - self.stats_menu_rect.x) * 0.1

        # Draw the background panel
        panel_surface = pygame.Surface((self.stats_menu_expanded_width, HEIGHT), pygame.SRCALPHA)
        panel_surface.fill((20, 20, 25, 230)) # Semi-transparent dark background
        self.screen.blit(panel_surface, (self.stats_menu_rect.x, 0))

        # Draw a border/handle
        handle_color = (255, 200, 0) if is_hovering else (200, 150, 0)
        pygame.draw.rect(self.screen, handle_color, (self.stats_menu_rect.x, 0, 10, HEIGHT))

        # --- Draw Content ---
        # Only draw content if the menu is mostly expanded
        if self.stats_menu_rect.x < WIDTH - self.stats_menu_collapsed_width - 5:
            # Title
            self.stats_menu_tier_rects.clear() # Reset rects for the new frame
            stats_title = self.font.render("PULL STATS", True, WHITE)
            self.screen.blit(stats_title, (self.stats_menu_rect.x + 25, 20))

            # Rarity List
            y_offset = 70
            for tier in RARITY_TIERS:
                tier_rect = pygame.Rect(self.stats_menu_rect.x + 15, y_offset, self.stats_menu_expanded_width - 30, 30)
                self.stats_menu_tier_rects[tier['name']] = tier_rect

                # Draw rarity color indicator
                pygame.draw.circle(self.screen, tier['color'], (tier_rect.x + 20, tier_rect.centery), 8)

                # Draw rarity name
                name_text = self.stats_menu_small_font.render(tier['name'], True, WHITE)
                self.screen.blit(name_text, (tier_rect.x + 40, tier_rect.y + 5))

                # Draw count
                count = sum(1 for hero in self.clicker_game.heroes.values() if hero.rarity == tier['name'] and hero.level > 0)
                count_text = self.font.render(str(count), True, WHITE)
                self.screen.blit(count_text, (tier_rect.right - count_text.get_width() - 10, tier_rect.y + 2))

                # Highlight on hover
                if tier_rect.collidepoint(mouse_pos):
                    pygame.draw.rect(self.screen, (255, 255, 255, 50), tier_rect, border_radius=5)
                y_offset += 35
        else:
            # Draw vertical "STATS" text when collapsed
            stats_label = self.font.render("STATS", True, WHITE)
            stats_label = pygame.transform.rotate(stats_label, 90)
            self.screen.blit(stats_label, (self.stats_menu_rect.x + 5, HEIGHT // 2 - stats_label.get_height() // 2))

    def draw_rarity_menu(self):
        """Draws a hoverable menu on the left to show gacha rates."""
        mouse_pos = pygame.mouse.get_pos()
        is_hovering = self.rarity_menu_rect.collidepoint(mouse_pos)

        # Determine current width based on hover state
        target_width = self.rarity_menu_expanded_width if is_hovering else self.rarity_menu_collapsed_width
        
        # Smoothly animate the menu position
        self.rarity_menu_rect.w += (target_width - self.rarity_menu_rect.w) * 0.1

        # Draw the background panel
        panel_surface = pygame.Surface((self.rarity_menu_rect.width, HEIGHT), pygame.SRCALPHA)
        panel_surface.fill((20, 20, 25, 230))
        self.screen.blit(panel_surface, (0, 0))

        # Draw a border/handle on the right side
        handle_color = (255, 200, 0) if is_hovering else (200, 150, 0)
        pygame.draw.rect(self.screen, handle_color, (self.rarity_menu_rect.right - 10, 0, 10, HEIGHT))

        # --- Draw Content ---
        if self.rarity_menu_rect.width > self.rarity_menu_collapsed_width + 5:
            # Title
            title_text = "Normal Rates" if self.gacha_mode == "NORMAL" else "Premium Rates"
            rates_title = self.rarity_menu_font.render(title_text, True, WHITE)
            self.screen.blit(rates_title, (15, 20))

            # Determine which tiers to display
            tiers_to_display = self.current_normal_rates if self.gacha_mode == "NORMAL" else PREMIUM_RARITY_TIERS
            
            # Calculate total weight for percentage calculation
            total_weight = sum(tier['weight'] for tier in tiers_to_display)

            # Rarity List
            y_offset = 60
            for tier in tiers_to_display:
                tier_rect = pygame.Rect(15, y_offset, self.rarity_menu_expanded_width - 30, 30)

                # Draw rarity color indicator
                pygame.draw.circle(self.screen, tier['color'], (tier_rect.x + 10, tier_rect.centery), 8)

                # Draw rarity name
                name_text = self.rarity_menu_small_font.render(tier['name'], True, WHITE)
                self.screen.blit(name_text, (tier_rect.x + 25, tier_rect.y + 5))

                # Draw percentage
                if total_weight > 0:
                    percentage = (tier['weight'] / total_weight) * 100
                    percent_text = self.rarity_menu_small_font.render(f"{percentage:.2f}%", True, WHITE)
                    self.screen.blit(percent_text, (tier_rect.right - percent_text.get_width() - 5, tier_rect.y + 5))

                y_offset += 30
        else:
            # Draw vertical "RATES" text when collapsed
            rates_label = self.font.render("RATES", True, WHITE)
            rates_label = pygame.transform.rotate(rates_label, -90)
            self.screen.blit(rates_label, (self.rarity_menu_rect.right - rates_label.get_width() - 5, HEIGHT // 2 - rates_label.get_height() // 2))

    def draw_rolling_animation(self):
        # Shake the machine logic or show a spinning ball
        import math
        offset_x = random.randint(-5, 5)
        offset_y = random.randint(-5, 5)
        self.screen.blit(self.machine_surface, (offset_x, offset_y))
        
        # --- Animate the Knob ---
        rotation_speed = 40 # degrees per frame
        angle = (pygame.time.get_ticks() * rotation_speed / 100) % 360
        # self.draw_knob(self.screen, angle) # Knob is part of machine now

        # --- Fading Text Animation ---
        # Calculate a pulsing alpha value using a sine wave based on time
        # This creates a smooth fade in/out effect.
        alpha = (math.sin(pygame.time.get_ticks() * 0.005) + 1) / 2 * 255

        # Render the text and its border (shadow)
        text_surface = self.title_font.render("ROLLING...", True, WHITE)
        border_surface = self.title_font.render("ROLLING...", True, BLACK)

        # Apply the calculated alpha for transparency
        text_surface.set_alpha(alpha)
        border_surface.set_alpha(alpha)

        # Blit the border first, then the main text on top
        self.screen.blit(border_surface, (WIDTH//2 - border_surface.get_width()//2 + 2, HEIGHT//2 + 2))
        self.screen.blit(text_surface, (WIDTH//2 - text_surface.get_width()//2, HEIGHT//2))

    def draw_collection_screen(self):
        """Draws the screen showing collected items for a specific tier."""
        # Dim background (this is the GachaponMenu's full screen overlay)
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(230)
        overlay.fill(UI_BG)
        self.screen.blit(overlay, (0, 0))

        if not self.viewing_collection_tier:
            return

        # --- Title ---
        tier_info = next((t for t in RARITY_TIERS if t['name'] == self.viewing_collection_tier), None)
        title_color = tier_info['color'] if tier_info else WHITE
        title_text = self.title_font.render(f"{self.viewing_collection_tier} Collection", True, title_color)
        self.screen.blit(title_text, (WIDTH // 2 - title_text.get_width() // 2, 20))

        # --- Item List ---
        collected_items = sorted([h.name for h in self.clicker_game.heroes.values() if h.rarity == self.viewing_collection_tier and h.level > 0])
        
        if not collected_items:
            no_items_text = self.font.render("No items collected for this tier yet.", True, GRAY)
            self.screen.blit(no_items_text, (WIDTH // 2 - no_items_text.get_width() // 2, HEIGHT // 2))
        else:
            y_offset = 100
            icon_size = 50
            for item_name in collected_items:
                # --- Draw Icon (Placeholder) ---
                # We'll generate a simple icon based on the item name
                icon_rect = pygame.Rect(50, y_offset, icon_size, icon_size)
                
                # Use the rarity color for the icon's border
                pygame.draw.rect(self.screen, tier_info['color'], icon_rect, 3, border_radius=5)
                
                # Simple letter icon from the item name
                icon_letter = self.font.render(item_name[0], True, tier_info['color'])
                self.screen.blit(icon_letter, icon_letter.get_rect(center=icon_rect.center))

                # --- Draw Item Name ---
                item_text = self.font.render(item_name, True, WHITE)
                self.screen.blit(item_text, (icon_rect.right + 20, y_offset + (icon_size - item_text.get_height()) // 2))

                y_offset += icon_size + 15 # Spacing

        # --- Footer ---
        cont_text = self.font.render("Click to Return to Menu", True, WHITE)
        self.screen.blit(cont_text, (WIDTH // 2 - cont_text.get_width() // 2, HEIGHT - 40))

    def draw_result(self):
        # Dim background
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(200)
        overlay.fill(BLACK)
        self.screen.blit(overlay, (0, 0))
        
        # Draw rays of light behind the ball (Canvas manual drawing)
        center_x, center_y = WIDTH // 2, HEIGHT // 2
        if self.current_rarity_info['rarity']['name'] in ['Legendary', 'Mythical', 'Hidden']:
            # Spinning star for TOP tiers
            import math
            ticks = pygame.time.get_ticks() / 20 # Control rotation speed
            num_points = 8 # The number of points on the star
            outer_radius = 450
            inner_radius = 220
            points = []
            for i in range(num_points * 2):
                # Alternate between outer and inner radius
                radius = outer_radius if i % 2 == 0 else inner_radius
                # Calculate the angle for each point, adding rotation
                angle_deg = (i * 360 / (num_points * 2)) + ticks
                angle_rad = math.radians(angle_deg)
                x = center_x + radius * math.cos(angle_rad)
                y = center_y + radius * math.sin(angle_rad)
                points.append((x, y))
            # Draw the star polygon with some transparency
            star_color = self.current_rarity_info['rarity']['color'] + (150,) # Add alpha for transparency
            pygame.draw.polygon(self.screen, star_color, points)
        elif self.current_rarity_info['rarity']['name'] == 'Epic':
            # Smaller spinning star for EPIC tier
            import math
            ticks = pygame.time.get_ticks() / 25 # Control rotation speed (slightly slower)
            num_points = 6 # Fewer points for a different look
            outer_radius = 350 # Smaller than top tiers
            inner_radius = 180 # Smaller than top tiers

            points = []
            for i in range(num_points * 2):
                # Alternate between outer and inner radius
                radius = outer_radius if i % 2 == 0 else inner_radius
                
                # Calculate the angle for each point, adding rotation
                angle_deg = (i * 360 / (num_points * 2)) + ticks
                angle_rad = math.radians(angle_deg)
                
                x = center_x + radius * math.cos(angle_rad)
                y = center_y + radius * math.sin(angle_rad)
                points.append((x, y))

            # Draw the star polygon with some transparency
            star_color = self.current_rarity_info['rarity']['color'] + (120,) # Slightly more transparent
            pygame.draw.polygon(self.screen, star_color, points)

        # Draw the Pillow-generated Ball
        if self.current_result_image:
            # --- Pop-in Animation ---
            progress = min(1.0, self.result_animation_timer / self.result_animation_duration)
            
            # Use an "ease-out" function for a smooth, natural pop
            ease_out_progress = 1 - pow(1 - progress, 4)

            original_size = self.current_result_image.get_size()
            current_width = int(original_size[0] * ease_out_progress)
            current_height = int(original_size[1] * ease_out_progress)

            if current_width > 0 and current_height > 0:
                # Scale the image smoothly
                scaled_image = pygame.transform.smoothscale(self.current_result_image, (current_width, current_height))
                img_rect = scaled_image.get_rect(center=(WIDTH//2, HEIGHT//2))
                self.screen.blit(scaled_image, img_rect)

        # Only draw the text after the animation is complete
        if self.result_animation_timer >= self.result_animation_duration:
            item_name = self.current_rarity_info['name']
            rarity_color = self.current_rarity_info['rarity']['color']

            # Create a darker version of the rarity color for better text contrast
            r, g, b = rarity_color
            darkness_factor = 0.7 # Reduce brightness to 70%
            darker_text_color = (
                max(0, int(r * darkness_factor)),
                max(0, int(g * darkness_factor)),
                max(0, int(b * darkness_factor))
            )
            
            name_text = self.title_font.render(item_name + "!", True, darker_text_color)
            
            # Outline for text readability
            outline_text = self.title_font.render(item_name + "!", True, WHITE)
            
            # Center text below ball
            text_pos = (WIDTH//2 - name_text.get_width()//2, HEIGHT//2 + 160)
            self.screen.blit(outline_text, (text_pos[0]-2, text_pos[1]-2))
            self.screen.blit(outline_text, (text_pos[0]+2, text_pos[1]+2))
            self.screen.blit(name_text, text_pos)

            cont_text = self.font.render("Click to Continue", True, WHITE)
            self.screen.blit(cont_text, (WIDTH//2 - cont_text.get_width()//2, HEIGHT - 50))

    def draw_multi_result_screen(self):
        """Draws a grid of 10 results for a multi-pull."""
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(230)
        overlay.fill(UI_BG)
        self.screen.blit(overlay, (0, 0))

        title_text = self.title_font.render("10-Pull Results", True, WHITE)
        self.screen.blit(title_text, (WIDTH // 2 - title_text.get_width() // 2, 20))

        items_per_row = 5
        padding = 20
        grid_width = WIDTH - 100
        icon_size = (grid_width - (items_per_row - 1) * padding) // items_per_row
        start_x = (WIDTH - grid_width) // 2
        start_y = 120

        small_font = pygame.font.SysFont("Arial", 14)

        for i, result in enumerate(self.multi_roll_results):
            row = i // items_per_row
            col = i % items_per_row

            x = start_x + col * (icon_size + padding)
            y = start_y + row * (icon_size + padding + 20) # Extra padding for text

            rarity_info = result['rarity']
            pygame.draw.rect(self.screen, rarity_info['color'], (x, y, icon_size, icon_size), 4, border_radius=8)
            
            # Display item name wrapped inside the box
            item_name_text = small_font.render(result['name'], True, WHITE)
            text_rect = item_name_text.get_rect(center=(x + icon_size // 2, y + icon_size // 2))
            self.screen.blit(item_name_text, text_rect)

        cont_text = self.font.render("Click to Continue", True, WHITE)
        self.screen.blit(cont_text, (WIDTH // 2 - cont_text.get_width() // 2, HEIGHT - 50))

    def draw_multi_reveal_screen(self):
        """Draws the interactive 10-pull screen where orbs are 'cleaved'."""
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(230)
        overlay.fill(UI_BG)
        self.screen.blit(overlay, (0, 0))

        title_text = self.title_font.render("Click to Reveal Your Items", True, WHITE)
        self.screen.blit(title_text, (WIDTH // 2 - title_text.get_width() // 2, 20))

        small_font = pygame.font.SysFont("Arial", 14)
        all_cleaved = True

        for orb in self.reveal_orbs:
            # --- Glow Effect for High-Tier Uncleaved Orbs ---
            if orb.state == "UNCLEAVED":
                all_cleaved = False
                rarity_name = orb.result['rarity']['name']
                if rarity_name in ['Legendary', 'Mythical', 'Hidden']:
                    import math
                    # Create a pulsing glow effect using a sine wave
                    glow_alpha = (math.sin(pygame.time.get_ticks() * 0.005) + 1) / 2 * 120 + 30 # Varies between 30 and 150
                    glow_color = orb.result['rarity']['color']
                    glow_radius = orb.rect.width // 2 + 8
                    
                    # To render transparency correctly, we draw the glow on a separate surface
                    glow_surf = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
                    pygame.draw.circle(glow_surf, glow_color + (int(glow_alpha),), (glow_radius, glow_radius), glow_radius)
                    self.screen.blit(glow_surf, glow_surf.get_rect(center=orb.rect.center))

            if orb.state == "UNCLEAVED":
                # Draw a simple, un-revealed orb
                pygame.draw.circle(self.screen, (100, 100, 120), orb.rect.center, orb.rect.width // 2)
                pygame.draw.circle(self.screen, WHITE, orb.rect.center, orb.rect.width // 2, 3)
            elif orb.state == "CLEAVING":
                all_cleaved = False
                # Animate the "cleaving" process
                # Flash the rarity color
                if orb.animation_timer % 10 > 5:
                    color = orb.result['rarity']['color']
                    pygame.draw.circle(self.screen, color, orb.rect.center, orb.rect.width // 2)
                # Shake effect
                shake_rect = orb.rect.move(random.randint(-3, 3), random.randint(-3, 3))
                # Draw a cracked outline effect
                pygame.draw.circle(self.screen, WHITE, shake_rect.center, shake_rect.width // 2, 3)
                pygame.draw.line(self.screen, WHITE, shake_rect.center, 
                                 (shake_rect.centerx + random.randint(-10, 10), shake_rect.centery + random.randint(-10, 10)), 2)

            elif orb.state == "CLEAVED":
                # Draw the revealed item
                rarity_info = orb.result['rarity']
                pygame.draw.rect(self.screen, rarity_info['color'], orb.rect, 4, border_radius=8)
                
                item_name_text = small_font.render(orb.result['name'], True, WHITE)
                text_rect = item_name_text.get_rect(center=orb.rect.center)
                self.screen.blit(item_name_text, text_rect)

                # Display rarity name below the box
                rarity_name_text = small_font.render(rarity_info['name'], True, rarity_info['color'])
                rarity_text_rect = rarity_name_text.get_rect(center=(orb.rect.centerx, orb.rect.bottom + 15))
                self.screen.blit(rarity_name_text, rarity_text_rect)

        # Show a "Skip" or "Continue" message
        if all_cleaved:
            footer_text = "All Items Revealed! Click to Continue."
        else:
            footer_text = "Click an orb to reveal it."
        
        cont_text = self.font.render(footer_text, True, WHITE)
        self.screen.blit(cont_text, (WIDTH // 2 - cont_text.get_width() // 2, HEIGHT - 50))

        # --- Draw Skip Button if not all are cleaved ---
        if not all_cleaved:
            mouse_pos = pygame.mouse.get_pos()
            is_hovering = self.skip_button_rect.collidepoint(mouse_pos)
            btn_color = (100, 100, 120) if is_hovering else (50, 50, 60)
            pygame.draw.rect(self.screen, btn_color, self.skip_button_rect, border_radius=8)
            pygame.draw.rect(self.screen, WHITE, self.skip_button_rect, 2, border_radius=8)
            skip_text = self.font.render("Skip All", True, WHITE)
            self.screen.blit(skip_text, skip_text.get_rect(center=self.skip_button_rect.center))


    def draw(self):
        # Draw Background
        if self.background_image and self.state != "HERO_LIST_VIEW":
            self.screen.blit(self.background_image, (0, 0))
        else:
            # Fallback or for screens that don't use the main background
            self.screen.fill(UI_BG)

        # --- Draw the dynamic machine body based on gacha mode ---
        machine_w, machine_h = 400, 400
        machine_x = (WIDTH - machine_w) // 2
        machine_y = (HEIGHT - machine_h) // 2
        machine_rect = pygame.Rect(machine_x, machine_y, machine_w, machine_h)
        if self.gacha_mode == "PREMIUM":
            machine_color = (140, 40, 180) # A nice deep purple
        else:
            machine_color = (200, 50, 50) # The original red
        pygame.draw.rect(self.screen, machine_color, machine_rect, border_radius=20)

        # Draw the static parts of the machine (glass, etc.) on top
        self.machine_surface = self.draw_machine_bg() # Redraw surface to match current scale
        self.screen.blit(self.machine_surface, (0, 0)) # Always blit the transparent surface with glass/output hole

        # Draw the knob on top of the body
        self.draw_knob(self.screen, 0 if self.state != "ROLLING" else (pygame.time.get_ticks() * 40 / 100) % 360)
        
        # Draw bouncing balls if on the menu
        if self.state == "GACHA_MENU":
            for ball in self.bouncing_balls:
                ball.draw(self.screen)
        
        # Draw UI based on state
        if self.state == "CLICKER_GAME":
            self.clicker_game.draw()
            mouse_pos = pygame.mouse.get_pos()

            # Draw "Back to Menu" button
            exit_to_menu_rect = pygame.Rect(WIDTH - 140, 10, 120, 35)
            is_hovering_exit = exit_to_menu_rect.collidepoint(mouse_pos)
            exit_btn_color = (180, 50, 50) if is_hovering_exit else (120, 30, 30)
            pygame.draw.rect(self.screen, exit_btn_color, exit_to_menu_rect, border_radius=8)
            pygame.draw.rect(self.screen, WHITE, exit_to_menu_rect, 2, border_radius=8)
            exit_text = self.small_button_font.render("Back to Menu", True, WHITE)
            self.screen.blit(exit_text, exit_text.get_rect(center=exit_to_menu_rect.center))

            # Draw "Gacha Game" button
            gacha_game_btn_rect = pygame.Rect(WIDTH - 275, 10, 120, 35)
            is_hovering_gacha = gacha_game_btn_rect.collidepoint(mouse_pos)
            gacha_btn_color = (255, 150, 0) if is_hovering_gacha else (200, 100, 0)
            pygame.draw.rect(self.screen, gacha_btn_color, gacha_game_btn_rect, border_radius=8)
            pygame.draw.rect(self.screen, WHITE, gacha_game_btn_rect, 2, border_radius=8)
            gacha_text = self.small_button_font.render("Gacha Game", True, WHITE)
            self.screen.blit(gacha_text, gacha_text.get_rect(center=gacha_game_btn_rect.center))

            # Draw "Upgrade Heroes" button at the bottom
            upgrade_heroes_btn_rect = pygame.Rect(WIDTH // 2 - 100, HEIGHT - 70, 200, 50)
            is_hovering_upgrade = upgrade_heroes_btn_rect.collidepoint(mouse_pos)
            upgrade_btn_color = (0, 150, 150) if is_hovering_upgrade else (0, 100, 100)
            pygame.draw.rect(self.screen, upgrade_btn_color, upgrade_heroes_btn_rect, border_radius=10)
            pygame.draw.rect(self.screen, WHITE, upgrade_heroes_btn_rect, 2, border_radius=10)
            upgrade_text = self.font.render("Upgrade Heroes", True, WHITE)
            self.screen.blit(upgrade_text, upgrade_text.get_rect(center=upgrade_heroes_btn_rect.center))

            # Draw "Permanent Upgrades" button
            perm_upgrade_btn_rect = pygame.Rect(WIDTH // 2 - 320, HEIGHT - 70, 200, 50)
            is_hovering_perm = perm_upgrade_btn_rect.collidepoint(mouse_pos)
            perm_btn_color = (80, 0, 120) if is_hovering_perm else (50, 0, 80)
            pygame.draw.rect(self.screen, perm_btn_color, perm_upgrade_btn_rect, border_radius=10)
            pygame.draw.rect(self.screen, WHITE, perm_upgrade_btn_rect, 2, border_radius=10)
            perm_text = self.font.render("Perm. Upgrades", True, WHITE)
            self.screen.blit(perm_text, perm_text.get_rect(center=perm_upgrade_btn_rect.center))


        elif self.state == "OFFLINE_PROGRESS":
            self.draw_offline_progress_screen()

        elif self.state == "GACHA_MENU":
            self.draw_menu_ui()
            self.draw_rarity_menu() # Draw rarity rates menu
            self.draw_stats_menu() # Draw stats menu
        elif self.state == "ROLLING":
            self.draw_rolling_animation()
        elif self.state == "RESULT":
            self.draw_result()
        elif self.state == "COLLECTION":
            self.draw_collection_screen()
        elif self.state == "MULTI_REVEAL":
            self.draw_multi_reveal_screen()
        elif self.state == "MULTI_RESULT":
            self.draw_multi_result_screen()
        elif self.state == "PERM_UPGRADE_VIEW":
            self.perm_upgrades_view.draw()
        elif self.state == "HERO_LIST_VIEW":
            self.hero_list_view.draw()
            # Draw a back button
            mouse_pos = pygame.mouse.get_pos()
            back_button_rect = pygame.Rect(1024 - 140, 10, 120, 35)
            is_hovering_back = back_button_rect.collidepoint(mouse_pos)
            back_btn_color = (0, 150, 150) if is_hovering_back else (0, 100, 100)
            pygame.draw.rect(self.screen, back_btn_color, back_button_rect, border_radius=8)
            pygame.draw.rect(self.screen, WHITE, back_button_rect, 2, border_radius=8)
            back_text = self.small_button_font.render("Back", True, WHITE)
            self.screen.blit(back_text, back_text.get_rect(center=back_button_rect.center))


        # The flip is now in the main loop, but if this were standalone, it would be here.
        # For clarity in the test file, we'll keep it in the run loop.
        # pygame.display.flip()



    def run(self):
        self.running = True
        while self.running:
            self.handle_input()
            self.update()
            self.draw()
            pygame.display.flip()
            self.clock.tick(FPS)

if __name__ == "__main__":
    game = GachaponGame()
    game.run()