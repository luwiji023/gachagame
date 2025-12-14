import pygame
import sys
from config import WIDTH, HEIGHT, WHITE, BLACK, UI_BG, FPS

CREDITS_TEXT = [
    ("Game Programming", "Luigie R. Lato"),
    ("Gacha System", "Luigie R. Lato"),
    ("Clicker System", "Luigie R. Lato"),
    ("Art & Assets", "Luigie R, Lato"),
    ("Special Thanks", "You, the Player!"),
]

class CreditsScreen:
    """
    A simple screen to display scrolling credits.
    """
    def __init__(self):
        self.screen = pygame.display.get_surface() # Get the existing display surface
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("Arial", 24, bold=True)
        self.title_font = pygame.font.SysFont("Arial", 32, bold=True)
        self.running = False
        
        # Load background image
        try:
            self.background_image = pygame.image.load('finals-game/assets/background.jpg').convert()
            self.background_image = pygame.transform.scale(self.background_image, (WIDTH, HEIGHT))
        except pygame.error as e:
            print(f"Error loading credits background image: {e}")
            self.background_image = None

        # Back button
        self.back_btn_rect = pygame.Rect(WIDTH // 2 - 100, HEIGHT - 80, 200, 50)

    def draw(self):
        """Draws the credits text and back button."""
        if self.background_image:
            self.screen.blit(self.background_image, (0, 0))
        else:
            self.screen.fill(UI_BG)
        mouse_pos = pygame.mouse.get_pos()

        # Draw Title
        title = self.title_font.render("CREDITS", True, WHITE)
        title_rect = title.get_rect(center=(WIDTH // 2, 80))
        self.screen.blit(title, title_rect)

        # Draw Credits Text
        y_offset = 150
        for category, name in CREDITS_TEXT:
            category_text = self.font.render(category, True, (255, 215, 0)) # Gold color for category
            name_text = self.font.render(name, True, WHITE)

            self.screen.blit(category_text, category_text.get_rect(center=(WIDTH // 2, y_offset)))
            y_offset += 30
            self.screen.blit(name_text, name_text.get_rect(center=(WIDTH // 2, y_offset)))
            y_offset += 50 # Space before next category

        # Back Button
        back_hover = self.back_btn_rect.collidepoint(mouse_pos)
        back_color = (0, 150, 150) if back_hover else (0, 100, 100)
        pygame.draw.rect(self.screen, back_color, self.back_btn_rect, border_radius=15)
        pygame.draw.rect(self.screen, WHITE, self.back_btn_rect, 3, border_radius=15)
        back_text = self.font.render("Back to Menu", True, WHITE)
        self.screen.blit(back_text, back_text.get_rect(center=self.back_btn_rect.center))

        pygame.display.flip()

    def run(self):
        """The main loop for the credits screen."""
        self.running = True
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    mx, my = pygame.mouse.get_pos()
                    if self.back_btn_rect.collidepoint(mx, my):
                        self.running = False # Exit the credits loop to return to the main menu

            self.draw()
            self.clock.tick(FPS)

if __name__ == "__main__":
    pygame.init()
    pygame.display.set_mode((WIDTH, HEIGHT))
    credits_screen = CreditsScreen()
    credits_screen.run()