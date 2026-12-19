# TP4 — Partie 2 : faire passer les tests de US-01

**Projet :** Demandes de congés du personnel — Sujet 13 · **Story :** US-01 — Soumettre une demande de congé annuel

## 1. Ce qui a été ajouté au dépôt

```
conges-personnel/
├── app/
│   ├── modeles.py   ← Salarie, DemandeConge, DemandeCongeCreation (schéma de l'API)
│   ├── depot.py     ← lit et enregistre (aucune règle)
│   ├── service.py   ← les règles de US-01
│   └── main.py      ← POST /demandes-conge (reçoit, traduit le résultat en code HTTP)
├── tests/
│   ├── conftest.py              ← les données de départ
│   ├── test_us01_exemples.py    ← 14 exemples × 2 tests (Partie 1)
│   ├── test_us01_criteres.py    ← critères d'acceptation 1 et 5
│   └── test_us01_limites.py     ← cas aux limites
├── requirements.txt, pytest.ini
```

Résultat : `pytest` affiche **59 passed**.

## 2. Q3 — Les règles dans le Service

| Règle | Refus | Code | Pourquoi ce code |
|---|---|---:|---|
| Fin avant début | `RegleNonRespectee` | 400 | La demande est fausse quel que soit l'état du système. |
| RM-12 : contrat ni CDI ni CDD | `HorsPerimetre` | 403 | Le salarié n'est pas autorisé en version 1. |
| RM-02 : période sans jour ouvrable | `RegleNonRespectee` | 400 | Une période de week-end ne donnera jamais un jour ouvrable. |
| RM-04 : premier jour ouvrable à moins de 7 jours | `RegleNonRespectee` | 400 | La demande elle-même est trop tardive : renvoyée telle quelle, elle sera toujours refusée. |
| RM-09 : blocage de 30 jours actif | `Conflit` | 409 | La demande est correcte ; elle passera quand le blocage aura expiré. |
| RM-05 : solde insuffisant | `Conflit` | 409 | Dépend du solde actuel. |
| RM-06 / RM-10 : limite d'absents (2, ou 3 avec dérogation) | `Conflit` | 409 | Dépend du planning actuel de l'équipe. |

Ordre des vérifications dans `soumettre()` : d'abord ce qui ne demande aucune lecture (les dates), puis le salarié, puis les jours fériés (calcul des jours ouvrables et préavis), puis le blocage, le solde et enfin les absences de l'équipe. Si votre diagramme de séquence de US-01 place les vérifications dans un autre ordre, changez l'ordre dans `service.py` : les tests ne dépendent pas de l'ordre, sauf si une demande enfreint deux règles à la fois.

Le statut est décidé en dernier (RM-11) : 2 jours ouvrables ou moins → `acceptée` ; au-delà → `en attente`. Dans les deux cas, les jours sont réservés (RM-03) et le code est **201**.

## 3. Q4 — Le plafond d'absents (l'équivalent du chevauchement)

Le piège est le même que pour `chevauche()` : une règle qui regarde seulement le début ou la fin d'une période manque des cas. Ici, le Service ne compare pas des périodes : il **vérifie chaque jour ouvrable demandé** et compte, pour ce jour, les collègues de l'équipe dont une absence (acceptée ou en attente) contient ce jour : `début ≤ jour ≤ fin`. Un seul jour saturé suffit à refuser **toute** la demande (US-10, exemple 4). Les tests aux limites vérifient :

- une absence qui finit la veille, ou qui commence le lendemain, ne compte pas ;
- une absence de plusieurs jours compte sur chacun de ses jours ;
- une demande qui englobe les absences est refusée ;
- les demandes en attente comptent, les demandes refusées ou annulées non ;
- les absences d'une autre équipe ne comptent pas ;
- quand la directrice RH saisit la demande, la limite est de 3, pas plus (jamais 4), et le solde reste vérifié.

## 4. Q5 — Les critères d'acceptation

| Critère de US-01 | Où il est testé |
|---|---|
| 1. Demande de 2 jours ou moins : acceptée, jours réservés | `test_critere_1_…` (le test des exemples 1 et 2 vérifie aussi les jours réservés) |
| 2. Deux absents déjà : refus | exemple 9 |
| 3. Moins de 7 jours : refus | exemple 5 |
| 4. Plus de 2 jours : en attente | exemples 3 et 11 |
| 5. Solde insuffisant : refus, sans réserver les jours | `test_critere_5_…` |

## 5. Ordre de commits proposé (pour que GitHub Actions montre rouge puis vert)

1. `Squelette : modèles, dépôt, API` (le Service accepte tout)
2. `US-01 : un test par exemple` (rouge)
3. `RM-12` puis `RM-02 et RM-04` puis `RM-09` puis `RM-05` puis `RM-06 et RM-10` puis `RM-11` (un commit par règle, de moins en moins de tests en échec)
4. `Tests des critères et des limites` (vert)

## 6. Hypothèses à valider

- **Date du dépôt** : le Service reçoit une horloge (`aujourd_hui`). Les tests la fixent au vendredi 4 décembre 2026.
- **Préavis de 7 jours** : jours calendaires, jusqu'au premier jour **ouvrable** ; exactement 7 jours est accepté (hypothèse provisoire de la story).
- **Authentification** : le jeton `Authorization: Bearer E01` contient l'identifiant du salarié. C'est une simplification de la v1 ; sans jeton valide, la réponse est 401 (REQ-NF-01).
- **Exemple 13 (dérogation)** : d'après la réponse 9 du client (`responses.md`), c'est la directrice RH qui saisit la demande dérogatoire. Elle envoie `POST /demandes-conge` avec le champ optionnel `salarie` (ajouté à `openapi.yaml`) ; le Service applique alors la limite de 3 absents (RM-10), sans lever le préavis, le solde ni le blocage. Un autre utilisateur qui envoie `salarie` reçoit 403 (REQ-NF-02).
- **Exemple 14** : le code 403 est celui du contrat `openapi.yaml`.

## 7. Lancer les tests

```bash
pip install -r requirements.txt
pytest
```
