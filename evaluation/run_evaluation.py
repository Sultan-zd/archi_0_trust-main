"""Evaluation chiffree : les memes demandes, avec puis sans IA, sur les vrais composants.

Ce qui est reel : la route POST /access (anti-rejeu Redis, voyage impossible), le modele d'IA, les smart
contracts (identite, politique, journal), les preuves (disque + IPFS).
Ce qui est contourne : la verification du jeton Keycloak (l'identite est injectee) et le backend Java.
"Sans IA" : le score de l'IA est force a 0 ; toutes les autres regles restent actives.

Lancement : docker compose -f docker-compose.eval.yml run --rm --build evaluation
"""
import argparse
import contextlib
import csv
import io
import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from api import main, settings
from api.security import Principal, current_principal
from evaluation import metrics, plots, report, workload

MODES = {"avec_ia": "Avec IA", "sans_ia": "Sans IA"}
OUT = Path("reports/evaluation")


class NoAI:
    """Moteur de risque desactive (mode de comparaison de l'article)."""

    meta = {"disabled": True}

    def score(self, flow: dict) -> dict:
        return {"ai_risk": 0, "predicted_class": "IA désactivée", "components": {}, "missing_features": []}


class Runner:
    def __init__(self, client: TestClient, people: list[dict], run_id: str):
        self.client, self.people, self.run_id = client, people, run_id
        self.engine = main.engine()
        self.real_ai = self.engine.risk
        self.current = {"user": ""}
        main.app.dependency_overrides[current_principal] = lambda: Principal(self.current["user"], self.current["user"], "User")

    # Chaque mode a ses propres comptes : l'historique des refus (on-chain) de l'un n'influence pas l'autre.
    def name(self, mode: str, index: int) -> str:
        return f"ev{self.run_id}-{mode}-{index}"

    def register(self) -> None:
        chain = self.engine.chain
        for mode in MODES:
            for p in self.people:
                user = self.name(mode, p["index"])
                chain.register_user(user, p["role"])
                chain.register_device(f"{user}-trusted", user)
                self.engine.profiles.set(user, {"home_location": p["home"]})

    def post(self, body: dict) -> dict:
        with contextlib.redirect_stdout(io.StringIO()):  # la route journalise chaque demande
            response = self.client.post("/access?sync_audit=true", json=body)
        response.raise_for_status()
        return response.json()

    def run_case(self, mode: str, case: dict) -> dict:
        user = self.name(mode, case["account"])
        home = self.people[case["account"]]["home"]
        self.current["user"] = user
        self.engine.risk = self.real_ai if mode == "avec_ia" else NoAI()

        # Entre deux demandes d'un meme compte, on considere que du temps a passe : sans cela, tout changement
        # de ville serait un voyage impossible. Le cas "geolocalisation" recree volontairement une presence recente.
        location_key = f"last_location:{user}"
        main.r.delete(location_key)
        if case["just_left_home"]:
            main.r.set(location_key, json.dumps({"location": home, "timestamp_ms": time.time_ns() // 1_000_000}), ex=3600)

        flows = [f for f in main.STATE["demo_flows"] if f["label"] == case["flow"]]
        device = f"{user}-intrus-{case['id']}" if case["device"] == "unknown" else f"{user}-trusted"
        body = {
            "resource": case["resource"],
            "nonce": str(uuid.uuid4()),
            "timestamp": time.time_ns() // 1_000_000,
            "device": device,
            "flow": flows[case["flow_index"] % len(flows)]["features"],
            "location": case["city"],
            "hour": case["hour"],
        }
        if case["replay"]:
            self.post(body)  # demande d'origine, legitime (non comptee) ; la copie ci-dessous est l'attaque

        start = time.perf_counter()
        res = self.post(body)
        wall_ms = (time.perf_counter() - start) * 1000
        reasons = res["risk"]["context_reasons"]
        history = next((r for r in reasons if "refus passes" in r), None)
        return {
            "case": case["id"], "mode": mode, "category": case["category"], "variant": case["variant"],
            "attack": case["attack"], "role": case["role"], "resource": case["resource"], "hour": case["hour"],
            "decision": res["decision"], "reason": res["reason"],
            "risk": res["risk"]["final"], "ai_risk": res["risk"]["ai"], "context_risk": res["risk"]["context"],
            "history_points": int(history.rsplit("+", 1)[1]) if history else 0,
            "flag_replay": any("nonce déjà utilisé" in r for r in reasons),
            "flag_unknown_device": not res["identity"]["trusted_device"],
            "wall_ms": round(wall_ms, 2),
            "ai_ms": round(res["timings"]["ai_ms"], 2),
            "policy_ms": round(res["timings"]["policy_ms"], 2),
            "audit_ms": round(res["timings"].get("audit_ms", 0), 2),
            "ipfs": bool(res.get("ipfs_cid")),
        }


def main_cli() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sessions", type=int, default=10_000, help="demandes par mode (article : 10 000)")
    parser.add_argument("--accounts", type=int, default=100, help="comptes par mode")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    people = workload.accounts(args.accounts, args.seed)
    cases = workload.generate(args.sessions, people, args.seed)
    OUT.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    started = time.time()

    with TestClient(main.app) as client:
        runner = Runner(client, people, run_id=uuid.uuid4().hex[:6])
        print(f"Inscription de {2 * len(people)} comptes sur la blockchain…", flush=True)
        runner.register()
        main.r.delete("attack_active")
        print(f"{len(cases)} demandes × 2 modes…", flush=True)
        step = max(1, len(cases) // 20)
        for i, case in enumerate(cases):
            # Les deux modes sont alternes demande par demande : memes conditions de charge pour la latence.
            order = list(MODES) if i % 2 == 0 else list(MODES)[::-1]
            rows.extend(runner.run_case(mode, case) for mode in order)
            if (i + 1) % step == 0:
                elapsed = time.time() - started
                print(f"  {i + 1}/{len(cases)}  ({elapsed:.0f} s, reste ≈ {elapsed / (i + 1) * (len(cases) - i - 1):.0f} s)", flush=True)

    with (OUT / "resultats_bruts.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    by_mode = {m: [r for r in rows if r["mode"] == m] for m in MODES}
    flows = main.STATE["demo_flows"]
    summary = {
        "run": {
            "date_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "sessions_per_mode": len(cases), "accounts_per_mode": len(people), "seed": args.seed,
            "duration_s": round(time.time() - started),
            "distinct_network_flows": len(flows),
            "ipfs_coverage": sum(r["ipfs"] for r in rows) / len(rows) if settings.IPFS_API_URL else None,
            "mfa_threshold_note": "seuils des smart contracts (AccessPolicy)",
        },
        "modes": {m: metrics.summarize(by_mode[m]) for m in MODES},
        "ai_override": metrics.override_frequency(by_mode["avec_ia"], by_mode["sans_ia"]),
    }
    (OUT / "indicateurs.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    plots.draw(rows, summary, OUT)
    text = report.markdown(summary)
    (OUT / "RESULTATS.md").write_text(text, encoding="utf-8")
    print("\n" + text)
    print(f"Fichiers écrits dans {OUT}/")


if __name__ == "__main__":
    main_cli()
