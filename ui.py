# ui.py — Interface graphique (HUD, menus, écrans)

import pygame
import os
import math
from config import *


class UI:

    def __init__(self, screen):
        self.screen = screen
        self._load_fonts()
        self._load_images()
        self.floating_texts = []
        # Cache de textes pré-rendus pour éviter font.render() à chaque frame.
        # Clé : (texte, id(font), couleur) → Surface
        self._text_cache = {}

    def _load_images(self):
        """Charge le logo HE2B pour le menu (optionnel)."""
        self.menu_logo = None
        logo_path = os.path.join(SPRITES_DIR, "logo_he2b.png")
        if not os.path.exists(logo_path):
            print("[ui] logo_he2b.png absent — menu en mode texte seul")
            return
        try:
            img = pygame.image.load(logo_path).convert()
            # Rend le fond blanc transparent (nécessite un PNG avec un blanc pur
            # ou quasi-pur en arrière-plan ; sinon on garde tel quel).
            img.set_colorkey((255, 255, 255))
            img = img.convert_alpha()

            # Mise à l'échelle : largeur ≈ 85% de l'écran, hauteur proportionnelle
            target_w = int(SCREEN_W * 0.85)
            ratio    = target_w / img.get_width()
            target_h = int(img.get_height() * ratio)
            self.menu_logo = pygame.transform.smoothscale(img, (target_w, target_h))
            print(f"[ui] logo HE2B chargé ({target_w}x{target_h})")
        except pygame.error as e:
            print(f"[ui] Erreur chargement logo : {e}")

    def _load_fonts(self):
        font_path = os.path.join(FONTS_DIR, "pixel.ttf")
        try:
            if os.path.exists(font_path):
                self.font_large  = pygame.font.Font(font_path, 32)
                self.font_medium = pygame.font.Font(font_path, 20)
                self.font_small  = pygame.font.Font(font_path, 14)
            else:
                raise FileNotFoundError
        except (FileNotFoundError, pygame.error):
            self.font_large  = pygame.font.SysFont("monospace", 32, bold=True)
            self.font_medium = pygame.font.SysFont("monospace", 20, bold=True)
            self.font_small  = pygame.font.SysFont("monospace", 14)

    # ── HUD ───────────────────────────────────────────────────────────────

    def draw_hud(self, score, high_score, lives, level, pacman=None, credits=0):
        y_hud = SCREEN_H - 80
        pygame.draw.rect(self.screen, (10, 10, 30), (0, y_hud, SCREEN_W, 80))
        pygame.draw.line(self.screen, BLUE_WALL, (0, y_hud), (SCREEN_W, y_hud), 2)

        # Compteur ECTS (pac-gommes mangées) bas-gauche du HUD
        pct = credits / CREDITS_TARGET if CREDITS_TARGET else 0
        color = GREEN_UI if pct >= 0.8 else (CYAN if pct >= 0.5 else WHITE)
        self._text(f"ECTS {credits:02d}/{CREDITS_TARGET}",
                   self.font_small, color, 10, y_hud + 60)

        # Score / meilleur / niveau
        self._text(f"SCORE  {score:06d}", self.font_medium, YELLOW, 10, y_hud + 8)
        self._text(f"BEST  {high_score:06d}", self.font_medium, WHITE,
                   SCREEN_W // 2, y_hud + 8, center=True)
        self._text(f"NIV {level}", self.font_medium, GREEN_UI, SCREEN_W - 90, y_hud + 8)

        # Vies
        for i in range(lives):
            cx = 20 + i * 30
            cy = y_hud + 50
            pygame.draw.circle(self.screen, YELLOW, (cx, cy), 10)
            pygame.draw.polygon(self.screen, BLACK, [
                (cx, cy), (cx + 12, cy - 5), (cx + 12, cy + 5)])

        # Titre
        self._text("PAC-ÉCOLE  HE2B", self.font_small, GRAY,
                   SCREEN_W // 2, 6, center=True)

        # ── Indicateur Boost ─────────────────────────────────────────────
        if pacman:
            bx = SCREEN_W - 95
            by = y_hud + 30
            ticks = pygame.time.get_ticks()

            if pacman.boost_active:
                # Boost actif — clignote en orange
                if (ticks // 150) % 2 == 0:
                    self._text("BOOST!", self.font_medium, ORANGE, bx, by)
                else:
                    self._text("BOOST!", self.font_medium, YELLOW, bx, by)

            elif pacman.boost_ready:
                # Disponible — clignote en vert
                if (ticks // 400) % 2 == 0:
                    self._text("BOOST OK", self.font_small, GREEN_UI, bx, by + 4)
                else:
                    self._text("BOOST OK", self.font_small, WHITE, bx, by + 4)
                self._text("[ X ]", self.font_small, CYAN, bx + 10, by + 20)

            else:
                # Recharge en cours — barre de progression
                pct    = pacman.dots_since_boost / PACMAN_BOOST_DOTS
                bar_w  = 80
                filled = int(bar_w * pct)
                # Fond gris
                pygame.draw.rect(self.screen, (60, 60, 60),
                                 (bx, by + 6, bar_w, 10), border_radius=4)
                # Remplissage cyan
                if filled > 0:
                    pygame.draw.rect(self.screen, CYAN,
                                     (bx, by + 6, filled, 10), border_radius=4)
                # Contour
                pygame.draw.rect(self.screen, GRAY,
                                 (bx, by + 6, bar_w, 10), 1, border_radius=4)
                # Texte compteur
                self._text(
                    f"BOOST {pacman.dots_since_boost}/{PACMAN_BOOST_DOTS}",
                    self.font_small, GRAY, bx, by + 20)

    # ── Menu ──────────────────────────────────────────────────────────────

    def draw_menu(self, ticks, high_score, credits=0):
        self.screen.fill(BLACK)

        # Logo HE2B en bannière (remplace le titre texte si dispo)
        if self.menu_logo:
            lx = (SCREEN_W - self.menu_logo.get_width()) // 2
            ly = 30
            self.screen.blit(self.menu_logo, (lx, ly))
            self._text("PAC-ÉCOLE", self.font_large, YELLOW,
                       SCREEN_W // 2,
                       ly + self.menu_logo.get_height() + 10, center=True)
        else:
            self._text("PAC-ÉCOLE", self.font_large, YELLOW,
                       SCREEN_W // 2, 120, center=True)
            self._text("HE2B EDITION", self.font_medium, WHITE,
                       SCREEN_W // 2, 164, center=True)

        if (ticks // 500) % 2 == 0:
            self._text("APPUIE SUR START", self.font_medium, YELLOW,
                       SCREEN_W // 2, 260, center=True)
        self._text(f"OBJECTIF : {CREDITS_TARGET} CRÉDITS ECTS",
                   self.font_small, GREEN_UI,
                   SCREEN_W // 2, 290, center=True)
        self._text(f"MEILLEUR SCORE : {high_score:06d}", self.font_small, CYAN,
                   SCREEN_W // 2, 315, center=True)
        self._text("LES FANTÔMES :", self.font_small, WHITE,
                   SCREEN_W // 2, 375, center=True)
        for i, (name, color) in enumerate(zip(PROF_NAMES, GHOST_COLORS)):
            y = 400 + i * 22
            pygame.draw.circle(self.screen, color, (SCREEN_W // 2 - 80, y + 8), 8)
            self._text(name, self.font_small, WHITE, SCREEN_W // 2 - 65, y)
        self._text("flèches=déplacer  X=boost  Z=pause  ESC=quitter",
                   self.font_small, GRAY, SCREEN_W // 2, SCREEN_H - 30, center=True)

    # ── Game Over ─────────────────────────────────────────────────────────

    def draw_game_over(self, score, high_score, ticks, credits=0):
        self.screen.fill(BLACK)
        box_w, box_h = 400, 260
        box_x = (SCREEN_W - box_w) // 2
        box_y = (SCREEN_H - box_h) // 2 - 20
        pygame.draw.rect(self.screen, (20, 0, 0),
                         (box_x, box_y, box_w, box_h), border_radius=12)
        pygame.draw.rect(self.screen, RED,
                         (box_x, box_y, box_w, box_h), 3, border_radius=12)

        if (ticks // 400) % 2 == 0:
            self._text("GAME OVER", self.font_large, RED,
                       SCREEN_W // 2, box_y + 30, center=True)
        else:
            self._text("GAME OVER", self.font_large, (180, 0, 0),
                       SCREEN_W // 2, box_y + 30, center=True)

        self._text("Vous avez raté votre année", self.font_small, WHITE,
                   SCREEN_W // 2, box_y + 65, center=True)

        pygame.draw.line(self.screen, RED,
                         (box_x + 20, box_y + 85), (box_x + box_w - 20, box_y + 85), 1)

        self._text("SCORE FINAL", self.font_small, GRAY,
                   SCREEN_W // 2, box_y + 95, center=True)
        self._text(f"{score:06d}", self.font_large, YELLOW,
                   SCREEN_W // 2, box_y + 115, center=True)

        if score >= high_score and score > 0:
            if (ticks // 300) % 2 == 0:
                self._text("★ NOUVEAU RECORD ! ★", self.font_medium, GREEN_UI,
                           SCREEN_W // 2, box_y + 170, center=True)
        else:
            self._text(f"RECORD : {high_score:06d}", self.font_small, GRAY,
                       SCREEN_W // 2, box_y + 170, center=True)

        # Compteur ECTS au moment de la mort
        self._text(f"ECTS validés : {credits}/{CREDITS_TARGET}",
                   self.font_small, CYAN,
                   SCREEN_W // 2, box_y + 195, center=True)

        if (ticks // 600) % 2 == 0:
            self._text("START = rejouer     ESC = menu",
                       self.font_small, WHITE,
                       SCREEN_W // 2, box_y + 220, center=True)

    # ── Année réussie (60 ECTS) ───────────────────────────────────────────

    def draw_year_done(self, score, ticks):
        """Écran de victoire quand le joueur a mangé 60 pac-gommes."""
        # Fond confettis-like (cercles colorés clignotants)
        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((0, 30, 0, 180))
        self.screen.blit(overlay, (0, 0))

        # Cadre vert
        box_w, box_h = 540, 280
        box_x = (SCREEN_W - box_w) // 2
        box_y = (SCREEN_H - box_h) // 2 - 20
        pygame.draw.rect(self.screen, (10, 50, 10),
                         (box_x, box_y, box_w, box_h), border_radius=12)
        pygame.draw.rect(self.screen, GREEN_UI,
                         (box_x, box_y, box_w, box_h), 3, border_radius=12)

        # Titre clignotant
        if (ticks // 400) % 2 == 0:
            self._text("BRAVO !", self.font_large, YELLOW,
                       SCREEN_W // 2, box_y + 25, center=True)
        else:
            self._text("BRAVO !", self.font_large, GREEN_UI,
                       SCREEN_W // 2, box_y + 25, center=True)

        pygame.draw.line(self.screen, GREEN_UI,
                         (box_x + 20, box_y + 75),
                         (box_x + box_w - 20, box_y + 75), 1)

        self._text("VOUS AVEZ RÉUSSI", self.font_medium, WHITE,
                   SCREEN_W // 2, box_y + 90, center=True)
        self._text("VOTRE ANNÉE !", self.font_medium, WHITE,
                   SCREEN_W // 2, box_y + 120, center=True)

        self._text(f"{CREDITS_TARGET} CRÉDITS ECTS VALIDÉS",
                   self.font_small, GREEN_UI,
                   SCREEN_W // 2, box_y + 160, center=True)

        self._text(f"SCORE FINAL : {score:06d}", self.font_small, YELLOW,
                   SCREEN_W // 2, box_y + 190, center=True)

        if (ticks // 600) % 2 == 0:
            self._text("START = nouvelle année     ESC = menu",
                       self.font_small, WHITE,
                       SCREEN_W // 2, box_y + 235, center=True)

    # ── Fin de niveau ─────────────────────────────────────────────────────

    def draw_win(self, level, ticks):
        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        self.screen.blit(overlay, (0, 0))
        self._text(f"NIVEAU {level} TERMINÉ !", self.font_large, GREEN_UI,
                   SCREEN_W // 2, SCREEN_H // 2 - 60, center=True)
        if (ticks // 500) % 2 == 0:
            self._text("PRÉPARE-TOI...", self.font_medium, YELLOW,
                       SCREEN_W // 2, SCREEN_H // 2 + 20, center=True)

    # ── Pause ─────────────────────────────────────────────────────────────

    def draw_pause(self):
        overlay = pygame.Surface((SCREEN_W, SCREEN_H - 80), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        self.screen.blit(overlay, (0, 0))
        self._text("PAUSE", self.font_large, WHITE,
                   SCREEN_W // 2, (SCREEN_H - 80) // 2 - 20, center=True)
        self._text("Z ou ENTRÉE pour continuer", self.font_small, GRAY,
                   SCREEN_W // 2, (SCREEN_H - 80) // 2 + 30, center=True)

    # ── Prêt ──────────────────────────────────────────────────────────────

    def draw_ready(self, ticks):
        if (ticks // 400) % 2 == 0:
            self._text("PRÊT !", self.font_medium, YELLOW,
                       SCREEN_W // 2, SCREEN_H // 2 - 40, center=True)

    # ── Textes flottants ──────────────────────────────────────────────────

    def add_floating_text(self, text, x, y, color=WHITE):
        self.floating_texts.append([str(text), x, y, 60, color])

    def update_floating_texts(self):
        for ft in self.floating_texts:
            ft[2] -= 1
            ft[3] -= 1
        self.floating_texts = [ft for ft in self.floating_texts if ft[3] > 0]

    def draw_floating_texts(self):
        # On rend chaque texte une seule fois (depuis le cache), puis on ne
        # modifie que l'alpha → bien moins de travail que font.render() à chaque frame.
        for text, x, y, timer, color in self.floating_texts:
            key = (text, id(self.font_small), color)
            surf = self._text_cache.get(key)
            if surf is None:
                surf = self.font_small.render(text, True, color).convert_alpha()
                self._text_cache[key] = surf
            surf.set_alpha(min(255, timer * 5))
            self.screen.blit(surf, (x - surf.get_width() // 2, y))

    # ── Utilitaire ────────────────────────────────────────────────────────

    def _text(self, text, font, color, x, y, center=False):
        # Cache hit ? on évite l'appel coûteux à font.render()
        key  = (text, id(font), color)
        surf = self._text_cache.get(key)
        if surf is None:
            surf = font.render(text, True, color)
            self._text_cache[key] = surf
            # Garde-fou contre une croissance illimitée (scores qui défilent…)
            if len(self._text_cache) > 256:
                # Purge agressive : on vide tout, ça se reconstruit en quelques frames
                self._text_cache.clear()
                self._text_cache[key] = surf
        if center:
            self.screen.blit(surf, (x - surf.get_width() // 2, y))
        else:
            self.screen.blit(surf, (x, y))