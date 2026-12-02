import asyncio
import httpx
import time
import json
import statistics
import uuid
from pathlib import Path

API_URL = "http://api:8000/access?sync_audit=true"
KEYCLOAK_URL = "http://keycloak:8080/realms/ztb/protocol/openid-connect/token"
N_REQUESTS = 50
CONCURRENCY = 5  # Nombre de requêtes simultanées

async def get_token():
    async with httpx.AsyncClient() as client:
        resp = await client.post(KEYCLOAK_URL, data={
            "client_id": "ztb-frontend",
            "username": "alice",
            "password": "alice123",
            "grant_type": "password"
        })
        resp.raise_for_status()
        return resp.json()["access_token"]

async def one_request(client: httpx.AsyncClient, token: str, semaphore: asyncio.Semaphore) -> tuple[float, str]:
    """Une demande d'accès réelle ; renvoie (latence en ms, décision ou code d'erreur HTTP)."""
    async with semaphore:
        start = time.perf_counter()
        resp = await client.post(
            API_URL,
            headers={"Authorization": f"Bearer {token}"},
            json={
                # L'utilisateur vient du jeton ; la ressource doit exister dans le smart contract AccessPolicy.
                "device": "dev-alice-01",
                "location": "Lyon",
                "resource": "charge:start",
                "nonce": str(uuid.uuid4()),
                "timestamp": int(time.time() * 1000),
            },
        )
        latency = (time.perf_counter() - start) * 1000
        outcome = resp.json().get("decision", "?") if resp.status_code == 200 else f"HTTP {resp.status_code}"
        return latency, outcome

async def main():
    print(f"Démarrage du benchmark : {N_REQUESTS} requêtes, concurrence = {CONCURRENCY}")
    token = await get_token()
    semaphore = asyncio.Semaphore(CONCURRENCY)

    async with httpx.AsyncClient(timeout=60.0) as client:
        tasks = [one_request(client, token, semaphore) for _ in range(N_REQUESTS)]
        wall_start = time.perf_counter()
        results = await asyncio.gather(*tasks)
        wall_seconds = time.perf_counter() - wall_start

    latencies = sorted(latency for latency, _ in results)
    outcomes = {}
    for _, outcome in results:
        outcomes[outcome] = outcomes.get(outcome, 0) + 1
    report = {
        "n_requests": N_REQUESTS,
        "concurrency": CONCURRENCY,
        "mean_ms": round(statistics.mean(latencies), 2),
        "median_ms": round(statistics.median(latencies), 2),
        "p95_ms": round(latencies[int(0.95 * len(latencies))], 2),
        "p99_ms": round(latencies[int(0.99 * len(latencies))], 2),
        "min_ms": round(min(latencies), 2),
        "max_ms": round(max(latencies), 2),
        # Débit réel : requêtes traitées par seconde sur la durée totale du test.
        "rps": round(N_REQUESTS / wall_seconds, 2),
        # Répartition des réponses : un benchmark qui ne mesure que des erreurs ne veut rien dire.
        "outcomes": outcomes,
    }

    Path("reports").mkdir(exist_ok=True)
    with open("reports/benchmark.json", "w") as f:
        json.dump(report, f, indent=2)
    
    print(json.dumps(report, indent=2))
    print("Résultats sauvegardés dans reports/benchmark.json")

if __name__ == "__main__":
    asyncio.run(main())
