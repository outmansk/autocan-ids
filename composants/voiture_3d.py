"""Animation 3D de l'écran d'accueil : une voiture, son bus CAN et une attaque repérée.

Le dessin est fait en Canvas 2D dans `voiture_3d.js`, sans bibliothèque externe, pour que
l'animation marche aussi sans connexion internet (soutenance). Les couleurs suivent le thème de
l'app (clair ou sombre). Si l'ordinateur demande moins d'animations, l'image reste fixe.
C'est une illustration : l'outil analyse des enregistrements, hors ligne.
"""
from pathlib import Path

import streamlit as st

_JS = Path(__file__).with_name("voiture_3d.js").read_text(encoding="utf-8")

_HTML = """
<div class="v3d">
  <canvas role="img"
          aria-label="Voiture en 3D : des messages circulent sur le bus CAN, un faux message entre par la prise OBD-II et AutoCAN IDS le repère."></canvas>
</div>
"""

_CSS = """
.v3d { position: relative; width: 100%; height: 420px; overflow: hidden; }
.v3d canvas { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
"""

# Déclaré une seule fois, à l'import du module.
_VOITURE_3D = st.components.v2.component("autocan_voiture_3d", html=_HTML, css=_CSS, js=_JS)


def voiture_3d(hauteur: int = 420, *, key: str = "voiture_3d"):
    """Affiche la voiture 3D animée (illustration de l'écran d'accueil)."""
    return _VOITURE_3D(key=key, data={"height": int(hauteur)}, height=int(hauteur))
