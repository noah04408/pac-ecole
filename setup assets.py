#!/usr/bin/env python3
"""
setup_assets.py — Génère les assets placeholder pour tester le jeu
sans avoir encore créé les pixel arts des profs.

Lance ce script UNE FOIS avant de démarrer le jeu :
    python setup_assets.py
"""

import os
import pygame

# Initialise pygame (nécessaire pour créer des surfaces)
pygame.init()
pygame.display.set_mode((1, 1), pygame.NOFRAME)

from config  import *
from sprites import save_placeholders
from sounds  import SoundManager

print("=== PAC-ÉCOLE — Génération des assets ===\n")

# Crée les dossiers
for d in [SPRITES_DIR, SOUNDS_DIR, FONTS_DIR]:
    os.makedirs(d, exist_ok=True)
    print(f"[ok] Dossier créé : {d}")

# Sprites placeholder (fantômes colorés génériques)
print("\n[sprites] Génération des fantômes placeholder...")
save_placeholders()

# Sons synthétiques placeholder
print("\n[audio] Génération des sons placeholder...")
SoundManager.generate_beep_sounds()

print("\n=== Terminé ! ===")
print("Lance le jeu avec :  python main.py")
print()
print("Pour personnaliser :")
print(f"  → Remplace les .png dans {SPRITES_DIR}")
print(f"    Format : 32×32 px par frame, fond transparent")
print(f"    ghost_0.png = M. Binôme  (Rouge  / Blinky) — 2 frames côte à côte (64×32)")
print(f"    ghost_1.png = Mme Vecteur (Rose  / Pinky)  — 2 frames (64×32)")
print(f"    ghost_2.png = Dr. Récursif (Cyan / Inky)   — 2 frames (64×32)")
print(f"    ghost_3.png = Prof. Legacy (Orange / Clyde) — 2 frames (64×32)")
print()
print(f"  → Remplace les .wav/.ogg dans {SOUNDS_DIR}")

pygame.quit()