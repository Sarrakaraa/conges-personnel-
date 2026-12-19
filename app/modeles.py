"""Les concepts du métier (modèle du domaine) et la forme des données de l'API."""
import datetime
from dataclasses import dataclass

from pydantic import BaseModel

CONTRATS_AUTORISES = ("CDI", "CDD")          # RM-12 : hors de ces contrats = hors périmètre v1
STATUTS_RESERVANT = ("acceptée", "en attente")  # RM-03 : ces demandes réservent des jours
ROLE_DIRECTRICE_RH = "directrice RH"


@dataclass
class Salarie:
    id: str
    equipe: str
    contrat: str = "CDI"
    solde_initial: int = 10
    nom: str = ""
    role: str = "salarié"            # « salarié » ou « directrice RH »


@dataclass
class DemandeConge:
    salarie: str
    date_debut: datetime.date
    date_fin: datetime.date
    jours_ouvrables: int
    statut: str                      # acceptée, en attente, refusée, annulée
    id: int = 0
    motif_refus: str | None = None


class DemandeCongeCreation(BaseModel):
    """Le corps de POST /demandes-conge (schéma DemandeCongeCreation de openapi.yaml)."""
    dateDebut: datetime.date
    dateFin: datetime.date
    salarie: str | None = None       # réservé à la directrice RH : demande saisie pour un salarié (RM-10)
