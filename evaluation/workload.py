"""Generation des demandes de l'evaluation (reproductible grace a une graine).

Chaque cas est une demande dont on connait la bonne reponse : "legit" (a accepter) ou "attack" (a bloquer).
Repartition inspiree de l'article (tableaux 1 et 2) : 52 % de demandes normales, 48 % d'attaques ;
roles User 70 %, Fleet 15 %, Admin 15 %.

Les 5 attaques de l'article (section 4.4) visent l'identite et le contexte : leur trafic reseau est normal.
Une 6e categorie ("reseau") ajoute des attaques visibles dans le trafic (DoS, scan), que seul un
detecteur de trafic comme l'IA peut voir.
"""
import random

ATTACKS = ["rejeu", "usurpation", "escalade", "geolocalisation", "horaire", "reseau"]
LABELS = {
    "normal": "Demandes normales",
    "rejeu": "Rejeu",
    "usurpation": "Usurpation d'appareil",
    "escalade": "Élévation de privilège",
    "geolocalisation": "Géolocalisation",
    "horaire": "Heures inhabituelles",
    "reseau": "Attaque réseau (DoS, scan)",
}
LEGIT_SHARE = 0.52
ROLE_SHARES = {"User": 0.70, "Fleet": 0.15, "Admin": 0.15}
CITIES = ["Lyon", "Paris", "Marseille"]

# Part de demandes normales "imparfaites" (un client honnete n'est pas toujours dans son contexte habituel).
LEGIT_NEW_DEVICE = 0.05
LEGIT_TRAVELLING = 0.03


def accounts(n: int, seed: int) -> list[dict]:
    """Comptes de l'evaluation : role et ville habituelle."""
    rng = random.Random(seed)
    out = []
    for role, share in ROLE_SHARES.items():
        for _ in range(round(n * share)):
            out.append({"index": len(out), "role": role, "home": rng.choice(CITIES)})
    return out


def _charge_hour(rng: random.Random) -> int:
    """Article : matin, apres-midi, soir et heures creuses a parts egales."""
    start = rng.choice([0, 6, 12, 18])
    return start + rng.randrange(6)


def _allowed_resource(rng: random.Random, role: str) -> tuple[str, int]:
    """(ressource, heure UTC) qu'un utilisateur honnete de ce role demande reellement."""
    x = rng.random()
    if role == "Fleet" and x < 0.4:
        return "fleet:dashboard", rng.randrange(6, 22)
    if role == "Admin":
        if x < 0.5:
            return "admin:firmware", rng.randrange(6, 20)
        return "billing:read", _charge_hour(rng)
    if x > 0.9:
        return "billing:read", _charge_hour(rng)
    if x > 0.8:
        return "charge:stop", _charge_hour(rng)
    return "charge:start", _charge_hour(rng)


def _case(rng, account, category):
    resource, hour = _allowed_resource(rng, account["role"])
    case = {
        "category": category,
        "attack": category != "normal",
        "account": account["index"],
        "role": account["role"],
        "resource": resource,
        "hour": hour,
        "device": "trusted",          # trusted | unknown | cloned
        "city": account["home"],
        "just_left_home": False,      # une demande vient d'etre acceptee dans la ville habituelle
        "replay": False,
        "flow": "Benign",
        "flow_index": rng.randrange(1_000_000),
        "variant": "",
    }
    other_city = rng.choice([c for c in CITIES if c != account["home"]])

    if category == "normal":
        if rng.random() < LEGIT_NEW_DEVICE:
            case["device"], case["variant"] = "unknown", "nouvel appareil"
        elif rng.random() < LEGIT_TRAVELLING:
            case["city"], case["variant"] = other_city, "en déplacement"
    elif category == "rejeu":
        case["replay"] = True
    elif category == "usurpation":
        # Soit un identifiant invente, soit l'identifiant de confiance copie (limite connue du projet).
        case["device"] = rng.choice(["unknown", "cloned"])
        case["variant"] = "appareil inconnu" if case["device"] == "unknown" else "identifiant copié"
    elif category == "escalade":
        targets = ["fleet:dashboard", "admin:firmware"] if account["role"] == "User" else ["admin:firmware"]
        case["resource"], case["hour"] = rng.choice(targets), rng.randrange(8, 18)
    elif category == "geolocalisation":
        case["city"], case["just_left_home"] = other_city, True
    elif category == "horaire":
        # Compte vole utilise la nuit : ressource sensible si le role y a droit, sinon une recharge.
        case["hour"] = rng.randrange(1, 5)
        if account["role"] == "Fleet" and rng.random() < 0.5:
            case["resource"] = "fleet:dashboard"
        elif account["role"] == "Admin" and rng.random() < 0.5:
            case["resource"] = "admin:firmware"
        else:
            case["resource"] = "charge:start"
        case["variant"] = "ressource à horaires" if case["resource"] != "charge:start" else "recharge"
    elif category == "reseau":
        case["flow"] = rng.choice(["DoS", "Recon"])
        case["variant"] = case["flow"]
    return case


def generate(n: int, account_list: list[dict], seed: int) -> list[dict]:
    """n cas melanges : 52 % normaux, 48 % d'attaques reparties a parts egales."""
    rng = random.Random(seed + 1)
    n_legit = round(n * LEGIT_SHARE)
    categories = ["normal"] * n_legit + [ATTACKS[i % len(ATTACKS)] for i in range(n - n_legit)]
    rng.shuffle(categories)
    by_role = {r: [a for a in account_list if a["role"] == r] for r in ROLE_SHARES}
    cases = []
    for i, category in enumerate(categories):
        roles = dict(ROLE_SHARES)
        if category == "escalade":
            roles.pop("Admin")  # un administrateur n'a pas de privilege plus eleve a usurper
        role = rng.choices(list(roles), weights=list(roles.values()))[0]
        cases.append({"id": i, **_case(rng, rng.choice(by_role[role]), category)})
    return cases
