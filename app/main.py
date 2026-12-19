"""L'API : reçoit les requêtes HTTP et renvoie les réponses (code, message). Aucune règle métier."""
import datetime
from collections.abc import Callable

from fastapi import Depends, FastAPI, Header
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.depot import Depot
from app.modeles import DemandeConge, DemandeCongeCreation
from app.service import AccesRefuse, Conflit, HorsPerimetre, RegleNonRespectee, ServiceConge


class NonAuthentifie(Exception):
    pass


def erreur(code: int, message: str) -> JSONResponse:
    """Le corps d'erreur du contrat : le schéma Erreur de openapi.yaml."""
    return JSONResponse(status_code=code, content={"message": message})


def vers_json(demande: DemandeConge) -> dict:
    corps = {"id": demande.id, "salarie": demande.salarie,
             "dateDebut": demande.date_debut.isoformat(),
             "dateFin": demande.date_fin.isoformat(),
             "joursOuvrables": demande.jours_ouvrables, "statut": demande.statut}
    if demande.motif_refus:
        corps["motifRefus"] = demande.motif_refus
    return corps


def creer_app(depot: Depot,
              aujourd_hui: Callable[[], datetime.date] = datetime.date.today) -> FastAPI:
    app = FastAPI(title="Demandes de congés du personnel")
    service = ServiceConge(depot, aujourd_hui)

    def salarie_connecte(authorization: str | None = Header(default=None)) -> str:
        """REQ-NF-01. Le jeton « Bearer <identifiant> » est une simplification de la v1."""
        if not authorization or not authorization.startswith("Bearer "):
            raise NonAuthentifie()
        salarie_id = authorization.removeprefix("Bearer ").strip()
        if depot.lire_salarie(salarie_id) is None:
            raise NonAuthentifie()
        return salarie_id

    @app.exception_handler(NonAuthentifie)
    async def _non_authentifie(request, exc):
        return erreur(401, "Authentification requise.")

    @app.exception_handler(RequestValidationError)
    async def _corps_invalide(request, exc):
        return erreur(400, "Demande invalide : dates absentes ou mal écrites (AAAA-MM-JJ).")

    @app.post("/demandes-conge", status_code=201)
    def soumettre_une_demande(corps: DemandeCongeCreation,
                              salarie_id: str = Depends(salarie_connecte)):
        try:
            demande = service.soumettre(salarie_id, corps.dateDebut, corps.dateFin, pour=corps.salarie)
        except RegleNonRespectee as refus:
            return erreur(400, str(refus))
        except (HorsPerimetre, AccesRefuse) as refus:
            return erreur(403, str(refus))
        except Conflit as refus:
            return erreur(409, str(refus))
        return JSONResponse(status_code=201, content=vers_json(demande))

    return app
