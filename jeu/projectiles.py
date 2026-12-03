"""Les armes du jeu : le tir normal et la mine.

Pour ajouter une arme, hérite de Projectile et redéfinis avancer() ou
ennemis_touches(). La partie traite toutes les armes de la même façon
(polymorphisme) : il suffit ensuite d'associer une touche dans main.py.
"""

from .constantes import HAUTEUR_TERRAIN, EvenementPartie
from .entite import Entite


class Projectile(Entite):
    """Tir vertical qui touche le premier ennemi rencontré.

    Utilisé par le joueur (vers le haut) et par les ennemis (vers le bas).
    """

    LARGEUR = 6
    HAUTEUR = 12
    VITESSE = 8
    EVENEMENT_TIR = EvenementPartie.TIR_JOUEUR
    EVENEMENT_IMPACT = None
    DETRUIT_A_L_IMPACT = True
    CHARGES_REQUISES = False   # True : il faut ramasser un bonus pour tirer

    def suivre(self, joueur):
        """Par défaut, un projectile ne suit pas le vaisseau."""

    def __init__(self, x, y, direction=-1):
        """Place un tir à l'endroit où il apparaît.

        :param x: Centre horizontal du tir en pixels.
        :type x: int
        :param y: Bord inférieur du tir en pixels.
        :type y: int
        :param direction: -1 vers le haut ou 1 vers le bas.
        :type direction: int
        """
        super().__init__(x, y)
        self.direction = direction

    def __repr__(self):
        """Représentation de débogage, par exemple « Mine(x=400, y=316) »."""
        return f"{type(self).__name__}(x={self.x}, y={self.y})"

    def avancer(self):
        """Déplace le tir d'un tour dans sa direction."""
        self.decaler(0, self.VITESSE * self.direction)

    def zone_collision(self):
        """Renvoie le rectangle (x, y, largeur, hauteur) du tir.

        Redéfinie : pour un tir, x est le centre et y le bas du tir.
        """
        return self.x - self.largeur // 2, self.y - self.hauteur, self.largeur, self.hauteur

    def est_sorti(self):
        """Indique si le tir a quitté le terrain par le haut ou par le bas."""
        return self.y <= 0 or self.y - self.hauteur >= HAUTEUR_TERRAIN

    def ennemis_touches(self, ennemis):
        """Renvoie les ennemis touchés à ce tour.

        :param ennemis: Ennemis encore en jeu.
        :type ennemis: Iterable[Ennemi]
        :return: Le premier ennemi touché, ou une liste vide.
        :rtype: list[Ennemi]
        """
        for ennemi in ennemis:
            if self.touche(ennemi):
                return [ennemi]
        return []


class Mine(Projectile):
    """Monte jusqu'au milieu du terrain, puis explose près d'un ennemi.

    Elle redéfinit avancer() (elle s'arrête) et ennemis_touches() (elle
    touche tous les ennemis dans son rayon d'explosion).
    """

    LARGEUR = 16
    HAUTEUR = 16
    EVENEMENT_TIR = EvenementPartie.MINE_LANCEE
    EVENEMENT_IMPACT = EvenementPartie.EXPLOSION_MINE
    RAYON_DETECTION = 22
    RAYON_EXPLOSION = 65

    def __init__(self, x, y):
        """Prépare une mine qui s'arrête au milieu du terrain."""
        super().__init__(x, y)
        self._y_arret = HAUTEUR_TERRAIN // 2 + self.hauteur // 2

    @property
    def armee(self):
        """Indique si la mine a atteint sa position d'arrêt."""
        return self.y <= self._y_arret

    def avancer(self):
        """Fait monter la mine jusqu'à sa hauteur d'arrêt."""
        if not self.armee:
            super().avancer()
            self._y = max(self._y, self._y_arret)

    def ennemis_touches(self, ennemis):
        """Explose si un ennemi est assez proche de la mine armée.

        :return: Tous les ennemis dans le rayon d'explosion, ou une liste
            vide si la mine n'explose pas encore.
        :rtype: list[Ennemi]
        """
        ennemis = list(ennemis)
        if not self.armee:
            return []
        if not any(self._dans_rayon(e, self.RAYON_DETECTION) for e in ennemis):
            return []
        return [e for e in ennemis if self._dans_rayon(e, self.RAYON_EXPLOSION)]

    def _dans_rayon(self, ennemi, rayon):
        """Vérifie si le rectangle d'un ennemi touche un cercle centré sur la mine."""
        gauche, haut, largeur, hauteur = ennemi.zone_collision()
        x, y = self.x, self.y - self.hauteur // 2
        proche_x = max(gauche, min(x, gauche + largeur))
        proche_y = max(haut, min(y, haut + hauteur))
        return (x - proche_x) ** 2 + (y - proche_y) ** 2 <= rayon ** 2



class Laser(Projectile):
    """Faisceau vertical qui suit le vaisseau et blesse les ennemis à intervalles réguliers."""

    LARGEUR = 10
    DUREE = 180          # tours de jeu (3 s à 60 images/s)
    DELAI_DEGATS = 30    # attente avant de retoucher le même ennemi (0,5 s)
    EVENEMENT_TIR = EvenementPartie.LASER_TIR
    DETRUIT_A_L_IMPACT = False
    CHARGES_REQUISES = True

    def __init__(self, x, y):
        """Prépare un faisceau qui dure DUREE tours."""
        super().__init__(x, y)
        self._tours_restants = self.DUREE
        self._dernier_coup = {}   # ennemi -> tours restants lors de son dernier coup

    @property
    def tours_restants(self):
        """Tours avant la fin du faisceau, en lecture seule."""
        return self._tours_restants

    @property
    def age(self):
        """Tours écoulés depuis le tir."""
        return self.DUREE - self._tours_restants

    def suivre(self, joueur):
        """Recentre le faisceau sur le vaisseau."""
        self._x = joueur.x + joueur.largeur // 2

    def avancer(self):
        """Ne bouge pas : fait seulement avancer le compte à rebours."""
        self._tours_restants -= 1

    def zone_collision(self):
        """Rectangle du haut de l'écran jusqu'au vaisseau."""
        return self.x - self.largeur // 2, 0, self.largeur, self.y

    def est_sorti(self):
        """Indique si le faisceau est épuisé."""
        return self._tours_restants <= 0

    def ennemis_touches(self, ennemis):
        """Touche chaque ennemi dès qu'il entre dans le faisceau.

        Un même ennemi n'est retouché qu'après DELAI_DEGATS tours. La flotte
        accélère : un coup à intervalles fixes la laisserait passer.
        """
        touches = [
            e for e in ennemis
            if self.touche(e)
            and (e not in self._dernier_coup
                 or self._dernier_coup[e] - self._tours_restants >= self.DELAI_DEGATS)
        ]
        for ennemi in touches:
            self._dernier_coup[ennemi] = self._tours_restants
        return touches