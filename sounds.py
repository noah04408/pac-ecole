# sounds.py — Gestion audio (pygame.mixer)
# Compatible avec un ampli externe branché sur la sortie audio du Raspberry Pi

import pygame
import os
from config import *


class SoundManager:
    """
    Charge et joue les effets sonores et la musique de fond.
    Si un fichier est absent, l'effet est simplement ignoré (pas de crash).

    Fichiers attendus dans assets/sounds/ (n'importe quelle extension parmi
    .ogg / .wav / .mp3 est acceptée — la première trouvée est utilisée) :
      intro       — musique d'intro / menu
      siren       — boucle pendant le jeu (fantômes normaux)
      siren_fast  — boucle accélérée (peu de dots restants)
      scared      — boucle fantômes effrayés
      chomp       — manger un dot (canal dédié)
      eat_ghost   — manger un fantôme
      death       — mort de Pac-Man
      extra_life  — vie supplémentaire
      credit      — insertion de pièce / start
      fruit       — manger un fruit
    """

    SOUND_KEYS = (
        "intro", "siren", "siren_fast", "scared",
        "chomp", "eat_ghost", "death", "extra_life", "credit", "fruit",
    )
    SUPPORTED_EXTS = (".ogg", ".wav", ".mp3")

    def __init__(self):
        self.sounds  = {}
        self.enabled = True
        self._current_music = None

        # Initialisation du mixer
        # Buffer plus large sur Pi : moins de risque d'underrun / craquements
        # (latence un peu supérieure, mais inaudible en pratique).
        buffer_size = 2048 if ON_RASPBERRY else 512
        try:
            pygame.mixer.pre_init(frequency=44100, size=-16, channels=2,
                                  buffer=buffer_size)
            pygame.mixer.init()
            # Canal dédié au chomping (évite de couper les autres sons)
            pygame.mixer.set_num_channels(8)
            self.chomp_channel  = pygame.mixer.Channel(0)
            self.ghost_channel  = pygame.mixer.Channel(1)
            self.effect_channel = pygame.mixer.Channel(2)
            self.music_channel  = pygame.mixer.Channel(3)
            self._load_all()
            print("[audio] Mixer initialisé")
        except pygame.error as e:
            print(f"[audio] Impossible d'initialiser le mixer : {e}")
            self.enabled = False

    def _load_all(self):
        for key in self.SOUND_KEYS:
            loaded = False
            for ext in self.SUPPORTED_EXTS:
                path = os.path.join(SOUNDS_DIR, key + ext)
                if os.path.exists(path):
                    try:
                        self.sounds[key] = pygame.mixer.Sound(path)
                        print(f"[audio] OK    {key + ext}")
                        loaded = True
                    except pygame.error as e:
                        print(f"[audio] ERREUR {key + ext}: {e}")
                    break
            if not loaded:
                print(f"[audio] MANQUE '{key}' (cherché: "
                      f"{', '.join(key + e for e in self.SUPPORTED_EXTS)})")

    # ── Musique de fond ────────────────────────────────────────────────────

    def play_music(self, key, loops=-1, fade_ms=300):
        """Joue une piste musicale en boucle sur le canal dédié (n'interrompt pas les SFX)."""
        if not self.enabled or self._current_music == key or key not in self.sounds:
            return
        self._current_music = key
        self.music_channel.stop()
        self.music_channel.play(self.sounds[key], loops=loops, fade_ms=fade_ms)

    def stop_music(self, fade_ms=300):
        if not self.enabled:
            return
        self._current_music = None
        self.music_channel.fadeout(fade_ms)

    # ── Effets sonores ─────────────────────────────────────────────────────

    def play(self, key):
        """Joue un effet sonore."""
        if not self.enabled or key not in self.sounds:
            return
        if key == "chomp":
            if not self.chomp_channel.get_busy():
                self.chomp_channel.play(self.sounds[key])
        elif key in ("eat_ghost", "fruit", "extra_life", "death", "credit"):
            self.effect_channel.play(self.sounds[key])
        else:
            self.sounds[key].play()

    def play_scared_music(self):
        self.play_music("scared")

    def play_siren(self, fast=False):
        # Ne pas couper l'intro tant qu'elle joue (jouée en one-shot)
        if self._current_music == "intro" and self.music_channel.get_busy():
            return
        key = "siren_fast" if fast else "siren"
        self.play_music(key)

    def play_intro(self):
        self.play_music("intro", loops=0)

    # ── Volume ─────────────────────────────────────────────────────────────

    def set_volume(self, vol):
        """vol entre 0.0 et 1.0"""
        if not self.enabled:
            return
        vol = max(0.0, min(1.0, vol))
        for sound in self.sounds.values():
            sound.set_volume(vol)

    def toggle_mute(self):
        if not self.enabled:
            return
        if pygame.mixer.get_volume() > 0:
            pygame.mixer.set_volume(0.0)
        else:
            pygame.mixer.set_volume(1.0)

    # ── Génération de sons synthétiques (placeholder) ─────────────────────

    @staticmethod
    def generate_beep_sounds():
        """
        Génère des sons synthétiques simples en attendant les vrais fichiers audio.
        Sauvegarde dans assets/sounds/.
        Nécessite numpy.
        """
        try:
            import numpy as np
            os.makedirs(SOUNDS_DIR, exist_ok=True)

            sr = 44100  # sample rate

            def make_tone(freq, duration, vol=0.4, wave="square"):
                t = np.linspace(0, duration, int(sr * duration), False)
                if wave == "square":
                    s = np.sign(np.sin(2 * np.pi * freq * t))
                else:
                    s = np.sin(2 * np.pi * freq * t)
                s = (s * vol * 32767).astype(np.int16)
                stereo = np.column_stack([s, s])
                return stereo

            def save_wav(data, path):
                import wave, struct
                with wave.open(path, 'w') as wf:
                    wf.setnchannels(2)
                    wf.setsampwidth(2)
                    wf.setframerate(sr)
                    wf.writeframes(data.tobytes())

            # Chomp — deux tons alternés courts
            c1 = make_tone(500, 0.05)
            c2 = make_tone(400, 0.05)
            save_wav(np.vstack([c1, c2]), os.path.join(SOUNDS_DIR, "chomp.wav"))

            # Eat ghost — glissando descendant
            freqs = np.linspace(800, 200, int(sr * 0.3))
            t = np.arange(int(sr * 0.3)) / sr
            phase = np.cumsum(2 * np.pi * freqs / sr)
            s = (np.sin(phase) * 0.5 * 32767).astype(np.int16)
            stereo = np.column_stack([s, s])
            save_wav(stereo, os.path.join(SOUNDS_DIR, "eat_ghost.wav"))

            # Death — descente chromatique
            death = []
            for freq in [600, 550, 500, 450, 400, 350, 300, 250]:
                death.append(make_tone(freq, 0.08))
            save_wav(np.vstack(death), os.path.join(SOUNDS_DIR, "death.wav"))

            print("[audio] Sons placeholder générés dans", SOUNDS_DIR)

        except ImportError:
            print("[audio] numpy non disponible — sons non générés")