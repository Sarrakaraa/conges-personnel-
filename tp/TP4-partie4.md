# TP4 — Partie 4 : Pull request et revue

**Projet :** Demandes de congés du personnel — Sujet 13  
**Équipe :** LIBIS 2 — G3  
**Story principale :** US-01 — Soumettre une demande de congé annuel

## Q7 — Préparer la pull request

### a) Vérification des critères d'acceptation

La story US-01 contient 5 critères d'acceptation. Ils sont couverts comme suit :

| Critère | Vérification dans le dépôt | Résultat |
|---|---|---|
| 1. Une demande de 2 jours ouvrables ou moins est acceptée automatiquement et les jours sont réservés. | `tests/test_us01_criteres.py` : `test_critere_1_une_demande_courte_est_acceptee_et_les_jours_sont_reserves` | Test dédié |
| 2. Si deux salariés de l'équipe sont déjà absents, la demande d'un troisième est refusée. | `tests/test_us01_exemples.py` : exemple 9, vérifié par `test_regle` et `test_contrat` | Testé |
| 3. Si le premier jour ouvrable est à moins de 7 jours, la demande est refusée. | `tests/test_us01_exemples.py` : exemple 5, vérifié par `test_regle` et `test_contrat` | Testé |
| 4. Une demande de plus de 2 jours reste en attente. | `tests/test_us01_exemples.py` : exemples 3 et 11, vérifiés par `test_regle` et `test_contrat` | Testé |
| 5. Si le solde est insuffisant, la demande est refusée sans réserver les jours. | `tests/test_us01_criteres.py` : `test_critere_5_un_solde_insuffisant_refuse_sans_reserver_les_jours` | Test dédié |

Les 14 exemples de la story sont également couverts par deux vérifications chacun dans `tests/test_us01_exemples.py` :
- `test_regle` vérifie la décision métier du Service et la règle indiquée dans le message de refus ;
- `test_contrat` vérifie le code HTTP et le contenu de la réponse de `POST /demandes-conge`.

Les critères 2, 3 et 4 sont déjà représentés par des exemples de la story ; ils ne sont donc pas dupliqués dans un autre fichier de tests. Les critères 1 et 5 possèdent des tests dédiés pour vérifier aussi la réservation ou la non-réservation des jours.

### b) Description à utiliser dans la pull request

**Titre proposé :** `TP4 — US-01 : tests, règles métier et intégration continue`

Copier le texte suivant dans la description de la pull request :

## Story

Fichier : `docs/stories/US-01-soumettre-une-demande-de-conge-annuel.md`

Story principale : **US-01 — Soumettre une demande de congé annuel**.

## Ce qui change

- Ajout des tests Service et API pour les 14 exemples de US-01.
- Ajout des tests dédiés aux critères d'acceptation 1 et 5.
- Vérification des critères 2, 3 et 4 par les exemples 9, 5 et 3/11.
- Implémentation des règles métier dans `app/service.py`, dans l'ordre prévu par le diagramme de séquence.
- Exposition de la route `POST /demandes-conge` conformément au contrat `docs/api/openapi.yaml`.
- Ajout du workflow GitHub Actions `.github/workflows/tests.yml`, qui exécute `pytest` lors des événements `push` et `pull_request`.

## Definition of Done

- [x] Les 14 exemples de la story possèdent un test Service et un test API.
- [x] Les 5 critères d'acceptation sont vérifiés.
- [x] Les règles métier sont codées dans le Service.
- [x] La route `POST /demandes-conge` respecte les codes HTTP du contrat OpenAPI.
- [x] Les vérifications du Service suivent l'ordre prévu par le diagramme de séquence.
- [x] Le workflow GitHub Actions lance automatiquement les tests.
- [x] `pytest` passe localement : **59 passed** au moment de la vérification du dépôt fourni.
- [ ] Le dernier workflow GitHub Actions de cette branche est vert.
- [ ] Un autre membre a effectué une revue et approuvé la pull request.

## Relecture demandée

Merci de vérifier particulièrement :
- la correspondance entre les règles RM-02 à RM-12 et leur implémentation dans `app/service.py` ;
- le refus complet d'une demande si la limite d'absents est dépassée un seul jour ;
- le fait que les demandes en attente réservent les jours et comptent dans la limite d'absents ;
- l'application de la limite de 3 absents uniquement pour la dérogation autorisée de la directrice RH.

## Q8 — Revue de la pull request

La revue doit être effectuée par un autre membre de l'équipe. La personne qui a ouvert la pull request ne doit pas approuver sa propre contribution.

Le relecteur doit :

1. Lire la description et vérifier que les fichiers annoncés sont bien présents.
2. Examiner les tests des 14 exemples et des 5 critères d'acceptation.
3. Vérifier que les règles métier sont dans `app/service.py` et non dans la route API.
4. Vérifier que l'API transforme correctement les exceptions du Service en réponses HTTP : 400, 403 et 409.
5. Consulter l'onglet **Actions** et vérifier que le workflow de la pull request est vert.
6. Ajouter au moins un commentaire précis sur une ligne de code si une clarification ou une amélioration est nécessaire.
7. Soumettre une revue **Approve** si le travail est correct, ou **Request changes** si une correction est nécessaire.

### Exemples de commentaires utiles pour cette story

- « Est-ce que les demandes en attente sont bien comptées dans le nombre d'absents de l'équipe ? »
- « Pourquoi le dépassement de la limite d'absents retourne-t-il HTTP 409 ? »
- « Le calcul des jours ouvrables exclut-il bien les jours fériés enregistrés par les RH ? »
- « La dérogation RM-10 est-elle réservée à la directrice RH et limitée à 3 absents au maximum ? »
- « Le solde est-il vérifié même lorsqu'une demande est saisie par la directrice RH ? »

### Étapes GitHub à effectuer

1. Pousser la branche de travail sur GitHub (ne pas travailler directement sur `main`).
2. Ouvrir **Pull requests** puis **New pull request**.
3. Choisir la branche de travail comme branche source et `main` comme branche cible.
4. Ajouter le titre et la description proposés ci-dessus.
5. Dans **Reviewers**, sélectionner l'enseignant et demander également la revue d'un autre membre de l'équipe.
6. Créer la pull request et vérifier le résultat dans **Actions**.
7. Attendre la revue et l'approbation. **Ne pas fusionner soi-même la pull request** : l'enseignant la validera.

> La pull request, son approbation et la coche verte GitHub sont des actions à réaliser sur le dépôt GitHub de l'équipe. Elles ne peuvent pas être déclarées terminées à partir du seul ZIP du projet.
