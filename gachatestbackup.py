import pygame
import sys
import random
from PIL import Image, ImageDraw, ImageFilter, ImageOps

# --- CONFIGURATION ---
WIDTH, HEIGHT = 800, 600
FPS = 60

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (50, 50, 50)
UI_BG = (30, 30, 40)

# Rarity Configuration (Name, Color, Chance %)
# Note: Colors are RGB
RARITY_TIERS = [
    {"name": "Common",    "color": (200, 200, 200), "weight": 50.0},
    {"name": "Uncommon",  "color": (50, 200, 50),   "weight": 25.0},
    {"name": "Rare",      "color": (50, 100, 255),  "weight": 10.0},
    {"name": "Epic",      "color": (150, 50, 200),  "weight": 5.0},
    {"name": "Legendary", "color": (255, 215, 0),   "weight": 3.0},
    {"name": "Mythical",  "color": (255, 50, 50),   "weight": 1.9},
    {"name": "Hidden",    "color": (0, 0, 0),   "weight": 0.1},
]

# Pity System Configuration
PITY_THRESHOLD = 40
PITY_RARITY_TIERS = [
    {"name": "Common",    "color": (200, 200, 200), "weight": 10.0}, # Drastically reduced
    {"name": "Uncommon",  "color": (50, 200, 50),   "weight": 10.0}, # Drastically reduced
    {"name": "Rare",      "color": (50, 100, 255),  "weight": 15.0}, # Slightly increased
    {"name": "Epic",      "color": (150, 50, 200),  "weight": 30.0}, # Increased
    {"name": "Legendary", "color": (255, 215, 0),   "weight": 25.0}, # Greatly increased
    {"name": "Mythical",  "color": (255, 50, 50),   "weight": 10.0}, # Greatly increased
    {"name": "Hidden",    "color": (0, 0, 0),   "weight": 5.0}, # Greatly increased
]

# --- Premium Gacha Configuration ---
PREMIUM_PITY_THRESHOLD = 60
PREMIUM_RARITY_TIERS = [
    # Excludes Common, Uncommon, and Rare
    {"name": "Epic",      "color": (150, 50, 200),  "weight": 60.0},
    {"name": "Legendary", "color": (255, 215, 0),   "weight": 25.0},
    {"name": "Mythical",  "color": (255, 50, 50),   "weight": 14.0},
    {"name": "Hidden",    "color": (0, 0, 0),       "weight": 1.0},
]
# Premium pity guarantees at least a Legendary
PREMIUM_PITY_RARITY_TIERS = [
    {"name": "Legendary", "color": (255, 215, 0),   "weight": 70.0},
    {"name": "Mythical",  "color": (255, 50, 50),   "weight": 25.0},
    {"name": "Hidden",    "color": (0, 0, 0),       "weight": 5.0},
]
# --- ITEM DATABASE ---
# In a real game, this would be in a separate file (e.g., a JSON or CSV)
ITEMS_BY_RARITY = {
    # Change this for classmate names HWAHWAHWAH
    # Each item is now a dictionary with a name and an image path.
    # Place your character images in an 'assets' folder next to the script.
    "Common": [
        {"name": "Emman of the Glass", "image": "assets/emman.png"},
        {"name": "Melvin of the Mask", "image": "finals-game/assets/melvin.jpeg"},
        {"name": "Elijah's Leather Cap", "image": "finals-game/assets/elijah.jpeg"},
    ],
    "Uncommon": [
        {"name": "Frinz's Iron Sword", "image": "finals-game/assets/jordan.jpg"},
        {"name": "Ren of the Dark", "image": "finals-game/assets/ren.png"},
    ],
    "Rare": [
        {"name": "Veridianorse", "image": "finals-game/assets/veridianorse.png"},
        {"name": "Tris & Tan", "image": "assets/tristan.png"},
        {"name": "Joe'Kar", "image": "assets/joekar.png"},
        {"name": "Pajo's Cloak", "image": "finals-game/assets/pajo.jpg"},
    ],
    "Epic": [
        {"name": "Timothy of the Earth", "image": "finals-game/assets/timothy of the eart.jpg"},
        {"name": "Jonnel's Drill", "image": "finals-game/assets/jonnel.png"},
        {"name": "Rainnier of the Sea", "image": "finals-game/assets/rain.jpg"},
        {"name": "Erwin of the Dawn", "image": "assets/erwin.png"},
    ],
    "Legendary": [
        {"name": "Adam's Apple", "image": "finals-game/assets/adam's apple.jpg"},
        {"name": "Lalagooners", "image": "finals-game/assets/lalagooners.jpg"},
        {"name": "Gerard of the Sword", "image": "finals-game/assets/gerard.jpg"},
    ],
    "Mythical": [
        {"name": "Lizardo Lazarus", "image": "finals-game/assets/lizardo lazarus.jpg"},
        {"name": "Evil Hanz", "image": "finals-game/assets/evil hanz.jpg"},
        {"name": "Lorenzo Homo Erectus", "image": "assets/lorenzo.png"},
    ],
    "Hidden": [
        {"name": "Luigie", "image": "finals-game/assets/Luigie.png"},
        {"name": "Hanz Cracker", "image": "finals-game/assets/hanz cracker.png"},
        {"name": "Timothy & Galang", "image": "finals-game/assets/timothy & galang.jpg"},
    ],
}
# Generate a reverse lookup for convenience
ITEM_RARITY_LOOKUP = {item['name']: tier for tier, items in ITEMS_BY_RARITY.items() for item in items}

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
    def __init__(self):
        pygame.init()
        pygame.mixer.init() # Initialize sound mixer
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        # Make the window resizable
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
        pygame.display.set_caption("Shiny Gacha Simulator")
        self.clock = pygame.time.Clock()

        # Game State
        self.base_width, self.base_height = WIDTH, HEIGHT
        self.current_width, self.current_height = self.screen.get_size()
        self.scale_factor = 1.0
        self.recalculate_fonts() # Initialize fonts
        self.state = "MENU" # MENU, ROLLING, RESULT, MULTI_RESULT, COLLECTION, MULTI_REVEAL
        self.roll_timer = 0
        self.current_result_image = None
        self.current_rarity_info = None
        self.multi_roll_results = [] # For the 10-pull results
        self.result_animation_timer = 0
        self.result_animation_duration = 30 # 0.5 seconds at 60 FPS
        self.viewing_collection_tier = None # e.g., "Legendary"
        self.reveal_orbs = []
        self.gacha_mode = "NORMAL" # "NORMAL" or "PREMIUM"


        # Player data (for this standalone gacha test)
        self.player_collection = {tier['name']: set() for tier in RARITY_TIERS}
        self.player_pull_stats = {tier['name']: 0 for tier in RARITY_TIERS}
        self.pity_counter = 0 # Pity counter is also player-specific
        self.current_normal_rates = [] # To store dynamically calculated rates
        self.update_dynamic_rates() # Initial calculation
        self.premium_pity_counter = 0 # Separate pity for premium gacha

        self.stats_menu_expanded_width = 220
        self.stats_menu_collapsed_width = 40
        self.stats_menu_rect = pygame.Rect(WIDTH - self.stats_menu_collapsed_width, 0, self.stats_menu_expanded_width, HEIGHT)
        self.stats_menu_tier_rects = {} # To store clickable rects for the stats menu

        self.rarity_menu_expanded_width = 180 # Made the panel narrower
        self.rarity_menu_collapsed_width = 40
        self.rarity_menu_rect = pygame.Rect(0, 0, self.rarity_menu_collapsed_width, HEIGHT)

        self.skip_button_rect = pygame.Rect(self.s(WIDTH - 160), self.s(HEIGHT - 70), self.s(150), self.s(50))
        
        # Load Sound (Placeholder)
        # self.roll_sound = pygame.mixer.Sound("your_sound_file.wav") 
        
        # Pre-generate or load UI assets and initial state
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

    def s(self, value):
        """Scales a given value based on the current window size."""
        return int(value * self.scale_factor)

    def recalculate_fonts(self):
        """Recalculates font sizes based on the current scale factor."""
        self.font = pygame.font.SysFont("Arial", self.s(24), bold=True)
        self.title_font = pygame.font.SysFont("Arial", self.s(48), bold=True)
        self.rarity_menu_font = pygame.font.SysFont("Arial", self.s(20), bold=True)
        self.rarity_menu_small_font = pygame.font.SysFont("Arial", self.s(16))
        self.stats_menu_small_font = pygame.font.SysFont("Arial", self.s(18))

    def handle_resize(self, event):
        """Handles the window resize event."""
        self.current_width, self.current_height = event.size
        self.scale_factor = min(self.current_width / self.base_width, self.current_height / self.base_height)
        self.recalculate_fonts()

    def reset_bouncing_balls(self):
        """Creates/resets the list of bouncing balls based on the current gacha mode."""
        self.bouncing_balls = []
        ball_radius = 20
        # Define the area where balls can bounce (inside the glass)
        bounds = (220 + ball_radius, 220 + 360 - ball_radius, 120 + ball_radius, 120 + 250 - ball_radius)

        if self.gacha_mode == "NORMAL":
            color_pool = [tier['color'] for tier in RARITY_TIERS]
        else: # PREMIUM mode
            color_pool = [(255, 215, 0)] # Only gold

        for _ in range(15):
            x = random.randint(bounds[0], bounds[1])
            y = random.randint(bounds[2], bounds[3])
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
        pygame.draw.rect(surf, (200, 230, 255), (220, 120, 360, 250), border_radius=10)

        # Draw Output Hole
        pygame.draw.rect(surf, (30, 30, 30), (325, 420, 150, 60))
        
        return surf

    def draw_knob(self, surface, angle):
        """Draws the gachapon knob at a specific angle."""
        import math
        knob_center = (400, 450)
        # 1. Draw the static circular part of the knob
        pygame.draw.circle(surface, (220, 220, 220), knob_center, 25) # Base circle
        pygame.draw.circle(surface, (180, 180, 180), knob_center, 25, 2) # Border for depth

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
        
        self.player_collection[rarity_selection['name']].add(item_name)
        self.player_pull_stats[rarity_selection['name']] += 1

        return result

    def start_roll(self, is_premium=False):
        self.state = "ROLLING"
        self.roll_timer = 60 # Frames to animate (approx 1 second)
        self.current_rarity_info = None # Reset for new roll
        
        # TODO: Play music/sound here
        # pygame.mixer.music.load("gacha_roll.mp3")
        # pygame.mixer.music.play()
        if is_premium:
            self.current_roll_is_premium = True
        print("Music Playing: *Crank sound* *Music*")

    def start_multi_roll(self):
        """Performs 10 gacha pulls and prepares the multi-result screen."""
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
                pygame.quit()
                sys.exit()
            
            if event.type == pygame.VIDEORESIZE:
                self.handle_resize(event)
            
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1: # Left click
                mx, my = pygame.mouse.get_pos()
                
                if self.state == "MENU":
                    is_hovering_ui = self.stats_menu_rect.collidepoint(mx, my) or self.rarity_menu_rect.collidepoint(mx, my)

                    # --- Check for UI Switch Clicks ---
                    switch_normal_rect = pygame.Rect(self.s(WIDTH // 2 - 190), self.s(450), self.s(180), self.s(50))
                    switch_premium_rect = pygame.Rect(self.s(WIDTH // 2 + 10), self.s(450), self.s(180), self.s(50))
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

                    # --- Check for Pull Button Clicks ---
                    btn_x1_rect = pygame.Rect(self.s(WIDTH // 2 - 190), self.s(520), self.s(180), self.s(60))
                    btn_x10_rect = pygame.Rect(self.s(WIDTH // 2 + 10), self.s(520), self.s(180), self.s(60))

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
                
                elif self.state == "RESULT":
                    self.current_rarity_info = None # Clear result for next roll
                    self.state = "MENU"
                elif self.state == "MULTI_RESULT":
                    self.state = "MENU"
                elif self.state == "COLLECTION":
                    self.state = "MENU"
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
                        if pygame.Rect(self.s(WIDTH - 160), self.s(HEIGHT - 70), self.s(150), self.s(50)).collidepoint(mx, my):
                            print("Skip button clicked. Revealing all.")
                            self.state = "MULTI_RESULT"
            
            if event.type == pygame.KEYDOWN:
                if self.state == "MENU":
                    if event.key == pygame.K_e:
                        self.start_roll()
                    elif event.key == pygame.K_q:
                        self.start_multi_roll()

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
        if self.state == "MENU":
            for ball in self.bouncing_balls:
                ball.update()
        elif self.state == "MULTI_REVEAL":
            for orb in self.reveal_orbs:
                orb.update()

    def draw_menu_ui(self):
        mouse_pos = pygame.mouse.get_pos()
        
        # --- Pity Counter Display ---
        pity_text_str = f"Pity: {self.pity_counter} / {PITY_THRESHOLD}"
        
        # Draw shadow for readability
        pity_shadow = self.font.render(pity_text_str, True, BLACK) 
        self.screen.blit(pity_shadow, (self.s(17), self.s(17)))
        # Draw main text
        pity_text = self.font.render(pity_text_str, True, WHITE)
        self.screen.blit(pity_text, (self.s(15), self.s(15)))

        # --- Premium Pity Counter Display ---
        pity_text_str = f"Premium Pity: {self.premium_pity_counter} / {PREMIUM_PITY_THRESHOLD}"
        pity_shadow = self.font.render(pity_text_str, True, BLACK)
        self.screen.blit(pity_shadow, (self.s(17), self.s(47)))
        pity_text = self.font.render(pity_text_str, True, WHITE)
        self.screen.blit(pity_text, (self.s(15), self.s(45)))

        # --- Gacha Mode Switch UI ---
        switch_normal_rect = pygame.Rect(self.s(WIDTH // 2 - 190), self.s(450), self.s(180), self.s(50))
        switch_premium_rect = pygame.Rect(self.s(WIDTH // 2 + 10), self.s(450), self.s(180), self.s(50))

        # Draw Normal Switch
        is_normal_active = self.gacha_mode == "NORMAL"
        normal_color = (255, 200, 0) if is_normal_active else (50, 50, 60)
        pygame.draw.rect(self.screen, normal_color, switch_normal_rect, border_radius=self.s(10))
        pygame.draw.rect(self.screen, WHITE, switch_normal_rect, self.s(2) if is_normal_active else self.s(1), border_radius=self.s(10))
        normal_text = self.font.render("Normal", True, BLACK if is_normal_active else GRAY)
        self.screen.blit(normal_text, normal_text.get_rect(center=switch_normal_rect.center))

        # Draw Premium Switch
        is_premium_active = self.gacha_mode == "PREMIUM"
        premium_color = (255, 100, 255) if is_premium_active else (50, 50, 60)
        pygame.draw.rect(self.screen, premium_color, switch_premium_rect, border_radius=self.s(10))
        pygame.draw.rect(self.screen, WHITE, switch_premium_rect, self.s(2) if is_premium_active else self.s(1), border_radius=self.s(10))
        premium_text = self.font.render("Premium", True, BLACK if is_premium_active else GRAY)
        self.screen.blit(premium_text, premium_text.get_rect(center=switch_premium_rect.center))


        # --- Dynamic Pull Buttons ---
        btn_x1_rect = pygame.Rect(self.s(WIDTH // 2 - 190), self.s(520), self.s(180), self.s(60))
        btn_x10_rect = pygame.Rect(self.s(WIDTH // 2 + 10), self.s(520), self.s(180), self.s(60))

        is_premium_mode = self.gacha_mode == "PREMIUM"
        base_color = (200, 80, 200) if is_premium_mode else (200, 150, 0)
        hover_color = (255, 100, 255) if is_premium_mode else (255, 200, 0)

        # Draw "PULL x1" Button
        color_x1 = hover_color if btn_x1_rect.collidepoint(mouse_pos) else base_color
        pygame.draw.rect(self.screen, color_x1, btn_x1_rect, border_radius=self.s(15))
        pygame.draw.rect(self.screen, WHITE, btn_x1_rect, self.s(3), border_radius=self.s(15))
        text_x1 = self.font.render("PULL x1", True, BLACK)
        self.screen.blit(text_x1, text_x1.get_rect(center=btn_x1_rect.center))

        # Draw "PULL x10" Button
        color_x10 = hover_color if btn_x10_rect.collidepoint(mouse_pos) else base_color
        pygame.draw.rect(self.screen, color_x10, btn_x10_rect, border_radius=self.s(15))
        pygame.draw.rect(self.screen, WHITE, btn_x10_rect, self.s(3), border_radius=self.s(15))
        text_x10 = self.font.render("PULL x10", True, BLACK)
        self.screen.blit(text_x10, text_x10.get_rect(center=btn_x10_rect.center))

        # Title
        title = self.title_font.render("GACHAPON SIMULATOR", True, WHITE)
        title_rect = title.get_rect(center=(self.s(WIDTH//2), self.s(80)))
        # Shadow
        title_shadow = self.title_font.render("GACHAPON SIMULATOR", True, BLACK)
        self.screen.blit(title_shadow, (title_rect.x + self.s(3), title_rect.y + self.s(3)))
        self.screen.blit(title, title_rect)

        # Draw the static knob
        # self.draw_knob(self.screen, 0) # Knob is drawn as part of the machine now

    def draw_stats_menu(self):
        """Draws a hoverable menu on the right to show pull statistics."""
        mouse_pos = pygame.mouse.get_pos()
        is_hovering = self.stats_menu_rect.collidepoint(mouse_pos)

        # Determine current width based on hover state
        target_x = self.current_width - self.s(self.stats_menu_expanded_width) if is_hovering else self.current_width - self.s(self.stats_menu_collapsed_width)
        
        # Smoothly animate the menu position
        # Move 10% of the distance to the target each frame for a smooth slide
        self.stats_menu_rect.x += (target_x - self.stats_menu_rect.x) * 0.1

        # Draw the background panel
        panel_surface = pygame.Surface((self.s(self.stats_menu_expanded_width), self.current_height), pygame.SRCALPHA)
        panel_surface.fill((20, 20, 25, 230)) # Semi-transparent dark background
        self.screen.blit(panel_surface, (self.stats_menu_rect.x, 0))

        # Draw a border/handle
        handle_color = (255, 200, 0) if is_hovering else (200, 150, 0)
        pygame.draw.rect(self.screen, handle_color, (self.stats_menu_rect.x, 0, self.s(10), self.current_height))

        # --- Draw Content ---
        # Only draw content if the menu is mostly expanded
        if self.stats_menu_rect.x < self.current_width - self.s(self.stats_menu_collapsed_width) - self.s(5):
            # Title
            self.stats_menu_tier_rects.clear() # Reset rects for the new frame
            stats_title = self.font.render("PULL STATS", True, WHITE)
            self.screen.blit(stats_title, (self.stats_menu_rect.x + self.s(25), self.s(20)))

            # Rarity List
            y_offset = self.s(70)
            for tier in RARITY_TIERS:
                tier_rect = pygame.Rect(self.stats_menu_rect.x + self.s(15), y_offset, self.s(self.stats_menu_expanded_width - 30), self.s(30))
                self.stats_menu_tier_rects[tier['name']] = tier_rect

                # Draw rarity color indicator
                pygame.draw.circle(self.screen, tier['color'], (tier_rect.x + self.s(20), tier_rect.centery), self.s(8))

                # Draw rarity name
                name_text = self.stats_menu_small_font.render(tier['name'], True, WHITE)
                self.screen.blit(name_text, (tier_rect.x + self.s(40), tier_rect.y + self.s(5)))

                # Draw count
                count = self.player_pull_stats[tier['name']]
                count_text = self.font.render(str(count), True, WHITE)
                self.screen.blit(count_text, (tier_rect.right - count_text.get_width() - self.s(10), tier_rect.y + self.s(2)))

                # Highlight on hover
                if tier_rect.collidepoint(mouse_pos):
                    pygame.draw.rect(self.screen, (255, 255, 255, 50), tier_rect, border_radius=self.s(5))
                y_offset += self.s(35)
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
        target_width = self.s(self.rarity_menu_expanded_width) if is_hovering else self.s(self.rarity_menu_collapsed_width)
        
        # Smoothly animate the menu position
        self.rarity_menu_rect.w += (target_width - self.rarity_menu_rect.w) * 0.1

        # Draw the background panel
        panel_surface = pygame.Surface((self.rarity_menu_rect.width, self.current_height), pygame.SRCALPHA)
        panel_surface.fill((20, 20, 25, 230))
        self.screen.blit(panel_surface, (0, 0))

        # Draw a border/handle on the right side
        handle_color = (255, 200, 0) if is_hovering else (200, 150, 0)
        pygame.draw.rect(self.screen, handle_color, (self.rarity_menu_rect.right - self.s(10), 0, self.s(10), self.current_height))

        # --- Draw Content ---
        if self.rarity_menu_rect.width > self.s(self.rarity_menu_collapsed_width + 5):
            # Title
            title_text = "Normal Rates" if self.gacha_mode == "NORMAL" else "Premium Rates"
            rates_title = self.rarity_menu_font.render(title_text, True, WHITE)
            self.screen.blit(rates_title, (self.s(15), self.s(20)))

            # Determine which tiers to display
            tiers_to_display = self.current_normal_rates if self.gacha_mode == "NORMAL" else PREMIUM_RARITY_TIERS
            
            # Calculate total weight for percentage calculation
            total_weight = sum(tier['weight'] for tier in tiers_to_display)

            # Rarity List
            y_offset = self.s(60)
            for tier in tiers_to_display:
                tier_rect = pygame.Rect(self.s(15), y_offset, self.s(self.rarity_menu_expanded_width - 30), self.s(30))

                # Draw rarity color indicator
                pygame.draw.circle(self.screen, tier['color'], (tier_rect.x + self.s(10), tier_rect.centery), self.s(8))

                # Draw rarity name
                name_text = self.rarity_menu_small_font.render(tier['name'], True, WHITE)
                self.screen.blit(name_text, (tier_rect.x + self.s(25), tier_rect.y + self.s(5)))

                # Draw percentage
                if total_weight > 0:
                    percentage = (tier['weight'] / total_weight) * 100
                    percent_text = self.rarity_menu_small_font.render(f"{percentage:.2f}%", True, WHITE)
                    self.screen.blit(percent_text, (tier_rect.right - percent_text.get_width() - self.s(5), tier_rect.y + self.s(5)))

                y_offset += self.s(30)
        else:
            # Draw vertical "RATES" text when collapsed
            rates_label = self.font.render("RATES", True, WHITE)
            rates_label = pygame.transform.rotate(rates_label, 90)
            self.screen.blit(rates_label, (self.rarity_menu_rect.x + self.s(5), self.current_height // 2 - rates_label.get_height() // 2))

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
        collected_items = sorted(list(self.player_collection[self.viewing_collection_tier])) # Accesses MainGame's collection
        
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
        self.screen.fill(UI_BG)

        # --- Draw the dynamic machine body based on gacha mode ---
        machine_rect = pygame.Rect(self.s(200), self.s(100), self.s(400), self.s(400))
        if self.gacha_mode == "PREMIUM":
            machine_color = (140, 40, 180) # A nice deep purple
        else:
            machine_color = (200, 50, 50) # The original red
        pygame.draw.rect(self.screen, machine_color, machine_rect, border_radius=self.s(20))

        # Draw the knob on top of the body
        self.draw_knob(self.screen, 0 if self.state != "ROLLING" else (pygame.time.get_ticks() * 40 / 100) % 360)

        # Draw the static parts of the machine (glass, etc.) on top
        self.screen.blit(self.machine_surface, (0, 0)) # Always blit the transparent surface with glass/output hole
        
        # Draw bouncing balls if on the menu
        if self.state == "MENU":
            for ball in self.bouncing_balls:
                ball.draw(self.screen)
        
        # Draw UI based on state
        if self.state == "MENU":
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

        # The flip is now in the main loop, but if this were standalone, it would be here.
        # For clarity in the test file, we'll keep it in the run loop.
        # pygame.display.flip()



    def run(self):
        while True:
            self.handle_input()
            self.update()
            self.draw()
            pygame.display.flip()
            self.clock.tick(FPS)

if __name__ == "__main__":
    game = GachaponGame()
    game.run()