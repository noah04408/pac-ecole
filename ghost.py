# ghost.py — Fantômes (Profs) avec IA Scatter / Chase / Scared / Eaten

import pygame
import random
import math
from config import *


def manhattan(ax, ay, bx, by):
    return abs(ax - bx) + abs(ay - by)


class Ghost:
    DIR_VECTORS = {
        "LEFT":  (-1,  0),
        "RIGHT": ( 1,  0),
        "UP":    ( 0, -1),
        "DOWN":  ( 0,  1),
    }
    OPPOSITE = {"LEFT": "RIGHT", "RIGHT": "LEFT", "UP": "DOWN", "DOWN": "UP"}

    def __init__(self, ghost_id, maze, sprite_sheet=None):
        self.id           = ghost_id
        self.name         = PROF_NAMES[ghost_id]
        self.color        = GHOST_COLORS[ghost_id]
        self.maze         = maze
        self.sprite_sheet = sprite_sheet
        self.start_col, self.start_row = self._start_position()
        self.scatter_col, self.scatter_row = self._scatter_target()
        # Référence à Blinky pour Inky (assignée par main.py)
        self.blinky = None
        self.reset()
        self.anim_frame   = 0
        self.anim_counter = 0
        self.anim_speed   = 8

    def _start_position(self):
        positions = [(10, 9), (9, 11), (10, 11), (11, 11)]
        return positions[self.id]

    def _scatter_target(self):
        corners = [(COLS - 2, 1), (1, 1), (COLS - 2, ROWS - 2), (1, ROWS - 2)]
        return corners[self.id]

    def reset(self):
        self.col       = self.start_col
        self.row       = self.start_row
        cx, cy         = self.maze.tile_to_pixel_center(self.col, self.row)
        self.x         = float(cx)
        self.y         = float(cy)
        self.direction = "LEFT"
        self.mode      = GHOST_SCATTER
        self.prev_mode = GHOST_SCATTER
        self.speed     = GHOST_SPEED
        self.scared_timer  = 0
        self.in_house      = True
        self.release_timer = self.id * 150
        self.anim_frame    = 0
        # Pour éviter de rester bloqué : compte les frames sans bouger
        self.stuck_timer   = 0
        self.last_col      = self.col
        self.last_row      = self.row

    # ── Cibles ────────────────────────────────────────────────────────────

    def _chase_target(self, pacman):
        px, py = pacman.col, pacman.row
        ddx, ddy = self.DIR_VECTORS.get(pacman.direction, (1, 0))

        if self.id == 0:
            # Blinky : cible directement Pac-Man
            return px, py

        elif self.id == 1:
            # Pinky : 4 cases devant Pac-Man (embuscade)
            return px + 4 * ddx, py + 4 * ddy

        elif self.id == 2:
            # Inky : cible symétrique par rapport à Blinky
            # Point intermédiaire = 2 cases devant Pac-Man
            tx = px + 2 * ddx
            ty = py + 2 * ddy
            if self.blinky is not None:
                # Double le vecteur depuis Blinky vers ce point
                bx, by = self.blinky.col, self.blinky.row
                return 2 * tx - bx, 2 * ty - by
            return tx, ty

        else:
            # Clyde : chasse si distance > 8, scatter sinon
            dist = manhattan(self.col, self.row, px, py)
            if dist > 8:
                return px, py
            else:
                return self.scatter_col, self.scatter_row

    def _scared_target(self, pacman):
        # Fuit dans la direction opposée à Pac-Man
        px, py = pacman.col, pacman.row
        # Cible = case la plus éloignée de Pac-Man parmi les voisins valides
        best = (self.col, self.row)
        best_dist = 0
        for d, (dx, dy) in self.DIR_VECTORS.items():
            nc = self.maze.wrap_x(self.col + dx)
            nr = self.row + dy
            if self.maze.is_walkable(nc, nr, ghost=True):
                dist = manhattan(nc, nr, px, py)
                if dist > best_dist:
                    best_dist = dist
                    best = (nc, nr)
        return best

    # ── Directions valides ────────────────────────────────────────────────

    def _get_valid_directions(self, allow_reverse=False):
        """
        Retourne les directions praticables depuis la case courante.
        Le demi-tour est interdit sauf si c'est la seule option,
        ou si allow_reverse=True.
        """
        opp   = self.OPPOSITE[self.direction]
        valid = []
        for d, (dx, dy) in self.DIR_VECTORS.items():
            if d == opp and not allow_reverse:
                continue
            nc = self.maze.wrap_x(self.col + dx)
            nr = self.row + dy
            if self.maze.is_walkable(nc, nr, ghost=True):
                valid.append(d)
        # Si bloqué sans demi-tour, autoriser le demi-tour
        if not valid:
            nc = self.maze.wrap_x(self.col + self.DIR_VECTORS[opp][0])
            nr = self.row + self.DIR_VECTORS[opp][1]
            if self.maze.is_walkable(nc, nr, ghost=True):
                valid.append(opp)
        return valid

    def _choose_direction(self, target_col, target_row):
        """Choisit la direction minimisant la distance à la cible."""
        valid = self._get_valid_directions()
        if not valid:
            return self.direction

        target_col = max(0, min(COLS - 1, int(target_col)))
        target_row = max(0, min(ROWS - 1, int(target_row)))

        best_dir  = valid[0]
        best_dist = float('inf')
        for d in valid:
            dx, dy = self.DIR_VECTORS[d]
            nc = self.maze.wrap_x(self.col + dx)
            nr = self.row + dy
            dist = manhattan(nc, nr, target_col, target_row)
            if dist < best_dist:
                best_dist = dist
                best_dir  = d
        return best_dir

    # ── Update ────────────────────────────────────────────────────────────

    def update(self, pacman, ai_mode):
        # ── Sortie de la maison ──────────────────────────────────────────
        if self.in_house:
            self.release_timer -= 1
            if self.release_timer <= 0:
                self.in_house  = False
                # Positionne le fantôme juste devant la porte
                self.col = 10
                self.row = 8
                cx, cy   = self.maze.tile_to_pixel_center(self.col, self.row)
                self.x   = float(cx)
                self.y   = float(cy)
                self.direction = "LEFT"
            else:
                self._animate()
                return

        # ── Mode ─────────────────────────────────────────────────────────
        if self.mode == GHOST_SCARED:
            self.scared_timer -= 1
            if self.scared_timer <= 0:
                self.mode  = self.prev_mode
                self.speed = GHOST_SPEED
        elif self.mode != GHOST_EATEN:
            self.mode  = ai_mode
            self.speed = GHOST_SPEED

        # ── Détection blocage ────────────────────────────────────────────
        if self.col == self.last_col and self.row == self.last_row:
            self.stuck_timer += 1
        else:
            self.stuck_timer = 0
            self.last_col = self.col
            self.last_row = self.row

        # ── Snap + choix direction quand centré sur la case ──────────────
        cx, cy = self.maze.tile_to_pixel_center(self.col, self.row)
        dist_x = abs(self.x - cx)
        dist_y = abs(self.y - cy)

        if dist_x <= self.speed and dist_y <= self.speed:
            self.x = float(cx)
            self.y = float(cy)

            # Cible selon le mode
            if self.mode == GHOST_SCATTER:
                tc, tr = self.scatter_col, self.scatter_row
            elif self.mode == GHOST_CHASE:
                tc, tr = self._chase_target(pacman)
            elif self.mode == GHOST_SCARED:
                tc, tr = self._scared_target(pacman)
            elif self.mode == GHOST_EATEN:
                tc, tr = self.start_col, self.start_row
            else:
                tc, tr = self.scatter_col, self.scatter_row

            # Si bloqué depuis trop longtemps → forcer une direction valide aléatoire
            if self.stuck_timer > 30:
                valid = self._get_valid_directions(allow_reverse=True)
                if valid:
                    self.direction = random.choice(valid)
                self.stuck_timer = 0
            else:
                self.direction = self._choose_direction(tc, tr)

            # Avancer vers la case suivante
            dx, dy   = self.DIR_VECTORS[self.direction]
            next_col = self.maze.wrap_x(self.col + dx)
            next_row = self.row + dy
            if self.maze.is_walkable(next_col, next_row, ghost=True):
                self.col = next_col
                self.row = max(0, min(ROWS - 1, next_row))
            else:
                # Direction impossible : choisir n'importe quelle direction valide
                valid = self._get_valid_directions(allow_reverse=True)
                if valid:
                    self.direction = valid[0]

        # ── Déplacement pixel vers le centre de la case ──────────────────
        target_cx, target_cy = self.maze.tile_to_pixel_center(self.col, self.row)
        diff_x = target_cx - self.x
        diff_y = target_cy - self.y
        if abs(diff_x) > 0:
            move = min(abs(diff_x), self.speed)
            self.x += move * (1 if diff_x > 0 else -1)
        if abs(diff_y) > 0:
            move = min(abs(diff_y), self.speed)
            self.y += move * (1 if diff_y > 0 else -1)

        # ── Tunnel ───────────────────────────────────────────────────────
        if self.x < -TILE_SIZE // 2:
            self.x   = float(SCREEN_W + TILE_SIZE // 2)
            self.col = COLS - 1
        elif self.x > SCREEN_W + TILE_SIZE // 2:
            self.x   = float(-TILE_SIZE // 2)
            self.col = 0

        # ── Retour maison si EATEN ────────────────────────────────────────
        if self.mode == GHOST_EATEN:
            if self.col == self.start_col and self.row == self.start_row:
                self.mode  = GHOST_SCATTER
                self.speed = GHOST_SPEED
                self.in_house = False

        self._animate()

    # ── Utilitaires ───────────────────────────────────────────────────────

    def _animate(self):
        # Le compteur avance ; le rendu fait `frames[anim_frame % len(frames)]`,
        # donc ça cycle correctement quel que soit le nombre de frames.
        self.anim_counter += 1
        if self.anim_counter >= self.anim_speed:
            self.anim_counter = 0
            self.anim_frame  += 1

    def scare(self):
        if self.mode != GHOST_EATEN:
            self.prev_mode    = self.mode
            self.mode         = GHOST_SCARED
            self.speed        = GHOST_SCARED_SPEED
            self.scared_timer = ENERGIZER_DURATION

    def eat(self):
        self.mode  = GHOST_EATEN
        self.speed = GHOST_SPEED_FAST

    def is_scared(self):
        return self.mode == GHOST_SCARED

    def is_flashing(self):
        return self.mode == GHOST_SCARED and self.scared_timer < GHOST_FLASH_START

    def collides_with_pacman(self, pacman):
        dist = math.hypot(self.x - pacman.x, self.y - pacman.y)
        return dist < TILE_SIZE * 0.65

    # ── Dessin ────────────────────────────────────────────────────────────

    def draw(self, surface):
        ix = int(self.x) - TILE_SIZE // 2
        iy = int(self.y) - TILE_SIZE // 2
        if self.sprite_sheet:
            frame = self._get_sprite_frame()
            if frame:
                surface.blit(frame, (ix, iy))
                return
        self._draw_fallback(surface, ix, iy)

    def _get_sprite_frame(self):
        ss = self.sprite_sheet
        if self.mode == GHOST_SCARED:
            frames = ss.ghost_scared_white if (self.is_flashing() and self.anim_frame % 2 == 1) else ss.ghost_scared
            if frames:
                return frames[self.anim_frame % len(frames)]
        elif self.mode == GHOST_EATEN:
            frames = ss.ghost_eyes.get(self.direction)
            if frames:
                return frames[0]
        else:
            frames = ss.ghost_frames.get(self.id)
            if frames:
                n = len(frames)
                if n >= 8:
                    # Spritesheet directionnel : 4 directions × 2 frames
                    try:
                        dir_idx = GHOST_DIRECTION_ORDER.index(self.direction)
                    except ValueError:
                        dir_idx = 0
                    base = (dir_idx * 2) % n
                    return frames[base + (self.anim_frame % 2)]
                # Fallback : pas assez de frames pour la directionalité
                return frames[self.anim_frame % n]
        return None

    def _draw_fallback(self, surface, ix, iy):
        cx = ix + TILE_SIZE // 2
        cy = iy + TILE_SIZE // 2

        if self.mode == GHOST_SCARED:
            color = WHITE if (self.is_flashing() and (pygame.time.get_ticks() // 150) % 2 == 0) else SCARED_COLOR
        elif self.mode == GHOST_EATEN:
            eye_y = cy - 4
            for ex in [cx - 6, cx + 6]:
                pygame.draw.circle(surface, WHITE, (ex, eye_y), 5)
                pygame.draw.circle(surface, (30, 30, 200),
                                   (ex + self.DIR_VECTORS[self.direction][0] * 2, eye_y), 3)
            return
        else:
            color = self.color

        pygame.draw.ellipse(surface, color,
                            pygame.Rect(ix + 1, iy + 1, TILE_SIZE - 2, TILE_SIZE - 2))

        teeth_y = iy + TILE_SIZE - 3
        tooth_w = (TILE_SIZE - 2) // 4
        for i in range(4):
            tx = ix + 1 + i * tooth_w
            pygame.draw.rect(surface, color, (tx, teeth_y - 4, tooth_w - 1, 6))
            pygame.draw.rect(surface, BLACK, (tx + tooth_w // 2 - 1, teeth_y - 3, 2, 5))

        if self.mode != GHOST_SCARED:
            eye_y = cy - 4
            for ex in [cx - 6, cx + 6]:
                pygame.draw.circle(surface, WHITE, (ex, eye_y), 5)
                ddx, ddy = self.DIR_VECTORS[self.direction]
                pygame.draw.circle(surface, (30, 30, 200),
                                   (ex + ddx * 2, eye_y + ddy * 2), 3)
        else:
            pygame.draw.line(surface, WHITE, (cx - 7, cy - 5), (cx - 4, cy - 2), 2)
            pygame.draw.line(surface, WHITE, (cx + 4, cy - 5), (cx + 7, cy - 2), 2)
            pygame.draw.arc(surface, WHITE, (cx - 6, cy, 12, 8), math.pi, 2 * math.pi, 2)