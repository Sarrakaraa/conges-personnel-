"""US-01 — Les cas aux limites que les 14 exemples ne touchent pas.
Une règle écrite avec < au lieu de <=, ou qui ne regarde que le début ou la fin de la période,
passerait les exemples : ces tests la feraient échouer."""
import datetime

import pytest
from conftest import rendre_absent

D = datetime.date
ENTETE = {"Authorization": "Bearer E01"}


def poster(client, debut, fin, entete=ENTETE):
    return client.post("/demandes-conge", headers=entete,
                       json={"dateDebut": debut.isoformat(), "dateFin": fin.isoformat()})


# --- RM-06 : la limite d'absents, jour par jour ------------------------------------------

def test_un_absent_qui_finit_la_veille_ne_compte_pas(depot, client):
    rendre_absent(depot, "E02", D(2026, 12, 14), D(2026, 12, 14))
    rendre_absent(depot, "E03", D(2026, 12, 14), D(2026, 12, 14))
    assert poster(client, D(2026, 12, 15), D(2026, 12, 15)).status_code == 201


def test_un_absent_qui_commence_le_lendemain_ne_compte_pas(depot, client):
    rendre_absent(depot, "E02", D(2026, 12, 15), D(2026, 12, 16))
    rendre_absent(depot, "E03", D(2026, 12, 15), D(2026, 12, 16))
    assert poster(client, D(2026, 12, 14), D(2026, 12, 14)).status_code == 201


def test_une_absence_de_plusieurs_jours_compte_chacun_de_ses_jours(depot, client):
    rendre_absent(depot, "E02", D(2026, 12, 14), D(2026, 12, 16))
    rendre_absent(depot, "E03", D(2026, 12, 14), D(2026, 12, 16))
    # Le deuxième jour de leur absence (et pas seulement le premier) est saturé
    assert poster(client, D(2026, 12, 15), D(2026, 12, 15)).status_code == 409
    # Le lendemain de la fin de leur absence, la demande passe
    assert poster(client, D(2026, 12, 17), D(2026, 12, 17)).status_code == 201


def test_une_limite_depassee_sur_un_seul_jour_refuse_toute_la_demande(depot, client):
    rendre_absent(depot, "E02", D(2026, 12, 16), D(2026, 12, 16))
    rendre_absent(depot, "E03", D(2026, 12, 16), D(2026, 12, 16))
    reponse = poster(client, D(2026, 12, 14), D(2026, 12, 18))     # 5 jours, mercredi saturé
    assert reponse.status_code == 409
    assert depot.jours_reserves("E01") == 0


def test_une_demande_qui_englobe_les_absences_est_refusee(depot, client):
    rendre_absent(depot, "E02", D(2026, 12, 16), D(2026, 12, 16))
    rendre_absent(depot, "E03", D(2026, 12, 16), D(2026, 12, 17))
    assert poster(client, D(2026, 12, 14), D(2026, 12, 18)).status_code == 409


def test_les_absences_d_une_autre_equipe_ne_comptent_pas(depot, client):
    rendre_absent(depot, "E02", D(2026, 12, 14), D(2026, 12, 14))
    rendre_absent(depot, "E05", D(2026, 12, 14), D(2026, 12, 14))   # équipe B
    assert poster(client, D(2026, 12, 14), D(2026, 12, 14)).status_code == 201


def test_les_demandes_en_attente_comptent_dans_la_limite(depot, client):
    rendre_absent(depot, "E02", D(2026, 12, 14), D(2026, 12, 14), statut="en attente")
    rendre_absent(depot, "E03", D(2026, 12, 14), D(2026, 12, 14), statut="en attente")
    assert poster(client, D(2026, 12, 14), D(2026, 12, 14)).status_code == 409


def test_les_demandes_refusees_ne_comptent_pas_dans_la_limite(depot, client):
    rendre_absent(depot, "E02", D(2026, 12, 14), D(2026, 12, 14), statut="refusée")
    rendre_absent(depot, "E03", D(2026, 12, 14), D(2026, 12, 14), statut="annulée")
    assert poster(client, D(2026, 12, 14), D(2026, 12, 14)).status_code == 201


ENTETE_RH = {"Authorization": "Bearer RH01"}


def poster_pour_e01(client, debut, fin, entete=ENTETE_RH):
    """La directrice RH (ou un autre utilisateur) saisit la demande de E01."""
    return client.post("/demandes-conge", headers=entete,
                       json={"dateDebut": debut.isoformat(), "dateFin": fin.isoformat(),
                             "salarie": "E01"})


def test_la_derogation_s_arrete_a_trois_absents(depot, client):
    for collegue in ("E02", "E03", "E04"):                 # trois absents le lundi 14
        rendre_absent(depot, collegue, D(2026, 12, 14), D(2026, 12, 14))
    reponse = poster_pour_e01(client, D(2026, 12, 14), D(2026, 12, 14))
    assert reponse.status_code == 409
    assert "RM-10" in reponse.json()["message"]


def test_la_directrice_rh_ne_depasse_pas_le_solde(depot, client):
    depot.lire_salarie("E01").solde_initial = 1
    reponse = poster_pour_e01(client, D(2026, 12, 14), D(2026, 12, 15))
    assert reponse.status_code == 409
    assert "RM-05" in reponse.json()["message"]
    assert depot.jours_reserves("E01") == 0


def test_la_derogation_ne_leve_pas_le_preavis(depot, client):
    reponse = poster_pour_e01(client, D(2026, 12, 10), D(2026, 12, 10))
    assert reponse.status_code == 400
    assert "RM-04" in reponse.json()["message"]


def test_la_demande_derogatoire_est_au_nom_du_salarie(depot, client):
    rendre_absent(depot, "E02", D(2026, 12, 14), D(2026, 12, 14))
    rendre_absent(depot, "E03", D(2026, 12, 14), D(2026, 12, 14))
    reponse = poster_pour_e01(client, D(2026, 12, 14), D(2026, 12, 14))
    assert reponse.status_code == 201
    assert reponse.json()["salarie"] == "E01"
    assert depot.jours_reserves("E01") == 1 and depot.jours_reserves("RH01") == 0


@pytest.mark.parametrize("demandeur", ["E02", "E05"])
def test_seule_la_directrice_rh_peut_saisir_pour_un_autre_salarie(depot, client, demandeur):
    reponse = poster_pour_e01(client, D(2026, 12, 14), D(2026, 12, 14),
                              {"Authorization": f"Bearer {demandeur}"})
    assert reponse.status_code == 403
    assert depot.jours_reserves("E01") == 0


def test_la_directrice_rh_ne_peut_pas_saisir_pour_un_salarie_inconnu(client):
    reponse = client.post("/demandes-conge", headers=ENTETE_RH,
                          json={"dateDebut": "2026-12-14", "dateFin": "2026-12-14", "salarie": "E99"})
    assert reponse.status_code == 400


# --- RM-04 : le préavis, compté jusqu'au premier jour ouvrable ----------------------------

def test_un_conge_qui_commence_le_week_end_se_compte_depuis_le_lundi(depot, client):
    # Aujourd'hui = vendredi 4 : samedi 5 → premier jour ouvrable lundi 7 (3 jours) : refusé
    assert poster(client, D(2026, 12, 5), D(2026, 12, 7)).status_code == 400
    # samedi 12 → premier jour ouvrable lundi 14 (10 jours) : accepté
    assert poster(client, D(2026, 12, 12), D(2026, 12, 14)).status_code == 201


def test_le_preavis_se_compte_jusqu_au_premier_jour_ouvrable_hors_ferie(depot, client):
    depot.ajouter_jour_ferie(D(2026, 12, 10))      # jeudi, 6 jours après le dépôt
    reponse = poster(client, D(2026, 12, 10), D(2026, 12, 11))
    assert reponse.status_code == 201               # premier jour ouvrable : vendredi 11 = 7 jours
    assert reponse.json()["joursOuvrables"] == 1


# --- RM-09 : la fin du blocage ------------------------------------------------------------

def test_le_blocage_prend_fin_a_sa_date(depot, client):
    depot.bloquer("E01", D(2026, 12, 4))            # expire aujourd'hui
    assert poster(client, D(2026, 12, 14), D(2026, 12, 14)).status_code == 201


def test_le_blocage_dure_jusqu_a_sa_date(depot, client):
    depot.bloquer("E01", D(2026, 12, 5))            # encore actif aujourd'hui
    assert poster(client, D(2026, 12, 14), D(2026, 12, 14)).status_code == 409


# --- RM-03 : les demandes en attente réservent déjà les jours ----------------------------

def test_une_demande_en_attente_reduit_le_solde_disponible(depot, client):
    assert poster(client, D(2026, 12, 14), D(2026, 12, 18)).status_code == 201   # 5 jours, en attente
    assert depot.jours_reserves("E01") == 5
    assert poster(client, D(2026, 12, 21), D(2026, 12, 28)).status_code == 409   # 6 jours > 5 restants


def test_on_peut_utiliser_exactement_tout_son_solde(depot, client):
    assert poster(client, D(2026, 12, 14), D(2026, 12, 18)).status_code == 201   # 5 jours
    assert poster(client, D(2026, 12, 21), D(2026, 12, 25)).status_code == 201   # 5 jours : solde à 0
    assert depot.jours_reserves("E01") == 10
    assert poster(client, D(2026, 12, 28), D(2026, 12, 28)).status_code == 409   # 1 jour de trop


# --- RM-02 : une période sans jour ouvrable -----------------------------------------------

def test_une_periode_de_week_end_seulement_est_refusee(client):
    assert poster(client, D(2026, 12, 12), D(2026, 12, 13)).status_code == 400


# --- Contrat : les refus du schéma Erreur -------------------------------------------------

def test_fin_avant_debut_est_refusee(client):
    reponse = poster(client, D(2026, 12, 15), D(2026, 12, 14))
    assert reponse.status_code == 400
    assert "message" in reponse.json()


@pytest.mark.parametrize("corps", [{}, {"dateDebut": "2026-12-14"},
                                   {"dateDebut": "14/12/2026", "dateFin": "15/12/2026"}])
def test_un_corps_invalide_est_refuse_en_400(client, corps):
    reponse = client.post("/demandes-conge", json=corps, headers=ENTETE)
    assert reponse.status_code == 400
    assert "message" in reponse.json()


@pytest.mark.parametrize("entete", [{}, {"Authorization": "Bearer E99"}, {"Authorization": "E01"}])
def test_sans_authentification_valide_la_reponse_est_401(client, entete):
    reponse = poster(client, D(2026, 12, 14), D(2026, 12, 14), entete)
    assert reponse.status_code == 401
