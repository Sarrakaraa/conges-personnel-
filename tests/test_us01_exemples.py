"""US-01 — Soumettre une demande de congé annuel : un test par exemple de la story
(docs/stories/US-01-soumettre-une-demande-de-conge-annuel.md, tableau des exemples).
Aujourd'hui = vendredi 4 décembre 2026 (conftest.py)."""
import datetime

import pytest
from conftest import rendre_absent

from app.service import Conflit, HorsPerimetre, RegleNonRespectee

D = datetime.date
LUNDI_14, MARDI_15 = D(2026, 12, 14), D(2026, 12, 15)

EXEMPLES = [
    # n°  salarié  début          fin            attendu       jours  code HTTP
    (1,  "E01", D(2026, 12, 14), D(2026, 12, 15), "acceptée",   2,    201),
    (2,  "E01", D(2026, 12, 14), D(2026, 12, 14), "acceptée",   1,    201),
    (3,  "E01", D(2026, 12, 14), D(2026, 12, 16), "en attente", 3,    201),
    (4,  "E01", D(2026, 12, 14), D(2026, 12, 18), "RM-05",      None, 409),
    (5,  "E01", D(2026, 12, 10), D(2026, 12, 10), "RM-04",      None, 400),
    (6,  "E01", D(2026, 12, 11), D(2026, 12, 11), "acceptée",   1,    201),
    (7,  "E01", D(2026, 12, 18), D(2026, 12, 21), "acceptée",   2,    201),
    (8,  "E01", D(2026, 12, 16), D(2026, 12, 18), "acceptée",   2,    201),
    (9,  "E01", D(2026, 12, 14), D(2026, 12, 14), "RM-06",      None, 409),
    (10, "E01", D(2026, 12, 14), D(2026, 12, 14), "acceptée",   1,    201),
    (11, "E01", D(2026, 12, 14), D(2026, 12, 18), "en attente", 5,    201),
    (12, "E01", D(2026, 12, 14), D(2026, 12, 14), "RM-09",      None, 409),
    (13, "E01", D(2026, 12, 14), D(2026, 12, 15), "acceptée",   2,    201),
    (14, "E04", D(2026, 12, 14), D(2026, 12, 15), "RM-12",      None, 403),
]


# Qui envoie la demande, quand ce n'est pas le salarié lui-même : la directrice RH saisit
# la demande dérogatoire (réponse 9 du client, responses.md).
DEMANDEUR = {13: "RH01"}


def preparer(depot, n):
    """« Étant donné » propre à chaque exemple (en plus de conftest.py)."""
    if n == 4:        # solde disponible de 3 jours
        depot.lire_salarie("E01").solde_initial = 3
    elif n == 8:      # le jeudi 17 décembre est férié (liste des RH)
        depot.ajouter_jour_ferie(D(2026, 12, 17))
    elif n == 9:      # deux collègues de l'équipe A déjà absents le lundi 14
        rendre_absent(depot, "E02", LUNDI_14, LUNDI_14)
        rendre_absent(depot, "E03", LUNDI_14, LUNDI_14, statut="en attente")
    elif n == 10:     # un seul collègue déjà absent le lundi 14
        rendre_absent(depot, "E02", LUNDI_14, LUNDI_14)
    elif n == 12:     # blocage de 30 jours encore actif
        depot.bloquer("E01", D(2026, 12, 20))
    elif n == 13:     # deux collègues absents : la directrice RH saisit la demande de E01 (RM-10)
        rendre_absent(depot, "E02", LUNDI_14, MARDI_15)
        rendre_absent(depot, "E03", LUNDI_14, MARDI_15)


par_exemple = pytest.mark.parametrize(
    "n, salarie, debut, fin, attendu, jours, code", EXEMPLES,
    ids=[f"exemple {e[0]}" for e in EXEMPLES])


@par_exemple
def test_regle(depot, service, n, salarie, debut, fin, attendu, jours, code):
    """Le Service, sans HTTP : la bonne décision, pour la bonne règle."""
    preparer(depot, n)
    reserves_avant = depot.jours_reserves(salarie)
    demandeur = DEMANDEUR.get(n, salarie)
    try:
        demande = service.soumettre(demandeur, debut, fin,
                                    pour=salarie if demandeur != salarie else None)
    except (RegleNonRespectee, Conflit, HorsPerimetre) as refus:
        assert attendu in str(refus)                            # le message cite la règle
        assert depot.jours_reserves(salarie) == reserves_avant  # un refus ne réserve aucun jour
        return
    assert demande.statut == attendu
    assert demande.jours_ouvrables == jours
    assert depot.jours_reserves(salarie) == reserves_avant + jours


@par_exemple
def test_contrat(depot, client, n, salarie, debut, fin, attendu, jours, code):
    """L'API : même demande, même code HTTP que dans la story."""
    preparer(depot, n)
    demandeur = DEMANDEUR.get(n, salarie)
    corps_demande = {"dateDebut": debut.isoformat(), "dateFin": fin.isoformat()}
    if demandeur != salarie:
        corps_demande["salarie"] = salarie
    reponse = client.post("/demandes-conge", json=corps_demande,
                          headers={"Authorization": f"Bearer {demandeur}"})
    assert reponse.status_code == code
    corps = reponse.json()
    if code == 201:
        assert corps["statut"] == attendu
        assert corps["joursOuvrables"] == jours
    else:
        assert attendu in corps["message"]                      # schéma Erreur : un message
