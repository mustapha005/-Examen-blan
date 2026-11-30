# Vérifications exécutées

Date : **30 novembre 2026**. Environnement : Windows, Java 17.0.19, Maven 3.9.9, Node 24.15.0, Docker Desktop / moteur 29.8.1, Compose 5.5.1.

## Compilation et tests

| Contrôle | Résultat observé |
|---|---|
| `mvn -q verify` après correction JWT | Réussi, **27 tests**, 0 échec, 0 erreur |
| Sécurité JWT | 6 tests : token valide, audience absente/incorrecte, issuer incorrect, expiration, signature incorrecte |
| CustomerAggregate | 3 tests : création, relecture/mise à jour, e-mail invalide |
| ProductAggregate | 6 tests : stock insuffisant, idempotence, compensation, états, réservations concurrentes |
| OrderAggregate | 7 tests : transitions, activation en attente, refus, nouvelle tentative, montant falsifié |
| OrderStockSaga | 3 tests : confirmation complète, refus suivi d'une réponse tardive, abandon |
| Kafka Streams | 2 tests : frontières de 5 secondes, montants, doublons, temps d'événement et message retardé ; configuration RocksDB réelle activée |
| `npm ci` puis `npm run build` | TypeScript et production Vite réussis |
| `docker compose config --quiet` | Réussi |
| `docker compose up --build -d --wait --wait-timeout 900` | Réussi : **12 conteneurs healthy** |
| Rebuild des cinq services concernés, puis `docker compose up -d --no-build --wait --wait-timeout 900` après correction JWT | Réussi : **12 conteneurs healthy**, test d'intégration complet réussi |

Le relevé machine des suites réellement exécutées est disponible dans [unit-test-results.json](unit-test-results.json). Il se régénère après Maven avec `python scripts/collect-test-results.py`.

Vite signale un bundle JavaScript d'environ 637 ko avant compression ; la compilation réussit. Les tests négatifs des agrégats produisent des traces d'exceptions attendues dans les logs, sans échec JUnit.

## Tests d'intégration sur les services réels

Les vérifications initiales ont couvert Axon, MySQL, Kafka, Keycloak et les routes de la gateway :

- Connexion des deux utilisateurs de démonstration, issuer public correct et santé d'Axon.
- Création/mise à jour et projection client ; profil CLIENT privé ; requêtes anonymes refusées.
- Création et filtrage du catalogue ; changements d'état ; écritures CLIENT refusées.
- Prix issus du catalogue, remise, activation, diminution du stock, préparation, expédition et livraison.
- Refus d'une ligne après réservation d'une autre, compensation, nouvelle tentative après réapprovisionnement, restitution lors de l'abandon.
- Commandes CLIENT limitées à son profil et exécution logistique refusée.
- Flux SSE réel observé dans le navigateur après création d'une commande.

**Dernier contrôle complet après correction JWT : RÉUSSI.** `python -u scripts/smoke.py --stage all` s'est terminé avec le code 0 et `ALL INTEGRATION CHECKS PASSED`. Il confirme aussi le refus HTTP 401 des JWT sans audience et avec signature altérée, les sept spécifications OpenAPI, les fenêtres Kafka et le flux SSE. Sortie conservée dans [integration-results.txt](integration-results.txt).

## Vérification du navigateur

Application de production servie par le conteneur frontend, connectée aux API réelles :

1. Connexion OIDC ; la requête d'autorisation utilise `code_challenge_method=S256`.
2. Consultation du catalogue et création du client de démonstration « Client interface QA ».
3. Création d'une commande à deux lignes, dont une remise de 10 % : **280,00 MAD**.
4. Activation, préparation, expédition puis livraison de cette commande, via les boutons de l'interface.
5. Réception SSE : la fenêtre affiche **1 commande / 280,00 MAD**.
6. Vue de bureau et largeur mobile **390 px** : navigation fonctionnelle et absence de débordement horizontal de la page. Les grands tableaux disposent de leur propre défilement.
7. Retour à la largeur normale et au tableau de bord.

Les captures réelles sont conservées dans [captures/](captures/) et intégrées au [rapport PDF](rapport-complet.pdf) et à la [version Word](rapport-complet.docx). Les emplacements de captures ont été remplacés par les images effectivement enregistrées.

## Scénario illustré du rapport

Une nouvelle démonstration a été réalisée avec des données fictives, sans remplacer les résultats des tests précédents :

- Atlas Tech ; catégorie « Équipements informatiques » ; 12 claviers K8 à 449 MAD, 2 écrans IPS à 1 899 MAD et 20 souris M2 à 199 MAD.
- Commande `751cc07e-cc83-4076-8cad-164012d7ce5c` : deux claviers avec remise de 10 % et une souris, total **1 007,20 MAD**. Activation, préparation, expédition et livraison ont été réalisées dans l'interface.
- Stock après activation : **10 claviers, 2 écrans, 19 souris**.
- Commande `34be6d75-c725-4dbf-aeab-011ab10ac607` : un clavier et trois écrans, total **6 146,00 MAD**. L'activation a été refusée et la réservation du clavier compensée ; la commande reste CREATED et le stock reste 10 / 2 / 19.
- Une création supplémentaire de **449,00 MAD** a produit dans le navigateur une fenêtre analytique de **1 commande / 449,00 MAD**.

Les états finaux ont été relus sur les API et conservés dans [report-scenario.json](report-scenario.json). Les 16 captures portent sur les écrans de bureau ; le test responsive à 390 px reste celui de la validation initiale décrite ci-dessus.

## Défauts trouvés et corrigés

- Dépendance `axon-modelling` manquante et typage des autorités JWT lors des premiers builds.
- Annotation de rôle au niveau du contrôleur analytics qui protégeait aussi son publieur planifié : autorisations déplacées sur les méthodes HTTP.
- Configuration RocksDB remplacée au lieu de réutiliser celle de Kafka Streams : correction et test avec le même paramétrage.
- JAR verrouillés par les JVM locales sous Windows : arrêt des seules JVM du projet avant Maven.
- Audience JWT absente entraînant une réponse 500 : contrôle nul ajouté dans les validateurs backend et gateway ; six tests de régression ajoutés.

## Périmètre et limites

Ce relevé distingue les tests locaux exécutés des vérifications CI : aucune réussite GitHub Actions n'est déduite des seuls fichiers de workflow. Les comptes, les données créées par les tests et les mots de passe sont destinés à la démonstration locale. Le déploiement reste mono-instance ; les volumes conservent les données.
