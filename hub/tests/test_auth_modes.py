"""Tests for flexible auth modes: totp_mode='once', pin_bio, one_tap, and POST /auth/mode."""
from __future__ import annotations

import json
import time
from fastapi.testclient import TestClient

from turbo_hub import crypto, totp
from turbo_hub.app import Settings, create_app
from turbo_hub.runners import FakeRunner
from turbo_hub.store import SecretStore


def _signed_headers(method: str, path: str, body: bytes, priv, device_id: str, auth_priv=None, session: str = ""):
    ts = str(int(time.time() * 1000))
    nonce = f"n{time.time_ns()}"
    msg = crypto.canonical_request(method, path, body, ts, nonce)
    h = {"X-Device": device_id, "X-Ts": ts, "X-Nonce": nonce, "X-Sig": crypto.sign(priv, msg)}
    if auth_priv is not None:
        h["X-Auth-Sig"] = crypto.sign(auth_priv, msg)
    if session:
        h["X-Session"] = session
    return h


def _pair_device(client: TestClient, admin_token: str):
    priv = crypto.generate_key()
    auth_priv = crypto.generate_key()
    pub = crypto.pub_to_b64(priv.public_key())
    auth_pub = crypto.pub_to_b64(auth_priv.public_key())
    p = client.post("/admin/pairing", headers={"X-Admin-Token": admin_token}).json()
    body = json.dumps({"code": p["code"], "name": "TestPhone", "pub": pub, "authPub": auth_pub}).encode()
    ts = str(int(time.time() * 1000))
    nonce = f"pair{time.time_ns()}"
    msg = crypto.canonical_request("POST", "/pair", body, ts, nonce)
    r = client.post("/pair", content=body, headers={
        "X-Ts": ts, "X-Nonce": nonce, "X-Sig": crypto.sign(priv, msg), "X-Auth-Sig": crypto.sign(auth_priv, msg),
    })
    assert r.status_code == 200
    return r.json()["deviceId"], priv, auth_priv


def test_totp_mode_once_requires_2fa_only_first_time(tmp_path):
    app = create_app(Settings(data_dir=tmp_path, runner_factory=FakeRunner, totp_required=True,
                              totp_mode="once", biometric_required=True,
                              loopback_hosts=("127.0.0.1", "testclient")))
    client = TestClient(app)
    store = SecretStore(tmp_path)
    admin_token = store.admin_token
    dev_id, priv, auth_priv = _pair_device(client, admin_token)

    # First time: /policy says totp is needed
    r_pol1 = client.get("/policy", headers=_signed_headers("GET", "/policy", b"", priv, dev_id))
    assert r_pol1.status_code == 200
    assert r_pol1.json()["needs"]["totp"] is True
    assert r_pol1.json()["authMode"] == "totp_once"

    # First session without TOTP is rejected
    b_empty = json.dumps({"totp": ""}).encode()
    r_fail = client.post("/session/start", content=b_empty,
                         headers=_signed_headers("POST", "/session/start", b_empty, priv, dev_id, auth_priv))
    assert r_fail.status_code == 401

    # First session WITH valid TOTP succeeds and marks device trusted
    code = totp.code_at(store.totp_secret, int(time.time() // totp.PERIOD))
    b_ok = json.dumps({"totp": code}).encode()
    r_ok1 = client.post("/session/start", content=b_ok,
                        headers=_signed_headers("POST", "/session/start", b_ok, priv, dev_id, auth_priv))
    assert r_ok1.status_code == 200
    sid = r_ok1.json()["sessionId"]

    # Subsequent /policy says totp is NO LONGER needed for this device
    r_pol2 = client.get("/policy", headers=_signed_headers("GET", "/policy", b"", priv, dev_id))
    assert r_pol2.json()["needs"]["totp"] is False
    assert r_pol2.json()["totpVerified"] is True

    # Second session succeeds WITHOUT any TOTP code (fingerprint/PIN only!)
    r_ok2 = client.post("/session/start", content=b_empty,
                        headers=_signed_headers("POST", "/session/start", b_empty, priv, dev_id, auth_priv))
    assert r_ok2.status_code == 200

    # Owner can also switch to pin_bio or one_tap from the phone
    b_mode = json.dumps({"mode": "pin_bio"}).encode()
    r_mode = client.post("/auth/mode", content=b_mode,
                         headers=_signed_headers("POST", "/auth/mode", b_mode, priv, dev_id, auth_priv, session=sid))
    assert r_mode.status_code == 200
    assert r_mode.json()["authMode"] == "pin_bio"
    assert r_mode.json()["needs"] == {"totp": False, "biometric": True}
