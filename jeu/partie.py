"""Règles d'une partie : déplacements, tirs, collisions, vagues et fin."""

from random import random

from .bonus import Bonus
from .bonus_laser import BonusLaser
from .constantes import HAUTEUR_TERRAIN, LARGEUR_TERRAIN, EtatPartie, EvenementPartie
from .flotte import Flotte
from .vagues import VAGUES
from .vaisseau import Vaisseau


class Partie:
    """Gère une partie et applique ses règles à chaque tour.

    La partie ne connaît pas Pygame : main.py lui transmet les actions
    du joueur, et l'interface lit son état pour l'afficher.
    """

    Y_JOUEUR = HAUTEUR_TERRAIN - 50   # hauteur du vaisseau sur l'écran
    CHANCE_BONUS = 0.15               # probabilité qu'un ennemi tué lâche un bonus
    CHANCE_BONUS_LASER = 0.10         # probabilité qu'un ennemi tué lâche un bonus laser

    def __init__(self, vagues=VAGUES, etat_initial=EtatPartie.MENU, chance_bonus=CHANCE_BONUS):
        """Prépare le vaisseau et la première vague.

        :param vagues: Formations à jouer, numérotées à partir de 1.
        :type vagues: dict[int, tuple[str, ...]]
        :param etat_initial: État de départ.
        :type etat_initial: EtatPartie
        :param chance_bonus: Probabilité (0 à 1) qu'un ennemi tué lâche un bonus.
        :type chance_bonus: float
        """
        self._chance_bonus = chance_bonus
        self._bonus = []
        self._vagues = vagues
        self._niveau = 1
        self._flotte = Flotte(vagues[1])
        self._joueur = Vaisseau(LARGEUR_TERRAIN // 2 - Vaisseau.LARGEUR // 2, self.Y_JOUEUR)
        self._projectiles_joueur = []
        self._projectiles_ennemis = []
        self._bonus_laser = []
        self._charges = {}   # classe d'arme -> nombre de charges
        self._etat = etat_initial
        self._score = 0
        self._evenements = []

    # Lecture seule depuis l'extérieur : seules les méthodes de Partie
    # modifient l'état du jeu (encapsulation, cours 04).

    @property
    def score(self):
        """Points gagnés : 1 par ennemi, plus pour le boss."""
        return self._score

    @property
    def etat(self):
        """État actuel de la partie (EtatPartie)."""
        return self._etat

    @property
    def niveau(self):
        """Numéro de la vague en cours."""
        return self._niveau

    @property
    def flotte(self):
        """Flotte de la vague en cours."""
        return self._flotte

    @property
    def joueur(self):
        """Vaisseau du joueur."""
        return self._joueur

    @property
    def projectiles_joueur(self):
        """Copie des tirs du joueur en vol (tuple : non modifiable)."""
        return tuple(self._projectiles_joueur)

    @property
    def projectiles_ennemis(self):
        """Copie des tirs ennemis en vol (tuple : non modifiable)."""
        return tuple(self._projectiles_ennemis)

    @property
    def bonus(self):
        """Copie des bonus en train de tomber (tuple : non modifiable)."""
        return tuple(self._bonus)

    @property
    def bonus_laser(self):
        """Copie des bonus laser en train de tomber."""
        return tuple(self._bonus_laser)

    def charges(self, type_projectile):
        """Nombre de charges disponibles pour une arme à bonus."""
        return self._charges.get(type_projectile, 0)

    def arme_active(self, type_projectile):
        """Indique si une arme de ce type agit en ce moment (partie en cours)."""
        return self._etat == EtatPartie.EN_COURS and any(
            type(p) is type_projectile for p in self._projectiles_joueur
        )

    def __str__(self):
        """Résumé lisible, par exemple « Vague 2 · score 7 · 3 vies »."""
        return f"Vague {self._niveau} · score {self._score} · {self._joueur.vies} vies"

    def demarrer(self):
        """Passe du menu à la partie en cours."""
        if self._etat == EtatPartie.MENU:
            self._etat = EtatPartie.EN_COURS

    def deplacer_joueur(self, sens):
        """Déplace le vaisseau si la partie est en cours.

        :param sens: -1 vers la gauche, 1 vers la droite.
        :type sens: int
        """
        if self._etat == EtatPartie.EN_COURS:
            self._joueur.deplacer(sens * Vaisseau.VITESSE, LARGEUR_TERRAIN)

    def tirer(self, type_projectile):
        """Lance une arme depuis le vaisseau.

        Chaque arme est limitée à un exemplaire à l'écran. Toute sous-classe
        de Projectile peut être utilisée sans modifier cette méthode.

        :param type_projectile: Classe de l'arme (Projectile, Mine, ...).
        :type type_projectile: type[Projectile]
        """
        if self._etat != EtatPartie.EN_COURS:
            return
        if any(type(p) is type_projectile for p in self._projectiles_joueur):
            return
        if type_projectile.CHARGES_REQUISES:
            if self.charges(type_projectile) == 0:
                return
            self._charges[type_projectile] -= 1

        x = self._joueur.x + self._joueur.largeur // 2
        self._projectiles_joueur.append(type_projectile(x, self._joueur.y))
        self._evenements.append(type_projectile.EVENEMENT_TIR)

    def actualiser(self):
        """Fait avancer la partie d'un tour."""
        if self._etat != EtatPartie.EN_COURS:
            return

        self._flotte.deplacer(LARGEUR_TERRAIN)
        self._actualiser_projectiles_joueur()
        self._actualiser_projectiles_ennemis()
        self._actualiser_bonus()
        self._actualiser_bonus_laser()
        self._verifier_fin()

    def recuperer_evenements(self):
        """Renvoie les événements du tour et vide la liste."""
        evenements, self._evenements = self._evenements, []
        return evenements

    def _actualiser_projectiles_joueur(self):
        """Déplace les armes du joueur et applique leurs impacts.

        Chaque arme décide elle-même quels ennemis elle touche
        (polymorphisme de ennemis_touches()).
        """
        for projectile in self._projectiles_joueur[:]:
            projectile.suivre(self._joueur)
            projectile.avancer()
            touches = projectile.ennemis_touches(self._flotte)

            if touches:
                if projectile.EVENEMENT_IMPACT is not None:
                    self._evenements.append(projectile.EVENEMENT_IMPACT)
                for ennemi in touches:
                    if ennemi.subir_impact():
                        self._flotte.retirer(ennemi)
                        self._score += ennemi.POINTS
                        self._lacher_bonus(ennemi)
                        self._lacher_bonus_laser(ennemi)

            if (touches and projectile.DETRUIT_A_L_IMPACT) or projectile.est_sorti():
                self._projectiles_joueur.remove(projectile)

    def _actualiser_projectiles_ennemis(self):
        """Fait tirer les ennemis, déplace leurs tirs et touche le joueur."""
        for ennemi in self._flotte:
            tirs = ennemi.tirer()
            if tirs:
                self._projectiles_ennemis.extend(tirs)
                self._evenements.append(EvenementPartie.TIR_ENNEMI)

        for projectile in self._projectiles_ennemis[:]:
            projectile.avancer()
            if projectile.touche(self._joueur):
                self._projectiles_ennemis.remove(projectile)
                self._joueur.perdre_vie()
                self._evenements.append(EvenementPartie.IMPACT_JOUEUR)
            elif projectile.est_sorti():
                self._projectiles_ennemis.remove(projectile)

    def _lacher_bonus(self, ennemi):
        """Fait tomber un bonus à l'endroit de l'ennemi, avec une certaine chance."""
        if random() < self._chance_bonus:
            x = ennemi.x + ennemi.largeur // 2 - Bonus.LARGEUR // 2
            self._bonus.append(Bonus(x, ennemi.y))

    def _actualiser_bonus(self):
        """Fait tomber les bonus et donne une vie si le joueur en attrape un."""
        for bonus in self._bonus[:]:
            bonus.avancer()
            if bonus.touche(self._joueur):
                self._bonus.remove(bonus)
                self._joueur.gagner_vie()
                self._evenements.append(EvenementPartie.BONUS_PRIS)
            elif bonus.est_sorti():
                self._bonus.remove(bonus)

    def _lacher_bonus_laser(self, ennemi):
        """Fait parfois tomber un bonus laser à la place d'un ennemi éliminé."""
        if random() < self.CHANCE_BONUS_LASER:
            # Juste à droite de la croix, au cas où les deux tombent ensemble
            x = ennemi.x + ennemi.largeur // 2 + Bonus.LARGEUR // 2
            self._bonus_laser.append(BonusLaser(x, ennemi.y))

    def _actualiser_bonus_laser(self):
        """Fait tomber les bonus et donne une charge à ceux ramassés."""
        for bonus in self._bonus_laser[:]:
            bonus.avancer()
            if bonus.touche(self._joueur):
                self._bonus_laser.remove(bonus)
                self._charges[bonus.ARME] = self.charges(bonus.ARME) + 1
                self._evenements.append(EvenementPartie.LASER_PRIS)
            elif bonus.est_sorti():
                self._bonus_laser.remove(bonus)

    def _verifier_fin(self):
        """Gère la défaite, le passage de vague et la victoire."""
        flotte_en_bas = any(
            e.y + e.hauteur >= self._joueur.y for e in self._flotte
        )
        if self._joueur.vies == 0 or flotte_en_bas:
            self._terminer(EtatPartie.DEFAITE, EvenementPartie.DEFAITE)
        elif len(self._flotte) == 0:
            if self._niveau + 1 in self._vagues:
                self._niveau += 1
                self._flotte = Flotte(self._vagues[self._niveau])
                self._projectiles_joueur.clear()
                self._projectiles_ennemis.clear()
                self._bonus.clear()
                self._bonus_laser.clear()
            else:
                self._terminer(EtatPartie.VICTOIRE, EvenementPartie.VICTOIRE)

    def _terminer(self, etat_final, evenement):
        """Applique l'état de fin et signale l'événement correspondant."""
        self._etat = etat_final
        self._evenements.append(evenement)
