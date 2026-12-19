package fr.citizen.menus;

import net.neoforged.fml.common.Mod;
import net.neoforged.fml.loading.FMLEnvironment;
import net.neoforged.fml.loading.FMLPaths;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Citizen Menus : installe l'interface royale de FancyMenu dans config/fancymenu au lancement du jeu.
 * Ne fait rien sur un serveur dédié.
 */
@Mod(CitizenMenus.MOD_ID)
public final class CitizenMenus {

    public static final String MOD_ID = "citizenmenus";
    public static final Logger LOG = LoggerFactory.getLogger("Citizen Menus");

    public CitizenMenus() {
        if (!FMLEnvironment.dist.isClient()) return;
        try {
            Installateur.installer(FMLPaths.CONFIGDIR.get());
        } catch (Throwable t) {
            // Le jeu doit toujours démarrer, même si l'installation échoue.
            LOG.error("Impossible d'installer l'interface Citizen", t);
        }
    }
}
