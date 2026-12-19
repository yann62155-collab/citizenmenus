# Citizen Menus

Interface royale des menus du serveur **Citizen** (Minecraft 1.21.1, NeoForge 21.1.215).

Au lancement du jeu, ce mod installe et met à jour la configuration FancyMenu du royaume dans `config/fancymenu` : menu principal, menus Minecraft, écrans de connexion et de chargement, boutique, crédits.

## Installation

- Joueurs : le `.jar` de la dernière Release dans le dossier `mods`, ou via Citizen Updater (dossier `clientmods/` du serveur).
- Obligatoire chez le joueur, depuis Modrinth : **FancyMenu** 3.11.2+ (NeoForge 1.21.1), **Konkrete** et **Melody**.
  Leur licence interdit de les redistribuer : ils ne sont pas inclus.
- Rien à installer sur le serveur.

## Mise à jour de l'interface

Les fichiers sont dans `src/main/resources/citizenmenus/config/fancymenu`.
À chaque nouvelle version du `.jar`, les joueurs reçoivent automatiquement la nouvelle interface (les anciens fichiers sont retirés).

Outils de génération (Python 3, Pillow, NumPy, OpenCV, cairocffi) dans `outils/` :
- `fonds_reference.py` : fonds à partir de l'illustration du royaume ;
- `dessiner_interface.py`, `ressources_complementaires.py` : boutons, bannière, logo, icônes, animations, sons ;
- `generer_layouts.py` : layouts FancyMenu et réglages ;
- `verifier_pack.py <sources FancyMenu>` : vérification complète du pack.

Polices : Cinzel et Cinzel Decorative (SIL Open Font License, `outils/polices`).
