# pacman.py — Gestion du joueur (Pac-Man / Étudiant)

import pygame
import math
from config import *


class PacMan:
    DIR_VECTORS = {
        "LEFT":  (-1,  0),
        "RIGHT": ( 1,  0),
        "UP":    ( 0, -1),
        "DOWN":  ( 0,  1),
    }

    def __init__(self, maze, sprite_sheet=None):
        self.maze         = maze
        self.sprite_sheet = sprite_sheet
        self.start_col    = 10
        self.start_row    = 17
        self.reset()
        self.anim_frame   = 0
        self.anim_counter = 0
        self.anim_speed   = 6
        self.dead         = False
        self.death_frame  = 0
        self.death_timer  = 0

    def reset(self):
        self.col = self.start_col
        self.row = self.start_row
        cx, cy   = self.maze.tile_to_pixel_center(self.col, self.row)
        self.x   = float(cx)
        self.y   = float(cy)

        self.direction      = "LEFT"
        self.next_direction = "LEFT"
        self.speed          = PACMAN_SPEED
        self.alive          = True
        self.dead           = False
        self.death_frame    = 0
        self.anim_frame     = 0

        # Boost
        self.boost_active     = False
        self.boost_timer      = 0
        self.boost_ready      = False
        self.dots_since_boost = 0

    # ── Boost ─────────────────────────────────────────────────────────────

    def activate_boost(self):
        """Active le boost si disponible."""
        if self.boost_ready and not self.boost_active:
            self.boost_active     = True
            self.boost_timer      = PACMAN_BOOST_DURATION
            self.boost_ready      = False
            self.dots_since_boost = 0
            self.speed            = PACMAN_BOOST_SPEED

    def on_dot_eaten(self):
        """À appeler chaque fois qu'une gomme est mangée."""
        if not self.boost_ready and not self.boost_active:
            self.dots_since_boost += 1
            if self.dots_since_boost >= PACMAN_BOOST_DOTS:
                self.boost_ready      = True
                self.dots_since_boost = 0

    def _update_boost(self):
        if self.boost_active:
            self.boost_timer -= 1
            if self.boost_timer <= 0:
                self.boost_active = False
                self.speed        = PACMAN_SPEED

    # ── Mouvement ─────────────────────────────────────────────────────────

    def set_direction(self, direction):
        if direction in self.DIR_VECTORS:
            self.next_direction = direction

    def _tile_center(self):
        return self.maze.tile_to_pixel_center(self.col, self.row)

    def _distance_to_center(self):
        cx, cy = self._tile_center()
        return abs(self.x - cx), abs(self.y - cy)

    def _can_move(self, direction):
        dx, dy   = self.DIR_VECTORS[direction]
        next_col = self.maze.wrap_x(self.col + dx)
        next_row = self.row + dy
        return self.maze.is_walkable(next_col, next_row, ghost=False)

    def update(self):
        if not self.alive:
            self._update_death()
            return

        self._update_boost()

        cx, cy           = self._tile_center()
        dist_x, dist_y   = self._distance_to_center()
        TOLERANCE        = self.speed + 1

        if dist_x <= TOLERANCE and dist_y <= TOLERANCE:
            self.x = cx
            self.y = cy
            if self._can_move(self.next_direction):
                self.direction = self.next_direction
            if self._can_move(self.direction):
                ddx, ddy  = self.DIR_VECTORS[self.direction]
                self.col  = self.maze.wrap_x(self.col + ddx)
                self.row += ddy

        if self._can_move(self.direction) or (dist_x > 1 or dist_y > 1):
            ddx, ddy  = self.DIR_VECTORS[self.direction]
            self.x   += ddx * self.speed
            self.y   += ddy * self.speed

        if self.x < -TILE_SIZE // 2:
            self.x   = SCREEN_W + TILE_SIZE // 2
            self.col = COLS - 1
        elif self.x > SCREEN_W + TILE_SIZE // 2:
            self.x   = -TILE_SIZE // 2
            self.col = 0

        self._animate()

    def _animate(self):
        self.anim_counter += 1
        if self.anim_counter >= self.anim_speed:
            self.anim_counter = 0
            self.anim_frame   = (self.anim_frame + 1) % 3

    def _update_death(self):
        self.death_timer += 1
        if self.death_timer % 6 == 0:
            self.death_frame += 1
        if self.death_frame >= 11:
            self.dead = True

    def die(self):
        self.alive       = False
        self.death_frame = 0
        self.death_timer = 0

    # ── Dessin ────────────────────────────────────────────────────────────

    def draw(self, surface):
        ix = int(self.x) - TILE_SIZE // 2
        iy = int(self.y) - TILE_SIZE // 2

        if self.sprite_sheet and self.sprite_sheet.pacman_frames:
            if not self.alive:
                frames = self.sprite_sheet.death_frames
                if frames:
                    surface.blit(frames[min(self.death_frame, len(frames)-1)], (ix, iy))
                    return
            else:
                frames = self.sprite_sheet.pacman_frames.get(self.direction)
                if frames:
                    surface.blit(frames[self.anim_frame % len(frames)], (ix, iy))
                    return

        self._draw_fallback(surface, ix, iy)

    def _draw_fallback(self, surface, ix, iy):
        cx     = ix + TILE_SIZE // 2
        cy     = iy + TILE_SIZE // 2
        radius = TILE_SIZE // 2 - 2

        # Couleur jaune vif pendant le boost
        color = (255, 160, 0) if self.boost_active else YELLOW

        if not self.alive:
            r = max(2, radius - self.death_frame * 2)
            pygame.draw.circle(surface, color, (cx, cy), r)
            return

        mouth_gaps = [0.15, 0.07, 0.01]
        gap = mouth_gaps[self.anim_frame % 3]

        base = {
            "RIGHT": 0,
            "LEFT":  math.pi,
            "UP":    math.pi * 1.5,
            "DOWN":  math.pi * 0.5,
        }[self.direction]

        if gap < 0.02:
            pygame.draw.circle(surface, color, (cx, cy), radius)
            return

        start  = base + gap
        end    = base + 2 * math.pi - gap
        points = [(cx, cy)]
        for i in range(33):
            angle = start + (end - start) * i / 32
            points.append((
                cx + radius * math.cos(angle),
                cy + radius * math.sin(angle)
            ))
        pygame.draw.polygon(surface, color, points)

        # Halo orange autour de Pac-Man pendant le boost
        if self.boost_active:
            pygame.draw.circle(surface, ORANGE, (cx, cy), radius + 3, 2)

    # ── Utilitaires ───────────────────────────────────────────────────────

    def get_tile(self):
        cx, cy = self._tile_center()
        if abs(self.x - cx) < TILE_SIZE // 2 and abs(self.y - cy) < TILE_SIZE // 2:
            return self.col, self.row
        return None

    def get_pixel_rect(self):
        return pygame.Rect(
            int(self.x) - TILE_SIZE // 2 + 4,
            int(self.y) - TILE_SIZE // 2 + 4,
            TILE_SIZE - 8,
            TILE_SIZE - 8
        )