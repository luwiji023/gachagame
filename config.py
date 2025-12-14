# --- CONFIGURATION ---
WIDTH, HEIGHT = 800, 600
FPS = 60

# --- Portrait Mode for Hero List ---
PORTRAIT_WIDTH, PORTRAIT_HEIGHT = 600, 800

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
        {"name": "Emman of the Glass", "image": "finals-game/assets/emman.png"},
        {"name": "Melvin of the Mask", "image": "finals-game/assets/melvin.jpeg"},
        {"name": "Elijah's Leather Cap", "image": "finals-game/assets/elijah.jpeg"},
    ],
    "Uncommon": [
        {"name": "Frinz's Iron Sword", "image": "finals-game/assets/jordan.jpg"},
        {"name": "Ren of the Dark", "image": "finals-game/assets/ren.png"},
    ],
    "Rare": [
        {"name": "Veridianorse", "image": "finals-game/assets/veridianorse.png"},
        {"name": "Tris & Tan", "image": "finals-game/assets/tris and tan.png"},
        {"name": "Joe'Kar", "image": "finals-game/assets/joekar.png"},
        {"name": "Pajo's Cloak", "image": "finals-game/assets/pajo.jpg"},
    ],
    "Epic": [
        {"name": "Timothy of the Earth", "image": "finals-game/assets/timothy of the eart.jpg"},
        {"name": "Jonnel's Drill", "image": "finals-game/assets/jonnel.png"},
        {"name": "Rainnier of the Sea", "image": "finals-game/assets/rain.jpg"},
        {"name": "Erwin of the Dawn", "image": "finals-game/assets/erwin of the dawn.jpg"},
    ],
    "Legendary": [
        {"name": "Adam's Apple", "image": "finals-game/assets/adam's apple.jpg"},
        {"name": "Lalagooners", "image": "finals-game/assets/lalagooners.jpg"},
        {"name": "Gerard of the Sword", "image": "finals-game/assets/gerard.jpg"},
    ],
    "Mythical": [
        {"name": "Lizardo Lazarus", "image": "finals-game/assets/lizardo lazarus.jpg"},
        {"name": "Evil Hanz", "image": "finals-game/assets/evil hanz.jpg"},
        {"name": "Lorenzo Homo Erectus", "image": "finals-game/assets/artganda.jpg"},
    ],
    "Hidden": [
        {"name": "Luigie", "image": "finals-game/assets/Luigie.png"},
        {"name": "Hanz Cracker", "image": "finals-game/assets/hanz cracker.png"},
        {"name": "Timothy & Galang", "image": "finals-game/assets/timothy & galang.jpg"},
    ],
}
# Generate a reverse lookup for convenience
ITEM_RARITY_LOOKUP = {item['name']: tier for tier, items in ITEMS_BY_RARITY.items() for item in items}