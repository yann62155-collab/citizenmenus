package fr.citizen.menus;

import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Copie les fichiers de l'interface (rangés dans le .jar sous /citizenmenus/config/) vers le dossier config du jeu.
 *
 * - Nouvelle version de l'interface : tous les fichiers sont réécrits et ceux qui n'existent plus sont retirés.
 * - Même version : seuls les fichiers manquants sont remis (FancyMenu complète lui-même options.txt).
 */
final class Installateur {

    private static final String RACINE = "/citizenmenus/";
    private static final String ETAT = "fancymenu/.citizenmenus";

    private Installateur() {}

    static void installer(Path dossierConfig) throws Exception {
        List<String> index = lireIndex();
        Map<String, byte[]> fichiers = new LinkedHashMap<>();
        MessageDigest md = MessageDigest.getInstance("SHA-1");
        for (String chemin : index) {
            byte[] contenu = lireRessource(RACINE + "config/" + chemin);
            if (contenu == null) {
                CitizenMenus.LOG.warn("Fichier absent du .jar : {}", chemin);
                continue;
            }
            fichiers.put(chemin, contenu);
            md.update(chemin.getBytes(StandardCharsets.UTF_8));
            md.update(contenu);
        }
        String version = HexFormat.of().formatHex(md.digest());

        Path etat = dossierConfig.resolve(ETAT);
        List<String> ancienneListe = new ArrayList<>();
        String ancienneVersion = "";
        if (Files.isRegularFile(etat)) {
            List<String> lignes = Files.readAllLines(etat, StandardCharsets.UTF_8);
            if (!lignes.isEmpty()) {
                ancienneVersion = lignes.get(0).trim();
                ancienneListe.addAll(lignes.subList(1, lignes.size()));
            }
        }
        boolean miseAJour = !version.equals(ancienneVersion);

        int ecrits = 0;
        for (Map.Entry<String, byte[]> f : fichiers.entrySet()) {
            Path cible = sur(dossierConfig, f.getKey());
            if (miseAJour || !Files.exists(cible)) {
                Files.createDirectories(cible.getParent());
                Path tmp = cible.resolveSibling(cible.getFileName() + ".tmp");
                Files.write(tmp, f.getValue());
                Files.move(tmp, cible, StandardCopyOption.REPLACE_EXISTING);
                ecrits++;
            }
        }

        int retires = 0;
        if (miseAJour) {
            for (String ancien : ancienneListe) {
                if (ancien.isBlank() || fichiers.containsKey(ancien)) continue;
                Path cible = sur(dossierConfig, ancien);
                if (Files.deleteIfExists(cible)) retires++;
            }
            List<String> lignes = new ArrayList<>();
            lignes.add(version);
            lignes.addAll(fichiers.keySet());
            Files.createDirectories(etat.getParent());
            Files.write(etat, lignes, StandardCharsets.UTF_8);
        }

        if (miseAJour) {
            CitizenMenus.LOG.info("Interface Citizen installée : {} fichiers écrits, {} retirés (version {})", ecrits, retires, version.substring(0, 10));
        } else {
            CitizenMenus.LOG.info("Interface Citizen à jour ({} fichiers restaurés)", ecrits);
        }
    }

    /** Refuse tout chemin qui sortirait du dossier config/fancymenu. */
    private static Path sur(Path dossierConfig, String chemin) throws IOException {
        Path base = dossierConfig.resolve("fancymenu").normalize();
        Path cible = dossierConfig.resolve(chemin).normalize();
        if (!cible.startsWith(base)) throw new IOException("Chemin refusé : " + chemin);
        return cible;
    }

    private static List<String> lireIndex() throws IOException {
        byte[] brut = lireRessource(RACINE + "index.txt");
        if (brut == null) throw new IOException("index.txt introuvable dans le .jar");
        List<String> liste = new ArrayList<>();
        for (String l : new String(brut, StandardCharsets.UTF_8).split("\n")) {
            l = l.trim();
            if (!l.isEmpty()) liste.add(l);
        }
        return liste;
    }

    private static byte[] lireRessource(String chemin) throws IOException {
        try (InputStream in = Installateur.class.getResourceAsStream(chemin)) {
            return in == null ? null : in.readAllBytes();
        }
    }
}
