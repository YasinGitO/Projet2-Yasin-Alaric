"""Vérifie le laser et le bonus qui le débloque."""

import unittest

from jeu.bonus_laser import BonusLaser
from jeu.constantes import EtatPartie, EvenementPartie
from jeu.ennemis import Boss
from jeu.partie import Partie
from jeu.projectiles import Laser, Projectile


def placer(entite, x, y):
    """Met une entité à une position précise pour préparer un test."""
    entite.decaler(x - entite.x, y - entite.y)


def nouvelle_partie(grille=("N",)):
    """Crée une partie en cours avec une seule vague."""
    return Partie({1: grille}, etat_initial=EtatPartie.EN_COURS)


def donner_charge(partie):
    """Fait ramasser un bonus au vaisseau."""
    joueur = partie.joueur
    partie._bonus_laser.append(BonusLaser(joueur.x, joueur.y - BonusLaser.VITESSE))
    partie.actualiser()


class TestLaser(unittest.TestCase):
    """Tests du faisceau."""

    def test_le_laser_reste_apres_un_impact_puis_s_eteint(self):
        """Il survit à ses impacts et disparaît après DUREE tours."""
        laser = Laser(100, 550)
        boss = Boss(80, 100)
        coups = 0
        for _ in range(Laser.DUREE):
            self.assertFalse(laser.est_sorti())
            laser.avancer()
            coups += len(laser.ennemis_touches([boss]))
        self.assertTrue(laser.est_sorti())
        self.assertEqual(coups, Laser.DUREE // Laser.DELAI_DEGATS)

    def test_le_laser_touche_des_qu_un_ennemi_entre(self):
        """Un ennemi rapide ne peut pas traverser le faisceau sans dégât."""
        laser = Laser(100, 550)
        boss = Boss(300, 100)
        for _ in range(7):
            laser.avancer()
        self.assertEqual(laser.ennemis_touches([boss]), [])
        placer(boss, 80, 100)
        laser.avancer()
        self.assertEqual(laser.ennemis_touches([boss]), [boss])
        laser.avancer()
        self.assertEqual(laser.ennemis_touches([boss]), [])

    def test_le_laser_suit_le_vaisseau(self):
        """Le faisceau reste centré sur le vaisseau."""
        partie = nouvelle_partie()
        donner_charge(partie)
        partie.tirer(Laser)
        partie.deplacer_joueur(1)
        partie.actualiser()
        centre = partie.joueur.x + partie.joueur.largeur // 2
        self.assertEqual(partie.projectiles_joueur[0].x, centre)


    def test_le_laser_n_est_actif_que_pendant_sa_duree(self):
        """Sert à couper le son en même temps que le faisceau."""
        partie = nouvelle_partie()
        donner_charge(partie)
        placer(list(partie.flotte)[0], 0, 60)
        self.assertFalse(partie.arme_active(Laser))
        partie.tirer(Laser)
        self.assertTrue(partie.arme_active(Laser))
        for _ in range(Laser.DUREE):
            partie.actualiser()
        self.assertFalse(partie.arme_active(Laser))


class TestBonus(unittest.TestCase):
    """Tests du bonus."""

    def test_sans_charge_pas_de_laser(self):
        """Le laser est verrouillé au départ."""
        partie = nouvelle_partie()
        partie.tirer(Laser)
        self.assertEqual(partie.projectiles_joueur, ())
        self.assertEqual(partie.recuperer_evenements(), [])

    def test_ramasser_un_bonus_donne_un_seul_tir(self):
        """Une charge permet un laser, puis elle est consommée."""
        partie = nouvelle_partie()
        donner_charge(partie)
        self.assertEqual(partie.charges(Laser), 1)
        self.assertEqual(partie.bonus_laser, ())
        self.assertIn(EvenementPartie.LASER_PRIS, partie.recuperer_evenements())
        partie.tirer(Laser)
        self.assertEqual(partie.charges(Laser), 0)
        self.assertEqual(len(partie.projectiles_joueur), 1)

    def test_un_laser_actif_ne_consomme_pas_de_charge(self):
        """Rappuyer pendant le faisceau ne gaspille rien."""
        partie = nouvelle_partie()
        donner_charge(partie)
        donner_charge(partie)
        partie.tirer(Laser)
        partie.tirer(Laser)
        self.assertEqual(partie.charges(Laser), 1)

    def test_un_ennemi_elimine_lache_un_bonus_selon_sa_chance(self):
        """CHANCE_BONUS_LASER à 1 lâche toujours un bonus, à 0 jamais."""
        for chance, attendu in ((1.0, 1), (0.0, 0)):
            partie = nouvelle_partie(("NN",))
            partie.CHANCE_BONUS_LASER = chance
            ennemi = list(partie.flotte)[0]
            placer(ennemi, partie.joueur.x, partie.joueur.y - 100)
            partie.tirer(Projectile)
            for _ in range(15):
                partie.actualiser()
            self.assertEqual(partie.score, 1)
            self.assertEqual(len(partie.bonus_laser), attendu)

    def test_le_changement_de_vague_retire_les_bonus_laser(self):
        """Même règle que pour les bonus de vie."""
        partie = Partie({1: ("N",), 2: ("N",)}, etat_initial=EtatPartie.EN_COURS)
        partie._bonus_laser.append(BonusLaser(0, 100))
        partie.flotte.retirer(list(partie.flotte)[0])
        partie.actualiser()
        self.assertEqual(partie.niveau, 2)
        self.assertEqual(partie.bonus_laser, ())

    def test_un_bonus_manque_disparait(self):
        """Un bonus sorti par le bas est retiré sans donner de charge."""
        partie = nouvelle_partie()
        partie._bonus_laser.append(BonusLaser(0, 598))
        partie.actualiser()
        self.assertEqual(partie.bonus_laser, ())
        self.assertEqual(partie.charges(Laser), 0)


if __name__ == "__main__":
    unittest.main()
