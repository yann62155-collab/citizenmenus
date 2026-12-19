"""Textures pixel (boutons Minecraft, curseurs, séparateurs), animations APNG, sons et icônes de fenêtre."""
import math
import subprocess
import wave

import numpy as np
from PIL import Image

from commun import *
import dessiner_interface as di


def px(c, a=255):
    return (c[0], c[1], c[2], a)


# ---------------------------------------------------------------- boutons pixel 1x (9-slice, bordure 4 px)

def bouton_pixel(etat):
    w, h = 200, 20
    im = np.zeros((h, w, 4), np.uint8)
    if etat == "normal":
        haut, bas, cadre, filet, angle = (32, 33, 43), (15, 16, 22), OR, BRONZE_SOMBRE, OR_CLAIR
    elif etat == "survol":
        haut, bas, cadre, filet, angle = (36, 54, 86), (14, 24, 42), OR_CLAIR, OR, (255, 244, 205)
    else:
        haut, bas, cadre, filet, angle = (30, 31, 36), (22, 23, 28), PIERRE_CLAIRE, PIERRE, PIERRE_CLAIRE
    for y in range(h):
        t = y / (h - 1)
        c = [int(haut[k] * (1 - t) + bas[k] * t) for k in range(3)]
        im[y, :] = px(c)
    rng = np.random.default_rng(5)
    bruit_ = rng.integers(-3, 4, (h, w, 1))
    im[..., :3] = np.clip(im[..., :3].astype(int) + bruit_, 0, 255)
    # cadre extérieur 1 px (coins coupés)
    im[0, 1:-1] = px(cadre)
    im[-1, 1:-1] = px(OR_SOMBRE if etat != "inactif" else PIERRE)
    im[1:-1, 0] = px(cadre)
    im[1:-1, -1] = px(cadre)
    im[0, 0] = im[0, -1] = im[-1, 0] = im[-1, -1] = (0, 0, 0, 0)
    # ombre intérieure + filet à 2 px
    im[1, 1:-1] = px((0, 0, 0), 90)
    im[2, 2:-2] = px(filet)
    im[-3, 2:-2] = px(filet)
    im[2:-2, 2] = px(filet)
    im[2:-2, -3] = px(filet)
    # petits angles dorés
    for (x, y) in ((1, 1), (w - 2, 1), (1, h - 2), (w - 2, h - 2)):
        im[y, x] = px(angle)
    # pointes latérales
    for y in (h // 2 - 1, h // 2):
        im[y, 0] = px(angle)
        im[y, -1] = px(angle)
    if etat == "survol":
        # lueur bleue au centre
        ys, xs = np.mgrid[0:h, 0:w]
        d = np.sqrt(((xs - w / 2) / (w * 0.5)) ** 2 + ((ys - h / 2) / (h * 0.7)) ** 2)
        l = np.exp(-d ** 2 * 2.0) * 0.35
        zone = (slice(3, h - 3), slice(3, w - 3))
        base = im[zone][..., :3].astype(np.float32)
        base += (l[zone][..., None] * np.array(BLEU))
        im[zone][..., :3] = np.clip(base, 0, 255).astype(np.uint8)
    return Image.fromarray(im, "RGBA")


def curseur_fond():
    w, h = 200, 20
    im = np.zeros((h, w, 4), np.uint8)
    im[..., :] = px((10, 11, 16))
    im[0, 1:-1] = px(OR_SOMBRE)
    im[-1, 1:-1] = px(OR_SOMBRE)
    im[1:-1, 0] = px(OR_SOMBRE)
    im[1:-1, -1] = px(OR_SOMBRE)
    im[0, 0] = im[0, -1] = im[-1, 0] = im[-1, -1] = (0, 0, 0, 0)
    im[1, 1:-1] = px((0, 0, 0), 120)
    # rainure centrale
    im[h // 2 - 1: h // 2 + 1, 4:-4] = px((24, 30, 46))
    im[h // 2, 4:-4] = px((14, 18, 30))
    return Image.fromarray(im, "RGBA")


def curseur_poignee(etat):
    w, h = 8, 20
    im = np.zeros((h, w, 4), np.uint8)
    c1, c2, c3 = {
        "normal": (OR_CLAIR, OR, OR_SOMBRE),
        "survol": ((255, 244, 205), OR_CLAIR, OR),
        "inactif": (PIERRE_CLAIRE, PIERRE, PIERRE_SOMBRE),
    }[etat]
    for y in range(h):
        t = y / (h - 1)
        c = [int(c1[k] * (1 - t) + c3[k] * t) for k in range(3)]
        im[y, :] = px(c)
    im[:, 0] = px(c3)
    im[:, -1] = px(BRONZE_SOMBRE)
    im[0, :] = px(c1)
    im[-1, :] = px(BRONZE_SOMBRE)
    im[0, 0] = im[0, -1] = im[-1, 0] = im[-1, -1] = (0, 0, 0, 0)
    # gemme bleue
    im[h // 2 - 1: h // 2 + 1, 3:5] = px(BLEU_CLAIR if etat != "inactif" else PIERRE_CLAIRE)
    return Image.fromarray(im, "RGBA")


# ---------------------------------------------------------------- animations APNG

def apng(frames, chemin, duree_ms):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    frames[0].save(chemin, save_all=True, append_images=frames[1:], duration=duree_ms, loop=0, disposal=1, blend=0, compress_level=9)


def etincelle(n=24, taille=64):
    """Étincelle magique : losange lumineux qui pulse et tourne, avec deux éclats."""
    images = []
    for i in range(n):
        t = i / n
        s, cr = surface(taille, taille)
        c = taille / 2
        pulse = 0.65 + 0.35 * math.sin(t * 2 * math.pi)
        r = taille * 0.22 * (0.85 + 0.15 * pulse)
        cr.translate(c, c)
        cr.rotate(math.sin(t * 2 * math.pi) * 0.25)
        # rayons
        for k in range(4):
            ang = k * math.pi / 2
            cr.move_to(0, 0)
            cr.line_to(math.cos(ang - 0.08) * r * 2.1, math.sin(ang - 0.08) * r * 2.1)
            cr.line_to(math.cos(ang + 0.08) * r * 2.1, math.sin(ang + 0.08) * r * 2.1)
            cr.close_path()
            cr.set_source_rgba(*rgb(BLEU_CLAIR, 0.55 * pulse))
            cr.fill()
        cr.move_to(0, -r)
        cr.line_to(r * 0.6, 0)
        cr.line_to(0, r)
        cr.line_to(-r * 0.6, 0)
        cr.close_path()
        cr.set_source_rgba(*rgb((255, 244, 205), 0.95))
        cr.fill()
        img = surface_vers_rgba(s)
        halo = flou(img[..., 3].copy(), 4)
        couche = np.zeros_like(img)
        couche[..., :3] = np.array(BLEU) / 255.0
        couche[..., 3] = np.clip(halo * 0.9 * pulse, 0, 1)
        img = composer(couche, img)
        # petits éclats qui gravitent
        for k in range(2):
            ang = t * 2 * math.pi + k * math.pi
            ex, ey = c + math.cos(ang) * taille * 0.36, c + math.sin(ang) * taille * 0.18
            s2, c2 = surface(taille, taille)
            c2.arc(ex, ey, 1.6, 0, 2 * math.pi)
            c2.set_source_rgba(*rgb(OR_CLAIR, 0.9))
            c2.fill()
            img = composer(img, surface_vers_rgba(s2))
        images.append(Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), "RGBA"))
    return images


def halo_pulsant(largeur_gui, hauteur_gui, n=30, echelle=1.0):
    """Lueur bleue douce qui respire derrière le bouton principal (basse résolution, agrandie en jeu)."""
    images = []
    base = di.halo(largeur_gui, hauteur_gui, BLEU, marge_gui=12, force=1.0, echelle=echelle)
    for i in range(n):
        t = i / n
        f = 0.35 + 0.30 * (0.5 + 0.5 * math.sin(t * 2 * math.pi))
        img = base.copy()
        img[..., 3] *= f
        images.append(Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), "RGBA"))
    return images


def runes_logo(n=36, w=240, h=100):
    """Lueur dorée et bleue qui respire derrière le logo."""
    images = []
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xs - w / 2) / (w * 0.45)) ** 2 + ((ys - h / 2) / (h * 0.42)) ** 2)
    for i in range(n):
        t = i / n
        p = 0.5 + 0.5 * math.sin(t * 2 * math.pi)
        img = np.zeros((h, w, 4), np.float32)
        a_or = np.exp(-d ** 2 * 2.4) * (0.22 + 0.12 * p)
        a_bleu = np.exp(-((d - 0.55) / 0.25) ** 2) * (0.10 + 0.10 * (1 - p))
        a = np.clip(a_or + a_bleu, 0, 1)
        img[..., :3] = (np.array(OR_CLAIR) / 255.0 * a_or[..., None] + np.array(BLEU) / 255.0 * a_bleu[..., None]) / np.maximum(a[..., None], 1e-5)
        img[..., 3] = a
        images.append(Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), "RGBA"))
    return images


# ---------------------------------------------------------------- sons

def ecrire_ogg(signal, chemin, taux=44100):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    tmp = chemin + ".wav"
    s = np.clip(signal, -1, 1)
    with wave.open(tmp, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(taux)
        w.writeframes((s * 32767).astype("<i2").tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-c:a", "libvorbis", "-q:a", "5", "-ac", "1", chemin], check=True)
    os.remove(tmp)


def son_clic(taux=44100):
    t = np.arange(int(taux * 0.35)) / taux
    env = np.exp(-t * 18)
    s = (np.sin(2 * np.pi * 1320 * t) * 0.45 + np.sin(2 * np.pi * 1980 * t) * 0.22 + np.sin(2 * np.pi * 2640 * t + 0.4) * 0.12) * env
    choc = np.exp(-t * 90) * np.sin(2 * np.pi * 180 * t) * 0.5
    bruit_ = np.random.default_rng(3).normal(0, 1, len(t)) * np.exp(-t * 200) * 0.15
    s = s + choc + bruit_
    return s / np.abs(s).max() * 0.55


def son_survol(taux=44100):
    t = np.arange(int(taux * 0.22)) / taux
    env = np.minimum(t / 0.01, 1) * np.exp(-t * 16)
    s = (np.sin(2 * np.pi * 2093 * t) * 0.35 + np.sin(2 * np.pi * 3136 * t) * 0.15) * env
    return s / np.abs(s).max() * 0.22


# ---------------------------------------------------------------- icônes de fenêtre

def icones_fenetre():
    b = di.blason(512)
    im = Image.fromarray((np.clip(b, 0, 1) * 255).astype(np.uint8), "RGBA")
    for t in (16, 32):
        im.resize((t, t), Image.LANCZOS).save(dossier("icones", f"fenetre_{t}.png"))
    im.save(dossier("icones", "fenetre_macos.icns"), sizes=[(16, 16), (32, 32), (128, 128), (256, 256), (512, 512)])


def main():
    for etat in ("normal", "survol", "inactif"):
        bouton_pixel(etat).save(dossier("textures", f"bouton_vanilla_{etat}.png"))
        curseur_poignee(etat).save(dossier("textures", f"curseur_poignee_{etat}.png"))
    curseur_fond().save(dossier("textures", "curseur_fond.png"))

    apng(etincelle(), dossier("animations", "etincelle_survol.png"), 50)
    apng(halo_pulsant(196, 36, echelle=1.0), dossier("animations", "halo_rejoindre_pulsant.png"), 80)
    apng(runes_logo(), dossier("animations", "lueur_logo.png"), 90)

    ecrire_ogg(son_clic(), dossier("sons", "clic_royal.ogg"))
    ecrire_ogg(son_survol(), dossier("sons", "survol_cristal.ogg"))

    icones_fenetre()


if __name__ == "__main__":
    main()
