"""Vérifie le pack FancyMenu Citizen à partir du code source de FancyMenu 3.11.2 et produit des aperçus.

Usage : python3 verifier_pack.py <dossier source FancyMenu>
"""
import glob
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(RACINE, "src", "main", "resources", "citizenmenus")
CONFIG = os.path.join(PACK, "config", "fancymenu")


# ---------------------------------------------------------------- lecture fidèle au PropertiesParser de FancyMenu

def lire_ensemble(chemin):
    texte = open(chemin, encoding="utf-8").read().replace("\r", "\n")
    type_ = None
    conteneurs = []
    courant = None
    dedans = False
    for ligne in texte.split("\n"):
        compact = re.sub(r"[\s\u00a0\u2000-\u200b\u2028\u2029\u202f\u205f\u3000]+", "", ligne)
        if compact.startswith("type=") and not dedans:
            type_ = compact.split("=", 1)[1]
            continue
        if compact.endswith("{"):
            if dedans:
                raise ValueError(f"{chemin}: conteneur non fermé avant '{ligne}'")
            dedans = True
            courant = (compact.split("{")[0], {})
            continue
        if compact.startswith("}") and dedans:
            conteneurs.append(courant)
            dedans = False
            continue
        if dedans and "=" in compact:
            valeur = ligne.split("=", 1)[1]
            if valeur.startswith(" "):
                valeur = valeur[1:]
            cle = compact.split("=", 1)[0]
            if cle in courant[1]:
                raise ValueError(f"{chemin}: clé en double '{cle}' dans {courant[0]}")
            courant[1][cle] = valeur
    if dedans:
        raise ValueError(f"{chemin}: dernier conteneur non fermé")
    return type_, conteneurs


# ---------------------------------------------------------------- connaissances extraites du code source

def extraire(source):
    java = glob.glob(os.path.join(source, "common/src/main/java/**/*.java"), recursive=True)
    contenu = {f: open(f, encoding="utf-8", errors="ignore").read() for f in java}
    tout = "\n".join(contenu.values())

    def chaines_dans(motif_dossier, regex):
        r = set()
        for f, t in contenu.items():
            if motif_dossier in f.replace("\\", "/"):
                r.update(re.findall(regex, t))
        return r

    cles = set()
    for regex in (r'getValue\("([a-z0-9_]+)"\)', r'Property\(\s*"([a-z0-9_]+)"', r'Property\([A-Za-z0-9_.]*\.class,\s*"([a-z0-9_]+)"',
                  r'putProperty\("([a-z0-9_]+)"', r'hasProperty\("([a-z0-9_]+)"'):
        cles.update(re.findall(regex, tout))
    cles.update(re.findall(r'LOOK_KEY = "([a-z_]+)"', tout))
    # clés des réglages de sons des widgets : <clé>_volume / <clé>_channel
    for k in re.findall(r'new WidgetSoundSettings\(this, "([a-z_]+)"\)', tout):
        cles.update({k + "_volume", k + "_channel"})
    # options de style Markdown
    for k in re.findall(r'this\.(?:color|optionalColor|bool|size|mode|font|factor|number|wholeNumber|thickness)\("([a-z0-9_]+)"', tout):
        cles.add("markdown_style_" + k)

    actions = chaines_dans("/customization/action/actions/", r'super\("([a-z0-9_]+)"\)')
    exigences = chaines_dans("/customization/requirement/requirements/", r'super\("([a-z0-9_]+)"\)')
    elements = chaines_dans("/customization/element/elements/", r'super\("([a-z0-9_]+)"\)')
    fonds = chaines_dans("/customization/background/backgrounds/", r'super\("([a-z0-9_]+)"\)')
    decorations = chaines_dans("/customization/decorationoverlay/overlays/", r'super\("([a-z0-9_]+)"\)')
    ecrans = set(re.findall(r'register\("([a-z_]+)", ', contenu[[f for f in contenu if f.endswith("UniversalScreenIdentifierRegistry.java")][0]]))
    options = set(re.findall(r'new Option<>\(config, "([a-z0-9_]+)"', contenu[[f for f in contenu if f.endswith("/Options.java") or f.endswith("\\Options.java")][0]]))
    widgets = set(re.findall(r'"(mc_titlescreen_[a-z_]+|minecraft_[a-z_]+_widget)"', tout)) | {"titlescreen_mods_button"}
    return dict(cles=cles, actions=actions, exigences=exigences, elements=elements, fonds=fonds,
                decorations=decorations, ecrans=ecrans, options=options, widgets=widgets)


CLES_META_LAYOUT = {"identifier", "render_custom_elements_behind_vanilla", "last_edited_time", "is_enabled", "widget_identifier_revision",
                    "randommode", "randomgroup", "randomonlyfirsttime", "layout_index", "universal_layout_whitelist",
                    "universal_layout_blacklist", "custom_menu_title"}
CLES_BASE = {"element_type", "instance_identifier", "appearance_delay", "appearance_delay_seconds", "disappearance_delay", "fade_in_v2",
             "fade_in_speed", "fade_out", "base_opacity", "auto_sizing", "sticky_anchor", "anchor_point", "x", "y", "width", "height",
             "stretch_x", "stretch_y", "stay_on_screen", "enable_parallax", "load_once_per_session",
             "element_loading_requirement_container_identifier"}
ANCRES = {"top-left", "mid-left", "bottom-left", "top-centered", "mid-centered", "bottom-centered", "top-right", "mid-right", "bottom-right", "vanilla", "element"}


def ressource(valeur, erreurs, contexte):
    if not valeur.startswith("[source:local]"):
        erreurs.append(f"{contexte}: source non locale '{valeur}'")
        return None
    chemin = os.path.join(PACK, valeur[len("[source:local]"):].lstrip("/"))
    if not os.path.isfile(chemin):
        erreurs.append(f"{contexte}: fichier introuvable {valeur}")
        return None
    if chemin.lower().endswith((".png", ".jpg")):
        try:
            Image.open(chemin).verify()
        except Exception as ex:
            erreurs.append(f"{contexte}: image illisible {valeur} ({ex})")
    return chemin


def verifier(source):
    k = extraire(source)
    erreurs, utilises = [], set()
    guis = set()
    type_, cs = lire_ensemble(os.path.join(CONFIG, "custom_gui_screens.txt"))
    assert type_ == "custom_gui_screens", type_
    for nom, p in cs:
        if nom == "custom_gui":
            guis.add(p["identifier"])

    for f in sorted(glob.glob(os.path.join(CONFIG, "customization", "*.txt"))):
        nomf = os.path.basename(f)
        type_, conteneurs = lire_ensemble(f)
        if type_ != "fancymenu_layout":
            erreurs.append(f"{nomf}: type {type_}")
        ids = set()
        for nom, p in conteneurs:
            ctx = f"{nomf}/{nom}/{p.get('instance_identifier', p.get('action', ''))}"
            if nom == "layout-meta":
                ident = p["identifier"]
                if ident != "%fancymenu:universal_layout%" and ident not in k["ecrans"] and ident not in guis and "." not in ident:
                    erreurs.append(f"{ctx}: écran inconnu {ident}")
                for e in p.get("universal_layout_whitelist", "").split(";"):
                    if e and e not in k["ecrans"] and "." not in e:
                        erreurs.append(f"{ctx}: écran de liste blanche inconnu {e}")
                for cle in p:
                    if cle.startswith("[loading_requirement:"):
                        typ = cle.split("[loading_requirement:")[1].split("]")[0]
                        if typ not in k["exigences"]:
                            erreurs.append(f"{ctx}: exigence de layout inconnue {typ}")
                    elif cle not in CLES_META_LAYOUT and not cle.startswith("[loading_requirement_container_meta:"):
                        erreurs.append(f"{ctx}: clé meta inconnue {cle}")
            elif nom == "menu_background":
                if p["background_type"] not in k["fonds"]:
                    erreurs.append(f"{ctx}: type de fond inconnu")
                utilises.add(ressource(p["image_path"], erreurs, ctx))
                for cle in p:
                    if cle not in k["cles"] and cle not in ("background_type", "instance_identifier"):
                        erreurs.append(f"{ctx}: clé de fond inconnue {cle}")
            elif nom == "decoration_overlay":
                if p["overlay_type"] not in k["decorations"]:
                    erreurs.append(f"{ctx}: décoration inconnue {p['overlay_type']}")
                for cle in p:
                    if cle not in k["cles"] and cle not in ("overlay_type", "instance_identifier", "look"):
                        erreurs.append(f"{ctx}: clé de décoration inconnue {cle}")
            elif nom == "customization":
                if p.get("action") == "setopenaudio":
                    utilises.add(ressource(p["path"], erreurs, ctx))
            elif nom == "vanilla_button":
                if p["instance_identifier"] not in k["widgets"]:
                    erreurs.append(f"{ctx}: widget vanilla inconnu")
            elif nom == "element":
                t = p["element_type"]
                if t not in k["elements"]:
                    erreurs.append(f"{ctx}: type d'élément inconnu {t}")
                if p["instance_identifier"] in ids:
                    erreurs.append(f"{ctx}: identifiant en double")
                ids.add(p["instance_identifier"])
                if p["anchor_point"] not in ANCRES:
                    erreurs.append(f"{ctx}: ancre inconnue")
                blocs, actions_decl, meta_rc, req_decl = {}, set(), {}, set()
                for cle, val in p.items():
                    if cle.startswith("[executable_block:"):
                        bid = cle.split("[executable_block:")[1].split("]")[0]
                        blocs[bid] = [x for x in val.split("[executables:")[1].split("]")[0].split(";") if x]
                    elif cle.startswith("[executable_action_instance:"):
                        aid = cle.split("[executable_action_instance:")[1].split("]")[0]
                        typ = cle.split("[action_type:")[1].split("]")[0]
                        if typ not in k["actions"]:
                            erreurs.append(f"{ctx}: action inconnue {typ}")
                        actions_decl.add(aid)
                        if typ == "openlink" and not val.startswith("https://"):
                            erreurs.append(f"{ctx}: lien refusé par FancyMenu {val}")
                        if typ == "opengui" and val not in k["ecrans"] and val not in guis and "." not in val:
                            erreurs.append(f"{ctx}: écran à ouvrir inconnu {val}")
                    elif cle.startswith("[loading_requirement_container_meta:"):
                        rc = cle.split(":", 1)[1].rstrip("]")
                        meta_rc[rc] = [x for x in val.split("[instances:")[1].split("]")[0].split(";") if x]
                    elif cle.startswith("[loading_requirement:"):
                        typ = cle.split("[loading_requirement:")[1].split("]")[0]
                        if typ not in k["exigences"]:
                            erreurs.append(f"{ctx}: exigence inconnue {typ}")
                        req_decl.add(cle.split("[req_id:")[1].split("]")[0])
                        if typ.endswith("is_element_hovered") and val not in [c[1].get("instance_identifier") for c in conteneurs]:
                            erreurs.append(f"{ctx}: survol d'un élément absent {val}")
                    elif cle not in k["cles"] and cle not in CLES_BASE:
                        erreurs.append(f"{ctx}: clé inconnue {cle}")
                if "button_element_executable_block_identifier" in p:
                    b = p["button_element_executable_block_identifier"]
                    if b not in blocs:
                        erreurs.append(f"{ctx}: bloc d'actions absent")
                    else:
                        for a in blocs[b]:
                            if a not in actions_decl:
                                erreurs.append(f"{ctx}: action référencée absente {a}")
                        if not blocs[b]:
                            erreurs.append(f"{ctx}: bouton sans action")
                for cle in ("element_loading_requirement_container_identifier", "widget_active_state_requirement_container_identifier"):
                    if cle in p and p[cle] not in meta_rc:
                        erreurs.append(f"{ctx}: conteneur d'exigences absent {p[cle]}")
                for rc, inst in meta_rc.items():
                    for i in inst:
                        if i not in req_decl:
                            erreurs.append(f"{ctx}: exigence référencée absente {i}")
                if t == "text_v2":
                    for chemin in re.findall(r'(/config/fancymenu/assets/[^"\\]+)', p.get("source", "")):
                        utilises.add(ressource("[source:local]" + chemin, erreurs, ctx))
                for cle in ("source", "backgroundnormal", "backgroundhovered", "background_texture_inactive", "clicksound", "hoversound"):
                    if cle in p and (t != "text_v2" or cle != "source"):
                        utilises.add(ressource(p[cle], erreurs, ctx))
            elif nom in ("screen_audio_settings", "scroll_list_customization", "layout_action_executable_blocks"):
                for cle in ("scroll_list_header_texture", "scroll_list_footer_texture"):
                    if cle in p:
                        utilises.add(ressource(p[cle], erreurs, ctx))
            else:
                erreurs.append(f"{ctx}: conteneur inattendu {nom}")

    # options.txt (format Konkrete)
    cles_opt = set()
    categorie = None
    for ligne in open(os.path.join(CONFIG, "options.txt"), encoding="utf-8"):
        ligne = ligne.rstrip("\n")
        if ligne.startswith("##["):
            categorie = ligne[3:-1]
            continue
        m = re.match(r"^([SBIFLD]):([a-z0-9_]+) = '(.*)';$", ligne)
        if ligne and not m:
            erreurs.append(f"options.txt: ligne invalide {ligne}")
            continue
        if m:
            cle, val = m.group(2), m.group(3)
            cles_opt.add(cle)
            if cle not in k["options"]:
                erreurs.append(f"options.txt: option inconnue {cle}")
            if val.startswith("[source:local]"):
                utilises.add(ressource(val, erreurs, "options.txt/" + cle))
            elif val.startswith("/config/"):
                utilises.add(ressource("[source:local]" + val, erreurs, "options.txt/" + cle))

    # ressources non utilisées
    toutes = {os.path.normpath(p) for p in glob.glob(os.path.join(CONFIG, "assets", "**", "*.*"), recursive=True)}
    inutiles = sorted(toutes - {os.path.normpath(u) for u in utilises if u})
    return erreurs, inutiles, k


# ---------------------------------------------------------------- aperçus

def apercu(fichier_layout, sortie, survol=(), clic=(), largeur=1920, gui=(640, 360), avec_vanilla=None):
    """Dessine un écran comme FancyMenu le placerait (fonds couvrants, éléments ancrés)."""
    _, conteneurs = lire_ensemble(fichier_layout)
    W, H = gui
    k = largeur / W
    img = Image.new("RGBA", (int(W * k), int(H * k)), (0, 0, 0, 255))
    if avec_vanilla:
        img.alpha_composite(avec_vanilla.resize(img.size))
    for nom, p in conteneurs:
        if nom == "menu_background":
            im = Image.open(os.path.join(PACK, p["image_path"].split("]", 1)[1].lstrip("/"))).convert("RGBA")
            r = max(img.width / im.width, img.height / im.height)
            im = im.resize((int(im.width * r + 0.5), int(im.height * r + 0.5)), Image.LANCZOS)
            img.alpha_composite(im, ((img.width - im.width) // 2, (img.height - im.height) // 2))
    police_ = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", int(7 * k))
    police_g = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(7 * k))
    for nom, p in conteneurs:
        if nom != "element":
            continue
        ox = {"left": 0, "centered": W // 2, "right": W}
        oy = {"top": 0, "mid": H // 2, "bottom": H}
        v, hz = p["anchor_point"].split("-")
        x, y = ox[hz] + int(p["x"]), oy[v] + int(p["y"])
        w, h = int(p["width"]), int(p["height"])
        if p.get("stretch_x") == "true":
            x, w = 0, W
        if p.get("stretch_y") == "true":
            y, h = 0, H
        reqs = [(c, v_) for c, v_ in p.items() if c.startswith("[loading_requirement:")]
        visible = True
        for c, v_ in reqs:
            if "is_server_online" in c:
                visible &= ("if_not" not in c)
            if "is_element_hovered" in c:
                visible &= v_ in survol or v_ in clic
            if "mouse_click" in c:
                visible &= any(v_2 in clic for c2, v_2 in reqs if "is_element_hovered" in c2)
        if not visible:
            continue
        t = p["element_type"]
        op = float(p.get("base_opacity", "1"))
        if t in ("image", "custom_button"):
            if t == "image":
                ch = p["source"]
            else:
                ch = p["backgroundhovered"] if p["instance_identifier"] in survol or p["instance_identifier"] in clic else p["backgroundnormal"]
            im = Image.open(os.path.join(PACK, ch.split("]", 1)[1].lstrip("/")))
            if getattr(im, "n_frames", 1) > 1:
                im.seek(im.n_frames // 2)
            im = im.convert("RGBA").resize((max(1, int(w * k)), max(1, int(h * k))), Image.LANCZOS)
            if op < 1:
                a = im.getchannel("A").point(lambda v: int(v * op))
                im.putalpha(a)
            img.alpha_composite(im, (int(x * k), int(y * k)))
        elif t == "text_v2":
            d = ImageDraw.Draw(img)
            texte = p["source"].replace("%n%", "\n")
            texte = re.sub(r'\{"placeholder":"serverstatus"[^}]*\}\}', "§aOnline", texte)
            texte = re.sub(r'\{"placeholder":"serverplayercount"[^}]*\}\}', "18/60", texte)
            texte = re.sub(r'\{"placeholder":"servermotd"[^}]*\}\}', "CITIZEN | S2 | VOTRE SURVIE ! OUVERT JUSQUE : 00h30", texte)
            texte = re.sub(r'\{"placeholder":"randomtext"[^}]*\}\}', "Rejoignez une guilde pour explorer les donjons de guilde et partager vos trésors.", texte)
            texte = texte.replace('{"placeholder":"mcversion"}', "1.21.1").replace('{"placeholder":"loaderver"}', "21.1.215")
            ech = float(p.get("scale", "1"))
            f1 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", max(6, int(7 * k * ech)))
            f2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", max(6, int(7 * k * ech)))
            yy = y * k
            centre = False
            for ligne in texte.split("\n"):
                if ligne.strip() == "^^^":
                    centre = not centre
                    continue
                segs = re.split(r"(\*\*[^*]+\*\*)", ligne)
                largeur_l = sum(d.textlength(re.sub("§.", "", s.strip("*")), font=f2 if s.startswith("**") else f1) for s in segs)
                xx = (x * k + (w * k - largeur_l) / 2) if centre else x * k
                for s in segs:
                    gras = s.startswith("**")
                    s = s.strip("*")
                    for morceau in re.split(r"(§.)", s):
                        if not morceau:
                            continue
                        if morceau.startswith("§"):
                            continue
                        coul = p.get("markdown_style_bold_text_color" if gras else "markdown_style_text_color", "#FFFFFF")
                        couleur = tuple(int(coul[i:i + 2], 16) for i in (1, 3, 5)) + (255,)
                        fnt = f2 if gras else f1
                        d.text((xx + k * 0.8 * ech, yy + k * 0.8 * ech), morceau, font=fnt, fill=(20, 20, 20, 255))
                        d.text((xx, yy), morceau, font=fnt, fill=couleur)
                        xx += d.textlength(morceau, font=fnt)
                yy += 10 * k * ech
    img.convert("RGB").save(sortie, quality=90)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    source = sys.argv[1]
    erreurs, inutiles, k = verifier(source)
    print(f"Actions connues : {len(k['actions'])}, exigences : {len(k['exigences'])}, écrans : {len(k['ecrans'])}, options : {len(k['options'])}")
    print("ERREURS :" if erreurs else "Aucune erreur.")
    for e in erreurs:
        print("  -", e)
    print("Ressources non utilisées :" if inutiles else "Toutes les ressources sont utilisées.")
    for i in inutiles:
        print("  -", os.path.relpath(i, CONFIG))
    ap = os.path.join(RACINE, "build", "apercus")
    os.makedirs(ap, exist_ok=True)
    cz = os.path.join(CONFIG, "customization")
    apercu(os.path.join(cz, "citizen_01_menu_principal.txt"), os.path.join(ap, "menu_principal.jpg"))
    apercu(os.path.join(cz, "citizen_01_menu_principal.txt"), os.path.join(ap, "menu_principal_survol.jpg"),
           survol=("btn_options", "ico_langue", "ico_discord"), clic=("btn_rejoindre",))
    apercu(os.path.join(cz, "citizen_07_credits.txt"), os.path.join(ap, "credits.jpg"))
    apercu(os.path.join(cz, "citizen_04_chargement_connect_screen.txt"), os.path.join(ap, "chargement.jpg"), gui=(480, 270))
    apercu(os.path.join(cz, "citizen_08_boutique.txt"), os.path.join(ap, "boutique.jpg"), survol=("btn_conditions",))
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main())
