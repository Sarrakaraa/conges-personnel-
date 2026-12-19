"""Les données de départ de chaque test. pytest les recrée avant chaque test."""
import datetime

import pytest
from fastapi.testclient import TestClient

from app.depot import Depot
from app.main import creer_app
from app.modeles import DemandeConge, Salarie
from app.service import ServiceConge, jours_ouvrables

AUJOURDHUI = datetime.date(2026, 12, 4)   # un vendredi : le « jour du dépôt » de tous les tests


@pytest.fixture
def depot():
    """Étant donné : E01 (CDI, équipe A, solde 10 jours) · E02 et E03 (équipe A) ·
    E04 stagiaire (équipe A) · E05 (équipe B) · RH01 directrice RH.
    Aucune absence, aucun férié, aucun blocage."""
    depot = Depot()
    depot.ajouter_salarie(Salarie(id="E01", nom="Sarra", equipe="A", contrat="CDI", solde_initial=10))
    depot.ajouter_salarie(Salarie(id="E02", equipe="A", contrat="CDI", solde_initial=10))
    depot.ajouter_salarie(Salarie(id="E03", equipe="A", contrat="CDD", solde_initial=10))
    depot.ajouter_salarie(Salarie(id="E04", equipe="A", contrat="stagiaire", solde_initial=10))
    depot.ajouter_salarie(Salarie(id="E05", equipe="B", contrat="CDI", solde_initial=10))
    depot.ajouter_salarie(Salarie(id="RH01", equipe="RH", contrat="CDI", role="directrice RH"))
    return depot


@pytest.fixture
def service(depot):
    """Le Service seul, sans HTTP."""
    return ServiceConge(depot, aujourd_hui=lambda: AUJOURDHUI)


@pytest.fixture
def client(depot):
    """Un client qui envoie de vraies requêtes HTTP à l'API."""
    return TestClient(creer_app(depot, aujourd_hui=lambda: AUJOURDHUI))


def rendre_absent(depot, salarie, debut, fin, statut="acceptée"):
    """Prépare une absence déjà enregistrée pour un collègue."""
    jours = len(jours_ouvrables(debut, fin, depot.lire_jours_feries()))
    depot.enregistrer(DemandeConge(salarie=salarie, date_debut=debut, date_fin=fin,
                                   jours_ouvrables=jours, statut=statut))
