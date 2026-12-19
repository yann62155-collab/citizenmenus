"""Prépare les fonds à partir de l'illustration de référence du royaume (01_Royaume_Citizen.png)."""
import sys

import numpy as np
from PIL import Image, ImageFilter

from commun import *

SOURCE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RACINE, "outils", "references", "01_Royaume_Citizen.png")


def main():
    im = Image.open(SOURCE).convert("RGB")
    grand = im.resize((2560, 1440), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
    arr = np.asarray(grand, np.float32) / 255.0
    # légère harmonisation vers la palette (ombres bleu nuit)
    lum = arr.mean(axis=-1, keepdims=True)
    teinte = np.array([0.06, 0.08, 0.16])
    arr = arr * 0.92 + teinte * (1 - lum) * 0.10
    enregistrer_jpg(arr, dossier("fonds", "royaume_citizen.jpg"), 92)
    # fond des écrans secondaires : flou, sombre
    sec = cv2.GaussianBlur(arr, (0, 0), 9)
    sec *= 0.42
    enregistrer_jpg(cv2.resize(sec, (1920, 1080), interpolation=cv2.INTER_AREA), dossier("fonds", "royaume_interfaces.jpg"), 90)
    # fond des écrans de chargement : net mais assombri, bande basse plus sombre pour les astuces
    ys = np.linspace(0, 1, 1440)[:, None, None]
    ch = arr * (0.62 - 0.25 * np.clip((ys - 0.55) / 0.45, 0, 1))
    enregistrer_jpg(ch, dossier("fonds", "royaume_chargement.jpg"), 90)


def vignette():
    W, H = 2560, 1440
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    nx, ny = xs / W - 0.5, ys / H - 0.5
    d = np.sqrt((nx * 1.1) ** 2 + (ny * 1.6) ** 2)
    a = np.clip((d - 0.30) / 0.55, 0, 1) ** 1.6 * 0.85
    gauche = np.clip(1 - xs / (W * 0.48), 0, 1) ** 1.4 * 0.55
    a = 1 - (1 - a) * (1 - gauche)
    img = np.zeros((H, W, 4), np.float32)
    img[..., :3] = np.array([0.012, 0.012, 0.025])
    img[..., 3] = a
    enregistrer_png(img, dossier("fonds", "vignette_royale.png"))


if __name__ == "__main__":
    vignette()
    main()
