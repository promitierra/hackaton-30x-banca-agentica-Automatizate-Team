"""Micro-backend FastAPI para UC-01 · Anticipos y Legalización con identidad Belo.

Expone el núcleo determinístico (geocercas, políticas YAML, cálculo Decimal e idempotencia),
gestión de roles Conductor <-> Administrador, puente seguro hacia Sol Promitierra (TTS + STT en vivo)
e interpretación de lenguaje natural vía Gemini con respaldo determinístico local.
"""

from __future__ import annotations

import json
import math
import os
import re
import secrets
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Literal

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent

SOL_API_KEY = os.getenv("SOL_API_KEY", "").strip()
SOL_VOICE_ID = os.getenv("SOL_VOICE_ID", "v_aaasbr3650tioh").strip()
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "").strip()
MAPBOX_PUBLIC_TOKEN = os.getenv("MAPBOX_PUBLIC_TOKEN", "").strip()

POLICY_YAML = """uc01_geofence_policy:
  mode: "yaml_deterministic_harness" # Emulación de smart contract (sin blockchain on-chain)
  rail: "BELOTAG"                    # Fee 0 COLt (verificado en belo_get_transfer_networks)
  currency: "COLt"                   # 1:1 COP, 0 decimales
  require_registered_driver: true
  require_gps_inside_geofence: true
  idempotency_window_seconds: 60
  checkpoints:
    puerto_triunfo:
      label: "Parada Logística Puerto Triunfo"
      center: [-74.7375, 5.9011]
      radius_km: 8.0
      max_advance_colt: 400000
    medellin_mayorista:
      label: "Central Mayorista Itagüí (Medellín)"
      center: [-75.5906, 6.1856]
      radius_km: 10.0
      max_settlement_colt: 1000000
  uc01b_settlement:
    anticipo_base_colt: 1000000
    comision_pct: 10
    tolerancia_exceso_pct: 5
    topes_categoria_colt:
      hospedaje: 600000
      transporte: 300000
      alimentacion: 200000"""

CHECKPOINTS: dict[str, dict[str, Any]] = {
    "origen": {
        "id": "origen",
        "label": "Bogotá · Puente Aranda (Salida)",
        "coords": [-74.1155, 4.6285],
        "radius_km": 0.0,
        "max_colt": Decimal("1000000"),
    },
    "puerto_triunfo": {
        "id": "puerto_triunfo",
        "label": "Puerto Triunfo · Parada Logística",
        "coords": [-74.7375, 5.9011],
        "radius_km": 8.0,
        "max_colt": Decimal("400000"),
    },
    "medellin_mayorista": {
        "id": "medellin_mayorista",
        "label": "Medellín · Central Mayorista Itagüí",
        "coords": [-75.5906, 6.1856],
        "radius_km": 10.0,
        "max_colt": Decimal("1000000"),
    },
}

UC01B_BREAKDOWN: dict[str, Any] = {
    "anticipo_inicial": "1000000",
    "hospedaje": "500000",
    "transporte": "300000",
    "alimentacion": "200000",
    "exceso_no_deducible": "200000",
    "deducibles_total": "1000000",
    "comision_base": "380000",
    "tolerancia_pct": 5,
    "exceso_pct": 20,
    "tolerance_exceeded": True,
    "giro_final": "380000",
}


class LoginInput(BaseModel):
    role: Literal["conductor", "supervisor", "admin"] | None = None
    identifier: str = Field(..., min_length=2, max_length=120)
    pin: str | None = Field(default=None, max_length=12)


class CompanySetupInput(BaseModel):
    company_name: str = Field(..., min_length=2, max_length=100)
    company_belotag: str = Field(..., min_length=2, max_length=60)
    admin_name: str = Field(..., min_length=2, max_length=80)
    admin_belotag: str = Field(..., min_length=2, max_length=60)
    admin_pin: str = Field(default="1234", min_length=4, max_length=8)
    initial_balance_colt: int = Field(default=3500000, ge=100000, le=100000000)


class CreateUserInput(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    belotag: str = Field(..., min_length=2, max_length=60)
    email: str = Field(default="", max_length=120)
    role: Literal["supervisor", "conductor"] = "conductor"
    trip_id: str = Field(default="VIAJE-BOG-MED-042", max_length=40)


class ContractAcceptInput(BaseModel):
    belotag: str = Field(..., min_length=2, max_length=60)


class GovernanceInput(BaseModel):
    puerto_triunfo_max_colt: int = Field(default=400000, ge=50000, le=5000000)
    puerto_triunfo_radius_km: float = Field(default=8.0, ge=1.0, le=50.0)
    medellin_max_colt: int = Field(default=1000000, ge=100000, le=10000000)
    medellin_radius_km: float = Field(default=10.0, ge=1.0, le=50.0)


class AiGovernanceInput(BaseModel):
    prompt: str = Field(..., min_length=4, max_length=1200)
    apply: bool = Field(default=False)


class NotificationRespondInput(BaseModel):
    belotag: str = Field(..., min_length=2, max_length=60)
    notification_id: str = Field(..., min_length=3, max_length=64)
    decision: Literal["accept", "reject"]


class LocationPingInput(BaseModel):
    belotag: str = Field(..., min_length=2, max_length=60)
    coords: list[float] = Field(..., min_length=2, max_length=2)
    source: Literal["device", "simulated"] = "device"


class RegisterDriverInput(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    email: str = Field(..., min_length=4, max_length=120)
    belotag: str = Field(..., min_length=2, max_length=60)
    role: str = Field(default="conductor", max_length=40)


class AgentRequestInput(BaseModel):
    driver_belotag: str = Field(..., min_length=2, max_length=60)
    message: str = Field(..., min_length=2, max_length=1000)
    gps_coords: list[float] = Field(..., min_length=2, max_length=2)
    checkpoint_hint: str | None = None


class AdminDecideInput(BaseModel):
    request_id: str = Field(..., min_length=3, max_length=64)
    approved: bool
    admin_name: str = Field(default="Dueño de Flota", max_length=80)


class SpeechInput(BaseModel):
    text: str = Field(..., min_length=1, max_length=3000)
    speed: float = Field(default=1.05, ge=0.5, le=2.0)


class LiveSessionInput(BaseModel):
    language: str = Field(default="es", max_length=10)


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%H:%M:%S UTC")


def _normalize_belotag(tag: str) -> str:
    clean = tag.strip().lower()
    return clean if clean.startswith("@") else f"@{clean}"


def _format_colt(value: Decimal) -> str:
    rounded = int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return f"{rounded:,}".replace(",", ".") + " COLt"


def _haversine_km(c1: list[float], c2: list[float]) -> float:
    lon1, lat1 = c1
    lon2, lat2 = c2
    r = 6371.0088
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    return 2.0 * r * math.asin(math.sqrt(a))


def _initial_state() -> dict[str, Any]:
    default_req_id = "req_puerto_triunfo_01"
    cp = CHECKPOINTS["puerto_triunfo"]
    coords = [-74.742, 5.899]
    dist = _haversine_km(coords, cp["coords"])
    initial_req = {
        "request_id": default_req_id,
        "trip_id": "VIAJE-BOG-MED-042",
        "driver_name": "Carlos R.",
        "driver_belotag": "@conductor_demo_01",
        "message": "Estoy en Puerto Triunfo, necesito 350.000 pesos para combustible y peajes.",
        "action": "anticipo_ruta",
        "target_checkpoint": "puerto_triunfo",
        "checkpoint_label": cp["label"],
        "gps_coords": coords,
        "distance_km": round(dist, 2),
        "radius_km": cp["radius_km"],
        "amount_colt": "350000",
        "status": "pending_approval",
        "rule_applied": "geofence_ok_and_within_cap",
        "explanation_es": (
            f"Ubicación verificada dentro de {cp['label']} ({dist:.2f} km ≤ {cp['radius_km']} km). "
            "Se preparó anticipo de 350.000 COLt a @conductor_demo_01 por red BELOTAG con comisión $0. "
            "Pulsa Aprobar giro para liberar el desembolso."
        ),
        "idempotency_key": "VIAJE-BOG-MED-042:anticipo_ruta:puerto_triunfo:350000",
        "tx_id": None,
        "approved_by": None,
        "breakdown": None,
        "intent_source": "deterministic",
        "created_at": _now_iso(),
    }
    return {
        "company": {
            "name": "Transportes Promitierra",
            "belotag": "@flota_promitierra",
            "admin_belotag": "@admin_flota",
        },
        "smart_contract": {
            "contract_id": "SC-BOG-MED-042",
            "title": "Contrato Inteligente de Ruta · Bogotá → Medellín",
            "rail": "BELOTAG · Comisión $0 COLt",
            "milestones": [
                {
                    "id": "puerto_triunfo",
                    "label": "Hito 1 · Puerto Triunfo",
                    "radius_km": 8.0,
                    "max_colt": 400000,
                    "rule": "Anticipo combustible/peajes dentro de geocerca",
                },
                {
                    "id": "medellin_mayorista",
                    "label": "Hito 2 · Medellín Central Mayorista",
                    "radius_km": 10.0,
                    "max_colt": 1000000,
                    "rule": "Liquidación final UC-01b con verificación de gastos",
                },
            ],
        },
        "fleet_balance_colt": Decimal("3500000"),
        "users": {
            "@admin_flota": {
                "name": "Admin Flota",
                "email": "admin@promitierra.co",
                "belotag": "@admin_flota",
                "role": "admin",
                "pin": "1234",
                "personal_balance_colt": Decimal("850000"),
                "contract_accepted": True,
                "trip_id": "ALL",
                "coords": [-74.1155, 4.6285],
                "gps_source": "simulated",
                "last_ping_at": _now_iso(),
                "notifications": [],
            },
            "@supervisor_01": {
                "name": "Supervisor Ruta",
                "email": "supervisor@promitierra.co",
                "belotag": "@supervisor_01",
                "role": "supervisor",
                "pin": "1234",
                "personal_balance_colt": Decimal("420000"),
                "contract_accepted": True,
                "trip_id": "ALL",
                "coords": [-74.7375, 5.9011],
                "gps_source": "simulated",
                "last_ping_at": _now_iso(),
                "notifications": [],
            },
            "@conductor_01": {
                "name": "Carlos R.",
                "email": "carlos@flota.co",
                "belotag": "@conductor_01",
                "role": "conductor",
                "pin": "1234",
                "personal_balance_colt": Decimal("185000"),
                "contract_accepted": False,
                "trip_id": "VIAJE-BOG-MED-042",
                "coords": coords,
                "gps_source": "simulated",
                "last_ping_at": _now_iso(),
                "notifications": [
                    {
                        "notification_id": "notif_sc_001",
                        "type": "contract_invitation",
                        "org_name": "Transportes Promitierra",
                        "org_belotag": "@flota_promitierra",
                        "assigned_role": "conductor",
                        "contract_id": "SC-BOG-MED-042",
                        "title": "Invitación + Smart Contract de Ruta (Bogotá → Medellín)",
                        "monitoring_note": (
                            "El agente Sol solo valida tu GPS cuando solicitas un anticipo o activas seguimiento en ruta. "
                            "Nunca accede a tu saldo personal de Belo."
                        ),
                        "rules": [
                            "Hito 1 · Puerto Triunfo: radio 8.0 km · hasta 400.000 COLt",
                            "Hito 2 · Medellín Central Mayorista: radio 10.0 km · liquidación UC-01b hasta 1.000.000 COLt",
                            "Desembolso directo por $belotag con $0 comisión (requiere aprobación del Supervisor/Admin)",
                        ],
                        "status": "pending",
                        "created_at": _now_iso(),
                    }
                ],
            },
        },
        "drivers": {
            "@conductor_01": {
                "name": "Carlos R.",
                "email": "carlos@flota.co",
                "belotag": "@conductor_01",
                "role": "conductor",
                "balance_colt": Decimal("0"),
                "max_colt": Decimal("400000"),
                "verified": True,
                "trip_id": "VIAJE-BOG-MED-042",
                "contract_accepted": False,
                "coords": coords,
                "gps_source": "simulated",
                "last_ping_at": _now_iso(),
            }
        },
        "active_driver_coords": coords,
        "pending_requests": [
            {
                **initial_req,
                "driver_belotag": "@conductor_01",
                "explanation_es": (
                    f"Ubicación verificada dentro de {cp['label']} ({dist:.2f} km ≤ {cp['radius_km']} km). "
                    "Se preparó anticipo de 350.000 COLt a @conductor_01 por red BELOTAG con comisión $0. "
                    "Pulsa Aprobar giro para liberar el desembolso."
                ),
            }
        ],
        "idempotency_index": {},
        "audit_log": [
            {
                "id": "aud_init_01",
                "time": _now_iso(),
                "action": "Solicitud recibida · 350.000 COLt",
                "status": "PENDING_HITL",
                "tag_type": "warn",
                "detail": "Carlos R. (@conductor_01) dentro de geocerca Puerto Triunfo (0.55 km).",
                "tx_id": "—",
                "actor": "@conductor_01",
            }
        ],
    }


STATE: dict[str, Any] = _initial_state()


def _serialize_state() -> dict[str, Any]:
    drivers_out = []
    for d in STATE["drivers"].values():
        drivers_out.append(
            {
                "name": d["name"],
                "email": d["email"],
                "belotag": d["belotag"],
                "role": d["role"],
                "balance_colt": str(d["balance_colt"]),
                "max_colt": str(d["max_colt"]),
                "verified": d["verified"],
                "trip_id": d["trip_id"],
                "contract_accepted": bool(d.get("contract_accepted", False)),
                "coords": d.get("coords", STATE["active_driver_coords"]),
                "gps_source": d.get("gps_source", "simulated"),
                "last_ping_at": d.get("last_ping_at", _now_iso()),
            }
        )
    users_out = []
    for u in STATE["users"].values():
        users_out.append(
            {
                "name": u["name"],
                "belotag": u["belotag"],
                "email": u.get("email", ""),
                "role": u["role"],
                "pin": u["pin"],
                "personal_balance_colt": str(u.get("personal_balance_colt", Decimal("0"))),
                "contract_accepted": bool(u.get("contract_accepted", False)),
                "trip_id": u.get("trip_id", "VIAJE-BOG-MED-042"),
                "coords": u.get("coords", STATE["active_driver_coords"]),
                "gps_source": u.get("gps_source", "simulated"),
                "last_ping_at": u.get("last_ping_at", _now_iso()),
                "notifications": u.get("notifications", []),
            }
        )
    return {
        "company": STATE["company"],
        "smart_contract": STATE["smart_contract"],
        "fleet_balance_colt": str(STATE["fleet_balance_colt"]),
        "drivers": drivers_out,
        "users": users_out,
        "active_driver_coords": STATE["active_driver_coords"],
        "pending_requests": STATE["pending_requests"],
        "audit_log": STATE["audit_log"],
        "policy_yaml": POLICY_YAML,
        "capabilities": {
            "sol_enabled": bool(SOL_API_KEY),
            "llm_enabled": bool(DEEPSEEK_API_KEY),
            "llm_provider": "deepseek-chat",
            "mapbox_enabled": bool(MAPBOX_PUBLIC_TOKEN),
        },
    }


def _parse_intent_deterministic(message: str, checkpoint_hint: str | None) -> dict[str, Any]:
    text = message.lower()

    if checkpoint_hint in ("puerto_triunfo", "medellin_mayorista"):
        target = checkpoint_hint
    elif "puerto" in text or "triunfo" in text:
        target = "puerto_triunfo"
    elif "medell" in text or "itag" in text or "marinilla" in text or "mayorista" in text:
        target = "medellin_mayorista"
    else:
        target = "puerto_triunfo"

    if "liquid" in text or "gasto" in text or "380" in text:
        action = "liquidacion_final"
        target = "medellin_mayorista"
        amount = 380000
    elif "inicial" in text or "arranc" in text or "salgo" in text or "1.000" in text or "1000" in text:
        action = "anticipo_inicial"
        amount = 1000000
    else:
        action = "anticipo_ruta"
        # Extrae montos escritos por el usuario (ej: "350.000", "650000", "350 mil")
        cleaned = text.replace(".", "").replace(",", "")
        match = re.search(r"(\d{2,7})\s*(mil|k)?", cleaned)
        if match:
            num = int(match.group(1))
            if match.group(2) or num < 2000:
                num *= 1000
            amount = num
        elif target == "medellin_mayorista":
            amount = 650000
        else:
            amount = 350000

    return {
        "action": action,
        "target_checkpoint": target,
        "amount_colt": amount,
        "intent_source": "deterministic",
    }


async def _parse_intent_with_deepseek(
    message: str, checkpoint_hint: str | None
) -> dict[str, Any]:
    if not DEEPSEEK_API_KEY:
        return _parse_intent_deterministic(message, checkpoint_hint)

    system_prompt = (
        "Eres el analizador de intención de un agente financiero de transporte en Colombia (moneda COLt/COP). "
        "Extrae la intención del conductor y responde SOLO JSON válido con esta estructura exacta: "
        '{"action":"anticipo_ruta|liquidacion_final|anticipo_inicial",'
        '"target_checkpoint":"puerto_triunfo|medellin_mayorista",'
        '"amount_colt":350000}. '
        "Reglas: si habla de liquidar viaje o gastos usa action=liquidacion_final, target_checkpoint=medellin_mayorista, amount_colt=380000. "
        "Si habla de Puerto Triunfo usa target_checkpoint=puerto_triunfo. "
        "Si habla de Medellín, Itagüí o Marinilla usa target_checkpoint=medellin_mayorista."
    )
    user_prompt = f'Pista de ubicación actual: {checkpoint_hint or "ninguna"}. Mensaje del conductor: "{message}"'
    payload = {
        "model": "deepseek-chat",
        "temperature": 0.0,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
    }
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(
                "https://api.deepseek.com/chat/completions",
                headers=headers,
                json=payload,
            )
            if resp.status_code != 200:
                return _parse_intent_deterministic(message, checkpoint_hint)
            data = resp.json()
            raw_text = data["choices"][0]["message"]["content"]
            parsed = json.loads(raw_text)
            action = parsed.get("action", "anticipo_ruta")
            target = parsed.get("target_checkpoint", "puerto_triunfo")
            if target not in ("puerto_triunfo", "medellin_mayorista"):
                target = "puerto_triunfo"
            amount = int(parsed.get("amount_colt", 350000))
            if action == "liquidacion_final":
                amount = 380000
                target = "medellin_mayorista"
            return {
                "action": action,
                "target_checkpoint": target,
                "amount_colt": max(1000, amount),
                "intent_source": "deepseek-chat",
            }
    except Exception:
        return _parse_intent_deterministic(message, checkpoint_hint)


app = FastAPI(title="Belo · UC-01 Agente de Anticipos y Geocercas")


@app.middleware("http")
async def disable_static_cache(request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path in ("/", "/login", "/app", "/conductor", "/admin") or path.endswith((".html", ".css", ".js", ".json")):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
    return response


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "belo-uc01-app",
        "sol_enabled": bool(SOL_API_KEY),
        "llm_enabled": bool(DEEPSEEK_API_KEY),
        "llm_provider": "deepseek-chat",
    }


@app.get("/config.js")
def runtime_config() -> Response:
    payload = json.dumps({"MAPBOX_PUBLIC_TOKEN": MAPBOX_PUBLIC_TOKEN})
    return Response(
        content=f"window.__APP_CONFIG__ = {payload};\n",
        media_type="application/javascript",
        headers={"Cache-Control": "no-store"},
    )


@app.get("/api/state")
def get_state() -> dict[str, Any]:
    return _serialize_state()


@app.post("/api/reset-demo")
def reset_demo() -> dict[str, Any]:
    global STATE
    STATE = _initial_state()
    return _serialize_state()


@app.post("/api/company/setup")
def setup_company(payload: CompanySetupInput) -> dict[str, Any]:
    comp_tag = _normalize_belotag(payload.company_belotag)
    adm_tag = _normalize_belotag(payload.admin_belotag)
    STATE["company"] = {
        "name": payload.company_name.strip(),
        "belotag": comp_tag,
        "admin_belotag": adm_tag,
    }
    STATE["fleet_balance_colt"] = Decimal(str(payload.initial_balance_colt))
    admin_user = {
        "name": payload.admin_name.strip(),
        "email": f"{adm_tag.lstrip('@')}@empresa.belo",
        "belotag": adm_tag,
        "role": "admin",
        "pin": payload.admin_pin.strip(),
        "contract_accepted": True,
        "trip_id": "ALL",
        "coords": [-74.1155, 4.6285],
        "gps_source": "simulated",
        "last_ping_at": _now_iso(),
    }
    STATE["users"][adm_tag] = admin_user
    STATE["audit_log"].append(
        {
            "id": f"aud_{secrets.token_hex(4)}",
            "time": _now_iso(),
            "action": f"Empresa Belo creada · {payload.company_name.strip()}",
            "status": "COMPANY_ACTIVE",
            "tag_type": "ok",
            "detail": f"Admin {payload.admin_name.strip()} ({adm_tag}) con tesorería {_format_colt(STATE['fleet_balance_colt'])}.",
            "tx_id": "—",
            "actor": adm_tag,
        }
    )
    return {
        "ok": True,
        "company": STATE["company"],
        "admin": admin_user,
        "state": _serialize_state(),
    }


@app.post("/api/company/users")
def create_company_user(payload: CreateUserInput) -> dict[str, Any]:
    belotag = _normalize_belotag(payload.belotag)
    pin = f"{secrets.randbelow(9000) + 1000}"
    coords = [-74.742, 5.899] if payload.role == "conductor" else [-74.1155, 4.6285]
    user_obj = {
        "name": payload.name.strip(),
        "email": payload.email.strip() or f"{belotag.lstrip('@')}@flota.co",
        "belotag": belotag,
        "role": payload.role,
        "pin": pin,
        "personal_balance_colt": Decimal("0"),
        "contract_accepted": payload.role != "conductor",
        "trip_id": payload.trip_id.strip() or "VIAJE-BOG-MED-042",
        "coords": coords,
        "gps_source": "simulated",
        "last_ping_at": _now_iso(),
        "notifications": [_make_contract_notification(payload.role)] if payload.role == "conductor" else [],
    }
    STATE["users"][belotag] = user_obj
    if payload.role == "conductor":
        STATE["drivers"][belotag] = {
            "name": user_obj["name"],
            "email": user_obj["email"],
            "belotag": belotag,
            "role": "conductor",
            "balance_colt": Decimal("0"),
            "max_colt": Decimal("400000"),
            "verified": True,
            "trip_id": user_obj["trip_id"],
            "contract_accepted": False,
            "coords": coords,
            "gps_source": "simulated",
            "last_ping_at": _now_iso(),
        }
    STATE["audit_log"].append(
        {
            "id": f"aud_{secrets.token_hex(4)}",
            "time": _now_iso(),
            "action": f"{payload.role.capitalize()} creado · {belotag}",
            "status": "USER_CREATED",
            "tag_type": "ok",
            "detail": f"{user_obj['name']} habilitado con PIN rápido de acceso.",
            "tx_id": "—",
            "actor": STATE["company"]["admin_belotag"],
        }
    )
    return {"ok": True, "pin": pin, "user": user_obj, "state": _serialize_state()}


@app.post("/api/company/governance")
def update_governance(payload: GovernanceInput) -> dict[str, Any]:
    CHECKPOINTS["puerto_triunfo"]["max_colt"] = Decimal(str(payload.puerto_triunfo_max_colt))
    CHECKPOINTS["puerto_triunfo"]["radius_km"] = float(payload.puerto_triunfo_radius_km)
    CHECKPOINTS["medellin_mayorista"]["max_colt"] = Decimal(str(payload.medellin_max_colt))
    CHECKPOINTS["medellin_mayorista"]["radius_km"] = float(payload.medellin_radius_km)

    STATE["smart_contract"]["milestones"] = [
        {
            "id": "puerto_triunfo",
            "label": "Hito 1 · Puerto Triunfo",
            "radius_km": float(payload.puerto_triunfo_radius_km),
            "max_colt": payload.puerto_triunfo_max_colt,
            "rule": "Anticipo combustible/peajes dentro de geocerca",
        },
        {
            "id": "medellin_mayorista",
            "label": "Hito 2 · Medellín Central Mayorista",
            "radius_km": float(payload.medellin_radius_km),
            "max_colt": payload.medellin_max_colt,
            "rule": "Liquidación final UC-01b con verificación de gastos",
        },
    ]
    STATE["audit_log"].append(
        {
            "id": f"aud_{secrets.token_hex(4)}",
            "time": _now_iso(),
            "action": "Gobernanza actualizada",
            "status": "GOVERNANCE_SAVED",
            "tag_type": "ok",
            "detail": (
                f"{STATE['company']['name']}: Hito 1 hasta {_format_colt(CHECKPOINTS['puerto_triunfo']['max_colt'])} "
                f"({payload.puerto_triunfo_radius_km} km), Hito 2 hasta {_format_colt(CHECKPOINTS['medellin_mayorista']['max_colt'])} "
                f"({payload.medellin_radius_km} km)."
            ),
            "tx_id": "—",
            "actor": STATE["company"]["admin_belotag"],
        }
    )
    return {"ok": True, "smart_contract": STATE["smart_contract"], "state": _serialize_state()}


@app.post("/api/contract/accept")
def accept_contract(payload: ContractAcceptInput) -> dict[str, Any]:
    belotag = _normalize_belotag(payload.belotag)
    user = STATE["users"].get(belotag)
    driver = STATE["drivers"].get(belotag)
    if not user and not driver:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    if user:
        user["contract_accepted"] = True
    if driver:
        driver["contract_accepted"] = True
    STATE["audit_log"].append(
        {
            "id": f"aud_{secrets.token_hex(4)}",
            "time": _now_iso(),
            "action": f"Smart Contract aceptado · {belotag}",
            "status": "CONTRACT_SIGNED",
            "tag_type": "ok",
            "detail": f"Términos de {STATE['smart_contract']['contract_id']} aceptados.",
            "tx_id": "—",
            "actor": belotag,
        }
    )
    return {"ok": True, "belotag": belotag, "state": _serialize_state()}


@app.post("/api/location/ping")
def ping_location(payload: LocationPingInput) -> dict[str, Any]:
    belotag = _normalize_belotag(payload.belotag)
    coords = [round(float(payload.coords[0]), 5), round(float(payload.coords[1]), 5)]
    now = _now_iso()
    if belotag in STATE["users"]:
        STATE["users"][belotag]["coords"] = coords
        STATE["users"][belotag]["gps_source"] = payload.source
        STATE["users"][belotag]["last_ping_at"] = now
    if belotag in STATE["drivers"]:
        STATE["drivers"][belotag]["coords"] = coords
        STATE["drivers"][belotag]["gps_source"] = payload.source
        STATE["drivers"][belotag]["last_ping_at"] = now
    STATE["active_driver_coords"] = coords
    return {"ok": True, "belotag": belotag, "coords": coords, "last_ping_at": now}


@app.post("/api/auth/login")
def login(payload: LoginInput) -> dict[str, Any]:
    ident = payload.identifier.strip().lower()
    matched = None
    for u in STATE["users"].values():
        if ident in (u["belotag"].lower(), u["belotag"].lstrip("@").lower(), u.get("email", "").lower(), u["name"].lower()):
            matched = u
            break

    if not matched:
        raise HTTPException(
            status_code=403,
            detail=f"Usuario '{payload.identifier}' no encontrado en la Empresa Belo.",
        )

    if payload.pin is not None and payload.pin.strip() != matched["pin"]:
        raise HTTPException(status_code=401, detail="PIN incorrecto. Verifica tu código de acceso.")

    drv = STATE["drivers"].get(matched["belotag"])
    return {
        "authenticated": True,
        "role": matched["role"],
        "company": STATE["company"],
        "user": {
            "name": matched["name"],
            "email": matched.get("email", ""),
            "belotag": matched["belotag"],
            "role": matched["role"],
            "balance_colt": str(drv["balance_colt"]) if drv else "0",
            "trip_id": matched.get("trip_id", "VIAJE-BOG-MED-042"),
            "contract_accepted": bool(matched.get("contract_accepted", False)),
            "coords": matched.get("coords", STATE["active_driver_coords"]),
        },
    }


@app.post("/api/drivers/register")
def register_driver(payload: RegisterDriverInput) -> dict[str, Any]:
    belotag = _normalize_belotag(payload.belotag)
    code = f"{secrets.randbelow(900000) + 100000}"
    driver = {
        "name": payload.name.strip(),
        "email": payload.email.strip().lower(),
        "belotag": belotag,
        "role": payload.role.strip() or "conductor",
        "balance_colt": Decimal("0"),
        "max_colt": Decimal("400000"),
        "verified": True,
        "trip_id": "VIAJE-BOG-MED-042",
    }
    STATE["drivers"][belotag] = driver
    STATE["audit_log"].append(
        {
            "id": f"aud_{secrets.token_hex(4)}",
            "time": _now_iso(),
            "action": f"Conductor registrado · {belotag}",
            "status": "WHITELISTED",
            "tag_type": "ok",
            "detail": f"{driver['name']} ({driver['email']}) verificado con código {code}.",
            "tx_id": "—",
            "actor": belotag,
        }
    )
    return {
        "ok": True,
        "verification_code": code,
        "driver": {
            "name": driver["name"],
            "email": driver["email"],
            "belotag": driver["belotag"],
            "role": driver["role"],
            "balance_colt": str(driver["balance_colt"]),
            "trip_id": driver["trip_id"],
        },
    }


@app.post("/api/agent/request")
async def create_agent_request(payload: AgentRequestInput) -> dict[str, Any]:
    belotag = _normalize_belotag(payload.driver_belotag)
    driver = STATE["drivers"].get(belotag)
    if not driver:
        STATE["audit_log"].append(
            {
                "id": f"aud_{secrets.token_hex(4)}",
                "time": _now_iso(),
                "action": f"Acceso bloqueado · {belotag}",
                "status": "UNREGISTERED",
                "tag_type": "block",
                "detail": "Conductor no registrado en la política YAML. Cero movimientos.",
                "tx_id": "none",
                "actor": belotag,
            }
        )
        return {
            "status": "blocked_unregistered",
            "explanation_es": (
                f"Solicitud rechazada: {belotag} no está registrado ni verificado en la lista blanca de conductores."
            ),
            "state": _serialize_state(),
        }

    intent = await _parse_intent_with_deepseek(payload.message, payload.checkpoint_hint)
    cp = CHECKPOINTS[intent["target_checkpoint"]]
    amount = Decimal(str(intent["amount_colt"]))
    coords = [round(float(payload.gps_coords[0]), 4), round(float(payload.gps_coords[1]), 4)]
    STATE["active_driver_coords"] = coords

    dist_km = _haversine_km(coords, cp["coords"])
    inside = dist_km <= cp["radius_km"]
    within_cap = amount <= cp["max_colt"]
    within_fleet = amount <= STATE["fleet_balance_colt"]
    idem_key = f"{driver['trip_id']}:{intent['action']}:{cp['id']}:{int(amount)}"

    breakdown = UC01B_BREAKDOWN if intent["action"] == "liquidacion_final" else None

    if not inside:
        status = "blocked_geofence"
        rule_applied = "require_gps_inside_geofence"
        explanation = (
            f"Desembolso detenido por seguridad: el GPS está a {dist_km:.2f} km de {cp['label']} "
            f"(radio permitido: {cp['radius_km']} km). No se movió dinero."
        )
        audit_status = "BLOCKED_GPS"
        audit_tag = "block"
    elif not within_cap:
        status = "blocked_cap"
        rule_applied = "max_advance_colt_exceeded"
        explanation = (
            f"Ubicación verificada ({dist_km:.2f} km), pero {_format_colt(amount)} supera el tope de la "
            f"política YAML para este punto ({_format_colt(cp['max_colt'])})."
        )
        audit_status = "BLOCKED_CAP"
        audit_tag = "block"
    elif not within_fleet:
        status = "blocked_balance"
        rule_applied = "insufficient_fleet_balance"
        explanation = (
            f"Saldo insuficiente en tesorería de flota ({_format_colt(STATE['fleet_balance_colt'])}) "
            f"para cubrir {_format_colt(amount)}."
        )
        audit_status = "BLOCKED_FUNDS"
        audit_tag = "block"
    else:
        status = "pending_approval"
        rule_applied = (
            "uc01b_tolerance_exceeded_hitl"
            if intent["action"] == "liquidacion_final"
            else "geofence_ok_and_within_cap"
        )
        if intent["action"] == "liquidacion_final":
            explanation = (
                f"Llegada verificada en {cp['label']} ({dist_km:.2f} km). "
                "Liquidación determinística calculada: anticipo 1.000.000, gastos deducibles 1.000.000 "
                "(exceso 20 % > tolerancia 5 %), giro final 380.000 COLt por BELOTAG con fee $0. "
                "Requiere aprobación del administrador."
            )
        else:
            explanation = (
                f"Ubicación verificada en {cp['label']} ({dist_km:.2f} km ≤ {cp['radius_km']} km). "
                f"Se preparó giro de {_format_colt(amount)} a {belotag} por red BELOTAG con comisión $0. "
                "Pendiente de aprobación del administrador."
            )
        audit_status = "PENDING_HITL"
        audit_tag = "warn"

    req_obj = {
        "request_id": f"req_{secrets.token_hex(4)}",
        "trip_id": driver["trip_id"],
        "driver_name": driver["name"],
        "driver_belotag": belotag,
        "message": payload.message.strip(),
        "action": intent["action"],
        "target_checkpoint": cp["id"],
        "checkpoint_label": cp["label"],
        "gps_coords": coords,
        "distance_km": round(dist_km, 2),
        "radius_km": cp["radius_km"],
        "amount_colt": str(int(amount)),
        "status": status,
        "rule_applied": rule_applied,
        "explanation_es": explanation,
        "idempotency_key": idem_key,
        "tx_id": None,
        "approved_by": None,
        "breakdown": breakdown,
        "intent_source": intent["intent_source"],
        "created_at": _now_iso(),
    }
    STATE["pending_requests"].insert(0, req_obj)
    STATE["audit_log"].append(
        {
            "id": f"aud_{secrets.token_hex(4)}",
            "time": _now_iso(),
            "action": f"Solicitud · {_format_colt(amount)}",
            "status": audit_status,
            "tag_type": audit_tag,
            "detail": f"{driver['name']} ({belotag}) · {cp['label']} ({dist_km:.2f} km) · vía {intent['intent_source']}.",
            "tx_id": "—",
            "actor": belotag,
        }
    )

    return {"request": req_obj, "state": _serialize_state()}


@app.post("/api/admin/decide")
def admin_decide(payload: AdminDecideInput) -> dict[str, Any]:
    target = next(
        (r for r in STATE["pending_requests"] if r["request_id"] == payload.request_id),
        None,
    )
    if not target:
        raise HTTPException(status_code=404, detail="Solicitud no encontrada.")

    idem_key = target["idempotency_key"]

    if payload.approved and target["status"] in ("confirmed",) or (
        payload.approved and idem_key in STATE["idempotency_index"]
    ):
        prev_tx = target.get("tx_id") or STATE["idempotency_index"][idem_key]
        STATE["audit_log"].append(
            {
                "id": f"aud_{secrets.token_hex(4)}",
                "time": _now_iso(),
                "action": "Reintento bloqueado (Idempotencia)",
                "status": "DEDUP",
                "tag_type": "warn",
                "detail": f"Se devolvió el giro original {prev_tx} sin debitar dos veces.",
                "tx_id": prev_tx,
                "actor": payload.admin_name,
            }
        )
        return {
            "deduplicated": True,
            "tx_id": prev_tx,
            "message": f"Idempotencia activa: ya existe el giro {prev_tx}. No se duplicó el pago.",
            "speech_text": "Idempotencia activa. Este giro ya fue ejecutado y no se duplicó el desembolso.",
            "request": target,
            "state": _serialize_state(),
        }

    if not payload.approved:
        target["status"] = "rejected"
        target["approved_by"] = payload.admin_name
        STATE["audit_log"].append(
            {
                "id": f"aud_{secrets.token_hex(4)}",
                "time": _now_iso(),
                "action": f"Rechazado · {_format_colt(Decimal(target['amount_colt']))}",
                "status": "REJECTED",
                "tag_type": "block",
                "detail": f"Rechazado manualmente por {payload.admin_name}. Cero movimientos de fondos.",
                "tx_id": "none",
                "actor": payload.admin_name,
            }
        )
        return {
            "deduplicated": False,
            "tx_id": None,
            "message": f"Operación rechazada por {payload.admin_name}. No se movió dinero.",
            "speech_text": "Operación rechazada por el administrador. No se realizó ningún movimiento de dinero.",
            "request": target,
            "state": _serialize_state(),
        }

    if target["status"] != "pending_approval":
        raise HTTPException(
            status_code=400,
            detail=f"La solicitud está en estado '{target['status']}' y no puede aprobarse.",
        )

    amount = Decimal(target["amount_colt"])
    if amount > STATE["fleet_balance_colt"]:
        raise HTTPException(status_code=400, detail="Saldo insuficiente en la cuenta de flota.")

    tx_id = f"belo_{secrets.token_hex(4)}"
    STATE["fleet_balance_colt"] -= amount
    driver = STATE["drivers"].get(target["driver_belotag"])
    if driver:
        driver["balance_colt"] += amount
    user_rec = STATE["users"].get(target["driver_belotag"])
    if user_rec:
        user_rec["personal_balance_colt"] = user_rec.get("personal_balance_colt", Decimal("0")) + amount

    target["status"] = "confirmed"
    target["tx_id"] = tx_id
    target["approved_by"] = payload.admin_name
    STATE["idempotency_index"][idem_key] = tx_id

    STATE["audit_log"].append(
        {
            "id": f"aud_{secrets.token_hex(4)}",
            "time": _now_iso(),
            "action": f"Aprobado · {_format_colt(amount)}",
            "status": "CONFIRMED",
            "tag_type": "ok",
            "detail": (
                f"Autorizado por {payload.admin_name} → {target['driver_belotag']} "
                f"({target['distance_km']} km en {target['checkpoint_label']}) · Fee $0."
            ),
            "tx_id": tx_id,
            "actor": payload.admin_name,
        }
    )

    return {
        "deduplicated": False,
        "tx_id": tx_id,
        "message": f"Giro confirmado por {_format_colt(amount)} hacia {target['driver_belotag']} · tx_id: {tx_id}",
        "speech_text": (
            f"Giro confirmado por {_format_colt(amount)} hacia {target['driver_name']} sin comisión por belotag."
        ),
        "request": target,
        "state": _serialize_state(),
    }


@app.post("/api/sol/speech")
async def sol_speech(payload: SpeechInput) -> Response:
    if not SOL_API_KEY:
        raise HTTPException(status_code=503, detail="SOL_API_KEY no configurada en el servidor.")

    body = {
        "text": payload.text.strip(),
        "voice_id": SOL_VOICE_ID,
        "country": "CO",
        "gender": "female",
        "age": "young",
        "speed": payload.speed,
        "output_format": "mp3",
    }
    headers = {
        "Authorization": f"Bearer {SOL_API_KEY}",
        "Content-Type": "application/json",
    }
    try:
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.post(
                "https://api.buildsol.ai/v1/text-to-speech",
                headers=headers,
                json=body,
            )
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Error de red llamando a Sol TTS: {exc}")

    if resp.status_code != 200:
        raise HTTPException(
            status_code=resp.status_code,
            detail=f"Sol TTS devolvió HTTP {resp.status_code}",
        )

    out_headers = {"Cache-Control": "no-store"}
    for h in ("X-Request-Id", "X-Voice-Id", "X-Characters"):
        if h in resp.headers:
            out_headers[h] = resp.headers[h]

    return Response(
        content=resp.content,
        media_type=resp.headers.get("content-type", "audio/mpeg"),
        headers=out_headers,
    )


@app.post("/api/sol/live-sessions")
async def sol_live_session(payload: LiveSessionInput) -> JSONResponse:
    if not SOL_API_KEY:
        raise HTTPException(status_code=503, detail="SOL_API_KEY no configurada en el servidor.")

    headers = {
        "Authorization": f"Bearer {SOL_API_KEY}",
        "Content-Type": "application/json",
    }
    body = {
        "model": "sol-transcribe-v1",
        "language": payload.language or "es",
    }
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                "https://api.buildsol.ai/v1/audio/transcription-sessions",
                headers=headers,
                json=body,
            )
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Error de red creando sesión Sol: {exc}")

    if resp.status_code not in (200, 201):
        raise HTTPException(
            status_code=resp.status_code,
            detail=f"Sol live-sessions devolvió HTTP {resp.status_code}",
        )

    data = resp.json()
    safe_payload = {
        "url": data.get("url"),
        "token": data.get("token"),
        "expires_in": data.get("expires_in"),
        "max_seconds": data.get("max_seconds"),
        "model": data.get("model"),
        "audio_format": data.get("audio_format"),
    }
    return JSONResponse(content=safe_payload, headers={"Cache-Control": "no-store"})


def _make_contract_notification(role: str) -> dict[str, Any]:
    ms = STATE["smart_contract"]["milestones"]
    rules = [
        f"{m['label']}: radio {m['radius_km']} km · hasta {_format_colt(Decimal(str(m['max_colt'])))} ({m['rule']})"
        for m in ms
    ]
    rules.append("Desembolso por $belotag con $0 comisión (tu cuenta personal Belo se mantiene independiente)")
    return {
        "notification_id": f"notif_{secrets.token_hex(4)}",
        "type": "contract_invitation",
        "org_name": STATE["company"]["name"],
        "org_belotag": STATE["company"]["belotag"],
        "assigned_role": role,
        "contract_id": STATE["smart_contract"]["contract_id"],
        "title": f"Invitación a {STATE['company']['name']} · Smart Contract ({role})",
        "monitoring_note": (
            "El agente Sol solo consulta tu ubicación GPS cuando solicitas fondos o activas el monitoreo de ruta. "
            "Tu saldo personal de Belo nunca es visible ni editable por la empresa."
        ),
        "rules": rules,
        "status": "pending",
        "created_at": _now_iso(),
    }


@app.post("/api/notifications/respond")
def respond_notification(payload: NotificationRespondInput) -> dict[str, Any]:
    belotag = _normalize_belotag(payload.belotag)
    user = STATE["users"].get(belotag)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    notif = next(
        (n for n in user.get("notifications", []) if n["notification_id"] == payload.notification_id),
        None,
    )
    if not notif:
        raise HTTPException(status_code=404, detail="Notificación no encontrada.")
    accepted = payload.decision == "accept"
    notif["status"] = "accepted" if accepted else "rejected"
    if accepted:
        user["contract_accepted"] = True
        if belotag in STATE["drivers"]:
            STATE["drivers"][belotag]["contract_accepted"] = True
    STATE["audit_log"].append(
        {
            "id": f"aud_{secrets.token_hex(4)}",
            "time": _now_iso(),
            "action": f"Contrato {'aceptado' if accepted else 'rechazado'} · {belotag}",
            "status": "CONTRACT_SIGNED" if accepted else "CONTRACT_REJECTED",
            "tag_type": "ok" if accepted else "block",
            "detail": f"{user['name']} respondió a la invitación de {notif['org_name']} ({notif['contract_id']}).",
            "tx_id": "—",
            "actor": belotag,
        }
    )
    return {"ok": True, "status": notif["status"], "state": _serialize_state()}


def _parse_governance_deterministic(prompt: str) -> dict[str, Any]:
    text = prompt.lower().replace(".", "").replace(",", "")
    nums = [int(n) for n in re.findall(r"\b(\d{2,7})\b", text)]
    h1_max = 400000
    h2_max = 1000000
    h1_rad = 8.0
    h2_rad = 10.0
    for n in nums:
        if 100000 <= n <= 900000:
            h1_max = n
        elif n >= 950000:
            h2_max = n
        elif 1 <= n <= 30:
            h1_rad = float(n)
    if "supervisor" in text:
        sup_cap = 300000
        for n in nums:
            if 50000 <= n <= 500000:
                sup_cap = n
                break
    else:
        sup_cap = 400000
    return {
        "puerto_triunfo_max_colt": h1_max,
        "puerto_triunfo_radius_km": h1_rad,
        "medellin_max_colt": h2_max,
        "medellin_radius_km": h2_rad,
        "supervisor_approval_cap_colt": sup_cap,
        "summary_es": (
            f"Borrador generado: Hito 1 (Puerto Triunfo) hasta {h1_max:,} COLt en radio {h1_rad} km; "
            f"Hito 2 (Medellín) hasta {h2_max:,} COLt en radio {h2_rad} km; "
            f"Supervisor aprueba hasta {sup_cap:,} COLt."
        ).replace(",", "."),
        "intent_source": "deterministic",
    }


@app.post("/api/company/governance/ai")
async def ai_governance(payload: AiGovernanceInput) -> dict[str, Any]:
    proposal = _parse_governance_deterministic(payload.prompt)
    if DEEPSEEK_API_KEY:
        sys_prompt = (
            "Eres el Agente de Gobernanza de Belo Empresas. Convierte la instrucción del administrador en reglas "
            "determinísticas de Smart Contract para anticipos de flota en Colombia (moneda COLt). "
            "Responde SOLO JSON válido con estas claves exactas: "
            '{"puerto_triunfo_max_colt":400000,"puerto_triunfo_radius_km":8.0,'
            '"medellin_max_colt":1000000,"medellin_radius_km":10.0,'
            '"supervisor_approval_cap_colt":400000,"summary_es":"Resumen claro en español de 1 frase"}'
        )
        try:
            async with httpx.AsyncClient(timeout=9.0) as client:
                resp = await client.post(
                    "https://api.deepseek.com/chat/completions",
                    headers={"Authorization": f"Bearer {DEEPSEEK_API_KEY}", "Content-Type": "application/json"},
                    json={
                        "model": "deepseek-chat",
                        "temperature": 0.0,
                        "response_format": {"type": "json_object"},
                        "messages": [
                            {"role": "system", "content": sys_prompt},
                            {"role": "user", "content": payload.prompt},
                        ],
                    },
                )
                if resp.status_code == 200:
                    parsed = json.loads(resp.json()["choices"][0]["message"]["content"])
                    proposal = {
                        "puerto_triunfo_max_colt": max(50000, int(parsed.get("puerto_triunfo_max_colt", 400000))),
                        "puerto_triunfo_radius_km": max(1.0, min(50.0, float(parsed.get("puerto_triunfo_radius_km", 8.0)))),
                        "medellin_max_colt": max(100000, int(parsed.get("medellin_max_colt", 1000000))),
                        "medellin_radius_km": max(1.0, min(50.0, float(parsed.get("medellin_radius_km", 10.0)))),
                        "supervisor_approval_cap_colt": max(50000, int(parsed.get("supervisor_approval_cap_colt", 400000))),
                        "summary_es": str(parsed.get("summary_es", proposal["summary_es"])),
                        "intent_source": "deepseek-chat",
                    }
        except Exception:
            pass

    if payload.apply:
        update_governance(
            GovernanceInput(
                puerto_triunfo_max_colt=proposal["puerto_triunfo_max_colt"],
                puerto_triunfo_radius_km=proposal["puerto_triunfo_radius_km"],
                medellin_max_colt=proposal["medellin_max_colt"],
                medellin_radius_km=proposal["medellin_radius_km"],
            )
        )
        # Notificar a los conductores sobre la nueva versión del Smart Contract
        for u in STATE["users"].values():
            if u["role"] == "conductor":
                u.setdefault("notifications", []).insert(0, _make_contract_notification("conductor"))
                u["contract_accepted"] = False
                if u["belotag"] in STATE["drivers"]:
                    STATE["drivers"][u["belotag"]]["contract_accepted"] = False

    return {"ok": True, "applied": payload.apply, "proposal": proposal, "state": _serialize_state()}


@app.get("/")
def page_landing() -> FileResponse:
    return FileResponse(BASE_DIR / "index.html")


@app.get("/login")
def page_login() -> FileResponse:
    return FileResponse(BASE_DIR / "login.html")


@app.get("/app")
def page_personal_app() -> FileResponse:
    return FileResponse(BASE_DIR / "app.html")


@app.get("/conductor")
def page_conductor() -> FileResponse:
    return FileResponse(BASE_DIR / "conductor.html")


@app.get("/admin")
def page_admin() -> FileResponse:
    return FileResponse(BASE_DIR / "admin.html")


app.mount("/", StaticFiles(directory=str(BASE_DIR), html=True), name="static")
