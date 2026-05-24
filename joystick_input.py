# joystick_input.py — Lecture d'une manette / encodeur USB d'arcade
#
# Compatible avec un encodeur "Zero Delay" reconnu comme
# "Generic USB Joystick" par Windows et Linux (Raspberry Pi).
# Fonctionne identiquement sur PC et sur Pi : il suffit que le périphérique
# apparaisse dans pygame.joystick.
#
# Le module poll l'état des axes et boutons une fois par frame et publie
# des événements pygame.KEYDOWN / KEYUP équivalents — le reste du jeu n'a
# pas à savoir que les entrées viennent d'un joystick.
#
# ── Mapping ──────────────────────────────────────────────────────────────
#   Stick (axes X/Y ou hat)  → flèches directionnelles
#   Bouton 1  (Windows n°1)  → K_x       (Boost)
#   Bouton 2  (Windows n°2)  → K_z       (Pause)
#   Bouton 9  (Windows n°9)  → K_RETURN  (Start / reprendre)
#   Bouton 10 (Windows n°10) → K_ESCAPE  (Reset / retour menu)
# ─────────────────────────────────────────────────────────────────────────

import pygame

# Indices pygame des boutons (= numéro affiché par Windows − 1)
BTN_BOOST = 0   # bouton 1
BTN_PAUSE = 1   # bouton 2
BTN_START = 8   # bouton 9
BTN_RESET = 9   # bouton 10

# Seuil pour considérer un axe analogique comme "poussé"
AXIS_THRESHOLD = 0.5


class JoystickInput:
    """Lit le premier joystick connecté et injecte des événements clavier."""

    DIR_KEYS = {
        "UP":    pygame.K_UP,
        "DOWN":  pygame.K_DOWN,
        "LEFT":  pygame.K_LEFT,
        "RIGHT": pygame.K_RIGHT,
    }

    BTN_KEYS = {
        BTN_BOOST: pygame.K_x,
        BTN_PAUSE: pygame.K_z,
        BTN_START: pygame.K_RETURN,
        BTN_RESET: pygame.K_ESCAPE,
    }

    def __init__(self):
        self.joystick   = None
        self.enabled    = False
        self._prev_dir  = None
        self._prev_btns = {}

        try:
            pygame.joystick.init()
            if pygame.joystick.get_count() == 0:
                print("[joystick] Aucun joystick détecté — clavier uniquement")
                return
            self.joystick = pygame.joystick.Joystick(0)
            self.joystick.init()
            self.enabled = True
            print(f"[joystick] '{self.joystick.get_name()}' connecté "
                  f"({self.joystick.get_numaxes()} axes, "
                  f"{self.joystick.get_numbuttons()} boutons, "
                  f"{self.joystick.get_numhats()} hat)")
        except pygame.error as e:
            print(f"[joystick] Erreur d'init : {e}")

    # ── Lecture de la direction du stick ────────────────────────────────

    def _read_direction(self):
        """Retourne 'UP', 'DOWN', 'LEFT', 'RIGHT' ou None."""
        # 1. Hat (D-pad numérique) prioritaire si utilisé
        if self.joystick.get_numhats() > 0:
            hx, hy = self.joystick.get_hat(0)
            if hy > 0: return "UP"
            if hy < 0: return "DOWN"
            if hx < 0: return "LEFT"
            if hx > 0: return "RIGHT"

        # 2. Sinon axes X/Y (analogique ou digital)
        try:
            x = self.joystick.get_axis(0)
            y = self.joystick.get_axis(1)
        except pygame.error:
            return None

        # Priorité à l'axe le plus poussé pour éviter les diagonales
        if abs(y) > abs(x):
            if y < -AXIS_THRESHOLD: return "UP"
            if y >  AXIS_THRESHOLD: return "DOWN"
        else:
            if x < -AXIS_THRESHOLD: return "LEFT"
            if x >  AXIS_THRESHOLD: return "RIGHT"
        return None

    # ── Injection d'événements ──────────────────────────────────────────

    def inject_events(self):
        """À appeler une fois par frame, AVANT pygame.event.get()."""
        if not self.enabled:
            return

        # Met à jour l'état interne du joystick
        pygame.event.pump()

        # ── Direction ──
        cur_dir = self._read_direction()
        if cur_dir != self._prev_dir:
            if self._prev_dir is not None:
                self._post(pygame.KEYUP,   self.DIR_KEYS[self._prev_dir])
            if cur_dir is not None:
                self._post(pygame.KEYDOWN, self.DIR_KEYS[cur_dir])
            self._prev_dir = cur_dir

        # ── Boutons ──
        for idx, key in self.BTN_KEYS.items():
            if idx >= self.joystick.get_numbuttons():
                continue
            cur  = bool(self.joystick.get_button(idx))
            prev = self._prev_btns.get(idx, False)
            if cur and not prev:
                self._post(pygame.KEYDOWN, key)
            elif prev and not cur:
                self._post(pygame.KEYUP, key)
            self._prev_btns[idx] = cur

    @staticmethod
    def _post(event_type, key):
        pygame.event.post(pygame.event.Event(
            event_type,
            {"key": key, "mod": 0, "unicode": "", "scancode": 0}
        ))

    # ── Cleanup ─────────────────────────────────────────────────────────

    def cleanup(self):
        if self.joystick:
            try:
                self.joystick.quit()
            except pygame.error:
                pass
        try:
            pygame.joystick.quit()
        except pygame.error:
            pass
