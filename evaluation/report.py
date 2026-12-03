"""Tableau de resultats lisible (Markdown), a reprendre dans le rapport."""
from evaluation.workload import ATTACKS, LABELS


def pct(x) -> str:
    return "—" if x is None else f"{100 * x:.1f} %".replace(".", ",")


def ms(d: dict, key="mean") -> str:
    return "—" if not d else f"{d[key]:.0f} ms"


def markdown(s: dict) -> str:
    a, b = s["modes"]["avec_ia"], s["modes"]["sans_ia"]
    run, o = s["run"], s["ai_override"]
    lines = [
        "# Résultats de l'évaluation",
        "",
        f"{run['sessions_per_mode']} demandes par mode ({a['legit']} normales, {a['attacks']} attaques), "
        f"{run['accounts_per_mode']} comptes par mode, graine {run['seed']}, durée {run['duration_s']} s, {run['date_utc']}.",
        "",
        "## Indicateurs globaux (article, section 4.5)",
        "",
        "| Indicateur | Avec IA | Sans IA |",
        "|---|---|---|",
        f"| Exactitude | {pct(a['accuracy'])} | {pct(b['accuracy'])} |",
        f"| FAR (attaques acceptées) | {pct(a['far'])} | {pct(b['far'])} |",
        f"| FRR (demandes normales refusées) | {pct(a['frr'])} | {pct(b['frr'])} |",
        f"| Demandes normales avec MFA (gêne) | {pct(a['legit_mfa'])} | {pct(b['legit_mfa'])} |",
        f"| ADR (part de DENY) | {pct(a['adr'])} | {pct(b['adr'])} |",
        f"| Attaques arrêtées par DENY | {pct(a['attacks_stopped_by_deny'])} | {pct(b['attacks_stopped_by_deny'])} |",
        f"| Attaques arrêtées par la MFA seulement | {pct(a['attacks_stopped_by_mfa_only'])} | {pct(b['attacks_stopped_by_mfa_only'])} |",
        f"| Ratio de sessions valides | {pct(a['session_validity_ratio'])} | {pct(b['session_validity_ratio'])} |",
        f"| Risque moyen : normal / attaque | {a['risk_mean']['normal']} / {a['risk_mean']['attaque']} | {b['risk_mean']['normal']} / {b['risk_mean']['attaque']} |",
        f"| Pénalité moyenne d'historique (demandes normales) | +{a['legit_history_penalty_mean']} | +{b['legit_history_penalty_mean']} |",
        "",
        "## Attaques bloquées, par type",
        "",
        "| Type d'attaque | Avec IA | Sans IA |",
        "|---|---|---|",
        *[f"| {LABELS[c]} | {pct(a['blocked_by_category'].get(c))} | {pct(b['blocked_by_category'].get(c))} |" for c in ATTACKS],
        "",
        "## Par rôle",
        "",
        "| Rôle | Normales acceptées (avec / sans IA) | Attaques acceptées (avec / sans IA) |",
        "|---|---|---|",
        *[f"| {r} | {pct(a['by_role'][r]['normal_accepted'])} / {pct(b['by_role'][r]['normal_accepted'])} | "
          f"{pct(a['by_role'][r]['attacks_accepted'])} / {pct(b['by_role'][r]['attacks_accepted'])} |" for r in a["by_role"]],
        "",
        "## Temps de réponse",
        "",
        "| Mesure | Avec IA (moyenne / 95e centile) | Sans IA (moyenne / 95e centile) |",
        "|---|---|---|",
        *[f"| {label} | {ms(a[k])} / {ms(a[k], 'p95')} | {ms(b[k])} / {ms(b[k], 'p95')} |" for label, k in [
            ("Décision complète (latence)", "latency_ms"), ("Calcul de l'IA", "ai_ms"),
            ("Évaluation de la politique (PET)", "policy_ms"), ("Écriture sur la blockchain", "chain_log_ms")]],
        "",
        "## Ce que l'IA change",
        "",
        f"- Fréquence de correction par l'IA : **{pct(o['frequency'])}** des demandes ont une décision différente.",
        f"- Décisions rendues justes par l'IA : **{o['corrected']}** ; rendues fausses : **{o['degraded']}**.",
        "",
        "## Graphiques",
        "",
        "![Indicateurs](1_indicateurs.png)",
        "![Attaques bloquées](2_attaques.png)",
        "![Scores de risque](3_risque.png)",
        "![Temps de réponse](4_latence.png)",
        "![Exactitude au fil des sessions](5_exactitude.png)",
        "",
        "## Comment lire ces chiffres (à reprendre dans le rapport)",
        "",
        "- Une attaque est « bloquée » par un DENY **ou une MFA** (l'attaquant n'a pas le téléphone) ; une demande normale n'est « refusée » que par un DENY.",
        f"- L'IA analyse {run['distinct_network_flows']} flux réseau réels distincts (CICEVSE2024), réutilisés d'une demande à l'autre : "
        "ses résultats sur le trafic ne valent que pour ces flux.",
        "- Les demandes sont générées par script : ce n'est pas du trafic d'utilisateurs réels.",
        "- La latence est mesurée sur la route de décision, sans la vérification du jeton Keycloak ni le backend Java.",
        "",
    ]
    return "\n".join(lines)
