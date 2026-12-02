import pyotp
from api import settings
from api.chain import Chain
from api.pdp import UserProfiles

USERS = [
    ("alice", "User", "Lyon"),
    ("bob", "Fleet", "Paris"),
    ("root", "Admin", "Lyon"),
    ("eve", "User", "Lyon"),
]
DEVICES = [
    ("alice-phone", "alice"),
    ("dev-alice-01", "alice"),
    ("bob-laptop", "bob"),
    ("dev-bob-01", "bob"),
    ("root-laptop", "root"),
    ("eve-phone", "eve"),
    ("alice-device", "alice"),
    ("bob-device", "bob"),
    ("root-device", "root"),
    ("eve-device", "eve"),
]

def main() -> None:
    chain = Chain(settings.CHAIN_RPC_URL, settings.DEPLOYMENTS_FILE, settings.PDP_PRIVATE_KEY)
    profiles = UserProfiles(settings.USERS_FILE)

    for user, role, zone in USERS:
        if not chain.user(user)["registered"]:
            tx = chain.register_user(user, role)
            print(f"utilisateur {user:6s} ({role}) gas={tx.gas_used}")
        if not profiles.get(user):
            profiles.set(user, {"home_location": zone, "totp_secret": pyotp.random_base32()})
            print(f"profil {user:6s} créé (secret TOTP chiffré)")

    for device, owner in DEVICES:
        if not chain.registry.functions.getDevice(chain.w3.keccak(text=device)).call()[2]:
            tx = chain.register_device(device, owner)
            print(f"appareil {device:12s} -> {owner} gas={tx.gas_used}")

    print(f"Profils hors chaine (zones, secrets TOTP chiffrés) : {settings.USERS_FILE}")
    for user, *_ in USERS:
        profile = profiles.get(user)
        if profile and profile.get("totp_secret"):
            print(f" code TOTP actuel de {user:5s} : {pyotp.TOTP(profile['totp_secret']).now()}")

if __name__ == "__main__":
    main()
