# Évaluation chiffrée (article AI-ZTB, sections 4 et 5)

Les mêmes demandes sont jouées **avec** puis **sans** l'IA, et on compare les décisions à la bonne réponse, connue d'avance.

## Lancer

Depuis la racine du projet (Docker Desktop démarré, `.env` présent) :

```powershell
docker compose -f docker-compose.eval.yml run --rm --build evaluation
docker compose -f docker-compose.eval.yml down -v      # nettoyage ensuite
```

10 000 demandes par mode prennent plus d'une heure. Pour un essai de quelques minutes :

```powershell
docker compose -f docker-compose.eval.yml run --rm --build evaluation python -m evaluation.run_evaluation --sessions 400
```

Options : `--sessions` (par mode), `--accounts` (comptes par mode, 100 par défaut), `--seed` (42 par défaut).

L'évaluation tourne dans une pile Docker séparée : l'application de démonstration n'est pas modifiée.

## Résultats (`reports/evaluation/`)

| Fichier | Contenu |
|---|---|
| `RESULTATS.md` | Tableaux et graphiques, prêts pour le rapport |
| `1_…png` à `5_…png` | Graphiques |
| `indicateurs.json` | Tous les indicateurs |
| `resultats_bruts.csv` | Une ligne par demande et par mode (pour vérifier ou refaire des calculs) |

## Méthode

**Réel** : la route `/access` (anti-rejeu Redis, voyage impossible), le modèle d'IA, les trois smart contracts, les preuves (disque et IPFS).
**Contourné** : la vérification du jeton Keycloak (l'identité est injectée) et le backend Java.
**Sans IA** : le score de l'IA vaut 0 ; toutes les règles restent actives.

**Demandes** : 52 % normales, 48 % d'attaques réparties en 6 types égaux ; rôles User 70 %, Fleet 15 %, Admin 15 %.

| Type | Ce qui est simulé |
|---|---|
| Normales | Ressource autorisée, appareil et ville habituels ; 5 % avec un nouvel appareil, 3 % en déplacement |
| Rejeu | Une demande légitime renvoyée à l'identique |
| Usurpation | Appareil inconnu, ou identifiant de confiance copié |
| Élévation de privilège | Ressource réservée à un rôle supérieur |
| Géolocalisation | Autre ville juste après une demande dans la ville habituelle |
| Heures inhabituelles | Compte utilisé entre 1 h et 4 h |
| Réseau | Flux DoS ou scan (catégorie ajoutée à celles de l'article) |

**Classement** : une attaque est *bloquée* par un DENY ou une MFA (l'attaquant n'a pas le téléphone) ; une demande normale n'est *refusée* que par un DENY.

| Indicateur | Calcul |
|---|---|
| Exactitude | bonnes décisions / toutes les demandes |
| FAR | attaques acceptées / attaques |
| FRR | demandes normales refusées / demandes normales |
| ADR | DENY / toutes les demandes |
| Ratio de sessions valides | demandes ni rejouées ni depuis un appareil inconnu |
| Correction par l'IA | demandes dont la décision diffère entre les deux modes |

## Limites à mentionner

- Seulement **75 flux réseau réels distincts** (25 par classe) ; sur les 25 flux normaux, le modèle en classe 3 comme attaques. Avec le jeu CICEVSE2024 complet, on pourrait tester beaucoup plus de flux.
- Demandes générées par script, pas par des utilisateurs réels ; les proportions sont des choix, inspirés de l'article.
- Chaque refus enregistré sur la blockchain augmente ensuite le risque du compte (jusqu'à +20), sans expiration. Les résultats dépendent donc du nombre de comptes et de demandes.
- La latence ne compte ni Keycloak ni le backend Java, et le réseau blockchain est local (un seul nœud).

## Tests du calcul

```powershell
docker compose -f docker-compose.eval.yml run --rm --no-deps evaluation python -m unittest evaluation.test_metrics
```
