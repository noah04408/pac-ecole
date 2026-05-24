#!/usr/bin/env python3
# main.py — PAC-ÉCOLE : HE2B Edition

import sys
import os
import pygame
from config  import *
from maze    import Maze
from pacman  import PacMan
from ghost   import Ghost
from sprites import SpriteSheet
from sounds  import SoundManager
from ui      import UI
from joystick_input import JoystickInput

if ON_RASPBERRY:
    from gpio_input import GPIOInput
else:
    GPIOInput = None


class Game:

    def __init__(self):
        pygame.init()
        # Flags d'affichage : double buffer toujours, plein écran selon plateforme,
        # SCALED sur Pi pour bénéficier de l'upscale matériel SDL2.
        flags = pygame.DOUBLEBUF
        if FULLSCREEN or ON_RASPBERRY:
            flags |= pygame.FULLSCREEN
        if ON_RASPBERRY:
            flags |= pygame.SCALED
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H), flags)
        pygame.display.set_caption(TITLE)
        pygame.mouse.set_visible(False)
        self.clock = pygame.time.Clock()

        os.makedirs(SPRITES_DIR, exist_ok=True)
        os.makedirs(SOUNDS_DIR,  exist_ok=True)
        os.makedirs(FONTS_DIR,   exist_ok=True)

        self.sprite_sheet = SpriteSheet()
        self.sound        = SoundManager()
        self.ui           = UI(self.screen)
        self.gpio         = GPIOInput() if GPIOInput else None
        self.joystick     = JoystickInput()

        self.maze   = Maze()
        self.pacman = PacMan(self.maze, self.sprite_sheet)
        self.ghosts = [Ghost(i, self.maze, self.sprite_sheet) for i in range(4)]
        self.ghosts[2].blinky = self.ghosts[0]

        self.state      = STATE_MENU
        self.score      = 0
        self.high_score = self._load_high_score()
        self.credits    = 0      # ECTS gagnés dans la partie en cours (0 → 60)
        self.lives      = LIVES_START
        self.level      = 1
        self.ai_mode    = GHOST_SCATTER
        self.ai_timer   = 0
        self.ai_cycle   = 0

        self.energizer_active = False
        self.energizer_timer  = 0
        self.ghost_combo      = 0
        self.state_timer      = 0
        self.ready_timer      = 180
        self.fruit_active     = False
        self.fruit_timer      = 0

    # ── Boucle ────────────────────────────────────────────────────────────

    def run(self):
        while True:
            self.clock.tick(FPS)
            ticks = pygame.time.get_ticks()
            if self.gpio:
                self.gpio.inject_events()
            if self.joystick:
                self.joystick.inject_events()
            self._handle_events()
            self._update(ticks)
            self._draw(ticks)

    # ── Événements ────────────────────────────────────────────────────────

    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._quit()

            elif event.type == pygame.KEYDOWN:
                key = event.key

                # ESC — quitter ou retour menu
                if key == pygame.K_ESCAPE:
                    if self.state == STATE_MENU:
                        self._quit()
                    else:
                        self._go_menu()

                elif self.state == STATE_MENU:
                    if key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_s):
                        self._start_game()

                elif self.state == STATE_PLAYING:
                    # Joystick
                    if key == pygame.K_UP:
                        self.pacman.set_direction("UP")
                    elif key == pygame.K_DOWN:
                        self.pacman.set_direction("DOWN")
                    elif key == pygame.K_LEFT:
                        self.pacman.set_direction("LEFT")
                    elif key == pygame.K_RIGHT:
                        self.pacman.set_direction("RIGHT")
                    # Bouton A → Pause
                    elif key in (pygame.K_z, pygame.K_p):
                        self.state = STATE_PAUSED
                    # Bouton B → Boost
                    elif key == pygame.K_x:
                        self.pacman.activate_boost()

                elif self.state == STATE_PAUSED:
                    # Bouton A ou P ou Entrée → reprendre
                    if key in (pygame.K_z, pygame.K_p, pygame.K_RETURN):
                        self.state = STATE_PLAYING

                elif self.state == STATE_GAME_OVER:
                    if key == pygame.K_RETURN:
                        self._start_game()
                    elif key == pygame.K_ESCAPE:
                        self._go_menu()

                elif self.state == STATE_YEAR_DONE:
                    if key == pygame.K_RETURN:
                        self._start_game()
                    elif key == pygame.K_ESCAPE:
                        self._go_menu()

    # ── Update ────────────────────────────────────────────────────────────

    def _update(self, ticks):
        self.state_timer += 1

        if self.state in (STATE_MENU, STATE_PAUSED):
            return

        if self.state == STATE_GAME_OVER:
            return

        if self.state == STATE_YEAR_DONE:
            return

        if self.state == STATE_DEAD:
            self.pacman.update()
            if self.pacman.dead:
                self.lives -= 1
                if self.lives <= 0:
                    self._save_high_score()
                    self.state       = STATE_GAME_OVER
                    self.state_timer = 0
                else:
                    self._respawn()
            return

        if self.state == STATE_LEVEL_END:
            if self.state_timer > 120:
                self.level += 1
                self._new_level()
            return

        if self.state == STATE_PLAYING:

            if self.ready_timer > 0:
                self.ready_timer -= 1
                return

            self._update_ai_mode()
            self.pacman.update()

            # Manger une case
            col, row    = self.pacman.col, self.pacman.row
            score, tile = self.maze.eat_tile(col, row)
            if score > 0:
                self.score += score
                if tile == ENERGIZER:
                    self._activate_energizer()
                elif tile == DOT:
                    self.sound.play("chomp")
                    self.pacman.on_dot_eaten()   # ← recharge le boost
                    # +1 ECTS par pac-gomme. Année réussie à CREDITS_TARGET.
                    self.credits += 1
                    if self.credits >= CREDITS_TARGET:
                        self._year_done()
                        return
                self.ui.add_floating_text(
                    f"+{score}", int(self.pacman.x), int(self.pacman.y), YELLOW)

            self._update_fruit()

            for ghost in self.ghosts:
                ghost.update(self.pacman, self.ai_mode)
                if ghost.collides_with_pacman(self.pacman):
                    if ghost.is_scared():
                        self._eat_ghost(ghost)
                    elif ghost.mode != GHOST_EATEN:
                        self._kill_pacman()
                        return

            if self.energizer_active:
                self.energizer_timer -= 1
                if self.energizer_timer <= 0:
                    self.energizer_active = False
                    self.ghost_combo      = 0
                    for g in self.ghosts:
                        if g.is_scared():
                            g.mode  = g.prev_mode
                            g.speed = GHOST_SPEED

            if self.maze.is_level_complete():
                self.state       = STATE_LEVEL_END
                self.state_timer = 0
                self.sound.stop_music()

            if not self.energizer_active:
                self.sound.play_siren(fast=self.maze.count_dots() < 30)

            self.ui.update_floating_texts()

    def _update_ai_mode(self):
        self.ai_timer += 1
        cycle_idx = min(self.level - 1, len(AI_SCATTER_CHASE) - 1)
        timings   = AI_SCATTER_CHASE[cycle_idx]
        if self.ai_cycle < len(timings):
            duration = timings[self.ai_cycle]
            if duration == -1:
                self.ai_mode = GHOST_CHASE
                return
            if self.ai_timer >= duration:
                self.ai_timer  = 0
                self.ai_cycle += 1
                self.ai_mode   = GHOST_CHASE if self.ai_mode == GHOST_SCATTER \
                                 else GHOST_SCATTER

    def _update_fruit(self):
        dots_eaten = self.maze.total_dots - self.maze.count_dots()
        if dots_eaten in (70, 170) and not self.fruit_active:
            self.fruit_active = True
            self.fruit_timer  = 600
        if self.fruit_active:
            self.fruit_timer -= 1
            if self.fruit_timer <= 0:
                self.fruit_active = False
            fruit_col, fruit_row = 10, 17
            if abs(self.pacman.col - fruit_col) + abs(self.pacman.row - fruit_row) == 0:
                self.score       += FRUIT_SCORE
                self.fruit_active = False
                self.sound.play("fruit")
                self.ui.add_floating_text(
                    f"+{FRUIT_SCORE}",
                    fruit_col * TILE_SIZE, fruit_row * TILE_SIZE, ORANGE)

    # ── Actions ───────────────────────────────────────────────────────────

    def _activate_energizer(self):
        self.energizer_active = True
        self.energizer_timer  = ENERGIZER_DURATION
        self.ghost_combo      = 0
        for g in self.ghosts:
            g.scare()
        self.sound.play_scared_music()

    def _eat_ghost(self, ghost):
        self.ghost_combo += 1
        pts = GHOST_EATEN_SCORE * (2 ** (self.ghost_combo - 1))
        self.score += pts
        self.ui.add_floating_text(f"+{pts}", int(ghost.x), int(ghost.y), CYAN)
        ghost.eat()
        self.sound.play("eat_ghost")

    def _kill_pacman(self):
        self.pacman.die()
        self.state       = STATE_DEAD
        self.state_timer = 0
        self.sound.stop_music()
        self.sound.play("death")

    def _respawn(self):
        self.pacman.reset()
        for g in self.ghosts:
            g.reset()
        self.energizer_active = False
        self.state       = STATE_PLAYING
        self.state_timer = 0
        self.ready_timer = 120

    def _new_level(self):
        self.maze.reset()
        self.pacman.reset()
        for g in self.ghosts:
            g.reset()
        self.energizer_active = False
        self.ai_mode   = GHOST_SCATTER
        self.ai_timer  = 0
        self.ai_cycle  = 0
        self.state       = STATE_PLAYING
        self.state_timer = 0
        self.ready_timer = 180

    def _start_game(self):
        self.sound.play("credit")    # ambiance "inscription"
        self.score   = 0
        self.credits = 0             # ECTS de l'année remis à zéro
        self.lives   = LIVES_START
        self.level   = 1
        self.maze.reset()
        self.pacman.reset()
        for g in self.ghosts:
            g.reset()
        self.energizer_active = False
        self.ai_mode   = GHOST_SCATTER
        self.ai_timer  = 0
        self.ai_cycle  = 0
        self.state       = STATE_PLAYING
        self.state_timer = 0
        self.ready_timer = 180
        self.sound.play_intro()

    def _go_menu(self):
        self.state       = STATE_MENU
        self.state_timer = 0
        self.sound.stop_music()

    # ── Dessin ────────────────────────────────────────────────────────────

    def _draw(self, ticks):
        self.screen.fill(BLACK)

        if self.state == STATE_MENU:
            self.ui.draw_menu(ticks, self.high_score, self.credits)
            pygame.display.flip()
            return

        self.maze.draw(self.screen)

        if self.fruit_active:
            fx = 10 * TILE_SIZE + TILE_SIZE // 2
            fy = 17 * TILE_SIZE + TILE_SIZE // 2
            pygame.draw.circle(self.screen, ORANGE, (fx, fy), 10)
            pygame.draw.circle(self.screen, (200, 100, 0), (fx, fy), 6)

        self.pacman.draw(self.screen)

        for ghost in self.ghosts:
            ghost.draw(self.screen)

        self.ui.draw_floating_texts()
        self.ui.draw_hud(self.score, self.high_score, self.lives, self.level,
                         self.pacman, self.credits)

        if self.state == STATE_PAUSED:
            self.ui.draw_pause()
        elif self.state == STATE_GAME_OVER:
            self.ui.draw_game_over(self.score, self.high_score, ticks, self.credits)
        elif self.state == STATE_YEAR_DONE:
            self.ui.draw_year_done(self.score, ticks)
        elif self.state in (STATE_WIN, STATE_LEVEL_END):
            self.ui.draw_win(self.level, ticks)
        elif self.state == STATE_PLAYING and self.ready_timer > 60:
            self.ui.draw_ready(ticks)

        pygame.display.flip()

    # ── Scores ────────────────────────────────────────────────────────────

    def _load_high_score(self):
        path = os.path.join(BASE_DIR, "highscore.txt")
        try:
            with open(path) as f:
                return int(f.read().strip())
        except Exception:
            return 0

    def _save_high_score(self):
        if self.score > self.high_score:
            self.high_score = self.score
        path = os.path.join(BASE_DIR, "highscore.txt")
        try:
            with open(path, "w") as f:
                f.write(str(self.high_score))
        except Exception:
            pass

    # ── Année réussie ─────────────────────────────────────────────────────

    def _year_done(self):
        """Déclenche l'écran de victoire quand le joueur a atteint 60 ECTS."""
        self.state       = STATE_YEAR_DONE
        self.state_timer = 0
        self.sound.stop_music()
        # Le son extra_life sert d'effet de victoire si disponible
        self.sound.play("extra_life")
        self._save_high_score()

    def _quit(self):
        self._save_high_score()
        if self.gpio:
            self.gpio.cleanup()
        if self.joystick:
            self.joystick.cleanup()
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    game = Game()
    game.run()