"""Indicateurs de l'article (section 4.5), calcules a partir des lignes brutes de l'evaluation.

Regle de classement (a rappeler dans le rapport) :
- une ATTAQUE est "bloquee" si la decision est DENY ou MFA (l'attaquant n'a pas le telephone du client) ;
  elle est "acceptee" seulement si la decision est ALLOW ;
- une demande NORMALE est "refusee" seulement si la decision est DENY ; une MFA est une gene
  (le client tape son code) et elle est comptee a part.
"""
from statistics import mean, median


def blocked(row: dict) -> bool:
    return row["decision"] != "ALLOW" if row["attack"] else row["decision"] == "DENY"


def correct(row: dict) -> bool:
    return blocked(row) if row["attack"] else not blocked(row)


def _share(rows, predicate) -> float | None:
    return sum(1 for r in rows if predicate(r)) / len(rows) if rows else None


def percentile(values, q: float) -> float:
    s = sorted(values)
    pos = (len(s) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def _timing(rows, key) -> dict:
    values = [r[key] for r in rows if r.get(key) is not None]
    if not values:
        return {}
    return {"mean": round(mean(values), 1), "median": round(median(values), 1), "p95": round(percentile(values, 0.95), 1)}


def summarize(rows: list[dict]) -> dict:
    """Indicateurs d'un mode ("avec IA" ou "sans IA")."""
    attacks = [r for r in rows if r["attack"]]
    legit = [r for r in rows if not r["attack"]]
    categories = sorted({r["category"] for r in attacks})
    roles = sorted({r["role"] for r in rows})
    return {
        "sessions": len(rows),
        "attacks": len(attacks),
        "legit": len(legit),
        "accuracy": _share(rows, correct),
        "far": _share(attacks, lambda r: not blocked(r)),
        "frr": _share(legit, blocked),
        "adr": _share(rows, lambda r: r["decision"] == "DENY"),
        "legit_mfa": _share(legit, lambda r: r["decision"] == "MFA"),
        "attacks_stopped_by_deny": _share(attacks, lambda r: r["decision"] == "DENY"),
        "attacks_stopped_by_mfa_only": _share(attacks, lambda r: r["decision"] == "MFA"),
        # Part des demandes non signalees comme rejouees ou venant d'un appareil inconnu.
        "session_validity_ratio": _share(rows, lambda r: not (r["flag_replay"] or r["flag_unknown_device"])),
        "legit_history_penalty_mean": round(mean([r["history_points"] for r in legit]), 2) if legit else None,
        "blocked_by_category": {c: _share([r for r in attacks if r["category"] == c], blocked) for c in categories},
        "by_role": {
            role: {
                "normal_accepted": _share([r for r in legit if r["role"] == role], lambda r: not blocked(r)),
                "attacks_accepted": _share([r for r in attacks if r["role"] == role], lambda r: not blocked(r)),
            }
            for role in roles
        },
        "latency_ms": _timing(rows, "wall_ms"),
        "ai_ms": _timing(rows, "ai_ms"),
        "policy_ms": _timing(rows, "policy_ms"),
        "chain_log_ms": _timing(rows, "audit_ms"),
        "risk_mean": {"normal": round(mean([r["risk"] for r in legit]), 1) if legit else None,
                      "attaque": round(mean([r["risk"] for r in attacks]), 1) if attacks else None},
    }


def override_frequency(with_ai: list[dict], without_ai: list[dict]) -> dict:
    """Part des demandes ou l'IA change la decision des regles seules (comparaison cas par cas)."""
    base = {r["case"]: r for r in without_ai}
    pairs = [(r, base[r["case"]]) for r in with_ai if r["case"] in base]
    changed = [(a, b) for a, b in pairs if a["decision"] != b["decision"]]
    return {
        "pairs": len(pairs),
        "frequency": len(changed) / len(pairs) if pairs else None,
        "corrected": sum(1 for a, b in changed if correct(a) and not correct(b)),
        "degraded": sum(1 for a, b in changed if not correct(a) and correct(b)),
    }
