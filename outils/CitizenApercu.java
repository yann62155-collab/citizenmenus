package de.keksuccino.fancymenu;

import de.keksuccino.fancymenu.customization.action.ActionRegistry;
import de.keksuccino.konkrete.input.MouseInput;
import net.minecraft.client.Minecraft;
import net.minecraft.client.MouseHandler;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.screens.ConfirmScreen;
import net.minecraft.client.gui.screens.DisconnectedScreen;
import net.minecraft.client.gui.screens.PauseScreen;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.Difficulty;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.common.NeoForge;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.List;

/**
 * Banc d'essai hors écran : ouvre les écrans personnalisés de Citizen, survole et presse des boutons, et prend des captures.
 * Actif uniquement si la variable d'environnement CITIZEN_APERCU vaut "1".
 */
public final class CitizenApercu {

    private static final Logger LOG = LogManager.getLogger("CitizenApercu");
    private static final List<Etape> ETAPES = new ArrayList<>();
    private static int tick = 0;
    private static int prochaine = -1;
    private static int index = 0;
    private static int titreDepuis = -1;

    private record Etape(int attente, Runnable action) {}

    private CitizenApercu() {}

    public static void init() {
        if (!"1".equals(System.getenv("CITIZEN_APERCU"))) return;
        LOG.info("Banc d'essai Citizen actif");
        construire();
        NeoForge.EVENT_BUS.addListener((ClientTickEvent.Post e) -> surTick());
    }

    private static void action(String type, String valeur) {
        var a = ActionRegistry.getAction(type);
        if (a == null) {
            LOG.error("Action introuvable : {}", type);
            return;
        }
        a.execute(valeur);
    }

    private static void capture(String nom) {
        Minecraft mc = Minecraft.getInstance();
        LOG.info("Capture {} (écran : {}, GUI {}x{}, échelle {})", nom,
                mc.screen == null ? "aucun" : mc.screen.getClass().getName(),
                mc.getWindow().getGuiScaledWidth(), mc.getWindow().getGuiScaledHeight(), mc.getWindow().getGuiScale());
        Screenshot.grab(mc.gameDirectory, nom + ".png", mc.getMainRenderTarget(), c -> {});
    }

    /** Place la souris aux coordonnées d'interface données. */
    private static void souris(double guiX, double guiY) {
        Minecraft mc = Minecraft.getInstance();
        double k = (double) mc.getWindow().getScreenWidth() / (double) mc.getWindow().getGuiScaledWidth();
        double ky = (double) mc.getWindow().getScreenHeight() / (double) mc.getWindow().getGuiScaledHeight();
        try {
            Field fx = MouseHandler.class.getDeclaredField("xpos");
            Field fy = MouseHandler.class.getDeclaredField("ypos");
            fx.setAccessible(true);
            fy.setAccessible(true);
            fx.setDouble(mc.mouseHandler, guiX * k);
            fy.setDouble(mc.mouseHandler, guiY * ky);
        } catch (Exception ex) {
            LOG.error("Impossible de déplacer la souris", ex);
        }
    }

    private static void clic(double guiX, double guiY) {
        Minecraft mc = Minecraft.getInstance();
        souris(guiX, guiY);
        if (mc.screen != null) {
            mc.screen.mouseClicked(guiX, guiY, 0);
            mc.screen.mouseReleased(guiX, guiY, 0);
        }
    }

    private static void ajouter(int attente, Runnable r) {
        ETAPES.add(new Etape(attente, r));
    }

    private static void construire() {
        // écran titre (positions en unités d'interface 640x360)
        ajouter(0, () -> souris(600, 200));
        ajouter(40, () -> capture("01_menu_principal"));
        ajouter(5, () -> souris(146, 187));
        ajouter(20, () -> capture("02_menu_survol_options"));
        ajouter(5, () -> { souris(146, 122); MouseInput.mouseHandler_screenLeftMouseDown = true; });
        ajouter(20, () -> capture("03_menu_clic_rejoindre"));
        ajouter(2, () -> { MouseInput.mouseHandler_screenLeftMouseDown = false; souris(104, 300); });
        ajouter(20, () -> capture("04_menu_survol_icone"));
        ajouter(5, () -> clic(146, 187));
        ajouter(40, () -> capture("05_options"));
        ajouter(5, () -> action("opengui", "video_settings_screen"));
        ajouter(40, () -> capture("06_options_video"));
        ajouter(5, () -> action("opengui", "sound_options_screen"));
        ajouter(40, () -> capture("07_options_son"));
        ajouter(5, () -> Minecraft.getInstance().setScreen(new TitleScreen()));
        ajouter(40, () -> clic(146, 161));
        ajouter(60, () -> capture("08_multijoueur"));
        ajouter(5, () -> Minecraft.getInstance().setScreen(new TitleScreen()));
        ajouter(40, () -> clic(146, 239));
        ajouter(60, () -> capture("09_credits"));
        ajouter(5, () -> Minecraft.getInstance().setScreen(new TitleScreen()));
        ajouter(40, () -> clic(146, 213));
        ajouter(60, () -> capture("10_boutique"));
        ajouter(5, () -> Minecraft.getInstance().setScreen(new TitleScreen()));
        ajouter(40, () -> clic(132, 300));
        ajouter(60, () -> capture("11_mods"));
        ajouter(5, () -> action("opengui", "language_select_screen"));
        ajouter(40, () -> capture("12_langue"));
        ajouter(5, () -> Minecraft.getInstance().setScreen(new ConfirmScreen(b -> Minecraft.getInstance().setScreen(new TitleScreen()),
                Component.literal("Quitter le royaume ?"), Component.literal("Votre progression est sauvegardée automatiquement."))));
        ajouter(40, () -> capture("13_confirmation"));
        ajouter(5, () -> Minecraft.getInstance().setScreen(new DisconnectedScreen(new TitleScreen(), Component.literal("Connexion perdue"),
                Component.literal("Le royaume ne répond plus. Réessayez dans quelques instants."))));
        ajouter(40, () -> capture("14_deconnexion"));
        // vraie tentative de connexion au serveur (le compte de développement sera refusé)
        ajouter(5, () -> Minecraft.getInstance().setScreen(new TitleScreen()));
        ajouter(40, () -> clic(146, 122));
        ajouter(6, () -> capture("15_connexion"));
        ajouter(300, () -> capture("16_apres_connexion"));
        // monde solo pour l'écran de chargement et la pause
        ajouter(5, () -> {
            Minecraft mc = Minecraft.getInstance();
            mc.setScreen(new TitleScreen());
            LevelSettings ls = new LevelSettings("Essai Citizen", GameType.CREATIVE, false, Difficulty.PEACEFUL, true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("essai_citizen", ls, WorldOptions.defaultWithRandomSeed(), WorldPresets::createNormalWorldDimensions, new TitleScreen());
        });
        ajouter(30, () -> capture("17_chargement_monde"));
        ajouter(1, () -> attendreMonde());
    }

    private static int attenteMonde = 0;

    private static void attendreMonde() {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null || mc.player == null) {
            attenteMonde++;
            if (attenteMonde % 100 == 0) capture("17_chargement_monde_" + attenteMonde);
            if (attenteMonde < 4000) {
                ETAPES.add(index, new Etape(1, CitizenApercu::attendreMonde));
                return;
            }
            LOG.error("Le monde ne s'est pas chargé à temps");
            mc.stop();
            return;
        }
        ETAPES.add(index, new Etape(60, () -> mc.setScreen(new PauseScreen(true))));
        ETAPES.add(index + 1, new Etape(40, () -> capture("18_pause")));
        ETAPES.add(index + 2, new Etape(5, () -> action("opengui", "options_screen")));
        ETAPES.add(index + 3, new Etape(40, () -> capture("19_options_en_jeu")));
        ETAPES.add(index + 4, new Etape(20, () -> { LOG.info("Banc d'essai Citizen terminé"); mc.stop(); }));
    }

    private static void surTick() {
        tick++;
        Minecraft mc = Minecraft.getInstance();
        if (titreDepuis < 0) {
            if (mc.screen instanceof TitleScreen && mc.getOverlay() == null) {
                titreDepuis = tick;
                LOG.info("Écran titre atteint au tick {}", tick);
            } else if (tick > 20 * 60 * 15) {
                LOG.error("Écran titre jamais atteint");
                mc.stop();
            }
            return;
        }
        if (tick - titreDepuis < 160) return;
        if (index >= ETAPES.size()) return;
        if (prochaine < 0) prochaine = tick + ETAPES.get(index).attente();
        if (tick >= prochaine) {
            Etape e = ETAPES.get(index);
            index++;
            try {
                e.action().run();
            } catch (Throwable t) {
                LOG.error("Étape {} en échec", index, t);
            }
            prochaine = index < ETAPES.size() ? tick + ETAPES.get(index).attente() : -1;
        }
    }
}
