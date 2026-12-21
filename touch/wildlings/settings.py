"""Global constants for Wildlings."""
import os
import pygame

SCREEN_W, SCREEN_H = 960, 640
TILE = 32            # on-screen tile size (16px art scaled x2)
ART = 16             # native tile art size
FPS = 60
TITLE = "Wildlings 2.0 Touch: Shards of Rivalry"

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAVE_FILE = os.path.join(BASE_DIR, "wildlings2_save.json")

# Colours
WHITE = (248, 248, 248)
BLACK = (16, 16, 24)
TEXT = (40, 40, 56)
TEXT_LIGHT = (240, 240, 250)
PANEL = (250, 248, 240)
PANEL_DARK = (44, 52, 74)
BORDER = (58, 66, 96)
ACCENT = (232, 92, 72)
HIGHLIGHT = (255, 214, 102)
GREEN = (88, 200, 96)
YELLOW = (240, 200, 60)
RED = (226, 72, 64)
BLUE = (80, 150, 240)
GREY = (150, 150, 160)

# Input
CONFIRM_KEYS = (pygame.K_z, pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER)
CANCEL_KEYS = (pygame.K_x, pygame.K_BACKSPACE, pygame.K_ESCAPE)
UP_KEYS = (pygame.K_UP, pygame.K_w)
DOWN_KEYS = (pygame.K_DOWN, pygame.K_s)
LEFT_KEYS = (pygame.K_LEFT, pygame.K_a)
RIGHT_KEYS = (pygame.K_RIGHT, pygame.K_d)

DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
OPPOSITE = {"up": "down", "down": "up", "left": "right", "right": "left"}

RIVAL_NAME = "Rook"
MAX_PARTY = 6
