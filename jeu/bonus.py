"""Le bonus : un objet qui tombe quand un ennemi meurt et donne une vie."""

from .constantes import HAUTEUR_TERRAIN
from .entite import Entite


class Bonus(Entite):
    """Bonus qui tombe tout droit. Si le vaisseau l'attrape, il gagne une vie."""

    LARGEUR = 24
    HAUTEUR = 24
    VITESSE = 3   # pixels par tour

    def avancer(self):
        """Fait descendre le bonus d'un tour."""
        self.decaler(0, self.VITESSE)

    def est_sorti(self):
        """Indique si le bonus est tombé en dehors du terrain."""
        return self.y >= HAUTEUR_TERRAIN
