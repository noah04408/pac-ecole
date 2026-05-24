# gpio_input.py — Lecture joystick + boutons via GPIO (Raspberry Pi)
# Ce module est importé uniquement si ON_RASPBERRY est True dans config.py

# ─── Câblage suggéré ──────────────────────────────────────────────────────────
#
#  Joystick (5 broches) :
#    GPIO 17 — Haut
#    GPIO 27 — Bas
#    GPIO 22 — Gauche
#    GPIO 23 — Droite
#
#  Boutons d'action :
#    GPIO  5 — Bouton A (action 1)
#    GPIO  6 — Bouton B (action 2)
#    GPIO 13 — Bouton C (action 3)
#    GPIO 19 — Bouton D (action 4)
#
#  Boutons système :
#    GPIO 26 — START (démarrer / continuer)
#    GPIO 21 — RESET (retour au menu)
#
#  Tous câblés en INPUT avec pull-up interne.
#  Actif BAS (LOW = bouton pressé, car pull-up).
#
# ─────────────────────────────────────────────────────────────────────────────

try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except ImportError:
    GPIO_AVAILABLE = False
    print("[gpio] RPi.GPIO non disponible — mode clavier uniquement")

import pygame


# ── Numéros de broches (BCM) ──────────────────────────────────────────────────

PIN_UP    = 17
PIN_DOWN  = 27
PIN_LEFT  = 22
PIN_RIGHT = 23

PIN_BTN_A = 5
PIN_BTN_B = 6
PIN_BTN_C = 13
PIN_BTN_D = 19

PIN_START = 26
PIN_RESET = 21

ALL_PINS = [
    PIN_UP, PIN_DOWN, PIN_LEFT, PIN_RIGHT,
    PIN_BTN_A, PIN_BTN_B, PIN_BTN_C, PIN_BTN_D,
    PIN_START, PIN_RESET
]


class GPIOInput:
    """
    Lit les entrées GPIO et les traduit en événements pygame,
    ce qui permet au reste du jeu de fonctionner identiquement
    sur PC (clavier) et Raspberry Pi (boutons physiques).
    """

    def __init__(self):
        self.enabled = False
        if not GPIO_AVAILABLE:
            return
        try:
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)
            for pin in ALL_PINS:
                GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
            self.enabled = True
            self._prev_states = {pin: True for pin in ALL_PINS}  # True = relâché (pull-up)
            print("[gpio] GPIO initialisé avec succès")
        except Exception as e:
            print(f"[gpio] Erreur initialisation : {e}")

    def cleanup(self):
        if self.enabled and GPIO_AVAILABLE:
            GPIO.cleanup()

    # ── Lecture et injection d'événements pygame ──────────────────────────────

    def inject_events(self):
        """
        Lit l'état des GPIO et injecte des événements pygame KEYDOWN/KEYUP
        pour chaque changement d'état.
        Appelle cette méthode une fois par frame, AVANT pygame.event.get().
        """
        if not self.enabled:
            return

        mappings = {
            PIN_UP:    pygame.K_UP,
            PIN_DOWN:  pygame.K_DOWN,
            PIN_LEFT:  pygame.K_LEFT,
            PIN_RIGHT: pygame.K_RIGHT,
            PIN_BTN_A: pygame.K_z,      # action 1
            PIN_BTN_B: pygame.K_x,      # action 2
            PIN_BTN_C: pygame.K_c,      # action 3
            PIN_BTN_D: pygame.K_v,      # action 4
            PIN_START: pygame.K_RETURN, # start
            PIN_RESET: pygame.K_ESCAPE, # reset
        }

        for pin, key in mappings.items():
            try:
                current = GPIO.input(pin)  # True = relâché, False = pressé
            except Exception:
                continue

            prev = self._prev_states.get(pin, True)

            if prev and not current:
                # Transition relâché → pressé : KEYDOWN
                pygame.event.post(pygame.event.Event(
                    pygame.KEYDOWN,
                    {"key": key, "mod": 0, "unicode": "", "scancode": 0}
                ))

            elif not prev and current:
                # Transition pressé → relâché : KEYUP
                pygame.event.post(pygame.event.Event(
                    pygame.KEYUP,
                    {"key": key, "mod": 0, "unicode": "", "scancode": 0}
                ))

            self._prev_states[pin] = current

    # ── Lecture directe (sans événements) ────────────────────────────────────

    def is_pressed(self, pin):
        """Lecture directe d'un pin (True si le bouton est actuellement pressé)."""
        if not self.enabled:
            return False
        try:
            return not GPIO.input(pin)  # pull-up inversé
        except Exception:
            return False

    def get_joystick_direction(self):
        """Retourne la direction courante du joystick ('UP','DOWN','LEFT','RIGHT',None)."""
        if not self.enabled:
            return None
        if self.is_pressed(PIN_UP):    return "UP"
        if self.is_pressed(PIN_DOWN):  return "DOWN"
        if self.is_pressed(PIN_LEFT):  return "LEFT"
        if self.is_pressed(PIN_RIGHT): return "RIGHT"
        return None

    def is_start(self):
        return self.is_pressed(PIN_START)

    def is_reset(self):
        return self.is_pressed(PIN_RESET)