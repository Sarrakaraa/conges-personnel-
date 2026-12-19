"""Le Dépôt : lit et enregistre les données (en mémoire). Il ne contient aucune règle métier."""
import datetime

from app.modeles import STATUTS_RESERVANT, DemandeConge, Salarie


class Depot:
    def __init__(self):
        self._salaries: dict[str, Salarie] = {}
        self._demandes: list[DemandeConge] = []
        self._jours_feries: set[datetime.date] = set()
        self._blocages: dict[str, datetime.date] = {}
        self._prochain_id = 1

    # --- salariés -------------------------------------------------------
    def ajouter_salarie(self, salarie: Salarie) -> None:
        self._salaries[salarie.id] = salarie

    def lire_salarie(self, salarie_id: str) -> Salarie | None:
        return self._salaries.get(salarie_id)

    # --- jours fériés (US-19) -------------------------------------------
    def ajouter_jour_ferie(self, jour: datetime.date) -> None:
        self._jours_feries.add(jour)

    def lire_jours_feries(self) -> set[datetime.date]:
        return set(self._jours_feries)

    # --- demandes -------------------------------------------------------
    def enregistrer(self, demande: DemandeConge) -> DemandeConge:
        demande.id = self._prochain_id
        self._prochain_id += 1
        self._demandes.append(demande)
        return demande

    def lire_demandes_reservant(self, salarie_id: str) -> list[DemandeConge]:
        return [d for d in self._demandes
                if d.salarie == salarie_id and d.statut in STATUTS_RESERVANT]

    def lire_demandes_reservant_equipe(self, equipe: str) -> list[DemandeConge]:
        return [d for d in self._demandes
                if d.statut in STATUTS_RESERVANT
                and self._salaries[d.salarie].equipe == equipe]

    def jours_reserves(self, salarie_id: str) -> int:
        return sum(d.jours_ouvrables for d in self.lire_demandes_reservant(salarie_id))

    # --- blocage de 30 jours (US-12) -------------------------------------
    def bloquer(self, salarie_id: str, jusqu_au: datetime.date) -> None:
        self._blocages[salarie_id] = jusqu_au

    def lire_blocage(self, salarie_id: str) -> datetime.date | None:
        return self._blocages.get(salarie_id)
