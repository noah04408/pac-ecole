# config.py — Constantes globales du jeu Pac-Man Thème École

import os

# ─── Chemins ─────────────────────────────────────────────────────────────────
BASE_DIR     = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR   = os.path.join(BASE_DIR, "assets")
SPRITES_DIR  = os.path.join(ASSETS_DIR, "sprites")
SOUNDS_DIR   = os.path.join(ASSETS_DIR, "sounds")
FONTS_DIR    = os.path.join(ASSETS_DIR, "fonts")

# ─── Fenêtre ──────────────────────────────────────────────────────────────────
TILE_SIZE    = 32
COLS         = 21
ROWS         = 23
SCREEN_W     = TILE_SIZE * COLS
SCREEN_H     = TILE_SIZE * ROWS + 80
# 60 par défaut. Si le Pi peine (saccades, ralentissements), passer à 45 ou 30.
# Attention : les vitesses pacman/fantômes sont exprimées en pixels/frame, donc
# baisser FPS ralentit aussi le jeu.
FPS          = 60
FULLSCREEN   = False

TITLE        = "PAC-ÉCOLE — HE2B Edition"

# ─── Couleurs ─────────────────────────────────────────────────────────────────
BLACK        = (0,   0,   0)
WHITE        = (255, 255, 255)
YELLOW       = (255, 220,   0)
BLUE_WALL    = ( 33,  33, 222)
DARK_BLUE    = (  0,   0,  80)
DOT_COLOR    = (255, 220, 180)

# Thème école : parquet (passages) et bureaux (murs)
FLOOR_BASE   = (200, 155, 100)   # bois clair de base
FLOOR_GROUT  = (115,  80,  45)   # joints entre planches
DESK_TOP     = ( 60,  30,  15)   # plateau sombre du bureau
DESK_BODY    = (115,  70,  35)   # corps en bois moyen
DESK_GRAIN   = ( 90,  55,  25)   # veines / lignes de bois
DESK_BORDER  = ( 50,  25,  10)   # contour
ENERGIZER_C  = (255, 255, 255)
SCARED_COLOR = ( 30,  30, 200)
RED          = (220,  30,  30)
PINK         = (255, 180, 200)
CYAN         = (  0, 220, 220)
ORANGE       = (255, 160,  30)
GREEN_UI     = ( 50, 200,  50)
GRAY         = (150, 150, 150)

GHOST_COLORS = [RED, PINK, CYAN, ORANGE]

# Ordre des directions dans les spritesheets ghost_X.png (2 frames par direction,
# lues en grille 4 colonnes × 2 lignes : haut→bas, gauche→droite).
# Si le rendu en jeu montre la mauvaise direction, réorganise cette liste.
GHOST_DIRECTION_ORDER = ["RIGHT", "LEFT", "UP", "DOWN"]

# ─── Jeu ──────────────────────────────────────────────────────────────────────
PACMAN_SPEED       = 3
GHOST_SPEED        = 2
GHOST_SCARED_SPEED = 1
GHOST_SPEED_FAST   = 3

# Boost
PACMAN_BOOST_SPEED    = 6    # vitesse boostée
PACMAN_BOOST_DURATION = 180  # frames (~3 sec)
PACMAN_BOOST_DOTS     = 10   # gommes nécessaires pour recharger le boost

ENERGIZER_DURATION = 300
GHOST_FLASH_START  = 120
GHOST_EATEN_SCORE  = 200
DOT_SCORE          = 10
ENERGIZER_SCORE    = 50
FRUIT_SCORE        = 300

LIVES_START  = 3
LEVEL_SPEEDS = {1: 2, 2: 2, 3: 3}

# ─── Objectif académique (thème école) ───────────────────────────────────────
# Nombre de pac-gommes (= crédits ECTS) à manger pour valider son année.
CREDITS_TARGET = 60

# ─── Tuiles ───────────────────────────────────────────────────────────────────
EMPTY       = 0
WALL        = 1
DOT         = 2
ENERGIZER   = 3
GHOST_GATE  = 4
GHOST_HOUSE = 5
FRUIT_SPOT  = 6

# ─── États du jeu ─────────────────────────────────────────────────────────────
STATE_MENU      = "menu"
STATE_PLAYING   = "playing"
STATE_PAUSED    = "paused"
STATE_DEAD      = "dead"
STATE_LEVEL_END = "level_end"
STATE_GAME_OVER = "game_over"
STATE_WIN       = "win"
STATE_YEAR_DONE = "year_done"   # 60 crédits ECTS atteints → année réussie

# ─── États des fantômes ───────────────────────────────────────────────────────
GHOST_SCATTER = "scatter"
GHOST_CHASE   = "chase"
GHOST_SCARED  = "scared"
GHOST_EATEN   = "eaten"

# ─── Timing IA ────────────────────────────────────────────────────────────────
AI_SCATTER_CHASE = [
    (420, 1200, 420, 1200, 300, 1200, 300, -1),
    (420,  900, 300, 1200, 300, 1200, 300, -1),
]

# ─── Plateforme ───────────────────────────────────────────────────────────────
import platform
ON_RASPBERRY = (platform.machine() in ("armv7l", "aarch64"))

# ─── Profs ────────────────────────────────────────────────────────────────────
PROF_NAMES = [
    "Mme Degeest",
    "M. Rodrigues",
    "M. Grobet",
    "M. Huraux",
]

# Spritesheets associés (même ordre que PROF_NAMES). Le code essaye d'abord
# ces noms, puis retombe sur ghost_0.png … ghost_3.png si absents.
GHOST_SPRITE_FILES = [
    "ghost_spritesheet_Degeest.png",   # 0 - rouge (Blinky)
    "ghost_spritesheet_Rodrigues.png", # 1 - rose  (Pinky)
    "ghost_spritesheet_Grobet.png",    # 2 - cyan  (Inky)
    "ghost_spritesheet_Huraux.png",    # 3 - orange (Clyde)
]