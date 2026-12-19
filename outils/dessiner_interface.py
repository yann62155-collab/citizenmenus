"""Dessine les éléments d'interface haute définition (boutons, bannière, logo, plaques, cadres, icônes)."""
import math

import numpy as np

from commun import *

U = 4  # 1 pixel d'interface = 4 pixels de texture


def grain(h, w, graine, force=0.06):
    n = bruit(h, w, octaves=4, base=max(4, w // 40), graine=graine)
    return (n - 0.5) * force


# ---------------------------------------------------------------- chemins

def rect_coupe(cr, x, y, w, h, c):
    """Rectangle aux coins coupés en biseau."""
    cr.move_to(x + c, y)
    cr.line_to(x + w - c, y)
    cr.line_to(x + w, y + c)
    cr.line_to(x + w, y + h - c)
    cr.line_to(x + w - c, y + h)
    cr.line_to(x + c, y + h)
    cr.line_to(x, y + h - c)
    cr.line_to(x, y + c)
    cr.close_path()


def losange(cr, x, y, r):
    cr.move_to(x, y - r)
    cr.line_to(x + r, y)
    cr.line_to(x, y + r)
    cr.line_to(x - r, y)
    cr.close_path()


def degrade_or(y0, y1, clair=False):
    g = cairo.LinearGradient(0, y0, 0, y1)
    if clair:
        g.add_color_stop_rgba(0.0, *rgb((255, 240, 190)))
        g.add_color_stop_rgba(0.45, *rgb(OR_CLAIR))
        g.add_color_stop_rgba(1.0, *rgb(OR))
    else:
        g.add_color_stop_rgba(0.0, *rgb(OR_CLAIR))
        g.add_color_stop_rgba(0.5, *rgb(OR))
        g.add_color_stop_rgba(1.0, *rgb(OR_SOMBRE))
    return g


# ---------------------------------------------------------------- bouton

def bouton(largeur_gui, hauteur_gui, texte, etat, principal=False, taille_texte=None, icone_nom=None):
    """etat : 'normal' | 'survol' | 'clic'"""
    m = 6 * U  # marge pour la lueur extérieure
    w, h = largeur_gui * U, hauteur_gui * U
    W2, H2 = w + 2 * m, h + 2 * m
    s, cr = surface(W2, H2)
    x, y = m, m
    c = 3 * U if principal else 2.2 * U
    survol = etat in ("survol", "clic")
    clic = etat == "clic"

    # ombre portée
    rect_coupe(cr, x + U * 0.5, y + U * 1.2, w, h, c)
    cr.set_source_rgba(0, 0, 0, 0.55)
    cr.fill()

    # fond
    rect_coupe(cr, x, y, w, h, c)
    g = cairo.LinearGradient(0, y, 0, y + h)
    if principal:
        haut, bas = ((22, 52, 98), (9, 22, 46)) if not clic else ((10, 26, 54), (14, 36, 72))
        if survol and not clic:
            haut, bas = (30, 70, 128), (12, 30, 60)
    else:
        haut, bas = ((30, 31, 40), (13, 14, 20)) if not clic else ((12, 13, 18), (24, 25, 33))
        if survol and not clic:
            haut, bas = (40, 42, 54), (17, 18, 26)
    g.add_color_stop_rgba(0, *rgb(haut))
    g.add_color_stop_rgba(1, *rgb(bas))
    cr.set_source(g)
    cr.fill()

    img = surface_vers_rgba(s)
    # grain de pierre sur le fond
    dedans = img[..., 3] > 0.99
    img[..., :3] += (grain(H2, W2, 7 if principal else 3, 0.07)[..., None]) * dedans[..., None]

    # lueur intérieure magique
    ys, xs = np.mgrid[0:H2, 0:W2].astype(np.float32)
    cx, cy = W2 / 2, H2 / 2 + (U if clic else 0)
    d = np.sqrt(((xs - cx) / (w * 0.55)) ** 2 + ((ys - cy) / (h * 0.9)) ** 2)
    intens = 0.0
    if principal:
        intens = 0.30 if not survol else (0.55 if not clic else 0.7)
    elif survol:
        intens = 0.22 if not clic else 0.34
    if intens > 0:
        lueur = np.exp(-d ** 2 * 2.2) * intens
        img[..., :3] += (lueur[..., None] * np.array(BLEU) / 255.0) * dedans[..., None]
    # reflet supérieur
    reflet = np.clip(1 - (ys - y) / (h * 0.45), 0, 1) ** 2 * 0.06
    img[..., :3] += (reflet[..., None]) * dedans[..., None]

    # cadre doré
    s2, c2 = surface(W2, H2)
    ep = 0.9 * U if not principal else 1.1 * U
    rect_coupe(c2, x + ep / 2, y + ep / 2, w - ep, h - ep, c)
    c2.set_line_width(ep)
    c2.set_source(degrade_or(y, y + h, clair=survol and not clic))
    c2.stroke()
    # filet intérieur bronze
    i = 2.6 * U if principal else 2.2 * U
    rect_coupe(c2, x + i, y + i, w - 2 * i, h - 2 * i, max(1, c - i * 0.6))
    c2.set_line_width(0.45 * U)
    c2.set_source_rgba(*rgb(BRONZE if not survol else OR, 0.85))
    c2.stroke()
    # ornements d'angles
    for ox, oy in ((x + c * 0.55, y + c * 0.55), (x + w - c * 0.55, y + c * 0.55), (x + c * 0.55, y + h - c * 0.55), (x + w - c * 0.55, y + h - c * 0.55)):
        losange(c2, ox, oy, 1.1 * U)
        c2.set_source(degrade_or(oy - U, oy + U, clair=survol))
        c2.fill()
    # pointes latérales
    for sx, sens in ((x, -1), (x + w, 1)):
        c2.move_to(sx, y + h / 2 - 2.2 * U)
        c2.line_to(sx + sens * (1.8 * U if principal else 1.2 * U), y + h / 2)
        c2.line_to(sx, y + h / 2 + 2.2 * U)
        c2.close_path()
        c2.set_source(degrade_or(y + h / 2 - 2 * U, y + h / 2 + 2 * U, clair=survol))
        c2.fill()
    if principal and not icone_nom:
        # ailes ornementales
        for sx, sens in ((x + 5 * U, 1), (x + w - 5 * U, -1)):
            for k in range(3):
                c2.move_to(sx + sens * k * 2.2 * U, y + h / 2 - (3.2 - k) * U)
                c2.line_to(sx + sens * (k * 2.2 + 1.6) * U, y + h / 2)
                c2.line_to(sx + sens * k * 2.2 * U, y + h / 2 + (3.2 - k) * U)
                c2.set_line_width(0.5 * U)
                c2.set_source_rgba(*rgb(OR_CLAIR if survol else OR, 0.8 - k * 0.2))
                c2.stroke()
    cadre = surface_vers_rgba(s2)

    img = composer(img, cadre)

    # icône gravée à gauche
    decal_texte = 0
    if icone_nom:
        s3, c3 = surface(W2, H2)
        r_ic = (h * (0.30 if principal else 0.34))
        icx = x + (16 * U if principal else 11 * U)
        icy = y + h / 2 + (U * 0.75 if clic else 0)
        symbole(c3, icone_nom, icx, icy, r_ic, (255, 236, 180) if survol else OR_CLAIR)
        ic = surface_vers_rgba(s3)
        ombre_ic = np.zeros_like(ic)
        ombre_ic[..., 3] = np.roll(np.roll(ic[..., 3], int(U * 0.6), axis=0), int(U * 0.4), axis=1) * 0.8
        img = composer(composer(img, ombre_ic), ic)
        decal_texte = int(4 * U)
    # texte
    if texte:
        taille = taille_texte or int((h * (0.36 if principal else 0.42)))
        f = police("cinzel", taille, 700)
        masque = masque_texte(texte.upper(), f, espacement=int(taille * 0.10))
        limite = w * (0.62 if principal else 0.66) if icone_nom else w * (0.70 if principal else 0.78)
        if masque.shape[1] > limite:
            r = limite / masque.shape[1]
            masque = cv2.resize(masque, (int(masque.shape[1] * r), int(masque.shape[0] * r)), interpolation=cv2.INTER_AREA)
        mh, mw = masque.shape
        tx = int(W2 / 2 - mw / 2) + decal_texte
        ty = int(H2 / 2 - mh / 2 + (U * 0.75 if clic else 0))
        coul = np.array(BLANC if not survol else (255, 243, 205)) / 255.0
        if principal:
            coul = np.array((255, 236, 180) if survol else OR_CLAIR) / 255.0
        ombre = np.zeros((mh, mw, 4), np.float32)
        ombre[..., 3] = masque * 0.85
        img = coller(img, ombre, tx + int(U * 0.5), ty + int(U * 0.8))
        # dégradé vertical léger sur les lettres
        grad = np.linspace(1.08, 0.86, mh)[:, None, None]
        lettres = np.zeros((mh, mw, 4), np.float32)
        lettres[..., :3] = np.clip(coul[None, None, :] * grad, 0, 1)
        lettres[..., 3] = masque
        img = coller(img, lettres, tx, ty)
    # on recadre sans la marge : la texture correspond exactement à la taille du bouton
    return img[m:m + h, m:m + w]


def halo(largeur_gui, hauteur_gui, couleur, marge_gui=12, force=0.75, echelle=U):
    """Lueur douce autour d'un bouton (affichée derrière lui au survol)."""
    w, h = int((largeur_gui + 2 * marge_gui) * echelle), int((hauteur_gui + 2 * marge_gui) * echelle)
    s, cr = surface(w, h)
    rect_coupe(cr, marge_gui * echelle, marge_gui * echelle, largeur_gui * echelle, hauteur_gui * echelle, 3 * echelle)
    cr.set_source_rgba(1, 1, 1, 1)
    cr.fill()
    a = surface_vers_rgba(s)[..., 3]
    a = flou(a, 4.5 * echelle)
    a = np.clip(a * 1.6, 0, 1) * force
    img = np.zeros((h, w, 4), np.float32)
    img[..., :3] = np.array(couleur) / 255.0
    img[..., 3] = a
    return img


# ---------------------------------------------------------------- icône ronde

def symbole(cr, nom, cx, cy, r, couleur):
    cr.set_source_rgba(*rgb(couleur))
    cr.set_line_width(r * 0.16)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    if nom == "solo":  # épée
        cr.move_to(cx - r * 0.55, cy + r * 0.55)
        cr.line_to(cx + r * 0.55, cy - r * 0.55)
        cr.stroke()
        cr.move_to(cx - r * 0.62, cy + r * 0.08)
        cr.line_to(cx - r * 0.08, cy + r * 0.62)
        cr.stroke()
        cr.arc(cx - r * 0.62, cy + r * 0.62, r * 0.1, 0, 2 * math.pi)
        cr.fill()
    elif nom == "mods":  # parchemin
        cr.rectangle(cx - r * 0.45, cy - r * 0.55, r * 0.9, r * 1.1)
        cr.stroke()
        for k in range(3):
            yy = cy - r * 0.25 + k * r * 0.25
            cr.move_to(cx - r * 0.25, yy)
            cr.line_to(cx + r * 0.25, yy)
            cr.stroke()
    elif nom == "langue":  # globe
        cr.arc(cx, cy, r * 0.58, 0, 2 * math.pi)
        cr.stroke()
        cr.save()
        cr.translate(cx, cy)
        cr.scale(0.45, 1)
        cr.arc(0, 0, r * 0.58, 0, 2 * math.pi)
        cr.restore()
        cr.stroke()
        cr.move_to(cx - r * 0.58, cy)
        cr.line_to(cx + r * 0.58, cy)
        cr.stroke()
    elif nom == "accessibilite":
        cr.arc(cx, cy - r * 0.42, r * 0.13, 0, 2 * math.pi)
        cr.fill()
        cr.move_to(cx - r * 0.5, cy - r * 0.18)
        cr.line_to(cx + r * 0.5, cy - r * 0.18)
        cr.stroke()
        cr.move_to(cx, cy - r * 0.18)
        cr.line_to(cx, cy + r * 0.15)
        cr.line_to(cx - r * 0.28, cy + r * 0.58)
        cr.move_to(cx, cy + r * 0.15)
        cr.line_to(cx + r * 0.28, cy + r * 0.58)
        cr.stroke()
    elif nom == "site":  # tour
        cr.move_to(cx - r * 0.35, cy + r * 0.55)
        cr.line_to(cx - r * 0.35, cy - r * 0.2)
        cr.line_to(cx, cy - r * 0.6)
        cr.line_to(cx + r * 0.35, cy - r * 0.2)
        cr.line_to(cx + r * 0.35, cy + r * 0.55)
        cr.close_path()
        cr.stroke()
        cr.rectangle(cx - r * 0.1, cy + r * 0.15, r * 0.2, r * 0.4)
        cr.fill()
    elif nom == "discord":  # bulle de discussion
        cr.move_to(cx - r * 0.55, cy - r * 0.35)
        cr.line_to(cx + r * 0.55, cy - r * 0.35)
        cr.line_to(cx + r * 0.55, cy + r * 0.25)
        cr.line_to(cx - r * 0.05, cy + r * 0.25)
        cr.line_to(cx - r * 0.35, cy + r * 0.55)
        cr.line_to(cx - r * 0.3, cy + r * 0.25)
        cr.line_to(cx - r * 0.55, cy + r * 0.25)
        cr.close_path()
        cr.stroke()
        for k in (-1, 0, 1):
            cr.arc(cx + k * r * 0.25, cy - r * 0.05, r * 0.06, 0, 2 * math.pi)
            cr.fill()
    elif nom == "couronne":
        cr.move_to(cx - r * 0.6, cy + r * 0.35)
        cr.line_to(cx - r * 0.66, cy - r * 0.35)
        cr.line_to(cx - r * 0.3, cy - r * 0.02)
        cr.line_to(cx, cy - r * 0.55)
        cr.line_to(cx + r * 0.3, cy - r * 0.02)
        cr.line_to(cx + r * 0.66, cy - r * 0.35)
        cr.line_to(cx + r * 0.6, cy + r * 0.35)
        cr.close_path()
        cr.fill()
        cr.rectangle(cx - r * 0.6, cy + r * 0.45, r * 1.2, r * 0.16)
        cr.fill()
    elif nom == "silhouettes":
        for dx, k in ((-0.34, 0.8), (0.34, 0.8), (0.0, 1.0)):
            cr.arc(cx + dx * r, cy - r * 0.25 * k, r * 0.2 * k, 0, 2 * math.pi)
            cr.fill()
            cr.arc(cx + dx * r, cy + r * 0.45, r * 0.36 * k, math.pi, 2 * math.pi)
            cr.fill()
    elif nom == "panier":
        cr.move_to(cx - r * 0.7, cy - r * 0.45)
        cr.line_to(cx - r * 0.5, cy - r * 0.45)
        cr.line_to(cx - r * 0.3, cy + r * 0.25)
        cr.line_to(cx + r * 0.5, cy + r * 0.25)
        cr.line_to(cx + r * 0.62, cy - r * 0.2)
        cr.line_to(cx - r * 0.42, cy - r * 0.2)
        cr.stroke()
        for dx in (-0.22, 0.38):
            cr.arc(cx + dx * r, cy + r * 0.5, r * 0.11, 0, 2 * math.pi)
            cr.fill()
    elif nom == "engrenage":
        for k in range(8):
            a = k * math.pi / 4
            cr.save()
            cr.translate(cx, cy)
            cr.rotate(a)
            cr.rectangle(-r * 0.12, -r * 0.68, r * 0.24, r * 0.3)
            cr.restore()
            cr.fill()
        cr.arc(cx, cy, r * 0.45, 0, 2 * math.pi)
        cr.fill()
        cr.set_operator(cairo.OPERATOR_CLEAR)
        cr.arc(cx, cy, r * 0.18, 0, 2 * math.pi)
        cr.fill()
        cr.set_operator(cairo.OPERATOR_OVER)
    elif nom == "livre":
        cr.move_to(cx, cy - r * 0.35)
        cr.curve_to(cx - r * 0.3, cy - r * 0.55, cx - r * 0.6, cy - r * 0.5, cx - r * 0.7, cy - r * 0.42)
        cr.line_to(cx - r * 0.7, cy + r * 0.5)
        cr.curve_to(cx - r * 0.5, cy + r * 0.4, cx - r * 0.2, cy + r * 0.42, cx, cy + r * 0.6)
        cr.curve_to(cx + r * 0.2, cy + r * 0.42, cx + r * 0.5, cy + r * 0.4, cx + r * 0.7, cy + r * 0.5)
        cr.line_to(cx + r * 0.7, cy - r * 0.42)
        cr.curve_to(cx + r * 0.6, cy - r * 0.5, cx + r * 0.3, cy - r * 0.55, cx, cy - r * 0.35)
        cr.close_path()
        cr.stroke()
        cr.move_to(cx, cy - r * 0.35)
        cr.line_to(cx, cy + r * 0.55)
        cr.stroke()
    elif nom == "porte":
        cr.move_to(cx - r * 0.4, cy + r * 0.62)
        cr.line_to(cx - r * 0.4, cy - r * 0.2)
        cr.arc(cx, cy - r * 0.2, r * 0.4, math.pi, 0)
        cr.line_to(cx + r * 0.4, cy + r * 0.62)
        cr.close_path()
        cr.stroke()
        cr.arc(cx + r * 0.18, cy + r * 0.2, r * 0.07, 0, 2 * math.pi)
        cr.fill()
    elif nom == "parchemin":
        cr.rectangle(cx - r * 0.42, cy - r * 0.55, r * 0.84, r * 1.1)
        cr.stroke()
        for k in range(3):
            yy = cy - r * 0.25 + k * r * 0.25
            cr.move_to(cx - r * 0.22, yy)
            cr.line_to(cx + r * 0.22, yy)
            cr.stroke()
    elif nom == "retour":
        cr.move_to(cx + r * 0.4, cy)
        cr.line_to(cx - r * 0.4, cy)
        cr.stroke()
        cr.move_to(cx - r * 0.1, cy - r * 0.32)
        cr.line_to(cx - r * 0.42, cy)
        cr.line_to(cx - r * 0.1, cy + r * 0.32)
        cr.stroke()


def icone(nom, taille_gui, etat):
    w = taille_gui * U
    m = 3 * U
    W2 = w + 2 * m
    s, cr = surface(W2, W2)
    cx = cy = W2 / 2
    r = w / 2 - U * 0.6
    survol = etat == "survol"
    # médaillon
    cr.arc(cx + U * 0.3, cy + U * 0.8, r, 0, 2 * math.pi)
    cr.set_source_rgba(0, 0, 0, 0.5)
    cr.fill()
    cr.arc(cx, cy, r, 0, 2 * math.pi)
    g = cairo.RadialGradient(cx, cy - r * 0.4, r * 0.1, cx, cy, r)
    if survol:
        g.add_color_stop_rgba(0, *rgb((34, 66, 112)))
        g.add_color_stop_rgba(1, *rgb((12, 20, 36)))
    else:
        g.add_color_stop_rgba(0, *rgb((36, 37, 48)))
        g.add_color_stop_rgba(1, *rgb((12, 13, 19)))
    cr.set_source(g)
    cr.fill()
    cr.arc(cx, cy, r - 0.5 * U, 0, 2 * math.pi)
    cr.set_line_width(0.9 * U)
    cr.set_source(degrade_or(cy - r, cy + r, clair=survol))
    cr.stroke()
    cr.arc(cx, cy, r - 2.0 * U, 0, 2 * math.pi)
    cr.set_line_width(0.35 * U)
    cr.set_source_rgba(*rgb(BRONZE, 0.8))
    cr.stroke()
    symbole(cr, nom, cx, cy, r * 0.72, (255, 243, 205) if survol else BLANC)
    img = surface_vers_rgba(s)
    if survol:
        halo = flou(img[..., 3].copy(), 1.8 * U)
        couche = np.zeros_like(img)
        couche[..., :3] = np.array(OR_CLAIR) / 255.0
        couche[..., 3] = np.clip(halo * 0.5, 0, 1)
        img = composer(couche, img)
    return img[m:m + w, m:m + w]


# ---------------------------------------------------------------- bannière royale

def motif_damas(h, w, pas):
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    u = (xs % pas) / pas - 0.5
    v = (ys % (pas * 1.4)) / (pas * 1.4) - 0.5
    d = np.abs(u) + np.abs(v) * 0.8
    motif = np.exp(-((d - 0.32) / 0.03) ** 2) + np.exp(-((np.sqrt(u ** 2 + v ** 2) - 0.08) / 0.02) ** 2)
    return np.clip(motif, 0, 1)


def banniere(largeur_gui, hauteur_gui):
    w, h = largeur_gui * U, hauteur_gui * U
    s, cr = surface(w, h)
    pointe = 26 * U
    tige = 7 * U
    # tissu
    def forme(dx=0.0, dy=0.0, retrait=0.0):
        cr.move_to(6 * U + retrait + dx, tige + dy + retrait)
        cr.line_to(w - 6 * U - retrait + dx, tige + dy + retrait)
        cr.line_to(w - 6 * U - retrait + dx, h - pointe - retrait * 0.4 + dy)
        cr.line_to(w / 2 + dx, h - 4 * U - retrait * 1.6 + dy)
        cr.line_to(6 * U + retrait + dx, h - pointe - retrait * 0.4 + dy)
        cr.close_path()
    forme(1.5 * U, 2.5 * U)
    cr.set_source_rgba(0, 0, 0, 0.45)
    cr.fill()
    forme()
    g = cairo.LinearGradient(0, tige, 0, h)
    g.add_color_stop_rgba(0, *rgb((17, 19, 30), 0.93))
    g.add_color_stop_rgba(0.5, *rgb((12, 14, 23), 0.90))
    g.add_color_stop_rgba(1, *rgb((9, 10, 17), 0.93))
    cr.set_source(g)
    cr.fill()
    img = surface_vers_rgba(s)
    dedans = img[..., 3] > 0.5
    # plis verticaux du tissu
    xs = np.arange(w)[None, :].astype(np.float32)
    plis = (np.sin(xs / w * math.pi * 5.0) * 0.035 + np.sin(xs / w * math.pi * 13.0 + 1) * 0.012)
    img[..., :3] += (plis[..., None] * dedans[..., None])
    # damas bleu très discret
    dam = motif_damas(h, w, 22 * U)
    img[..., :3] += (dam[..., None] * np.array(BLEU_PROFOND) / 255.0 * 0.10) * dedans[..., None]
    img[..., :3] += grain(h, w, 17, 0.05)[..., None] * dedans[..., None]
    # lueur bleue en haut (sous le logo)
    ys = np.arange(h)[:, None].astype(np.float32)
    l = np.exp(-((ys - 60 * U) / (70 * U)) ** 2) * np.exp(-((xs - w / 2) / (w * 0.5)) ** 2) * 0.12
    img[..., :3] += (l[..., None] * np.array(BLEU) / 255.0) * dedans[..., None]

    # bordures dorées
    s2, c2 = surface(w, h)
    def contour(retrait, ep, src):
        c2.move_to(6 * U + retrait, tige + retrait)
        c2.line_to(w - 6 * U - retrait, tige + retrait)
        c2.line_to(w - 6 * U - retrait, h - pointe - retrait * 0.4)
        c2.line_to(w / 2, h - 4 * U - retrait * 1.6)
        c2.line_to(6 * U + retrait, h - pointe - retrait * 0.4)
        c2.close_path()
        c2.set_line_width(ep)
        c2.set_source(src)
        c2.stroke()
    contour(1.2 * U, 1.4 * U, degrade_or(0, h))
    contour(4.2 * U, 0.5 * U, cairo.SolidPattern(*rgb(BRONZE, 0.9)))
    contour(5.6 * U, 0.35 * U, cairo.SolidPattern(*rgb(OR, 0.45)))
    # tringle
    c2.rectangle(0, U, w, 4.5 * U)
    c2.set_source(degrade_or(U, 5.5 * U, clair=True))
    c2.fill()
    for ex in (2.2 * U, w - 2.2 * U):
        c2.arc(ex, 3.2 * U, 3.4 * U, 0, 2 * math.pi)
        c2.set_source(degrade_or(0, 7 * U, clair=True))
        c2.fill()
        c2.arc(ex, 3.2 * U, 1.2 * U, 0, 2 * math.pi)
        c2.set_source_rgba(*rgb(BLEU))
        c2.fill()
    # anneaux
    for k in range(6):
        ax = 12 * U + k * (w - 24 * U) / 5
        c2.arc(ax, tige, 1.6 * U, 0, 2 * math.pi)
        c2.set_line_width(0.6 * U)
        c2.set_source_rgba(*rgb(OR_SOMBRE))
        c2.stroke()
    # gemme à la pointe et pompon
    gx, gy = w / 2, h - 13 * U
    losange(c2, gx, gy, 4.5 * U)
    c2.set_source(degrade_or(gy - 4 * U, gy + 4 * U, clair=True))
    c2.fill()
    losange(c2, gx, gy, 2.6 * U)
    c2.set_source_rgba(*rgb(BLEU_CLAIR))
    c2.fill()
    # séparateurs horizontaux (sous le logo et au-dessus des icônes)
    for yy in (94 * U, 280 * U):
        c2.move_to(18 * U, yy)
        c2.line_to(w / 2 - 8 * U, yy)
        c2.move_to(w / 2 + 8 * U, yy)
        c2.line_to(w - 18 * U, yy)
        c2.set_line_width(0.5 * U)
        c2.set_source_rgba(*rgb(OR, 0.75))
        c2.stroke()
        losange(c2, w / 2, yy, 2.4 * U)
        c2.set_source(degrade_or(yy - 2 * U, yy + 2 * U))
        c2.fill()
    bord = surface_vers_rgba(s2)
    img = composer(img, bord)
    return img


# ---------------------------------------------------------------- blason

def blason(taille):
    s, cr = surface(taille, taille)
    k = taille / 100.0

    def ecu(retrait=0.0):
        cr.move_to(50 * k, (14 + retrait) * k)
        cr.curve_to((68 - retrait) * k, (20 + retrait) * k, (80 - retrait) * k, (18 + retrait) * k, (84 - retrait) * k, (18 + retrait) * k)
        cr.curve_to((84 - retrait) * k, (52) * k, (76 - retrait) * k, (76 - retrait * 0.5) * k, 50 * k, (92 - retrait * 1.2) * k)
        cr.curve_to((24 + retrait) * k, (76 - retrait * 0.5) * k, (16 + retrait) * k, 52 * k, (16 + retrait) * k, (18 + retrait) * k)
        cr.curve_to((20 + retrait) * k, (18 + retrait) * k, (32 + retrait) * k, (20 + retrait) * k, 50 * k, (14 + retrait) * k)
        cr.close_path()
    ecu()
    cr.set_source(degrade_or(14 * k, 92 * k))
    cr.fill()
    ecu(4)
    g = cairo.LinearGradient(0, 18 * k, 0, 88 * k)
    g.add_color_stop_rgba(0, *rgb((24, 58, 108)))
    g.add_color_stop_rgba(1, *rgb((8, 20, 44)))
    cr.set_source(g)
    cr.fill()
    # couronne
    cr.move_to(34 * k, 46 * k)
    cr.line_to(32 * k, 30 * k)
    cr.line_to(41 * k, 38 * k)
    cr.line_to(50 * k, 26 * k)
    cr.line_to(59 * k, 38 * k)
    cr.line_to(68 * k, 30 * k)
    cr.line_to(66 * k, 46 * k)
    cr.close_path()
    cr.set_source(degrade_or(26 * k, 46 * k, clair=True))
    cr.fill()
    for px in (32, 50, 68):
        cr.arc(px * k, (30 if px != 50 else 26) * k - 2 * k, 2.2 * k, 0, 2 * math.pi)
        cr.fill()
    # épées croisées
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for sens in (-1, 1):
        cr.move_to((50 - sens * 20) * k, 80 * k)
        cr.line_to((50 + sens * 18) * k, 50 * k)
        cr.set_line_width(3.2 * k)
        cr.set_source_rgba(*rgb((220, 225, 235)))
        cr.stroke()
        cr.move_to((50 - sens * 22) * k, 70 * k)
        cr.line_to((50 - sens * 10) * k, 78 * k)
        cr.set_line_width(2.6 * k)
        cr.set_source(degrade_or(68 * k, 80 * k))
        cr.stroke()
    # gemme centrale
    losange(cr, 50 * k, 60 * k, 5 * k)
    cr.set_source_rgba(*rgb(BLEU_CLAIR))
    cr.fill()
    img = surface_vers_rgba(s)
    halo = flou(img[..., 3].copy(), taille * 0.03)
    couche = np.zeros_like(img)
    couche[..., :3] = np.array(OR) / 255.0
    couche[..., 3] = halo * 0.35
    return composer(couche, img)


# ---------------------------------------------------------------- logo

def logo(largeur_gui, hauteur_gui):
    w, h = largeur_gui * U, hauteur_gui * U
    img = np.zeros((h, w, 4), np.float32)
    # blason en haut
    b = blason(30 * U)
    img = coller(img, b, w // 2 - b.shape[1] // 2, 0)
    # CITIZEN
    f = police("cinzel_deco", 30 * U)
    m = masque_texte("CITIZEN", f, espacement=int(1.2 * U))
    if m.shape[1] > w - 8 * U:
        echelle = (w - 8 * U) / m.shape[1]
        m = cv2.resize(m, (int(m.shape[1] * echelle), int(m.shape[0] * echelle)), interpolation=cv2.INTER_AREA)
    mh, mw = m.shape
    tx, ty = w // 2 - mw // 2, int(29 * U)
    # biseau doré : relief à partir du masque
    rel = cv2.GaussianBlur(m, (0, 0), U * 0.6)
    gy = np.gradient(rel, axis=0)
    gx = np.gradient(rel, axis=1)
    lumiere = np.clip(0.5 - (gx * 0.6 + gy * 1.0) * 6, 0, 1)
    vert = np.linspace(0, 1, mh)[:, None]
    base = (np.array(OR_CLAIR)[None, None, :] * (1 - vert[..., None]) + np.array(OR_SOMBRE)[None, None, :] * vert[..., None]) / 255.0
    couleur = np.clip(base * (0.65 + 0.7 * lumiere[..., None]), 0, 1)
    contour = np.clip(cv2.dilate(m, np.ones((int(U * 1.6), int(U * 1.6)), np.uint8)), 0, 1)
    sombre = np.zeros((mh, mw, 4), np.float32)
    sombre[..., :3] = np.array((20, 12, 4)) / 255.0
    sombre[..., 3] = contour * 0.95
    ombre = np.zeros((mh, mw, 4), np.float32)
    ombre[..., 3] = flou(contour, U * 1.5) * 0.8
    img = coller(img, ombre, tx + U, ty + int(U * 1.5))
    img = coller(img, sombre, tx, ty)
    lettres = np.concatenate([couleur, m[..., None]], axis=-1)
    img = coller(img, lettres, tx, ty)
    # sous-titre
    f2 = police("cinzel", int(6.2 * U), 600)
    m2 = masque_texte("ROYAUME  ·  RP", f2, espacement=int(1.1 * U))
    m2h, m2w = m2.shape
    y2 = ty + mh + int(2.5 * U)
    sous = np.zeros((m2h, m2w, 4), np.float32)
    sous[..., :3] = np.array(BLANC) / 255.0
    sous[..., 3] = m2 * 0.92
    img = coller(img, sous, w // 2 - m2w // 2, y2)
    # filigranes de part et d'autre du sous-titre
    s, cr = surface(w, h)
    yy = y2 + m2h / 2
    for sens in (-1, 1):
        x0 = w / 2 + sens * (m2w / 2 + 4 * U)
        x1 = w / 2 + sens * (w / 2 - 10 * U)
        cr.move_to(x0, yy)
        cr.line_to(x1, yy)
        cr.set_line_width(0.5 * U)
        cr.set_source_rgba(*rgb(OR, 0.85))
        cr.stroke()
        losange(cr, x1, yy, 1.4 * U)
        cr.set_source_rgba(*rgb(OR))
        cr.fill()
    img = composer(img, surface_vers_rgba(s))
    return img


# ---------------------------------------------------------------- plaques et cadres

def cadre_royal(largeur_gui, hauteur_gui, opacite=0.92, titre_barre=False):
    w, h = largeur_gui * U, hauteur_gui * U
    s, cr = surface(w, h)
    c = 5 * U
    rect_coupe(cr, 2 * U, 3 * U, w - 3 * U, h - 3 * U, c)
    cr.set_source_rgba(0, 0, 0, 0.5)
    cr.fill()
    rect_coupe(cr, U, U, w - 3 * U, h - 3 * U, c)
    g = cairo.LinearGradient(0, 0, 0, h)
    g.add_color_stop_rgba(0, *rgb((22, 23, 32), opacite))
    g.add_color_stop_rgba(1, *rgb((10, 11, 17), opacite))
    cr.set_source(g)
    cr.fill()
    img = surface_vers_rgba(s)
    dedans = img[..., 3] > 0.5
    img[..., :3] += grain(h, w, 27, 0.05)[..., None] * dedans[..., None]
    s2, c2 = surface(w, h)
    rect_coupe(c2, U + 0.7 * U, U + 0.7 * U, w - 4.4 * U, h - 4.4 * U, c)
    c2.set_line_width(1.4 * U)
    c2.set_source(degrade_or(0, h))
    c2.stroke()
    rect_coupe(c2, 4.5 * U, 4.5 * U, w - 10 * U, h - 10 * U, c * 0.6)
    c2.set_line_width(0.45 * U)
    c2.set_source_rgba(*rgb(BRONZE, 0.9))
    c2.stroke()
    for ox, oy in ((U + c * 0.6, U + c * 0.6), (w - 2 * U - c * 0.6, U + c * 0.6), (U + c * 0.6, h - 2 * U - c * 0.6), (w - 2 * U - c * 0.6, h - 2 * U - c * 0.6)):
        losange(c2, ox, oy, 2.2 * U)
        c2.set_source(degrade_or(oy - 2 * U, oy + 2 * U, clair=True))
        c2.fill()
        losange(c2, ox, oy, 1.0 * U)
        c2.set_source_rgba(*rgb(BLEU_CLAIR))
        c2.fill()
    if titre_barre:
        yy = 30 * U
        c2.move_to(14 * U, yy)
        c2.line_to(w / 2 - 8 * U, yy)
        c2.move_to(w / 2 + 8 * U, yy)
        c2.line_to(w - 16 * U, yy)
        c2.set_line_width(0.5 * U)
        c2.set_source_rgba(*rgb(OR, 0.8))
        c2.stroke()
        losange(c2, w / 2, yy, 2.4 * U)
        c2.set_source(degrade_or(yy - 2 * U, yy + 2 * U))
        c2.fill()
    return composer(img, surface_vers_rgba(s2))


def titre_grave(texte, taille_gui, couleur=OR_CLAIR):
    """Texte de titre en Cinzel avec relief doré (pour les écrans secondaires)."""
    f = police("cinzel", int(taille_gui * U), 700)
    m = masque_texte(texte.upper(), f, espacement=int(taille_gui * U * 0.12))
    mh, mw = m.shape
    img = np.zeros((mh + 4 * U, mw + 4 * U, 4), np.float32)
    ombre = np.zeros((mh, mw, 4), np.float32)
    ombre[..., 3] = flou(m, U) * 0.9
    img = coller(img, ombre, 2 * U + int(U * 0.6), 2 * U + U)
    vert = np.linspace(0, 1, mh)[:, None]
    base = (np.array((255, 240, 190))[None, None, :] * (1 - vert[..., None]) + np.array(couleur)[None, None, :] * vert[..., None] * 0.9) / 255.0
    lettres = np.concatenate([np.clip(base, 0, 1) * np.ones((mh, mw, 1)), m[..., None]], axis=-1)
    img = coller(img, lettres, 2 * U, 2 * U)
    return img


# ---------------------------------------------------------------- génération

BOUTONS = {
    "multijoueur": ("Multijoueur", "silhouettes"),
    "options": ("Options", "engrenage"),
    "boutique": ("Boutique", "panier"),
    "credits": ("Crédits", "livre"),
    "quitter": ("Quitter", "porte"),
    "retour": ("Retour", "retour"),
    "conditions": ("Conditions", "parchemin"),
    "rejoindre_court": ("Rejoindre Citizen", "couronne"),
}


def main():
    for etat in ("normal", "survol", "clic"):
        enregistrer_png(bouton(196, 36, "Rejoindre le royaume", etat, principal=True, icone_nom="couronne"), dossier("boutons", f"rejoindre_royaume_{etat}.png"))
        for cle, (texte, ic) in BOUTONS.items():
            enregistrer_png(bouton(176, 22, texte, etat, icone_nom=ic), dossier("boutons", f"{cle}_{etat}.png"))
    for nom in ("solo", "mods", "langue", "accessibilite", "site", "discord"):
        for etat in ("normal", "survol"):
            enregistrer_png(icone(nom, 20, etat), dossier("icones", f"{nom}_{etat}.png"))
    enregistrer_png(halo(176, 22, OR_CLAIR, force=0.55), dossier("effets", "halo_bouton.png"))
    enregistrer_png(halo(196, 36, BLEU, force=0.8), dossier("effets", "halo_rejoindre.png"))
    enregistrer_png(halo(20, 20, OR_CLAIR, marge_gui=8, force=0.55), dossier("effets", "halo_icone.png"))
    enregistrer_png(banniere(220, 336), dossier("panneaux", "banniere_royale.png"))
    enregistrer_png(logo(200, 82), dossier("logos", "citizen_logo.png"))
    enregistrer_png(blason(512), dossier("logos", "blason_citizen.png"))
    enregistrer_png(cadre_royal(200, 36, 0.86), dossier("panneaux", "plaque_statut.png"))
    enregistrer_png(cadre_royal(400, 240, 0.94, titre_barre=True), dossier("panneaux", "cadre_royal.png"))
    enregistrer_png(cadre_royal(340, 150, 0.94), dossier("panneaux", "cadre_dialogue.png"))
    enregistrer_png(titre_grave("Crédits du royaume", 14), dossier("textures", "titre_credits.png"))
    enregistrer_png(titre_grave("Boutique du royaume", 14), dossier("textures", "titre_boutique.png"))
    enregistrer_png(titre_grave("Les portes du royaume s'ouvrent", 10), dossier("textures", "titre_chargement.png"))
    enregistrer_png(cadre_royal(320, 44, 0.9), dossier("panneaux", "cadre_astuce.png"))
    enregistrer_png(titre_grave("Astuce du royaume", 8), dossier("textures", "titre_astuce.png"))


if __name__ == "__main__":
    main()
