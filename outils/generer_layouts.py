"""Écrit les layouts FancyMenu (format 3.x) de l'interface Citizen et produit des aperçus fidèles aux positions."""
import json
import os

import numpy as np
from PIL import Image

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(RACINE, "src", "main", "resources", "citizenmenus", "config", "fancymenu")
ASSETS = "/config/fancymenu/assets/citizen/"

SERVEUR = "mc312.boxtoplay.com:26861"
SITE = "https://citizenrp.fr"
DISCORD = "https://discord.gg/mZsrzUsygU"
CONDITIONS_BOUTIQUE = "https://citizenrp.fr/boutique-conditions/"

OR_CLAIR = "#F2D27A"
BLANC = "#EEE6D3"
GRIS = "#9AA0AA"


def src(chemin):
    return "[source:local]" + ASSETS + chemin


# ======================================================================= modèle

class Exigence:
    def __init__(self, type_, valeur="", mode="if"):
        self.type = type_
        self.valeur = valeur
        self.mode = mode


SURVOL = "fancymenu_visibility_requirement_is_element_hovered"


class Element:
    compteur = 0

    def __init__(self, ident, x, y, w, h, ancre="top-left", exigences=None, apparition=None, opacite=1.0):
        self.id = ident
        self.x, self.y, self.w, self.h = x, y, w, h
        self.ancre = ancre
        self.exigences = exigences or []
        self.apparition = apparition  # (délai secondes, vitesse) ou None
        self.opacite = opacite
        self.proprietes = {}

    def base(self):
        p = {
            "element_type": self.type,
            "instance_identifier": self.id,
            "appearance_delay": "first_time" if self.apparition else "no_delay",
            "appearance_delay_seconds": str(self.apparition[0]) if self.apparition else "1.0",
            "disappearance_delay": "no_delay",
            "fade_in_v2": "first_time" if self.apparition else "no_fading",
            "fade_in_speed": str(self.apparition[1]) if self.apparition else "1.0",
            "fade_out": "no_fading",
            "base_opacity": str(self.opacite),
            "auto_sizing": "false",
            "sticky_anchor": "false",
            "anchor_point": self.ancre,
            "x": str(self.x),
            "y": str(self.y),
            "width": str(self.w),
            "height": str(self.h),
            "stretch_x": "false",
            "stretch_y": "false",
            "stay_on_screen": "false",
            "enable_parallax": "false",
            "load_once_per_session": "false",
        }
        rc = "rc_" + self.id
        p["element_loading_requirement_container_identifier"] = rc
        instances = "".join(f"req_{self.id}_{i};" for i in range(len(self.exigences)))
        p[f"[loading_requirement_container_meta:{rc}]"] = f"[groups:][instances:{instances}]"
        for i, e in enumerate(self.exigences):
            p[f"[loading_requirement:{e.type}][requirement_mode:{e.mode}][req_id:req_{self.id}_{i}]"] = e.valeur
        return p

    def serialiser(self):
        p = self.base()
        p.update(self.proprietes)
        return p


class Image_(Element):
    type = "image"

    def __init__(self, ident, chemin, x, y, w, h, **kw):
        super().__init__(ident, x, y, w, h, **kw)
        self.chemin = chemin
        self.proprietes.update({
            "source": src(chemin),
            "repeat_texture": "false",
            "nine_slice_texture": "false",
            "restart_animated_on_menu_load": "false",
            "image_tint": "#FFFFFF",
        })


class Bouton(Element):
    type = "custom_button"

    def __init__(self, ident, x, y, w, h, normal, survol, actions, info="", libelle=None, inactif=None, son_clic=True, son_survol=True, **kw):
        super().__init__(ident, x, y, w, h, **kw)
        self.normal, self.survol = normal, survol
        bloc = "bloc_" + ident
        cles = []
        self.proprietes.update({
            "button_element_executable_block_identifier": bloc,
            "backgroundnormal": src(normal),
            "backgroundhovered": src(survol),
            "background_texture_inactive": src(inactif or normal),
            "underline_label_on_hover": "false",
            "transparent_background": "false",
            "restartbackgroundanimations": "true",
            "nine_slice_custom_background": "false",
            "navigatable": "true",
            "description": info.replace("\n", "%n%"),
            "label_shadow": "true",
            "is_template": "false",
        })
        if libelle is not None:
            self.proprietes["label"] = libelle
        else:
            self.proprietes["label"] = ""
        if son_clic:
            self.proprietes["clicksound"] = src("sons/clic_royal.ogg")
        if son_survol:
            self.proprietes["hoversound"] = src("sons/survol_cristal.ogg")
            self.proprietes["hover_sound_volume"] = "0.6"
        for i, (type_action, valeur) in enumerate(actions):
            cle = f"action_{ident}_{i}"
            cles.append(cle)
            self.proprietes[f"[executable_action_instance:{cle}][action_type:{type_action}]"] = valeur
        self.proprietes[f"[executable_block:{bloc}][type:generic]"] = "[executables:" + "".join(c + ";" for c in cles) + "]"
        self.proprietes["widget_active_state_requirement_container_identifier"] = "actif_" + ident
        self.proprietes[f"[loading_requirement_container_meta:actif_{ident}]"] = "[groups:][instances:]"


class Texte(Element):
    type = "text_v2"

    def __init__(self, ident, contenu, x, y, w, h, couleur=BLANC, gras=OR_CLAIR, echelle=1.0, ombre=True, **kw):
        super().__init__(ident, x, y, w, h, **kw)
        self.contenu = contenu
        self.proprietes.update({
            "source": contenu.replace("\n", "%n%"),
            "source_mode": "direct",
            "interactable": "false",
            "auto_line_wrapping": "true",
            "remove_html_breaks": "true",
            "markdown_look": "classic",
            "scale": str(echelle),
            "parse_markdown": "true",
            "markdown_style_text_color": couleur,
            "markdown_style_bold_text_color": gras,
            "markdown_style_text_shadow": "true" if ombre else "false",
        })


class Vanilla(Element):
    type = "vanilla_button"

    def __init__(self, ident, cache=True):
        super().__init__(ident, 0, 0, 0, 0, ancre="vanilla")
        self.cache = cache

    def serialiser(self):
        return {
            "element_type": "vanilla_button",
            "instance_identifier": self.id,
            "is_hidden": "true" if self.cache else "false",
            "anchor_point": "vanilla",
        }


class Layout:
    def __init__(self, fichier, identifiant, echelle_auto=None, derriere_vanilla=False, universel=None, index=0):
        self.fichier = fichier
        self.identifiant = identifiant
        self.echelle_auto = echelle_auto
        self.derriere_vanilla = derriere_vanilla
        self.universel = universel  # liste blanche d'écrans
        self.index = index
        self.fonds = []
        self.decorations = []
        self.elements = []
        self.vanilla = []
        self.entete = None
        self.pied = None
        self.son_ouverture = None
        self.flou_vanilla = False
        self.exigences = []

    def fond_image(self, chemin, parallaxe=0.0, inverse=False):
        n = len(self.fonds)
        p = {
            "instance_identifier": f"fond_{n}",
            "background_type": "image",
            "show_background": "true",
            "image_path": src(chemin),
            "slide": "false",
            "repeat_texture": "false",
            "parallax": "true" if parallaxe > 0 else "false",
            "parallax_intensity_x": str(parallaxe or 0.02),
            "parallax_intensity_y": str(round((parallaxe or 0.02) * 0.6, 4)),
            "invert_parallax": "true" if inverse else "false",
            "restart_animated_on_menu_load": "false",
        }
        self.fonds.append((chemin, parallaxe, p))

    def ecrire(self):
        lignes = ["type = fancymenu_layout", ""]

        def bloc(nom, props):
            lignes.append(nom + " {")
            for k, v in props.items():
                lignes.append(f"  {k} = {v}")
            lignes.append("}")
            lignes.append("")

        meta = {
            "identifier": self.identifiant,
            "render_custom_elements_behind_vanilla": "true" if self.derriere_vanilla else "false",
            "last_edited_time": "1766150000000",
            "is_enabled": "true",
            "widget_identifier_revision": "2",
            "randommode": "false",
            "randomgroup": "1",
            "randomonlyfirsttime": "false",
            "layout_index": str(self.index),
        }
        if self.universel:
            meta["universal_layout_whitelist"] = "".join(s + ";" for s in self.universel)
        rc = "rc_layout_" + os.path.splitext(self.fichier)[0]
        meta["[loading_requirement_container_meta:" + rc + "]"] = "[groups:][instances:" + "".join(f"{rc}_{i};" for i in range(len(self.exigences))) + "]"
        for i, e in enumerate(self.exigences):
            meta[f"[loading_requirement:{e.type}][requirement_mode:{e.mode}][req_id:{rc}_{i}]"] = e.valeur
        bloc("layout-meta", meta)
        if self.echelle_auto:
            bloc("customization", {"action": "setscale", "scale": "1.0"})
            bloc("customization", {"action": "autoscale", "basewidth": str(self.echelle_auto[0]), "baseheight": str(self.echelle_auto[1])})
        for _, _, p in self.fonds:
            bloc("menu_background", p)
        for d in self.decorations:
            bloc("decoration_overlay", d)
        if self.son_ouverture:
            bloc("customization", {"action": "setopenaudio", "path": src(self.son_ouverture)})
        bloc("screen_audio_settings", {
            "open_audio_volume": "0.5", "open_audio_sound_channel": "master",
            "close_audio_volume": "1.0", "close_audio_sound_channel": "master",
        })
        bloc("customization", {"action": "backgroundoptions", "keepaspectratio": "true"})
        sl = {
            "preserve_scroll_list_header_footer_aspect_ratio": "false",
            "render_scroll_list_header_shadow": "false",
            "render_scroll_list_footer_shadow": "false",
            "show_scroll_list_header_footer_preview_in_editor": "false",
            "repeat_scroll_list_header_texture": "true",
            "repeat_scroll_list_footer_texture": "true",
            "show_screen_background_overlay_on_custom_background": "false",
            "apply_vanilla_background_blur": "true" if self.flou_vanilla else "false",
        }
        if self.entete:
            sl["scroll_list_header_texture"] = src(self.entete)
        if self.pied:
            sl["scroll_list_footer_texture"] = src(self.pied)
        bloc("scroll_list_customization", sl)
        bloc("layout_action_executable_blocks", {})
        for e in self.elements:
            bloc("element", e.serialiser())
        for v in self.vanilla:
            bloc("vanilla_button", v.serialiser())
        chemin = os.path.join(CONFIG, "customization", self.fichier)
        os.makedirs(os.path.dirname(chemin), exist_ok=True)
        with open(chemin, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lignes))
        return chemin


# ======================================================================= aides de construction

def bouton_complet(L, ident, x, y, w, h, nom_tex, actions, info, halo, halo_marge=12, etincelle=True, apparition=None, ancre="top-left"):
    """Ajoute au layout : halo de survol, bouton, état cliqué et étincelle."""
    survol = [Exigence(SURVOL, ident)]
    if halo:
        L.elements.append(Image_(ident + "_halo", halo, x - halo_marge, y - halo_marge, w + 2 * halo_marge, h + 2 * halo_marge,
                                 ancre=ancre, exigences=survol))
    L.elements.append(Bouton(ident, x, y, w, h, f"boutons/{nom_tex}_normal.png", f"boutons/{nom_tex}_survol.png", actions, info,
                             ancre=ancre, apparition=apparition))
    L.elements.append(Image_(ident + "_clic", f"boutons/{nom_tex}_clic.png", x, y, w, h, ancre=ancre,
                             exigences=[Exigence(SURVOL, ident), Exigence("mouse_click", "left")]))
    if etincelle:
        t = 12 if h <= 24 else 14
        L.elements.append(Image_(ident + "_etincelle", "animations/etincelle_survol.png", x + w - 7 - t, y + (h - t) // 2, t, t,
                                 ancre=ancre, exigences=survol))


def icone_complete(L, ident, nom, x, y, actions, info, ancre="top-left", apparition=None):
    L.elements.append(Image_(ident + "_halo", "effets/halo_icone.png", x - 8, y - 8, 36, 36, ancre=ancre, exigences=[Exigence(SURVOL, ident)]))
    L.elements.append(Bouton(ident, x, y, 20, 20, f"icones/{nom}_normal.png", f"icones/{nom}_survol.png", actions, info,
                             ancre=ancre, apparition=apparition))


def fonds_royaume(L, image="fonds/royaume_citizen.jpg"):
    L.fond_image(image, 0.025)
    L.fond_image("fonds/vignette_royale.png", 0.0)


def lucioles(L, densite=0.55, couleur="#8FD3FF"):
    L.decorations.append({
        "overlay_type": "fireflies",
        "instance_identifier": "lucioles_" + L.fichier.split(".")[0],
        "show_decoration_overlay": "true",
        "decoration_overlay_layers": "only_background",
        "look": "simple",
        "firefly_unlit_bodies": "false",
        "firefly_group_density": str(densite),
        "firefly_group_amount": "0.6",
        "firefly_group_size": "0.7",
        "firefly_scale": "0.8",
        "firefly_follow_mouse": "false",
        "firefly_landing": "false",
        "firefly_color_hex": couleur,
    })


def etoiles_filantes(L):
    L.decorations.append({
        "overlay_type": "shooting_stars",
        "instance_identifier": "etoiles_" + L.fichier.split(".")[0],
        "show_decoration_overlay": "true",
        "decoration_overlay_layers": "only_background",
    })


EN_LIGNE = "fancymenu_loading_requirement_is_server_online"
TEXTE_TITRE_STATUT = "**Royaume de Citizen**"
TEXTE_EN_LIGNE = "§a● §fServeur en ligne §7· §f{\"placeholder\":\"serverplayercount\",\"values\":{\"ip\":\"" + SERVEUR + "\"}} §7aventuriers"
TEXTE_HORS_LIGNE = "§c● §fServeur injoignable pour le moment"
TEXTE_MOTD = "{\"placeholder\":\"servermotd\",\"values\":{\"ip\":\"" + SERVEUR + "\",\"line\":\"1\"}}"


# ======================================================================= écran titre

def ecran_titre():
    L = Layout("citizen_01_menu_principal.txt", "title_screen", echelle_auto=(640, 360))
    fonds_royaume(L)
    lucioles(L)
    etoiles_filantes(L)

    L.elements.append(Image_("banniere", "panneaux/banniere_royale.png", 36, 0, 220, 336, apparition=(0.0, 1.6)))
    L.elements.append(Image_("lueur_logo", "animations/lueur_logo.png", 26, 2, 240, 100, apparition=(0.2, 1.2)))
    L.elements.append(Image_("logo", "logos/citizen_logo.png", 46, 10, 200, 82, apparition=(0.2, 1.2)))

    # bouton principal
    L.elements.append(Image_("rejoindre_pouls", "animations/halo_rejoindre_pulsant.png", 36, 92, 220, 60, apparition=(0.5, 1.4)))
    bouton_complet(L, "btn_rejoindre", 48, 104, 196, 36, "rejoindre_royaume",
                   [("joinserver", SERVEUR)], "Se connecter directement au royaume de Citizen", "effets/halo_rejoindre.png",
                   apparition=(0.5, 1.4))

    secondaires = [
        ("btn_multijoueur", "multijoueur", [("opengui", "join_multiplayer_screen")], "Ouvrir la liste des serveurs"),
        ("btn_options", "options", [("opengui", "options_screen")], "Réglages du jeu"),
        ("btn_boutique", "boutique", [("opengui", "citizen_boutique")], "Découvrir la boutique du royaume"),
        ("btn_credits", "credits", [("opengui", "citizen_credits")], "Ceux qui font vivre le royaume"),
        ("btn_quitter", "quitter", [("quitgame", "")], "Fermer le jeu"),
    ]
    y = 150
    for i, (ident, tex, actions, info) in enumerate(secondaires):
        bouton_complet(L, ident, 58, y, 176, 22, tex, actions, info, "effets/halo_bouton.png", apparition=(0.65 + 0.08 * i, 1.6))
        y += 26

    # rangée d'icônes (fonctions Minecraft conservées)
    icones = [
        ("ico_solo", "solo", [("opengui", "select_world_screen")], "Mondes solo"),
        ("ico_mods", "mods", [("opengui", "net.neoforged.neoforge.client.gui.ModListScreen")], "Liste des mods"),
        ("ico_langue", "langue", [("opengui", "language_select_screen")], "Langue"),
        ("ico_accessibilite", "accessibilite", [("opengui", "accessibility_options_screen")], "Accessibilité"),
    ]
    x = 94
    for ident, nom, actions, info in icones:
        icone_complete(L, ident, nom, x, 290, actions, info, apparition=(1.1, 1.6))
        x += 28

    # liens en haut à droite
    icone_complete(L, "ico_site", "site", -54, 10, [("openlink", SITE)], "Site du royaume : citizenrp.fr", ancre="top-right", apparition=(1.2, 1.6))
    icone_complete(L, "ico_discord", "discord", -30, 10, [("openlink", DISCORD)], "Rejoindre le Discord de Citizen", ancre="top-right", apparition=(1.2, 1.6))

    # plaque de statut du serveur
    L.elements.append(Image_("plaque_statut", "panneaux/plaque_statut.png", -214, -54, 200, 36, ancre="bottom-right", apparition=(1.0, 1.6)))
    L.elements.append(Texte("texte_statut_titre", TEXTE_TITRE_STATUT, -204, -50, 184, 10, ancre="bottom-right", apparition=(1.0, 1.6), echelle=0.75))
    L.elements.append(Texte("texte_statut_en_ligne", TEXTE_EN_LIGNE, -204, -41, 184, 10, ancre="bottom-right", echelle=0.7,
                            exigences=[Exigence(EN_LIGNE, SERVEUR)]))
    L.elements.append(Texte("texte_statut_hors_ligne", TEXTE_HORS_LIGNE, -204, -41, 184, 10, ancre="bottom-right", echelle=0.7,
                            exigences=[Exigence(EN_LIGNE, SERVEUR, mode="if_not")]))
    L.elements.append(Texte("texte_motd", TEXTE_MOTD, -204, -32, 184, 12, ancre="bottom-right", apparition=(1.0, 1.6), echelle=0.6, couleur="#C9CED8"))

    # version
    L.elements.append(Texte("texte_version",
                            "§7Minecraft {\"placeholder\":\"mcversion\"} · NeoForge {\"placeholder\":\"loaderver\"}",
                            4, -12, 260, 10, ancre="bottom-left", echelle=0.6, couleur=GRIS, apparition=(1.2, 1.6)))

    for v in ("mc_titlescreen_singleplayer_button", "mc_titlescreen_multiplayer_button", "mc_titlescreen_realms_button",
              "mc_titlescreen_options_button", "mc_titlescreen_quit_button", "mc_titlescreen_language_button",
              "mc_titlescreen_accessibility_button", "titlescreen_mods_button", "mc_titlescreen_playdemo_button",
              "minecraft_logo_widget", "minecraft_branding_widget", "minecraft_splash_widget",
              "minecraft_realms_notification_icons_widget"):
        L.vanilla.append(Vanilla(v))
    return L


# ======================================================================= écrans secondaires (universel)

ECRANS_MENUS = [
    "options_screen", "video_settings_screen", "sound_options_screen", "controls_screen", "key_binds_screen",
    "mouse_settings_screen", "language_select_screen", "accessibility_options_screen", "chat_options_screen",
    "skin_customization_screen", "online_options_screen", "pack_selection_screen", "telemetry_info_screen",
    "join_multiplayer_screen", "edit_server_screen", "direct_join_server_screen", "select_world_screen",
    "create_world_screen", "edit_world_screen", "edit_game_rules_screen", "experiments_screen",
    "credits_and_attribution_screen", "safety_screen", "warning_screen",
    "connect_screen", "disconnected_screen", "level_loading_screen", "receiving_level_screen",
    "generic_waiting_screen", "generic_dirt_message_screen", "progress_screen",
    "confirm_screen", "confirm_link_screen", "alert_screen", "popup_screen", "error_screen", "backup_confirm_screen",
    "datapack_load_failure_screen", "out_of_memory_screen",
    "net.neoforged.neoforge.client.gui.ModListScreen",
    "net.neoforged.neoforge.client.gui.ModMismatchDisconnectedScreen",
    "net.neoforged.neoforge.client.gui.LoadingErrorScreen",
]


def interfaces_universel():
    L = Layout("citizen_02_interfaces.txt", "%fancymenu:universal_layout%", universel=ECRANS_MENUS, derriere_vanilla=True)
    # uniquement hors d'un monde : en jeu, les menus laissent voir le monde
    L.exigences.append(Exigence("fancymenu_loading_requirement_is_world_loaded", "", mode="if_not"))
    L.fond_image("fonds/royaume_interfaces.jpg", 0.012)
    L.fond_image("fonds/vignette_royale.png", 0.0)
    lucioles(L, densite=0.35, couleur="#F2D27A")
    L.elements.append(Image_("filigrane_blason", "logos/blason_citizen.png", -40, -40, 32, 32, ancre="bottom-right", opacite=0.35))
    return L


def fenetres_dialogue():
    ecrans = ["confirm_screen", "confirm_link_screen", "alert_screen", "disconnected_screen", "backup_confirm_screen",
              "datapack_load_failure_screen", "error_screen", "net.neoforged.neoforge.client.gui.ModMismatchDisconnectedScreen"]
    couches = []
    for i, e in enumerate(ecrans):
        nom = e.split(".")[-1].lower()
        L = Layout(f"citizen_03_dialogue_{nom}.txt", e, derriere_vanilla=True, index=1)
        L.elements.append(Image_("cadre_dialogue", "panneaux/cadre_dialogue.png", -180, -96, 360, 170, ancre="mid-centered", opacite=0.95))
        couches.append(L)
    return couches


ASTUCES = "/config/fancymenu/assets/citizen/textes/astuces_royaume.txt"
TEXTE_ASTUCE = "^^^\n{\"placeholder\":\"randomtext\",\"values\":{\"source\":\"" + ASTUCES + "\",\"interval\":\"8\"}}\n^^^"


def ecrans_chargement():
    couches = []
    for e in ("connect_screen", "level_loading_screen", "receiving_level_screen", "generic_waiting_screen", "progress_screen"):
        L = Layout(f"citizen_04_chargement_{e}.txt", e, derriere_vanilla=True, index=1)
        fonds_royaume(L, "fonds/royaume_chargement.jpg")
        lucioles(L, densite=0.5)
        L.elements.append(Image_("lueur_logo", "animations/lueur_logo.png", -96, -2, 192, 80, ancre="top-centered"))
        L.elements.append(Image_("logo", "logos/citizen_logo.png", -80, 4, 160, 66, ancre="top-centered"))
        L.elements.append(Image_("titre_chargement", "textures/titre_chargement.png", -88, 70, 176, 11, ancre="top-centered"))
        L.elements.append(Image_("cadre_astuce", "panneaux/cadre_astuce.png", -160, -48, 320, 44, ancre="bottom-centered"))
        L.elements.append(Image_("titre_astuce", "textures/titre_astuce.png", -50, -44, 100, 10, ancre="bottom-centered"))
        L.elements.append(Texte("texte_astuce", TEXTE_ASTUCE, -150, -33, 300, 24, ancre="bottom-centered", echelle=0.75))
        couches.append(L)
    return couches


def pause():
    L = Layout("citizen_05_pause.txt", "pause_screen", derriere_vanilla=True)
    L.elements.append(Image_("voile_pause", "fonds/vignette_royale.png", 0, 0, 10, 10, opacite=0.9))
    L.elements[-1].proprietes["stretch_x"] = "true"
    L.elements[-1].proprietes["stretch_y"] = "true"
    L.elements.append(Image_("blason_pause", "logos/blason_citizen.png", -14, 6, 28, 28, ancre="top-centered", opacite=0.9))
    L.elements.append(Image_("filigrane_blason", "logos/blason_citizen.png", -40, -40, 32, 32, ancre="bottom-right", opacite=0.35))
    return L


def multijoueur():
    L = Layout("citizen_06_multijoueur.txt", "join_multiplayer_screen", index=1)
    bouton_complet(L, "btn_rejoindre_multi", -186, 6, 176, 22, "rejoindre_court", [("joinserver", SERVEUR)],
                   "Rejoindre directement le royaume de Citizen", "effets/halo_bouton.png", ancre="top-right", etincelle=False)
    return L


# ======================================================================= écrans personnalisés (crédits, boutique)

def ecran_cadre(fichier, ident, titre_tex, texte, boutons, extra=None):
    L = Layout(fichier, ident, echelle_auto=(640, 360))
    L.fond_image("fonds/royaume_interfaces.jpg", 0.012)
    L.fond_image("fonds/vignette_royale.png", 0.0)
    lucioles(L, densite=0.4)
    L.elements.append(Image_("cadre", "panneaux/cadre_royal.png", -200, -130, 400, 240, ancre="mid-centered", apparition=(0.0, 2.0)))
    L.elements.append(Image_("titre", titre_tex, -120, -122, 240, 16, ancre="mid-centered", apparition=(0.1, 2.0)))
    L.elements.append(Texte("texte", texte, -176, -92, 352, 110, ancre="mid-centered", echelle=0.9, apparition=(0.2, 2.0)))
    if extra:
        extra(L)
    n = len(boutons)
    total = n * 176 + (n - 1) * 8 if n > 1 else 176
    x = -total // 2
    for ident_b, tex, actions, info in boutons:
        bouton_complet(L, ident_b, x, 74, 176, 22, tex, actions, info, "effets/halo_bouton.png", ancre="mid-centered", apparition=(0.3, 2.0))
        x += 184
    return L


TEXTE_CREDITS = """^^^
Serveur RP médiéval-fantastique · Saison 2

**Fondateur et administration** — Ishawakiii
**Mods Citizen** — L'équipe Citizen
**Communauté** — Merci à tous les aventuriers du royaume
**Mods du pack** — Merci à leurs créateurs (voir Mods)
**Interface** — FancyMenu par Keksuccino
**Typographie** — Cinzel par Natanael Gama (SIL OFL)
^^^"""

TEXTE_BOUTIQUE = """^^^
La boutique du royaume s'ouvre **en jeu**, avec la touche **F6**.

Rejoignez le royaume pour découvrir les offres du moment.
Les conditions de vente sont consultables sur citizenrp.fr.
^^^"""


def credits():
    def blason(L):
        L.elements.append(Image_("blason", "logos/blason_citizen.png", -28, 2, 56, 56, ancre="mid-centered", opacite=0.85, apparition=(0.3, 2.0)))
    return ecran_cadre("citizen_07_credits.txt", "citizen_credits", "textures/titre_credits.png", TEXTE_CREDITS, [
        ("btn_retour_credits", "retour", [("back_to_last_screen", "")], "Revenir au menu"),
    ], extra=blason)


def boutique():
    def rejoindre(L):
        L.elements.append(Image_("rejoindre_pouls", "animations/halo_rejoindre_pulsant.png", -110, -20, 220, 60, ancre="mid-centered", apparition=(0.3, 2.0)))
        bouton_complet(L, "btn_rejoindre_boutique", -98, -8, 196, 36, "rejoindre_royaume", [("joinserver", SERVEUR)],
                       "Se connecter au royaume pour ouvrir la boutique (touche F6)", "effets/halo_rejoindre.png",
                       ancre="mid-centered", apparition=(0.3, 2.0))
    return ecran_cadre("citizen_08_boutique.txt", "citizen_boutique", "textures/titre_boutique.png", TEXTE_BOUTIQUE, [
        ("btn_retour_boutique", "retour", [("back_to_last_screen", "")], "Revenir au menu"),
        ("btn_conditions", "conditions", [("openlink", CONDITIONS_BOUTIQUE)], "Conditions de la boutique sur citizenrp.fr"),
    ], extra=rejoindre)


def tous():
    couches = [ecran_titre(), interfaces_universel(), pause(), multijoueur(), credits(), boutique()]
    couches += fenetres_dialogue()
    couches += ecrans_chargement()
    return couches


# ======================================================================= fichiers de configuration

def ecrire_guis():
    lignes = ["type = custom_gui_screens", "", "overridden_screens {", "}", ""]
    for ident, titre in (("citizen_credits", "Crédits du royaume"), ("citizen_boutique", "Boutique du royaume")):
        lignes += [
            "custom_gui {",
            f"  identifier = {ident}",
            f"  title = {titre}",
            "  allow_esc = true",
            "  transparent_world_background = false",
            "  transparent_world_background_overlay = false",
            "  pause_game = true",
            "  popup_mode = false",
            "  popup_mode_background_overlay = false",
            "}",
            "",
        ]
    with open(os.path.join(CONFIG, "custom_gui_screens.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lignes))


S = "net.minecraft.client.gui.screens."
CLASSES = {
    "title_screen": S + "TitleScreen", "pause_screen": S + "PauseScreen",
    "options_screen": S + "options.OptionsScreen", "video_settings_screen": S + "options.VideoSettingsScreen",
    "sound_options_screen": S + "options.SoundOptionsScreen", "controls_screen": S + "options.controls.ControlsScreen",
    "key_binds_screen": S + "options.controls.KeyBindsScreen", "mouse_settings_screen": S + "options.MouseSettingsScreen",
    "language_select_screen": S + "options.LanguageSelectScreen", "accessibility_options_screen": S + "options.AccessibilityOptionsScreen",
    "chat_options_screen": S + "options.ChatOptionsScreen", "skin_customization_screen": S + "options.SkinCustomizationScreen",
    "online_options_screen": S + "options.OnlineOptionsScreen", "pack_selection_screen": S + "packs.PackSelectionScreen",
    "telemetry_info_screen": S + "telemetry.TelemetryInfoScreen", "join_multiplayer_screen": S + "multiplayer.JoinMultiplayerScreen",
    "edit_server_screen": S + "EditServerScreen", "direct_join_server_screen": S + "DirectJoinServerScreen",
    "select_world_screen": S + "worldselection.SelectWorldScreen", "create_world_screen": S + "worldselection.CreateWorldScreen",
    "edit_world_screen": S + "worldselection.EditWorldScreen", "edit_game_rules_screen": S + "worldselection.EditGameRulesScreen",
    "experiments_screen": S + "worldselection.ExperimentsScreen", "credits_and_attribution_screen": S + "CreditsAndAttributionScreen",
    "safety_screen": S + "multiplayer.SafetyScreen", "warning_screen": S + "multiplayer.WarningScreen",
    "connect_screen": S + "ConnectScreen", "disconnected_screen": S + "DisconnectedScreen",
    "level_loading_screen": S + "LevelLoadingScreen", "receiving_level_screen": S + "ReceivingLevelScreen",
    "generic_waiting_screen": S + "GenericWaitingScreen", "generic_dirt_message_screen": S + "GenericMessageScreen",
    "progress_screen": S + "ProgressScreen", "confirm_screen": S + "ConfirmScreen", "confirm_link_screen": S + "ConfirmLinkScreen",
    "alert_screen": S + "AlertScreen", "popup_screen": "net.minecraft.client.gui.components.PopupScreen",
    "error_screen": S + "ErrorScreen", "backup_confirm_screen": S + "BackupConfirmScreen",
    "datapack_load_failure_screen": S + "DatapackLoadFailureScreen", "out_of_memory_screen": S + "OutOfMemoryScreen",
}


def ecrire_ecrans_actives():
    """FancyMenu n'applique un layout qu'aux écrans dont la personnalisation est activée (customizablemenus.txt)."""
    ecrans = []
    for L in tous():
        cibles = L.universel if L.universel else [L.identifiant]
        for e in cibles:
            if e in ("citizen_credits", "citizen_boutique"):
                continue
            c = e if "." in e else CLASSES[e]
            if c not in ecrans:
                ecrans.append(c)
    lignes = ["type = customizablemenus", ""]
    for c in ecrans:
        lignes += [c + " {", "}", ""]
    with open(os.path.join(CONFIG, "customizablemenus.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lignes))


def ecrire_options():
    def s(k, v):
        return f"S:{k} = '{v}';"

    def b(k, v):
        return f"B:{k} = '{'true' if v else 'false'}';"

    def i(k, v):
        return f"I:{k} = '{v}';"

    def fl(k, v):
        return f"F:{k} = '{v}';"

    texte = [
        "##[general]",
        b("play_vanilla_menu_music", True),
        "",
        "##[customization]",
        b("advanced_customization_mode", False),
        b("show_customization_overlay", False),
        b("modpack_mode", True),
        "",
        "##[window]",
        b("show_custom_window_icon", True),
        s("custom_window_icon_16", ASSETS + "icones/fenetre_16.png"),
        s("custom_window_icon_32", ASSETS + "icones/fenetre_32.png"),
        s("custom_window_icon_macos", ASSETS + "icones/fenetre_macos.icns"),
        s("custom_window_title", "Citizen - Royaume RP"),
        "",
        "##[global_customizations]",
        s("global_button_background_normal", src("textures/bouton_vanilla_normal.png")),
        s("global_button_background_hover", src("textures/bouton_vanilla_survol.png")),
        s("global_button_background_inactive", src("textures/bouton_vanilla_inactif.png")),
        b("global_button_background_transparent", False),
        b("global_button_background_nine_slice", True),
        i("global_button_background_nine_slice_border_top", 4),
        i("global_button_background_nine_slice_border_right", 4),
        i("global_button_background_nine_slice_border_bottom", 4),
        i("global_button_background_nine_slice_border_left", 4),
        s("global_button_label_base_color", BLANC),
        s("global_button_label_hover_color", OR_CLAIR),
        b("global_button_label_shadow", True),
        s("global_slider_background", src("textures/curseur_fond.png")),
        b("global_slider_background_nine_slice", True),
        i("global_slider_background_nine_slice_border_top", 3),
        i("global_slider_background_nine_slice_border_right", 3),
        i("global_slider_background_nine_slice_border_bottom", 3),
        i("global_slider_background_nine_slice_border_left", 3),
        s("global_slider_label_base_color", BLANC),
        s("global_slider_label_hover_color", OR_CLAIR),
        s("global_slider_handle_normal", src("textures/curseur_poignee_normal.png")),
        s("global_slider_handle_hover", src("textures/curseur_poignee_survol.png")),
        s("global_slider_handle_inactive", src("textures/curseur_poignee_inactif.png")),
        b("global_slider_handle_nine_slice", False),
        s("global_button_click_sound", src("sons/clic_royal.ogg")),
        fl("global_button_click_sound_volume", 0.8),
        "",
        "##[tutorial]",
        b("show_welcome_screen", False),
        "",
    ]
    with open(os.path.join(CONFIG, "options.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(texte))


def main():
    dossier_layouts = os.path.join(CONFIG, "customization")
    if os.path.isdir(dossier_layouts):
        for f in os.listdir(dossier_layouts):
            os.remove(os.path.join(dossier_layouts, f))
    for L in tous():
        L.ecrire()
    ecrire_guis()
    ecrire_options()
    ecrire_ecrans_actives()


if __name__ == "__main__":
    main()
