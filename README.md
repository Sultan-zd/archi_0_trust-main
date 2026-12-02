# AI-ZTB

AI-ZTB est une application de démonstration d'accès Zero Trust pour des bornes de recharge de véhicules électriques.

À chaque demande, le système vérifie le contexte, calcule un score de risque avec un modèle IA, applique une politique de sécurité, puis peut exiger une authentification forte. La décision est :

- authentifiée et enregistrée dans PostgreSQL ;
- validée par un smart contract (`ALLOW`, `MFA` ou `DENY`) ;
- journalisée dans une blockchain locale ;
- accompagnée d'une preuve stockée sur IPFS.

```text
Angular :4200
    |
    | JWT Keycloak
    v
Spring Boot :8081 -> FastAPI :8000 -> IA + smart contracts
    |                    |
    |                    +-> Redis (anti-rejeu / état d'attaque)
    +-> PostgreSQL       +-> IPFS
                         +-> Hardhat
```

## Fonctionnalités

- Authentification OIDC avec Keycloak et protection des routes par rôles.
- Enregistrement des utilisateurs avec validation du mot de passe et limite anti-abus.
- Décisions `ALLOW`, `MFA` et `DENY` selon le contexte et les politiques.
- MFA TOTP avec activation par QR code et renouvellement du secret.
- Détection des rejets, déplacements impossibles, appareils inconnus et attaques réseau.
- Bornes, sessions de recharge, historique et supervision administrateur.
- Journal blockchain avec vérification d'intégrité.
- Preuves JSON stockées sur IPFS.
- Scénarios automatisés, tests unitaires et benchmark de latence.

## Architecture

| Composant | Technologie | Rôle |
|---|---|---|
| `frontend` | Angular 22, nginx | Interface utilisateur |
| `backend` | Java 21, Spring Boot | API métier, rôles, PostgreSQL, administration |
| `api` | Python, FastAPI | IA, politique Zero Trust, MFA, anti-rejeu |
| `keycloak` | Keycloak 26 | Identités, connexion et jetons JWT |
| `postgres` | PostgreSQL 17 | Bornes, utilisateurs métier et sessions |
| `redis` | Redis 7 | Nonces, état d'attaque et données temporaires |
| `chain` | Hardhat | Blockchain locale et smart contracts |
| `ipfs` | Kubo | Stockage décentralisé des preuves |
| `sniffer` | Python | Détection des floods SYN |

## Prérequis

- Docker Desktop avec WSL 2 sous Windows ;
- Docker Engine et le plugin Compose v2 sous Linux ;
- Docker Desktop sous macOS ;
- Ports disponibles : `4200`, `8000`, `8081`, `8180`, `8545`, `8089` et `5001`.

Java, Node.js, Python, Maven, PostgreSQL et les dépendances de développement ne sont pas nécessaires sur la machine hôte : ils sont utilisés dans les conteneurs.

## Démarrage rapide

Depuis la racine du projet :

```bash
cp .env.example .env
```

Sous Windows PowerShell :

```powershell
Copy-Item .env.example .env
```

Générez une clé MFA Fernet, puis ajoutez sa valeur à la variable `ZTB_MASTER_KEY` dans `.env` :

```bash
docker run --rm python:3.12-slim python -c "import base64, os; print(base64.urlsafe_b64encode(os.urandom(32)).decode())"
```

Ensuite, démarrez la stack :

```bash
docker compose up --build
```

Au premier lancement, Docker télécharge les images et construit les images Maven, npm et Solidity. Cette opération peut prendre plusieurs minutes.

Laissez ensuite le terminal ouvert et vérifiez l'état des services :

```bash
docker compose ps
```

Services principaux attendus : `keycloak`, `chain`, `redis`, `postgres`, `api`, `sniffer`, `backend`, `frontend` et `ipfs`. Les services `keycloak-init`, `deploy` et `seed` peuvent afficher `exited (0)` : leur exécution est normale.

Ouvrir l'application :

- Application : http://localhost:4200
- API FastAPI : http://localhost:8000/docs
- Backend : http://localhost:8081
- Console Keycloak : http://127.0.0.1:8180
- Hardhat : http://127.0.0.1:8545
- IPFS Gateway : http://localhost:8089

## Comptes de démonstration

| Utilisateur | Mot de passe | Rôle |
|---|---|---|
| `alice` | `alice123` | User |
| `bob` | `bob123` | Fleet |
| `root` | `root123` | Admin |
| `eve` | `eve123` | User révoquable |

Console administrateur Keycloak :

- URL : http://127.0.0.1:8180
- Utilisateur : `admin`
- Mot de passe : `admin`

Utilisez `localhost` ou `127.0.0.1` pour accéder aux interfaces. Une adresse IP de machine peut changer l'émetteur du jeton JWT et provoquer une erreur `401 invalid_token`.

## Configuration

Le fichier `.env` contrôle les secrets locaux :

```dotenv
ADMIN_API_KEY=change-me
ATTACK_SECONDS=20
ZTB_MASTER_KEY=<cle-base64-fernet>
```

Générez une clé de chiffrement Fernet compatible en lançant :

```bash
docker run --rm python:3.12-slim python -c "import base64, os; print(base64.urlsafe_b64encode(os.urandom(32)).decode())"
```

Ajoutez la valeur obtenue à `.env` :

```dotenv
ZTB_MASTER_KEY=<valeur-affichee>
```

- `ADMIN_API_KEY` est partagé entre le backend Spring Boot et les routes d'administration FastAPI.
- `ZTB_MASTER_KEY` chiffre les secrets MFA TOTP.
- `ATTACK_SECONDS` configure la durée du profil `attack`.

Pour une démonstration locale, les valeurs par défaut sont suffisantes. Elles ne doivent pas être utilisées en production.

## Parcours de démonstration

### 1. Décision `ALLOW`

1. Connectez-vous avec `alice` / `alice123`.
2. Ouvrez **Recharger**.
3. Sélectionnez une borne de Lyon.
4. Cliquez sur **Démarrer la charge**.
5. La décision attendue est `ALLOW`.

### 2. Décision `MFA`

1. Activez la MFA depuis **Sécurité (MFA)**.
2. Scannez le QR code avec Google Authenticator ou Microsoft Authenticator.
3. Confirmez avec le code à six chiffres.
4. Ouvrez une fenêtre privée ou utilisez un autre appareil non enregistré.
5. Démarrez une charge : la décision attendue est `MFA`.
6. Saisissez le code TOTP pour obtenir `ALLOW`.

Un QR code non confirmé expire après 10 minutes. Un code TOTP accepté ne peut pas être réutilisé immédiatement.

### 3. Décision `DENY`

1. Testez un micro-segment avec le rôle `admin:firmware` avec le compte `alice`.
2. Simulez un déplacement Lyon-Marseille trop rapide.
3. Rejouez une même requête avec le même nonce.
4. Utilisez une requête dont l'horodatage est trop ancien.

Le nonce doit être un UUID unique. Les requêtes datant de plus de 30 secondes, ou datées de plus de 5 minutes dans le futur, sont refusées. Redis conserve un nonce pendant 330 secondes (30 s + 5 min), ce qui empêche tout rejeu pendant toute la durée d'acceptation.

> La tolérance de 5 minutes vers le futur (`REQUEST_MAX_FUTURE_SKEW_SECONDS` dans `api/settings.py`) compense un décalage d'horloge entre le navigateur et le serveur, par exemple une VM. Sur des machines synchronisées (NTP), on peut la réduire à quelques secondes.

### 4. Administration

Connectez-vous avec `root` / `root123`.

- Consultez les bornes occupées et arrêtez une charge.
- Consultez les statistiques, décisions et alertes.
- Testez les politiques d'accès.
- Créez un utilisateur.
- Réinitialisez la MFA d'un utilisateur ayant perdu son téléphone.
- Révoquez `eve` pour couper son accès.
- Vérifiez l'intégrité d'une preuve dans le journal blockchain.

## Attaque réseau de démonstration

Lancez un vrai flood SYN depuis Docker :

```bash
docker compose --profile attack run --rm attacker
```

Durée par défaut : 20 secondes. Pour la modifier :

```bash
# Linux/macOS
ATTACK_SECONDS=60 docker compose --profile attack run --rm attacker

# Windows PowerShell
$env:ATTACK_SECONDS="60"; docker compose --profile attack run --rm attacker

# Windows cmd
set ATTACK_SECONDS=60 && docker compose --profile attack run --rm attacker
```

Dans un autre terminal, suivez le sniffer :

```bash
docker compose logs -f sniffer
```

Pendant l'attaque, les nouvelles demandes sont refusées avec un risque élevé. Quelques secondes après la fin du flood, l'accès redevient normal.

Si le service `api` est reconstruit ou recréé, recréez aussi le sniffer :

```bash
docker compose up -d --force-recreate sniffer
```

## Vérifier IPFS

Lors d'une décision, FastAPI affiche le CID de la preuve. Avec un CID affiché sous la forme `Qm...` :

```text
http://localhost:8089/ipfs/<CID>
```

Le document JSON correspondant doit être accessible depuis cette URL.

## Tests

### Tests FastAPI

```bash
docker compose exec api python -m unittest api.test_request_security api.test_mfa
```

### Scénarios de bout en bout

```bash
docker compose exec api python -m scenarios.run_scenarios
```

Le rapport est écrit dans `reports/scenarios.json`. Le script vérifie notamment le rejeu exact d'une requête, l'expiration d'un horodatage et le déplacement Lyon-Marseille.

### Tests backend Spring

```bash
docker run --rm -v "${PWD}/backend:/app" -v ztb-m2:/root/.m2 -w /app maven:3.9-eclipse-temurin-21 mvn -B test
```

Sous Windows cmd, remplacez `${PWD}` par `%cd%`.

### Compilation frontend

```bash
docker run --rm -v "${PWD}/frontend:/app" -w /app node:22 sh -c "npm ci && npx ng build"
```

Sous Windows cmd, remplacez `${PWD}` par `%cd%`.

### Vérifications HTTP

```bash
curl http://localhost:8000/health
curl http://localhost:8081/api/health
curl -i http://localhost:8081/api/stations
```

Le dernier appel doit retourner `401` lorsqu'aucun jeton n'est fourni.

### Benchmark

```bash
docker compose cp scenarios/benchmark.py api:/app/scenarios/benchmark.py
docker compose exec api python /app/scenarios/benchmark.py
```

Les résultats sont enregistrés dans `reports/benchmark.json`.

## Arrêt et remise à zéro

Arrêt avec conservation des données :

```bash
docker compose down
```

Redémarrage propre en conservant PostgreSQL, les profils MFA et les données IPFS :

```bash
docker compose down
docker compose up --build
```

Remise à zéro complète :

```bash
docker compose down -v
docker compose up --build
```

La commande `-v` supprime les volumes Docker : PostgreSQL, les identités locales, les secrets MFA, le volume IPFS et les déploiements de contrats sont recréés au démarrage.

## Structure du projet

```text
ztb/
├── api/                    # FastAPI : décision, MFA, anti-rejeu
├── ai/                     # Prétraitement, entraînement et scoring IA
├── backend/                # Spring Boot : API métier et administration
├── blockchain/             # Smart contracts Solidity et Hardhat
├── frontend/               # Interface Angular
├── keycloak/themes/ztb/    # Thème de connexion
├── scripts/                # Initialisation, seed et sniffer
├── scenarios/              # Scénarios de démonstration et benchmark
├── docker/                 # Dockerfiles Python et attaquant
├── docs/                   # Notes Docker et Spring/Angular
├── reports/                # Rapports et résultats d'entraînement
├── docker-compose.yml      # Stack Docker complète
└── .env.example            # Exemple de configuration locale
```

## Commandes utiles

```bash
docker compose ps
docker compose logs -f api
docker compose logs -f backend
docker compose logs -f sniffer
docker compose up -d --build backend
docker compose up -d --force-recreate sniffer
docker compose down
docker compose down -v
```

## Dépannage

| Symptôme | Solution |
|---|---|
| Docker daemon indisponible | Démarrez Docker Desktop ou `sudo systemctl start docker`. |
| Port déjà utilisé | Identifiez le processus avec `netstat -ano \| findstr :<port>` sous Windows, puis libérez le port ou modifiez le premier nombre dans `ports:`. |
| `401 invalid_token` | Utilisez `localhost:4200` et `127.0.0.1:8180`, sans passer par une adresse IP de la machine. |
| Keycloak ne démarre pas | Consultez `docker compose logs keycloak-init` et attendez la fin de son initialisation. |
| Alice demande toujours la MFA | Vérifiez `docker compose logs seed`, puis réinitialisez avec `docker compose down -v` si nécessaire. |
| L'attaque ne déclenche rien | Recréez le sniffer avec `docker compose up -d --force-recreate sniffer`, puis relancez l'attaque. |
| IPFS ne répond pas | Vérifiez `docker compose ps ipfs` et `docker compose logs ipfs`. |
| Premier build trop lent | Maven, npm et les dépendances sont encore téléchargés ; les lancements suivants utilisent le cache Docker. |
| Erreur sur `ZTB_MASTER_KEY` | Générez une nouvelle clé puis ajoutez-la à `.env` avant de démarrer les services. |

## Limites connues

- Les identifiants et clés par défaut sont réservés à la démonstration.
- La blockchain Hardhat est locale et volatile.
- IPFS utilise un volume Docker local ; il ne constitue pas un stockage de production distribué.
- Le sniffer observe le réseau du conteneur `api` et doit être recréé après un rebuild complet de celui-ci.
- Une clé MFA doit être gérée par un KMS ou un HSM en production.
- Les données d'attaque et les nonces sont temporaires, tandis que PostgreSQL et les profils MFA peuvent être persistants selon les volumes Docker.
