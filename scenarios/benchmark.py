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

async def one_request(client: httpx.AsyncClient, token: str, semaphore: asyncio.Semaphore) -> float:
    async with semaphore:
        start = time.perf_counter()
        await client.post(
            API_URL,
            headers={"Authorization": f"Bearer {token}"},
            json={
                "user": "alice",
                "device": "dev-alice-01",
                "location": "Lyon",
                "resource": "borne:A",
                "nonce": str(uuid.uuid4()),
                "timestamp": int(time.time() * 1000),
            },
        )
        return (time.perf_counter() - start) * 1000

async def main():
    print(f"Démarrage du benchmark : {N_REQUESTS} requêtes, concurrence = {CONCURRENCY}")
    token = await get_token()
    semaphore = asyncio.Semaphore(CONCURRENCY)

    async with httpx.AsyncClient(timeout=60.0) as client:
        tasks = [one_request(client, token, semaphore) for _ in range(N_REQUESTS)]
        latencies = await asyncio.gather(*tasks)

    latencies.sort()
    report = {
        "n_requests": N_REQUESTS,
        "concurrency": CONCURRENCY,
        "mean_ms": round(statistics.mean(latencies), 2),
        "median_ms": round(statistics.median(latencies), 2),
        "p95_ms": round(latencies[int(0.95 * len(latencies))], 2),
        "p99_ms": round(latencies[int(0.99 * len(latencies))], 2),
        "min_ms": round(min(latencies), 2),
        "max_ms": round(max(latencies), 2),
        "rps": round(N_REQUESTS / (sum(latencies) / 1000 / N_REQUESTS), 2),
    }

    Path("reports").mkdir(exist_ok=True)
    with open("reports/benchmark.json", "w") as f:
        json.dump(report, f, indent=2)
    
    print(json.dumps(report, indent=2))
    print("Résultats sauvegardés dans reports/benchmark.json")

if __name__ == "__main__":
    asyncio.run(main())
