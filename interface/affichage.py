"""Tout l'affichage Pygame : chargement des images et dessin de la partie."""

from pathlib import Path

import pygame

from jeu.constantes import EtatPartie
from jeu.ennemis import Boss, Ennemi, Tireur
from jeu.partie import Partie
from jeu.projectiles import Laser, Mine, Projectile
from jeu.vaisseau import Vaisseau

DOSSIER_ASSETS = Path(__file__).resolve().parent.parent / "assets"
DOSSIER_IMAGES = DOSSIER_ASSETS / "images"

# Sous-dossiers de assets/images/ dont on charge tous les PNG.
# Le nom du fichier sert de nom à l'image : « boss.png » -> "boss".
DOSSIERS_IMAGES = ("ennemis", "projectiles", "bonus")

# Planches de sprites du laser : grilles de cases 96 x 96, 6 par ligne,
# faisceau orienté vers la droite.
TAILLE_CASE = 96
CASES_PAR_LIGNE = 6
IMAGES_PAR_ETAT_LASER = {"start": 7, "loop": 32, "end": 10}
# Partie de la case qu'on garde : le corps du faisceau (x, y, largeur, hauteur)
CORPS_LASER = (26, 28, 40, 40)
LARGEUR_DESSIN_LASER = 40
VITESSE_ANIMATION = 24   # images par seconde
TOURS_PAR_SECONDE = 60

# Classe -> nom de l'image (ou fonction qui le choisit selon l'état de l'objet).
# C'est l'interface qui choisit les images : jeu/ ne connaît aucun fichier.
# Une sous-classe sans ligne ici prend l'image de sa classe mère.
IMAGES = {
    Ennemi: "simple",
    Tireur: "tireur",
    Boss: "boss",
    Projectile: lambda tir: "tir_joueur" if tir.direction < 0 else "tir_ennemi",
    Mine: lambda mine: "mine_armee" if mine.armee else "mine",
}
BLANC = (255, 255, 255)


def nom_image_laser(laser):
    """Choisit l'image du laser : apparition, boucle puis disparition."""
    index = laser.age * VITESSE_ANIMATION // TOURS_PAR_SECONDE
    reste = laser.tours_restants * VITESSE_ANIMATION // TOURS_PAR_SECONDE
    index_fin = IMAGES_PAR_ETAT_LASER["end"] - 1 - reste

    if index_fin >= 0:
        return f"laser_end_{index_fin}"
    if index < IMAGES_PAR_ETAT_LASER["start"]:
        return f"laser_start_{index}"
    index_boucle = (index - IMAGES_PAR_ETAT_LASER["start"]) % IMAGES_PAR_ETAT_LASER["loop"]
    return f"laser_loop_{index_boucle}"


IMAGES[Laser] = nom_image_laser


def _charger(chemin):
    """Charge une image PNG transparente."""
    return pygame.image.load(chemin).convert_alpha()


def _charger_laser():
    """Découpe les planches du laser, les tourne vers le haut et les étire."""
    images = {}
    x, y, largeur, hauteur = CORPS_LASER
    for etat, nombre in IMAGES_PAR_ETAT_LASER.items():
        planche = _charger(DOSSIER_IMAGES / "lasers" / f"laser_beam_{etat}_96x96.png")
        for i in range(nombre):
            colonne, ligne = i % CASES_PAR_LIGNE, i // CASES_PAR_LIGNE
            zone = (colonne * TAILLE_CASE + x, ligne * TAILLE_CASE + y, largeur, hauteur)
            image = pygame.transform.rotate(planche.subsurface(zone), 90)
            images[f"laser_{etat}_{i}"] = pygame.transform.scale(
                image, (LARGEUR_DESSIN_LASER, Partie.Y_JOUEUR)
            )
    return images


def charger_images(taille_ecran):
    """Charge toutes les images du jeu.

    :param taille_ecran: Largeur et hauteur de la fenêtre.
    :type taille_ecran: tuple[int, int]
    :return: Les images indexées par nom (fond, vaisseau, ennemis, tirs).
    :rtype: dict[str, pygame.Surface]
    """
    fond = pygame.image.load(DOSSIER_IMAGES / "fonds" / "orbite.png").convert()
    vaisseau = _charger(DOSSIER_IMAGES / "vaisseau.png")

    images = {
        "fond": pygame.transform.smoothscale(fond, taille_ecran),
        "vaisseau": pygame.transform.scale(vaisseau, (Vaisseau.LARGEUR, Vaisseau.HAUTEUR)),
    }
    for dossier in DOSSIERS_IMAGES:
        for chemin in (DOSSIER_IMAGES / dossier).glob("*.png"):
            images[chemin.stem] = _charger(chemin)
    images.update(_charger_laser())
    return images


def nom_image(objet):
    """Trouve le nom de l'image d'un ennemi ou d'un projectile.

    On remonte les classes de l'objet (type(objet).__mro__) : la classe
    elle-même d'abord, puis sa classe mère, etc. Une nouvelle sous-classe
    sans image à elle prend donc celle de sa classe mère.

    :raises KeyError: Si aucune classe de l'objet n'a d'image.
    """
    for classe in type(objet).__mro__:
        if classe in IMAGES:
            image = IMAGES[classe]
            return image(objet) if callable(image) else image
    raise KeyError(f"Pas d'image pour {type(objet).__name__}")


def dessiner_texte(ecran, police, texte, centre):
    """Dessine un texte blanc centré sur un point."""
    image = police.render(texte, True, BLANC)
    ecran.blit(image, image.get_rect(center=centre))


def dessiner_partie(ecran, police, partie, images):
    """Dessine le terrain, les entités et le tableau de bord.

    :param ecran: Surface sur laquelle dessiner.
    :type ecran: pygame.Surface
    :param police: Police utilisée pour le texte.
    :type police: pygame.font.Font
    :param partie: Partie dont on affiche l'état.
    :type partie: Partie
    :param images: Images chargées par charger_images().
    :type images: dict[str, pygame.Surface]
    """
    ecran.blit(images["fond"], (0, 0))
    joueur = partie.joueur
    ecran.blit(images["vaisseau"], (joueur.x, joueur.y))

    for ennemi in partie.flotte:
        ecran.blit(images[nom_image(ennemi)], (ennemi.x, ennemi.y))

    for bonus in partie.bonus:
        ecran.blit(images["bonus"], (bonus.x, bonus.y))

    for bonus in partie.bonus_laser:
        ecran.blit(images["bonus_laser"], (bonus.x, bonus.y))

    for projectile in partie.projectiles_joueur + partie.projectiles_ennemis:
        x, y, largeur_zone, _ = projectile.zone_collision()
        image = images[nom_image(projectile)]
        # Centrée sur la zone : l'image du laser est plus large que sa collision.
        ecran.blit(image, image.get_rect(midtop=(x + largeur_zone // 2, y)))

    largeur = ecran.get_width()
    ecran.blit(police.render(f"Score : {partie.score}", True, BLANC), (15, 15))
    ecran.blit(police.render(f"Vies : {joueur.vies}", True, BLANC), (15, 40))
    ecran.blit(police.render(f"Laser : {partie.charges(Laser)}", True, BLANC), (15, 65))
    dessiner_texte(ecran, police, f"Vague {partie.niveau}", (largeur // 2, 25))

    if partie.etat == EtatPartie.MENU:
        dessiner_texte(ecran, police, "SPACE INVADERS", (largeur // 2, 300))
        dessiner_texte(ecran, police, "Entrée pour jouer", (largeur // 2, 340))
    elif partie.etat in (EtatPartie.VICTOIRE, EtatPartie.DEFAITE):
        titre = "VICTOIRE !" if partie.etat == EtatPartie.VICTOIRE else "PARTIE TERMINÉE"
        dessiner_texte(ecran, police, titre, (largeur // 2, 300))
        dessiner_texte(ecran, police, "Entrée pour rejouer", (largeur // 2, 340))
