from pathlib import Path
from typing import Any
import json, time, uuid
from datetime import datetime, timezone
from ai.risk import RiskEngine
from api import settings
from api.crypto import encrypt_secret, decrypt_secret
from api.chain import Chain
from api.evidence import EvidenceStore
from api.mfa import MfaService

class UserProfiles:
    """Gère les profils utilisateurs (zone habituelle, secret TOTP chiffré)."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text("{}")

    def _load(self) -> dict[str, dict[str, Any]]:
        return json.loads(self.path.read_text() or "{}")

    def _save(self, data: dict[str, dict[str, Any]]) -> None:
        self.path.write_text(json.dumps(data, indent=2))

    def get(self, user: str) -> dict[str, Any] | None:
        data = self._load()
        profile = data.get(user)
        if not profile:
            return None
        if "totp_secret" in profile and profile["totp_secret"]:
            try:
                profile["totp_secret"] = decrypt_secret(profile["totp_secret"])
            except Exception:
                pass
        return profile

    def set(self, user: str, profile: dict[str, Any]) -> None:
        data = self._load()
        stored = dict(profile)
        if "totp_secret" in stored and stored["totp_secret"]:
            stored["totp_secret"] = encrypt_secret(stored["totp_secret"])
        data[user] = stored
        self._save(data)

    def delete(self, user: str) -> None:
        data = self._load()
        data.pop(user, None)
        self._save(data)

    def all(self) -> dict[str, dict[str, Any]]:
        data = self._load()
        for profile in data.values():
            if "totp_secret" in profile and profile["totp_secret"]:
                try:
                    profile["totp_secret"] = decrypt_secret(profile["totp_secret"])
                except Exception:
                    pass
        return data


    def update(self, user: str, **kwargs) -> None:
        data = self._load()
        if user not in data:
            data[user] = {}
        for key, value in kwargs.items():
            if key == "totp_secret" and value:
                value = encrypt_secret(value)
            data[user][key] = value
        self._save(data)

class ZeroTrustEngine:
    def __init__(self, chain: Chain, risk: RiskEngine, evidence: EvidenceStore, profiles: UserProfiles):
        self.chain, self.risk, self.evidence, self.profiles = chain, risk, evidence, profiles
        self.sessions: dict[str, dict] = {}
        self.mfa = MfaService(profiles)

    def context_risk(self, user: str, location: str | None) -> tuple[int, list[str]]:
        points, why = 0, []
        home = self.profiles.get(user).get("home_location")
        if location and home and location != home:
            points += settings.CONTEXT_RISK_LOCATION_MISMATCH
            why.append(f"zone inhabituelle ({location} au lieu de {home}) +{settings.CONTEXT_RISK_LOCATION_MISMATCH}")
        past = self.chain.deny_count(user)
        if past:
            p = min(settings.CONTEXT_RISK_FAST_DENY_CAP, past * settings.CONTEXT_RISK_PER_FAST_DENY)
            points += p
            why.append(f"{past} refus passes enregistres on-chain +{p}")
        return points, why

    def verify_otp(self, user: str, otp: str | None) -> bool:
        # Seul un secret active par l'utilisateur (QR code + premier code) est accepte.
        return self.mfa.verify(user, otp)

    def decide(
        self,
        user: str,
        device: str,
        resource: str,
        flow: dict,
        location: str | None = None,
        hour: int | None = None,
        otp: str | None = None,
        session_id: str | None = None,
        additional_context_risk: int = 0,
        additional_context_reasons: list[str] | None = None,
    ) -> dict:
        t0 = time.perf_counter()
        request_id = str(uuid.uuid4())
        hour = datetime.now(timezone.utc).hour if hour is None else hour
        timings = {}

        t = time.perf_counter()
        identity = self.chain.user(user)
        trusted_device = self.chain.device_trusted(device, user)
        timings["identity_ms"] = (time.perf_counter() - t) * 1000

        t = time.perf_counter()
        ai = self.risk.score(flow)
        timings["ai_ms"] = (time.perf_counter() - t) * 1000

        ctx_points, ctx_why = self.context_risk(user, location)
        ctx_points += additional_context_risk
        if additional_context_reasons:
            ctx_why.extend(additional_context_reasons)
        final_risk = min(100, ai["ai_risk"] + ctx_points)

        t = time.perf_counter()
        decision, reason = self.chain.evaluate(user, device, resource, final_risk, hour)
        timings["policy_ms"] = (time.perf_counter() - t) * 1000
        policy_decision = decision

        mfa = None
        if decision == "MFA" and otp is not None:
            mfa = self.verify_otp(user, otp)
            decision = "ALLOW" if mfa else "DENY"

        doc = {"request_id": request_id, "time_utc": datetime.now(timezone.utc).isoformat(), "hour_utc": hour, "user": user, "device": device, "resource": resource, "location": location, "identity": identity, "trusted_device": trusted_device, "ai": ai, "context_risk": ctx_points, "context_reasons": ctx_why, "final_risk": final_risk, "policy_decision": policy_decision, "reason": reason, "mfa_passed": mfa, "decision": decision, "session_id": session_id, "flow": flow}

        evidence_hash, cid = self.evidence.save(request_id, doc)
        timings["decision_ms"] = (time.perf_counter() - t0) * 1000

        result = {"request_id": request_id, "decision": decision, "reason": reason, "policy_decision": policy_decision, "mfa_enrolled": self.mfa.enabled(user), "risk": {"final": final_risk, "ai": ai["ai_risk"], "context": ctx_points, "context_reasons": ctx_why, "components": ai["components"], "predicted_class": ai["predicted_class"]}, "identity": {"role": identity["role"], "active": identity["active"], "trusted_device": trusted_device}, "mfa_passed": mfa, "evidence_hash": "0x" + evidence_hash.hex(), "ipfs_cid": cid, "timings": timings}

        if decision == "ALLOW":
            sid = session_id or str(uuid.uuid4())
            self.sessions[sid] = {"user": user, "device": device, "resource": resource, "location": location, "expires": time.time() + settings.SESSION_TTL_SECONDS}
            result["session"] = {"id": sid, "ttl_seconds": settings.SESSION_TTL_SECONDS}
        elif session_id:
            self.sessions.pop(session_id, None)
            result["session"] = {"id": session_id, "revoked": True}
        result["_audit"] = (request_id, user, device, resource, final_risk, decision, reason, evidence_hash)
        return result

    def reverify(self, session_id: str, flow: dict, hour: int | None = None) -> dict | None:
        s = self.sessions.get(session_id)
        if not s:
            return None
        if s["expires"] < time.time():
            self.sessions.pop(session_id, None)
            return {"decision": "DENY", "reason": "SESSION_EXPIRED", "session": {"id": session_id, "revoked": True}}
        return self.decide(s["user"], s["device"], s["resource"], flow, s["location"], hour, session_id=session_id)

    def write_audit(self, args) -> dict:
        tx = self.chain.log_decision(*args)
        return {"tx_hash": tx.tx_hash, "block": tx.block, "gas_used": tx.gas_used, "tx_seconds": round(tx.seconds, 4)}
