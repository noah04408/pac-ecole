# sprites.py — Chargement des sprites et pixel art de fallback

import pygame
import os
from config import *


class SpriteSheet:
    """
    Charge tous les sprites du jeu.
    Si un fichier est absent, les méthodes retournent None
    et le jeu utilise le rendu pygame.draw de fallback.

    Convention des fichiers (fond transparent ou blanc, taille auto-détectée) :
      sprites/ghost_0.png  … ghost_3.png  — grille 4×2 = 8 frames (any size)
      sprites/ghost_scared.png            — 2 frames horizontales
      sprites/ghost_scared_white.png      — 2 frames horizontales
      sprites/ghost_eyes_LEFT.png … _RIGHT, _UP, _DOWN — 1 frame
      sprites/pacman_RIGHT.png … _LEFT, _UP, _DOWN  — 3 frames horizontales
      sprites/pacman_death.png            — 11 frames horizontales
    """

    def __init__(self):
        self.ghost_frames      = {}   # {id: [Surface, Surface]}
        self.ghost_scared      = []
        self.ghost_scared_white = []
        self.ghost_eyes        = {}   # {direction: [Surface]}
        self.pacman_frames     = {}   # {direction: [Surface, Surface, Surface]}
        self.death_frames      = []

        self._load_all()

    # ── Chargement ─────────────────────────────────────────────────────────

    def _load_all(self):
        # Fantômes normaux : grille 4 colonnes × 2 lignes = 8 frames
        # Essaye d'abord le nom configuré dans GHOST_SPRITE_FILES,
        # puis retombe sur ghost_<i>.png par défaut.
        for i in range(4):
            candidates = []
            if i < len(GHOST_SPRITE_FILES):
                candidates.append(GHOST_SPRITE_FILES[i])
            candidates.append(f"ghost_{i}.png")

            for filename in candidates:
                path = os.path.join(SPRITES_DIR, filename)
                if os.path.exists(path):
                    frames = self._load_sheet(path, cols=4, rows=2)
                    if frames:
                        self.ghost_frames[i] = frames
                        print(f"[sprites] {filename} chargé ({len(frames)} frames)")
                    break
            else:
                print(f"[sprites] ghost {i} : aucun fichier trouvé "
                      f"(cherché: {', '.join(candidates)})")

        # Fantômes effrayés
        self.ghost_scared       = self._load_strip(
            os.path.join(SPRITES_DIR, "ghost_scared.png"), 2) or []
        self.ghost_scared_white = self._load_strip(
            os.path.join(SPRITES_DIR, "ghost_scared_white.png"), 2) or []

        # Yeux (retour maison)
        for d in ("LEFT", "RIGHT", "UP", "DOWN"):
            path   = os.path.join(SPRITES_DIR, f"ghost_eyes_{d}.png")
            frames = self._load_strip(path, 1)
            if frames:
                self.ghost_eyes[d] = frames

        # Pac-Man
        for d in ("RIGHT", "LEFT", "UP", "DOWN"):
            path   = os.path.join(SPRITES_DIR, f"pacman_{d}.png")
            frames = self._load_strip(path, 3)
            if frames:
                self.pacman_frames[d] = frames

        # Animation de mort Pac-Man
        path = os.path.join(SPRITES_DIR, "pacman_death.png")
        self.death_frames = self._load_strip(path, 11) or []

    def _load_strip(self, path, count):
        """Charge un strip horizontal de `count` frames 32×32."""
        if not os.path.exists(path):
            return None
        try:
            sheet = pygame.image.load(path).convert_alpha()
            frames = []
            for i in range(count):
                frame = sheet.subsurface(
                    pygame.Rect(i * TILE_SIZE, 0, TILE_SIZE, TILE_SIZE))
                frames.append(frame)
            return frames
        except pygame.error as e:
            print(f"[sprites] Erreur chargement {path}: {e}")
            return None

    def _load_sheet(self, path, cols, rows=1):
        """
        Charge un spritesheet en grille `cols × rows`.
        La taille de chaque frame est auto-détectée (image_w/cols, image_h/rows)
        et chaque frame est mise à l'échelle à TILE_SIZE × TILE_SIZE.
        - Si le PNG a déjà un canal alpha, il est conservé.
        - Sinon (fond blanc plein), le blanc est rendu transparent automatiquement.
        Frames lues ligne par ligne (haut→bas, gauche→droite).
        """
        if not os.path.exists(path):
            return None
        try:
            # convert_alpha() préserve la transparence si présente dans le PNG
            sheet = pygame.image.load(path).convert_alpha()

            # Détecte un fond blanc opaque (pixel coin) et le rend transparent
            try:
                corner = sheet.get_at((0, 0))
                if corner[0] > 240 and corner[1] > 240 and corner[2] > 240 and corner[3] > 200:
                    import numpy as np
                    px    = pygame.surfarray.pixels3d(sheet)
                    alpha = pygame.surfarray.pixels_alpha(sheet)
                    white = (px[:, :, 0] > 240) & (px[:, :, 1] > 240) & (px[:, :, 2] > 240)
                    alpha[white] = 0
                    del px, alpha     # libère le verrou sur la surface
                    print(f"[sprites] {os.path.basename(path)} : fond blanc rendu transparent")
            except Exception as e:
                print(f"[sprites] détection fond blanc échouée pour {path}: {e}")

            sw, sh = sheet.get_size()
            if sw % cols != 0 or sh % rows != 0:
                print(f"[sprites] {os.path.basename(path)} : dimensions {sw}x{sh} "
                      f"non divisibles par {cols}x{rows} (frames possiblement décalées)")
            fw = sw // cols
            fh = sh // rows

            frames = []
            for r in range(rows):
                for c in range(cols):
                    rect  = pygame.Rect(c * fw, r * fh, fw, fh)
                    frame = sheet.subsurface(rect).copy()
                    if (fw, fh) != (TILE_SIZE, TILE_SIZE):
                        frame = pygame.transform.smoothscale(frame, (TILE_SIZE, TILE_SIZE))
                    frames.append(frame)
            return frames
        except pygame.error as e:
            print(f"[sprites] Erreur chargement {path}: {e}")
            return None


# ─── Outil de génération de pixel art placeholder ─────────────────────────────

def generate_placeholder_ghost(color, size=32):
    """
    Génère un sprite fantôme placeholder coloré pour tester
    avant d'avoir tes pixel arts de profs.
    """
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))

    cx, cy, r = size // 2, size // 2 - 2, size // 2 - 3

    # Corps
    pygame.draw.circle(surf, color, (cx, cy), r)
    pygame.draw.rect(surf, color, (3, cy, size - 6, r + 3))

    # Bas dentelé
    for i in range(4):
        tx = 3 + i * ((size - 6) // 4)
        pygame.draw.rect(surf, (0, 0, 0, 0), (tx + 3, size - 5, 3, 5))

    # Yeux
    pygame.draw.circle(surf, WHITE, (cx - 6, cy - 2), 4)
    pygame.draw.circle(surf, WHITE, (cx + 6, cy - 2), 4)
    pygame.draw.circle(surf, (30, 30, 200), (cx - 5, cy - 2), 2)
    pygame.draw.circle(surf, (30, 30, 200), (cx + 7, cy - 2), 2)

    return surf


def save_placeholders():
    """
    Sauvegarde des sprites placeholder dans assets/sprites/.
    Appelle cette fonction une fois pour créer les fichiers de test.
    """
    pygame.display.init()
    os.makedirs(SPRITES_DIR, exist_ok=True)

    colors = [RED, PINK, CYAN, ORANGE]
    for i, color in enumerate(colors):
        # 2 frames légèrement différentes (animation flottement)
        strip = pygame.Surface((TILE_SIZE * 2, TILE_SIZE), pygame.SRCALPHA)
        f1 = generate_placeholder_ghost(color)
        f2 = generate_placeholder_ghost(color)
        # Frame 2 : légèrement décalée vers le bas
        pygame.draw.rect(f2, (0, 0, 0, 0), (0, 0, TILE_SIZE, 2))
        strip.blit(f1, (0, 0))
        strip.blit(f2, (TILE_SIZE, 0))
        pygame.image.save(strip, os.path.join(SPRITES_DIR, f"ghost_{i}.png"))
        print(f"[sprites] ghost_{i}.png généré")

    # Ghost scared
    scared_strip = pygame.Surface((TILE_SIZE * 2, TILE_SIZE), pygame.SRCALPHA)
    for i in range(2):
        s = generate_placeholder_ghost(SCARED_COLOR)
        scared_strip.blit(s, (i * TILE_SIZE, 0))
    pygame.image.save(scared_strip, os.path.join(SPRITES_DIR, "ghost_scared.png"))

    print("[sprites] Placeholders générés dans", SPRITES_DIR)
    print("[sprites] Remplace-les par tes pixel arts de profs !")