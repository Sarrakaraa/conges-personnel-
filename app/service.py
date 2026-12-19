"""Le Service : applique les règles métier de US-01 (ADR-001 : les règles sont ici, pas dans l'API)."""
import datetime
from collections.abc import Callable

from app.depot import Depot
from app.modeles import CONTRATS_AUTORISES, ROLE_DIRECTRICE_RH, DemandeConge

PREAVIS_MINIMUM = 7        # RM-04 : jours calendaires entre le dépôt et le 1er jour ouvrable
SEUIL_ACCEPTATION_AUTO = 2  # RM-11 : 2 jours ouvrables ou moins = acceptée automatiquement
LIMITE_ABSENTS = 2         # RM-06 : 2 absents au maximum par équipe et par jour
LIMITE_AVEC_DEROGATION = 3  # RM-10 : 3 absents au maximum quand la directrice RH saisit la demande


class RegleNonRespectee(Exception):
    """La demande elle-même enfreint une règle : toujours refusée (HTTP 400)."""


class Conflit(Exception):
    """La demande est correcte, mais l'état actuel l'empêche (HTTP 409)."""


class HorsPerimetre(Exception):
    """Le salarié n'est pas concerné par la version 1 (HTTP 403)."""


class AccesRefuse(Exception):
    """L'utilisateur n'a pas le droit de faire cette action (REQ-NF-02, HTTP 403)."""


def jours_ouvrables(debut: datetime.date, fin: datetime.date,
                    feries: set[datetime.date]) -> list[datetime.date]:
    """RM-02 : du lundi au vendredi, sans les jours fériés enregistrés par les RH."""
    jours = []
    jour = debut
    while jour <= fin:
        if jour.weekday() < 5 and jour not in feries:   # 0 = lundi … 4 = vendredi
            jours.append(jour)
        jour += datetime.timedelta(days=1)
    return jours


class ServiceConge:
    def __init__(self, depot: Depot,
                 aujourd_hui: Callable[[], datetime.date] = datetime.date.today):
        self.depot = depot
        self.aujourd_hui = aujourd_hui

    def soumettre(self, demandeur_id: str, date_debut: datetime.date,
                  date_fin: datetime.date, pour: str | None = None) -> DemandeConge:
        """`demandeur_id` est l'utilisateur connecté. `pour` n'est utilisé que par la directrice RH,
        qui saisit une demande pour un salarié : c'est la dérogation de RM-10 (limite de 3 absents)."""
        # 1. Ce qui ne demande aucune lecture : les dates elles-mêmes.
        if date_fin < date_debut:
            raise RegleNonRespectee("La date de fin doit être après la date de début.")

        # 2. Lire l'utilisateur : pour qui la demande est-elle faite, et avec quelle limite ?
        demandeur = self.depot.lire_salarie(demandeur_id)
        salarie_id = pour or demandeur_id
        avec_derogation = False
        if salarie_id != demandeur_id:
            if demandeur is None or demandeur.role != ROLE_DIRECTRICE_RH:
                raise AccesRefuse(
                    "Seule la directrice RH peut déposer une demande pour un autre salarié (REQ-NF-02).")
            avec_derogation = True

        # 3. Lire le salarié : dans le périmètre de la version 1 ?
        salarie = self.depot.lire_salarie(salarie_id)
        if salarie is None:
            raise RegleNonRespectee(f"Le salarié {salarie_id} n'existe pas.")
        if salarie.contrat not in CONTRATS_AUTORISES:
            raise HorsPerimetre(
                f"Le contrat {salarie.contrat} est hors du périmètre de la version 1 (RM-12).")

        # 4. Lire les jours fériés : calculer les jours ouvrables, puis vérifier le préavis.
        jours = jours_ouvrables(date_debut, date_fin, self.depot.lire_jours_feries())
        if not jours:
            raise RegleNonRespectee(
                "La période ne contient aucun jour ouvrable (week-end ou jours fériés) (RM-02).")
        if (jours[0] - self.aujourd_hui()).days < PREAVIS_MINIMUM:
            raise RegleNonRespectee(
                f"Le premier jour de congé doit être au moins {PREAVIS_MINIMUM} jours "
                "après le dépôt (RM-04).")

        # 5. Lire le blocage : le salarié peut-il déposer ?
        fin_blocage = self.depot.lire_blocage(salarie_id)
        if fin_blocage is not None and self.aujourd_hui() < fin_blocage:
            raise Conflit(
                f"Les nouvelles demandes sont bloquées jusqu'au {fin_blocage.isoformat()} "
                "après une annulation tardive (RM-09).")

        # 6. Lire les jours déjà réservés : le solde suffit-il ?
        disponible = salarie.solde_initial - self.depot.jours_reserves(salarie_id)
        if len(jours) > disponible:
            raise Conflit(
                f"Solde insuffisant : {len(jours)} jours demandés, {disponible} disponibles (RM-05).")

        # 7. Lire les absences de l'équipe : la limite est-elle respectée chaque jour ?
        limite = LIMITE_AVEC_DEROGATION if avec_derogation else LIMITE_ABSENTS
        regle = "RM-10" if avec_derogation else "RM-06"
        reservations = self.depot.lire_demandes_reservant_equipe(salarie.equipe)
        for jour in jours:
            absents = {d.salarie for d in reservations
                       if d.salarie != salarie_id and d.date_debut <= jour <= d.date_fin}
            if len(absents) >= limite:
                raise Conflit(
                    f"Déjà {len(absents)} absents dans l'équipe le {jour.isoformat()} : "
                    f"limite de {limite} atteinte ({regle}).")

        # 8. Décider du statut (RM-11) et enregistrer : les jours sont réservés.
        statut = "acceptée" if len(jours) <= SEUIL_ACCEPTATION_AUTO else "en attente"
        demande = DemandeConge(salarie=salarie_id, date_debut=date_debut, date_fin=date_fin,
                               jours_ouvrables=len(jours), statut=statut)
        return self.depot.enregistrer(demande)
