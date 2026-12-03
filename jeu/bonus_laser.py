"""Le bonus laser : un Bonus qui donne une charge de laser au lieu d'une vie."""

from .bonus import Bonus
from .projectiles import Laser


class BonusLaser(Bonus):
    """Bonus « L » : même taille, même vitesse et même chute que Bonus."""

    ARME = Laser
