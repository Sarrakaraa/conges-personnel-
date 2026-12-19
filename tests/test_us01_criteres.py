"""US-01 — Soumettre une demande de congé annuel : les tests des critères d'acceptation
qu'aucun exemple ne vérifie entièrement.
Les critères 2, 3 et 4 sont les exemples 9, 5 et 3 (tests/test_us01_exemples.py)."""
import datetime

D = datetime.date
ENTETE = {"Authorization": "Bearer E01"}


def test_critere_1_une_demande_courte_est_acceptee_et_les_jours_sont_reserves(depot, client):
    # Étant donné : E01 a un solde de 10 jours et toutes les règles sont respectées (conftest.py)
    # Quand : E01 demande 2 jours ouvrables (lundi 14 et mardi 15 décembre)
    reponse = client.post("/demandes-conge", headers=ENTETE,
                          json={"dateDebut": "2026-12-14", "dateFin": "2026-12-15"})
    # Alors : la demande est acceptée automatiquement…
    assert reponse.status_code == 201
    assert reponse.json()["statut"] == "acceptée"
    # … et les 2 jours sont réservés
    assert depot.jours_reserves("E01") == 2


def test_critere_5_un_solde_insuffisant_refuse_sans_reserver_les_jours(depot, client):
    # Étant donné : E01 a un solde de 3 jours
    depot.lire_salarie("E01").solde_initial = 3
    # Quand : E01 demande 5 jours ouvrables
    reponse = client.post("/demandes-conge", headers=ENTETE,
                          json={"dateDebut": "2026-12-14", "dateFin": "2026-12-18"})
    # Alors : la demande est refusée (409) et aucun jour n'est réservé
    assert reponse.status_code == 409
    assert depot.jours_reserves("E01") == 0
