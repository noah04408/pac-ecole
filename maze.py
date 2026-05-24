# maze.py — Définition et rendu du labyrinthe

import pygame
import os
import random
import numpy as np
from config import *

# ─── Carte du labyrinthe (21 × 23) ──────────────────────────────────────────
# 0=vide  1=mur  2=dot  3=energizer  4=porte  5=maison fantôme  6=fruit
LEVEL_MAP = np.array([
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    [1,2,2,2,2,2,2,2,2,2,1,2,2,2,2,2,2,2,2,2,1],
    [1,3,1,1,2,1,1,1,2,1,1,1,2,1,1,1,2,1,1,3,1],
    [1,2,1,1,2,1,1,1,2,1,1,1,2,1,1,1,2,1,1,2,1],
    [1,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,1],
    [1,2,1,1,2,1,2,1,1,1,1,1,1,1,2,1,2,1,1,2,1],
    [1,2,2,2,2,1,2,2,2,2,1,2,2,2,2,1,2,2,2,2,1],
    [1,1,1,1,2,1,1,1,0,0,0,0,0,1,1,1,2,1,1,1,1],
    [1,1,1,1,2,1,0,0,0,1,1,1,0,0,0,1,2,1,1,1,1],
    [1,1,1,1,2,1,0,1,1,5,5,5,1,1,0,1,2,1,1,1,1],
    [0,0,0,0,2,0,0,1,5,5,5,5,5,1,0,0,2,0,0,0,0],  # tunnel gauche/droite
    [1,1,1,1,2,1,0,1,5,5,4,5,5,1,0,1,2,1,1,1,1],
    [1,1,1,1,2,1,0,0,0,1,1,1,0,0,0,1,2,1,1,1,1],
    [1,1,1,1,2,1,0,1,1,1,1,1,1,1,0,1,2,1,1,1,1],
    [1,1,1,1,2,1,0,0,0,0,0,0,0,0,0,1,2,1,1,1,1],
    [1,2,2,2,2,2,2,2,2,2,1,2,2,2,2,2,2,2,2,2,1],
    [1,2,1,1,2,1,1,1,2,1,1,1,2,1,1,1,2,1,1,2,1],
    [1,3,2,1,2,2,2,2,6,2,0,2,2,2,2,2,2,1,2,3,1],  # 6=fruit spot
    [1,1,2,1,2,1,2,1,1,1,1,1,1,1,2,1,2,1,2,1,1],
    [1,2,2,2,2,1,2,2,2,2,1,2,2,2,2,1,2,2,2,2,1],
    [1,2,1,1,1,1,1,1,2,1,1,1,2,1,1,1,1,1,1,2,1],
    [1,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,1],
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
], dtype=np.int8)

# Comptage initial des dots (pour savoir quand le niveau est terminé)
TOTAL_DOTS = int(np.sum(LEVEL_MAP == DOT) + np.sum(LEVEL_MAP == ENERGIZER))


class Maze:
    """Gère la grille du labyrinthe : état, rendu, collision."""

    def __init__(self):
        self.grid = LEVEL_MAP.copy()
        self._cap_dots(CREDITS_TARGET)
        self.total_dots = int(np.sum(self.grid == DOT) + np.sum(self.grid == ENERGIZER))
        self.dots_remaining = self.total_dots
        self.energizer_sprite = self._load_energizer_sprite()
        self._build_floor_surface()
        self._build_wall_surface()
        self._index_collectibles()

    def _index_collectibles(self):
        """Indexe les positions des gommes/cafés restants pour éviter de
        scanner les 483 tuiles à chaque frame."""
        self.dot_cells       = set()   # {(row, col)}
        self.energizer_cells = set()
        for row in range(ROWS):
            for col in range(COLS):
                tile = self.grid[row, col]
                if tile == DOT:
                    self.dot_cells.add((row, col))
                elif tile == ENERGIZER:
                    self.energizer_cells.add((row, col))

    def _load_energizer_sprite(self):
        """Charge la tasse de café qui remplace l'energizer.
        Trouve n'importe quel .png dont le nom contient un mot-clé évoquant
        le café (accents, casse, et place dans le nom tolérés)."""
        keywords = ("energizer", "energiser", "coffee", "cafe", "café",
                    "tasse", "mug")
        path = None
        try:
            for name in os.listdir(SPRITES_DIR):
                lower = name.lower()
                if lower.endswith(".png") and any(kw in lower for kw in keywords):
                    path = os.path.join(SPRITES_DIR, name)
                    print(f"[maze] sprite de café trouvé : {name}")
                    break
        except FileNotFoundError:
            pass
        if path is None:
            print(f"[maze] aucun sprite de café trouvé dans {SPRITES_DIR}")
            print(f"[maze]   mots-clés cherchés : {', '.join(keywords)}")
            try:
                files = [f for f in os.listdir(SPRITES_DIR) if f.endswith(".png")]
                print(f"[maze]   .png présents : {files}")
            except Exception:
                pass
            return None
        try:
            img = pygame.image.load(path).convert_alpha()
            # Si le fond du PNG est blanc opaque, le rendre transparent
            try:
                corner = img.get_at((0, 0))
                if corner[0] > 240 and corner[1] > 240 and corner[2] > 240 and corner[3] > 200:
                    px    = pygame.surfarray.pixels3d(img)
                    alpha = pygame.surfarray.pixels_alpha(img)
                    white = (px[:, :, 0] > 240) & (px[:, :, 1] > 240) & (px[:, :, 2] > 240)
                    alpha[white] = 0
                    del px, alpha
            except Exception:
                pass
            # Mise à l'échelle : un peu plus petit que la tuile
            sprite = pygame.transform.smoothscale(img, (TILE_SIZE - 2, TILE_SIZE - 2))
            print(f"[maze] energizer.png chargé ({sprite.get_width()}x{sprite.get_height()})")
            return sprite
        except pygame.error as e:
            print(f"[maze] Erreur chargement energizer.png : {e}")
            return None

    def _cap_dots(self, target_count):
        """Réduit le nombre de pac-gommes (DOT) à exactement target_count en
        supprimant l'excédent. Sélection déterministe (seed fixe) → la même
        disposition de 60 gommes à chaque partie. Les energizers ne sont pas
        touchés."""
        dot_mask = (self.grid == DOT)
        current  = int(np.sum(dot_mask))
        excess   = current - target_count
        if excess <= 0:
            return
        positions = np.argwhere(dot_mask)                # [[row, col], ...]
        rng       = np.random.default_rng(123)
        chosen    = rng.choice(len(positions), size=excess, replace=False)
        for idx in chosen:
            r, c = positions[idx]
            self.grid[r, c] = EMPTY

    def _build_floor_surface(self):
        """Pré-render un parquet décoratif sur toute la zone du labyrinthe."""
        self.floor_surface = pygame.Surface((SCREEN_W, SCREEN_H - 80))
        self.floor_surface.fill(FLOOR_BASE)

        rng = random.Random(42)  # seed fixe → rendu identique à chaque lancement
        plank_w, plank_h = 24, 7

        for y in range(0, SCREEN_H - 80, plank_h):
            row_idx = y // plank_h
            offset  = (row_idx * 13) % plank_w   # quinconce des planches

            for x in range(-plank_w, SCREEN_W + plank_w, plank_w):
                xx = x + offset
                # Couleur de planche avec petite variation aléatoire
                r = FLOOR_BASE[0] + rng.randint(-30, 20)
                g = FLOOR_BASE[1] + rng.randint(-25, 15)
                b = FLOOR_BASE[2] + rng.randint(-20, 15)
                color = (max(0, min(255, r)),
                         max(0, min(255, g)),
                         max(0, min(255, b)))
                pygame.draw.rect(self.floor_surface, color,
                                 (xx, y, plank_w, plank_h))

                # Veines verticales (grain du bois)
                for _ in range(2):
                    gx     = xx + rng.randint(2, plank_w - 2)
                    grain  = (max(0, color[0] - 35),
                              max(0, color[1] - 30),
                              max(0, color[2] - 25))
                    pygame.draw.line(self.floor_surface, grain,
                                     (gx, y + 1), (gx, y + plank_h - 1), 1)

                # Joints entre planches
                pygame.draw.line(self.floor_surface, FLOOR_GROUT,
                                 (xx, y + plank_h - 1),
                                 (xx + plank_w, y + plank_h - 1), 1)
                pygame.draw.line(self.floor_surface, FLOOR_GROUT,
                                 (xx + plank_w - 1, y),
                                 (xx + plank_w - 1, y + plank_h), 1)

        # Conversion au format pixel du display → blit beaucoup plus rapide
        self.floor_surface = self.floor_surface.convert()

    def _build_wall_surface(self):
        """Pré-render les murs (bureaux d'école) sur une surface statique."""
        self.wall_surface = pygame.Surface((SCREEN_W, SCREEN_H - 80), pygame.SRCALPHA)
        self.wall_surface.fill((0, 0, 0, 0))
        for row in range(ROWS):
            for col in range(COLS):
                tile = self.grid[row, col]
                x = col * TILE_SIZE
                y = row * TILE_SIZE
                if tile == WALL:
                    self._draw_wall_tile(self.wall_surface, x, y, row, col)
                elif tile == GHOST_GATE:
                    pygame.draw.rect(self.wall_surface, (220, 180, 255),
                                    (x, y + TILE_SIZE//2 - 2, TILE_SIZE, 4))
        # Idem : conversion alpha pour blit accéléré sur Pi
        self.wall_surface = self.wall_surface.convert_alpha()

    def _draw_wall_tile(self, surface, x, y, row, col):
        """Dessine un mur sous forme de bureau d'école (plateau sombre + corps bois)."""
        # Corps en bois moyen
        body = pygame.Rect(x + 1, y + 1, TILE_SIZE - 2, TILE_SIZE - 2)
        pygame.draw.rect(surface, DESK_BODY, body, border_radius=3)

        # Plateau sombre en haut (surface du bureau)
        top = pygame.Rect(x + 1, y + 1, TILE_SIZE - 2, 8)
        pygame.draw.rect(surface, DESK_TOP, top, border_radius=3)

        # Petit highlight sur l'arête haute du plateau
        pygame.draw.line(surface, (130, 80, 40),
                         (x + 3, y + 2), (x + TILE_SIZE - 4, y + 2), 1)

        # Veines du bois sur le corps
        for offset in (14, 20, 26):
            if offset < TILE_SIZE - 2:
                pygame.draw.line(surface, DESK_GRAIN,
                                 (x + 4, y + offset),
                                 (x + TILE_SIZE - 5, y + offset), 1)

        # Contour
        pygame.draw.rect(surface, DESK_BORDER, body, 1, border_radius=3)

    def reset(self):
        """Réinitialise la grille (nouvelle partie ou nouveau niveau)."""
        self.grid = LEVEL_MAP.copy()
        self._cap_dots(CREDITS_TARGET)
        self.total_dots = int(np.sum(self.grid == DOT) + np.sum(self.grid == ENERGIZER))
        self.dots_remaining = self.total_dots
        # Le parquet est statique, pas besoin de le reconstruire à chaque reset
        self._build_wall_surface()
        self._index_collectibles()

    def get_tile(self, col, row):
        """Retourne la valeur de la case (col, row)."""
        if 0 <= row < ROWS and 0 <= col < COLS:
            return int(self.grid[row, col])
        return EMPTY  # hors limites = tunnel

    def eat_tile(self, col, row):
        """Mange la case (dot / energizer / fruit). Retourne le score."""
        tile = self.get_tile(col, row)
        score = 0
        if tile == DOT:
            self.grid[row, col] = EMPTY
            self.dots_remaining -= 1
            self.dot_cells.discard((row, col))
            score = DOT_SCORE
        elif tile == ENERGIZER:
            self.grid[row, col] = EMPTY
            self.dots_remaining -= 1
            self.energizer_cells.discard((row, col))
            score = ENERGIZER_SCORE
        elif tile == FRUIT_SPOT:
            # Le fruit est géré séparément (objet Fruit)
            pass
        return score, tile

    def is_wall(self, col, row):
        return self.get_tile(col, row) == WALL

    def is_walkable(self, col, row, ghost=False):
        """
        Vérifie si une case est accessible.
        ghost=True autorise la porte de la maison.
        """
        tile = self.get_tile(col, row)
        if tile == WALL:
            return False
        if tile == GHOST_GATE and not ghost:
            return False
        return True

    def pixel_to_tile(self, px, py):
        """Convertit des coordonnées pixel en case (col, row)."""
        return px // TILE_SIZE, py // TILE_SIZE

    def tile_to_pixel_center(self, col, row):
        """Retourne le centre en pixels d'une case."""
        return col * TILE_SIZE + TILE_SIZE // 2, row * TILE_SIZE + TILE_SIZE // 2

    def wrap_x(self, col):
        """Gère le tunnel gauche/droite (wrap horizontal)."""
        return col % COLS

    def draw(self, surface):
        """Dessine le labyrinthe sur la surface principale."""
        # Sol parquet et murs pré-calculés (surfaces converties au format display)
        surface.blit(self.floor_surface, (0, 0))
        surface.blit(self.wall_surface, (0, 0))

        # Pac-gommes restantes — itère uniquement les positions actives
        half = TILE_SIZE // 2
        draw_circle = pygame.draw.circle   # micro-optim : alias local
        for row, col in self.dot_cells:
            draw_circle(surface, DOT_COLOR,
                        (col * TILE_SIZE + half, row * TILE_SIZE + half), 3)

        # Cafés (energizers) — clignotement 1 frame sur 2 toutes les 300 ms.
        # On évite tout travail si la frame est "off".
        if self.energizer_cells and (pygame.time.get_ticks() // 300) % 2 == 0:
            if self.energizer_sprite:
                blit = surface.blit
                sw   = self.energizer_sprite.get_width()
                sh   = self.energizer_sprite.get_height()
                for row, col in self.energizer_cells:
                    blit(self.energizer_sprite,
                         (col * TILE_SIZE + half - sw // 2,
                          row * TILE_SIZE + half - sh // 2))
            else:
                for row, col in self.energizer_cells:
                    draw_circle(surface, ENERGIZER_C,
                                (col * TILE_SIZE + half,
                                 row * TILE_SIZE + half), 7)

    def count_dots(self):
        return self.dots_remaining

    def is_level_complete(self):
        return self.dots_remaining <= 0