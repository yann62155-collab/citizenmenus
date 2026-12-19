"""Outils partagés pour générer les ressources graphiques Citizen."""
import math
import os

import cairocffi as cairo
import cv2
import numpy as np
from PIL import Image, ImageFont

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POLICES = os.path.join(RACINE, "outils", "polices")
PACK = os.path.join(RACINE, "src", "main", "resources", "citizenmenus")
SORTIE = os.path.join(PACK, "config", "fancymenu", "assets", "citizen")

# Palette Citizen
NOIR = (0x0B, 0x0B, 0x10)
NOIR_2 = (0x14, 0x15, 0x1C)
OR = (0xD4, 0xAF, 0x37)
OR_CLAIR = (0xF2, 0xD2, 0x7A)
OR_SOMBRE = (0x8C, 0x6A, 0x1F)
BRONZE = (0xA8, 0x6B, 0x32)
BRONZE_SOMBRE = (0x6E, 0x45, 0x20)
PIERRE = (0x4A, 0x4E, 0x57)
PIERRE_SOMBRE = (0x2C, 0x2F, 0x36)
PIERRE_CLAIRE = (0x6B, 0x70, 0x7A)
BLEU = (0x4F, 0xA8, 0xFF)
BLEU_CLAIR = (0x8F, 0xD3, 0xFF)
BLEU_PROFOND = (0x1D, 0x4E, 0x8F)
BLANC = (0xEE, 0xE6, 0xD3)


def hexa(c):
    return "#%02X%02X%02X" % c


def rgb(c, a=1.0):
    return (c[0] / 255.0, c[1] / 255.0, c[2] / 255.0, a)


def dossier(*parties):
    chemin = os.path.join(SORTIE, *parties)
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    return chemin


# ---------------------------------------------------------------- bruit

def bruit(h, w, octaves=5, base=4, persistance=0.5, graine=0, etirement=(1.0, 1.0)):
    """Bruit fractal 0..1 obtenu en additionnant des grilles aléatoires agrandies."""
    rng = np.random.default_rng(graine)
    total = np.zeros((h, w), np.float32)
    amp, somme = 1.0, 0.0
    for o in range(octaves):
        gy = max(2, int(base * (2 ** o) * etirement[0]))
        gx = max(2, int(base * (2 ** o) * etirement[1]))
        grille = rng.random((gy, gx), dtype=np.float32)
        total += cv2.resize(grille, (w, h), interpolation=cv2.INTER_CUBIC) * amp
        somme += amp
        amp *= persistance
    total /= somme
    total -= total.min()
    total /= max(1e-6, total.max())
    return total


def ligne_bruit(n, octaves=6, base=3, persistance=0.55, graine=0):
    rng = np.random.default_rng(graine)
    total = np.zeros(n, np.float32)
    amp, somme = 1.0, 0.0
    for o in range(octaves):
        k = base * (2 ** o) + 1
        pts = rng.random(k).astype(np.float32)
        xs = np.linspace(0, k - 1, n)
        total += np.interp(xs, np.arange(k), pts) * amp
        somme += amp
        amp *= persistance
    total /= somme
    return (total - total.min()) / max(1e-6, total.max() - total.min())


# ---------------------------------------------------------------- cairo <-> numpy

def surface(w, h):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    return s, cairo.Context(s)


def surface_vers_rgba(s):
    """Surface cairo (BGRA prémultiplié) vers tableau RGBA float 0..1 non prémultiplié."""
    s.flush()
    w, h = s.get_width(), s.get_height()
    a = np.frombuffer(s.get_data(), np.uint8).reshape(h, s.get_stride() // 4, 4)[:, :w, :].astype(np.float32) / 255.0
    rgba = np.empty_like(a)
    alpha = a[..., 3:4]
    rgba[..., :3] = np.where(alpha > 0, a[..., [2, 1, 0]] / np.maximum(alpha, 1e-6), 0)
    rgba[..., 3] = a[..., 3]
    return np.clip(rgba, 0, 1)


def composer(dessous, dessus):
    """Fusion 'normal' de deux images RGBA float non prémultipliées."""
    ad = dessus[..., 3:4]
    ab = dessous[..., 3:4]
    ao = ad + ab * (1 - ad)
    co = (dessus[..., :3] * ad + dessous[..., :3] * ab * (1 - ad)) / np.maximum(ao, 1e-6)
    out = np.concatenate([co, ao], axis=-1)
    return np.clip(out, 0, 1)


def ajouter_lumiere(img, lumiere_rgb, force=1.0):
    """Ajoute une lumière (mode 'éclaircir') à une image RGBA ; agrandit l'alpha là où la lumière est visible."""
    l = np.clip(lumiere_rgb * force, 0, 1)
    out = img.copy()
    lum = l.max(axis=-1, keepdims=True)
    a = img[..., 3:4]
    col = img[..., :3] * a + l
    na = np.clip(a + lum * (1 - a), 0, 1)
    out[..., :3] = np.clip(col / np.maximum(na, 1e-6), 0, 1)
    out[..., 3:4] = na
    return out


def flou(img, rayon):
    """Flou gaussien rapide (fait à quart de taille pour les grands rayons)."""
    if rayon <= 0:
        return img
    h, w = img.shape[:2]
    if rayon > 12:
        petit = cv2.resize(img, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
        petit = cv2.GaussianBlur(petit, (0, 0), rayon / 4)
        return cv2.resize(petit, (w, h), interpolation=cv2.INTER_LINEAR)
    return cv2.GaussianBlur(img, (0, 0), rayon)


def enregistrer_png(img, chemin):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    arr = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)
    mode = "RGBA" if arr.shape[-1] == 4 else "RGB"
    Image.fromarray(arr, mode).save(chemin, compress_level=9)


def enregistrer_jpg(img, chemin, qualite=90):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    arr = (np.clip(img[..., :3], 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(arr, "RGB").save(chemin, quality=qualite, subsampling=0, optimize=True)


# ---------------------------------------------------------------- polices

def police(nom, taille, graisse=None):
    fichiers = {
        "cinzel": "ofl_cinzel_Cinzel[wght].ttf",
        "cinzel_deco": "ofl_cinzeldecorative_CinzelDecorative-Bold.ttf",
        "cinzel_deco_r": "ofl_cinzeldecorative_CinzelDecorative-Regular.ttf",
    }
    f = ImageFont.truetype(os.path.join(POLICES, fichiers[nom]), taille)
    if graisse is not None:
        try:
            f.set_variation_by_axes([graisse])
        except Exception:
            pass
    return f


def masque_texte(texte, f, espacement=0):
    """Masque float (h, w) d'un texte, avec espacement entre lettres en pixels."""
    from PIL import ImageDraw
    largeurs = [f.getlength(c) for c in texte]
    total = int(math.ceil(sum(largeurs) + espacement * (len(texte) - 1))) + 8
    asc, desc = f.getmetrics()
    h = asc + desc + 8
    im = Image.new("L", (total, h), 0)
    d = ImageDraw.Draw(im)
    x = 4
    for c, lw in zip(texte, largeurs):
        d.text((x, 4), c, font=f, fill=255)
        x += lw + espacement
    arr = np.asarray(im, np.float32) / 255.0
    ys, xs = np.nonzero(arr > 0.01)
    if len(xs) == 0:
        return arr
    return arr[max(0, ys.min() - 2): ys.max() + 3, max(0, xs.min() - 2): xs.max() + 3]


def degrade_vertical(h, w, couleurs):
    """couleurs : liste de (position 0..1, (r,g,b))"""
    ys = np.linspace(0, 1, h)[:, None]
    out = np.zeros((h, w, 3), np.float32)
    pos = [p for p, _ in couleurs]
    for k in range(3):
        vals = [c[k] / 255.0 for _, c in couleurs]
        out[..., k] = np.interp(ys, pos, vals)
    return out


def coller(fond, motif, x, y):
    """Colle un RGBA float sur un autre (fusion normale) aux coordonnées données."""
    h, w = motif.shape[:2]
    H, W = fond.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return fond
    zone = fond[y0:y1, x0:x1]
    m = motif[y0 - y:y1 - y, x0 - x:x1 - x]
    fond[y0:y1, x0:x1] = composer(zone, m)
    return fond
