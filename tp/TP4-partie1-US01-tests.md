# TP4 — Partie 1 : tests des exemples de US-01

**Projet :** Demandes de congés du personnel — Sujet 13  
**Équipe :** LIBIS 2 — G3  
**Story principale :** US-01 — Soumettre une demande de congé annuel  
**Base documentaire :** `docs/stories/US-01-soumettre-une-demande-de-conge-annuel.md`, `docs/Exigences.md`, `docs/api/openapi.yaml`, `responses.md`, `tp/TP3-reponses.md` et la correction du TP4.

---

## 1. Périmètre et méthode

La story US-01 contient **14 exemples** et **5 critères d'acceptation**. Cette livraison traite uniquement la **partie 1 du TP4 : un test pour chaque exemple**. Les critères d'acceptation seront testés dans l'étape correspondante du TP4 ; ils ne sont pas remplacés par les tests d'exemples.

Conformément à la correction du TP4, chaque exemple doit être vérifié à deux niveaux :

1. **Test Service (`test_regle`)** : vérifie la décision métier et, en cas de refus, la règle qui justifie le refus. Il ne passe pas par HTTP.
2. **Test API (`test_contrat`)** : envoie une requête au contrat HTTP `POST /demandes-conge` et vérifie le code HTTP ainsi que les champs pertinents de la réponse.

Cela représente **14 tests Service + 14 tests API = 28 vérifications**.

> Important : le ZIP du dépôt fourni contient les spécifications, le backlog, les stories, les réponses du client, les diagrammes et le contrat OpenAPI, mais pas encore de code applicatif Python ni de fixtures pytest (`app/service.py`, `tests/conftest.py`, etc.). Ce document est donc le cahier de tests détaillé à transmettre à la personne qui réalise la partie 2. Les noms exacts des classes, méthodes, exceptions et fixtures devront être raccordés au code lorsqu'il sera créé ; ils ne sont pas inventés ici.

---

## 2. Contexte commun des tests

Sauf indication contraire dans un exemple :

- salarié : `E01` ;
- équipe : `A` ;
- contrat : `CDI` ;
- solde disponible : `10` jours ouvrables ;
- aucune demande existante ne crée de conflit ;
- aucun jour férié ne tombe dans la période ;
- les règles de date et de préavis sont respectées ;
- la demande porte sur un congé annuel.

Les données spécifiques d'un exemple remplacent uniquement les éléments concernés du contexte commun.

### Codes HTTP du contrat OpenAPI

| Code | Signification dans le contrat US-01 |
|---:|---|
| `201` | Demande créée ; elle peut être automatiquement acceptée ou rester en attente |
| `400` | Demande invalide ou règle portant sur la demande elle-même non respectée, notamment le préavis |
| `403` | Salarié hors périmètre v1 : contrat ni CDI ni CDD |
| `409` | Conflit avec l'état actuel : solde insuffisant, limite d'absents atteinte ou blocage de 30 jours |

Le statut métier (`acceptée`, `en attente`, etc.) ne doit pas être confondu avec le code HTTP. Une demande créée et mise en attente retourne également `201`.

---

## 3. Tableau des 14 exemples

| N° | Situation à tester | Décision métier attendue | HTTP attendu | Règle / exigence |
|---:|---|---|---:|---|
| 1 | Demande de 2 jours ouvrables, déposée 10 jours avant, solde suffisant et équipe sous la limite | Acceptée automatiquement ; jours réservés | 201 | REQ-F-17, RM-11 |
| 2 | Demande de 1 jour ouvrable, déposée 10 jours avant, solde suffisant et équipe sous la limite | Acceptée automatiquement ; jour réservé | 201 | REQ-F-17, RM-11 |
| 3 | Demande de 3 jours ouvrables, déposée 10 jours avant, solde suffisant et équipe sous la limite | En attente de décision du responsable ; jours réservés | 201 | REQ-F-03, RM-03, RM-11 |
| 4 | Demande de 5 jours ouvrables alors que le solde disponible est de 3 jours | Refusée automatiquement ; aucun jour réservé | 409 | RM-03, RM-05 |
| 5 | Premier jour ouvrable du congé situé à moins de 7 jours du dépôt | Refusée automatiquement | 400 | REQ-F-11, RM-04 |
| 6 | Demande déposée exactement 7 jours avant le premier jour ouvrable du congé | Préavis respecté ; acceptée ou en attente selon la durée et les autres règles | 201 | RM-04, RM-11 |
| 7 | Période comprenant un samedi et un dimanche | Samedi et dimanche exclus du calcul des jours ouvrables ; statut selon le nombre de jours ouvrables | 201 si la demande est créée | RM-02, RM-03 |
| 8 | Période comprenant un jour férié enregistré par le service RH | Jour férié exclu du calcul des jours ouvrables ; statut selon la durée restante | 201 si la demande est créée | REQ-F-19, RM-02 |
| 9 | Deux salariés de l'équipe sont déjà absents le même jour ouvré demandé | Refusée entièrement pour dépassement de la limite | 409 | REQ-F-10, RM-06 |
| 10 | Un seul salarié de l'équipe est déjà absent le jour ouvré demandé | Demande autorisée si les autres règles sont respectées ; statut selon la durée | 201 | RM-06, RM-11 |
| 11 | Demande de plus de 2 jours ouvrables, toutes les règles automatiques respectées | En attente de décision du responsable ; jours réservés | 201 | REQ-F-05, RM-03, RM-11 |
| 12 | Demande déposée par un salarié encore soumis au blocage de 30 jours | Refusée pendant le blocage | 409 | REQ-F-14, RM-09 |
| 13 | Demande saisie par la directrice RH avec dérogation autorisée ; solde suffisant et maximum de 3 absents non dépassé | Créée ; acceptée ou en attente selon la durée | 201 | REQ-F-16, RM-10, RM-11 |
| 14 | Demande d'un salarié dont le contrat n'est ni CDI ni CDD | Refusée car hors périmètre v1 | 403 | RM-12 |

### Précisions nécessaires pour les exemples 7, 8, 10 et 13

- **Exemple 7 :** choisir une période qui traverse réellement un samedi et un dimanche. Vérifier que seuls les jours du lundi au vendredi sont comptés. Pour isoler le calcul, choisir une période de deux jours ouvrables si l'on veut obtenir une acceptation automatique.
- **Exemple 8 :** préparer dans les données de test un jour férié effectivement enregistré par les RH et inclus dans la période. Vérifier qu'il n'est pas compté dans `joursOuvrables`. Pour isoler le calcul, choisir une demande de deux jours ouvrables hors jour férié.
- **Exemple 10 :** la limite est de deux absents maximum par équipe et par jour ouvré, demandes en attente comprises. Avec un seul salarié déjà absent, une deuxième absence reste possible si les autres règles sont respectées.
- **Exemple 13 :** la dérogation est une action de la directrice RH, et non une autorisation générale pour l'employé. La réponse du client précise que la directrice RH saisit elle-même la demande. L'OpenAPI fourni décrit toutefois le `POST /demandes-conge` sans détailler le mécanisme d'identification de ce rôle ; le test devra utiliser le mécanisme d'autorisation qui sera défini dans l'implémentation, sans inventer un champ JSON.

---

## 4. Détail « Étant donné / Quand / Alors » et assertions

### Exemple 1 — Acceptation automatique de 2 jours
- **Étant donné :** E01, contrat CDI, équipe A, solde de 10 jours, aucune absence conflictuelle.
- **Quand :** E01 soumet une demande de 2 jours ouvrables avec un préavis de 10 jours.
- **Alors — Service :** décision `acceptée` ; 2 jours sont réservés.
- **Alors — API :** `POST /demandes-conge` retourne `201` ; la réponse contient le statut `acceptée` et `joursOuvrables = 2`.

### Exemple 2 — Acceptation automatique de 1 jour
- **Étant donné :** même contexte de référence.
- **Quand :** E01 soumet une demande d'un jour ouvrable avec un préavis de 10 jours.
- **Alors — Service :** décision `acceptée` ; 1 jour est réservé.
- **Alors — API :** code `201` ; statut `acceptée` et `joursOuvrables = 1`.

### Exemple 3 — Demande de plus de 2 jours
- **Étant donné :** E01 dispose de 10 jours et toutes les règles sont respectées.
- **Quand :** E01 soumet une demande de 3 jours ouvrables avec un préavis de 10 jours.
- **Alors — Service :** décision `en attente` ; 3 jours sont réservés.
- **Alors — API :** code `201` ; statut `en attente` et `joursOuvrables = 3`.

### Exemple 4 — Solde insuffisant
- **Étant donné :** E01 dispose de 3 jours disponibles.
- **Quand :** E01 demande 5 jours ouvrables.
- **Alors — Service :** refus selon RM-05 ; aucun jour n'est réservé.
- **Alors — API :** code `409` et corps d'erreur conforme au schéma `Erreur`.

### Exemple 5 — Préavis inférieur à 7 jours
- **Étant donné :** la date de dépôt est telle que le premier jour ouvrable du congé est à moins de 7 jours.
- **Quand :** E01 soumet la demande.
- **Alors — Service :** refus selon RM-04.
- **Alors — API :** code `400` et corps d'erreur conforme au schéma `Erreur`.

### Exemple 6 — Préavis exactement égal à 7 jours
- **Étant donné :** le premier jour ouvrable du congé est exactement 7 jours après la date de dépôt.
- **Quand :** E01 soumet une demande respectant les autres règles.
- **Alors — Service :** le préavis est accepté ; la demande est `acceptée` si elle porte sur 2 jours ouvrables ou moins, sinon `en attente`.
- **Alors — API :** code `201` et statut correspondant à la durée.
- **Note :** l'hypothèse provisoire de la story est que « au moins 7 jours » inclut exactement 7 jours.

### Exemple 7 — Week-end exclu du calcul
- **Étant donné :** une période de congé traverse un samedi et un dimanche, sans jour férié.
- **Quand :** E01 soumet cette période.
- **Alors — Service :** seuls les jours du lundi au vendredi sont comptés ; le week-end ne diminue pas le solde.
- **Alors — API :** code `201` ; `joursOuvrables` correspond au nombre de jours ouvrables, pas au nombre de jours calendaires.

### Exemple 8 — Jour férié exclu du calcul
- **Étant donné :** un jour férié est enregistré dans la liste RH et tombe dans la période demandée.
- **Quand :** E01 soumet cette période.
- **Alors — Service :** le jour férié n'est pas compté dans les jours ouvrables ni déduit du solde.
- **Alors — API :** code `201` ; `joursOuvrables` exclut le jour férié.

### Exemple 9 — Limite d'absents déjà atteinte
- **Étant donné :** deux salariés de l'équipe A sont déjà absents le même jour ouvré demandé.
- **Quand :** E01 soumet une demande qui couvre ce jour.
- **Alors — Service :** refus selon RM-06 ; la demande entière est refusée, même si un seul jour dépasse la limite.
- **Alors — API :** code `409` et corps d'erreur conforme au schéma `Erreur`.

### Exemple 10 — Un seul salarié déjà absent
- **Étant donné :** un seul salarié de l'équipe A est déjà absent le jour demandé.
- **Quand :** E01 soumet une demande couvrant ce jour, avec un solde suffisant et les autres règles respectées.
- **Alors — Service :** la limite de deux absents n'est pas dépassée ; demande créée. Statut `acceptée` pour 2 jours ouvrables ou moins, `en attente` au-delà.
- **Alors — API :** code `201` et statut correspondant à la durée.

### Exemple 11 — Demande longue en attente
- **Étant donné :** E01 a un solde suffisant et toutes les règles automatiques sont respectées.
- **Quand :** E01 demande plus de 2 jours ouvrables.
- **Alors — Service :** statut `en attente` ; jours réservés.
- **Alors — API :** code `201` et statut `en attente`.

### Exemple 12 — Blocage de 30 jours
- **Étant donné :** E01 est encore dans la période de blocage de 30 jours après une annulation tardive d'un congé annuel accepté.
- **Quand :** E01 soumet une nouvelle demande de congé annuel.
- **Alors — Service :** refus selon RM-09.
- **Alors — API :** code `409` et corps d'erreur conforme au schéma `Erreur`.

### Exemple 13 — Dérogation autorisée par la directrice RH
- **Étant donné :** la directrice RH est autorisée à saisir une demande dérogatoire ; le solde est suffisant et le nombre d'absents ne dépasse pas 3 dans l'équipe pour chaque jour demandé.
- **Quand :** la directrice RH saisit la demande conformément au mécanisme d'autorisation de l'application.
- **Alors — Service :** demande créée ; statut `acceptée` pour 2 jours ouvrables ou moins, `en attente` au-delà, conformément à RM-11.
- **Alors — API :** code `201` ; statut et nombre de jours ouvrables conformes à la demande.

### Exemple 14 — Contrat hors périmètre
- **Étant donné :** le salarié a un contrat qui n'est ni CDI ni CDD (par exemple stagiaire ou intérimaire).
- **Quand :** il tente de soumettre une demande de congé annuel.
- **Alors — Service :** demande refusée selon RM-12.
- **Alors — API :** code `403` et corps d'erreur conforme au schéma `Erreur`.

---

## 5. Structure de tests à implémenter

Le projet fourni ne contient pas encore de code Python. Une fois le squelette applicatif et les fixtures créés par la personne chargée de la partie 2, les tests doivent être organisés dans `tests/test_us01_exemples.py`.

Pour chaque numéro `n` de 1 à 14, prévoir les deux cas suivants :

- `test_regle[exemple n]` : appeler directement le Service avec les données préparées et vérifier la décision / la règle.
- `test_contrat[exemple n]` : appeler `POST /demandes-conge` avec les mêmes données et vérifier le code HTTP et la réponse.

Les noms précis des fixtures, de la méthode du Service et des exceptions doivent être alignés sur le code réel. Ne pas créer artificiellement une signature telle que `service.soumettre(...)` si elle n'a pas encore été définie dans le diagramme de séquence et l'implémentation.

### Assertions minimales

- Demande créée : vérifier le statut HTTP `201`, le champ `statut`, `joursOuvrables` et les jours réservés lorsque le contexte permet de les consulter.
- Refus métier : vérifier la règle exacte côté Service et le code HTTP attendu côté API.
- Erreur HTTP : vérifier que le corps respecte le schéma OpenAPI `Erreur` (champ `message`).
- Week-end / jour férié : vérifier le calcul `joursOuvrables`, pas seulement le code HTTP.
- Refus : vérifier qu'aucun jour n'est réservé.

---

## 6. Couverture des critères d'acceptation (repérage, pas encore les tests de la partie 2)

| Critère d'acceptation de US-01 | Exemple(s) lié(s) |
|---|---|
| 1. Demande de 2 jours ouvrables ou moins acceptée automatiquement et jours réservés | 1, 2 |
| 2. Refus si deux salariés de l'équipe sont déjà absents le jour demandé | 9 |
| 3. Refus si le premier jour ouvrable est à moins de 7 jours | 5 |
| 4. Demande de plus de 2 jours mise en attente | 3, 11 |
| 5. Refus si le solde est insuffisant, sans réserver les jours | 4 |

Les tests dédiés à chacun des cinq critères d'acceptation restent à ajouter dans la suite du TP4.

---

## 7. Points à transmettre à la personne chargée de la partie 2

1. Implémenter les règles dans le Service selon l'ordre du diagramme de séquence existant, sans déplacer les vérifications arbitrairement.
2. Conserver les codes du contrat OpenAPI : `400` pour le préavis invalide, `403` pour le contrat hors périmètre, `409` pour les conflits liés à l'état actuel, `201` pour une demande créée acceptée ou en attente.
3. Les demandes en attente réservent déjà les jours ; les refus et annulations libèrent les jours (RM-03 / REQ-F-09).
4. Les demandes en attente comptent dans la limite des absents (RM-06).
5. Les congés exceptionnels et leur règle RM-07 ne font pas partie de cette story US-01, qui porte sur le congé annuel.
6. Pour l'exemple 13, respecter le rôle de la directrice RH décrit dans `responses.md` ; le mécanisme technique d'autorisation doit être clarifié dans l'implémentation.
7. Les deux questions ouvertes de US-01 sont encore signalées dans la story : le délai de 7 jours est provisoirement interprété en jours calendaires et exactement 7 jours est considéré comme conforme.

---

## 8. Sources du dépôt

- `docs/stories/US-01-soumettre-une-demande-de-conge-annuel.md`
- `docs/Exigences.md`
- `docs/api/openapi.yaml`
- `docs/backlog.md`
- `responses.md`
- `tp/TP3-reponses.md`
- `Correction - TP4 - Genie Logiciel.pdf` (Partie 1, pages 2 à 3)

**Fin du livrable — TP4, partie 1 uniquement.**
