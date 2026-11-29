# Integración con Sol — voz y transcripción en vivo

Esta integración cubre el caso de uso ya definido en el repositorio, no una idea nueva:

- [`prd/mvp-copiloto-bancario.md`](prd/mvp-copiloto-bancario.md) P0-5 y historia 5: dictar la instrucción por voz y escuchar la explicación previa al pago.
- [`MVP_SPEC.md`](MVP_SPEC.md) §2 y §8: «botón de voz» y flujo de voz en un caso clave.
- [`prd/uc-01b-requisitos.md`](prd/uc-01b-requisitos.md): RF-09 (explicar cada movimiento) y OQ-3, marcada como **blocking**: el navegador no debe recibir la clave de Sol.

Por eso se implementan **dos productos de Sol**: texto a voz (salida de la explicación) y transcripción en vivo (entrada dictada). No se implementan clonación, transcripción de archivos ni traducción: no están en el flujo definido y el equipo pidió no agregar productos innecesarios. El soporte demostrativo en quechua sigue pendiente: requeriría traducción `es → qu` y una voz verificada del catálogo, no un ID inventado.

## Contrato verificado

Fuentes consultadas el 2026-11-29:

- Guía para agentes: <https://www.buildsol.ai/sol-api.md>
- Documentación vigente: <https://www.buildsol.ai/docs>
- SDK oficial de Python: <https://github.com/hectordiazgomez/sol-sdks> (`buildsol` 0.1.1 en PyPI)

El contrato vigente coincide con la guía para los recursos usados. Dos precisiones del SDK que conviene registrar:

- `speech.create()` devuelve `Audio.content`, `Audio.headers` y `Audio.request_id`; `speech.stream()` entrega `bytes` incrementalmente y su `save()` **no** implementa reproducción en navegador. `stream=false` no desactiva el streaming.
- `live.create_session()` devuelve `id`, `model`, `token`, `url`, `expires_in`, `audio_format` y `max_seconds`. El token es de un solo uso y vence en 60 segundos.

No se usa compatibilidad con OpenAI ni rutas `/api` del Studio.

## Arquitectura

```
 Navegador / móvil (autenticado en la app)
        │  Authorization: Bearer <backend token>
        │  X-Sol-User-Id: <usuario autenticado>
        ▼
 Backend FastAPI  src/api/main.py
   ├── POST /api/sol/speech        → SolClient.synthesize()  → audio binario
   └── POST /api/sol/live-sessions → SolClient.create_live_session() → url + token
        │
        ▼
 buildsol.Sol (SDK oficial, SOL_API_KEY solo en el servidor)
        │
        ▼
 https://api.buildsol.ai/v1/text-to-speech
 https://api.buildsol.ai/v1/audio/transcription-sessions
```

El core financiero determinístico y el agente no se sustituyen. La demo de CLI añade, de forma **opt-in**, la explicación previa a la aprobación con `SOL_DEMO_SPEAK=1`; si Sol falla, continúa con texto.

### Endpoints

| Endpoint | Request | Respuesta | Límite por usuario |
| --- | --- | --- | --- |
| `POST /api/sol/speech` | `{text, speed?, output_format?, voice_id?, instruction?}` | Audio binario (`audio/mpeg`, `audio/wav` o `audio/pcm`) con `X-Request-Id`, `X-Characters`, `X-Sample-Rate`, `X-Voice-Id`, `X-Model-Version`, `X-Sol-Warning` | `SOL_RATE_SPEECH_PER_MINUTE` (default 10) |
| `POST /api/sol/live-sessions` | `{language?}` (default `es`) | `{url, token, expires_in, max_seconds, model, audio_format}`; `Cache-Control: no-store` | `SOL_RATE_SESSIONS_PER_MINUTE` (default 20) |

Errores: `{ "error": { "code": "...", "message": "...", "request_id": "..." } }`. Se propagan 400, 401, 402, 403, 404, 413, 429 (con `Retry-After`) y 5xx. Sin `SOL_BACKEND_TOKEN`, ambos endpoints responden 503 (**fail closed**). Un doble envío concurrente del mismo payload para el mismo usuario responde 409.

### Contrato para el frontend

1. `POST /api/sol/live-sessions` con el token de sesión del backend. Guardar solo `url` y `token`; el token caduca en 60 s y no se reutiliza.
2. Conectar al WebSocket devuelto y enviar `{"type":"start","token":"<token>"}`; esperar `ready`.
3. Enviar audio **PCM16LE mono a 16 kHz**, sin cabecera WAV, a velocidad real (100 ms = 3 200 bytes; máximo 64 KB por frame). No enviar WebM de `MediaRecorder` como si fuera PCM.
4. Cada evento `transcript` contiene la hipótesis **completa**: reemplazar el texto visible, no concatenarlo.
5. Enviar `{"type":"stop"}` y esperar `completed` para el texto final, `usage` y `billing`. Manejar `error`, desconexión, permisos de micrófono y cierre de recursos.

La explicación previa al pago se obtiene como audio del endpoint `/api/sol/speech`. El modo en vivo no devuelve timestamps ni etiquetas de hablantes.

### Controles estructurados de voz

La plantilla de la documentación usa controles estructurados además del `voice_id`. El patrón quedó verificado contra la cuenta del equipo el 2026-11-29:

```json
{
  "text": "Mi familia fue de paseo a Sao Paulo. ... ¿tú cómo vas?",
  "country": "CO",
  "gender": "female",
  "age": "young",
  "style": "sighs",
  "voice_id": "v_aaasbr3650tioh",
  "speed": 1.0,
  "output_format": "mp3"
}
```

Reglas aplicadas en `src/sol/validation.py` y `src/sol/client.py`:

- `country`, `gender` y `age` se envían **juntos**; `CO/female/young` y `CO/female/middle_aged` son combinaciones soportadas según `GET /v1/tts/controls`.
- `style` debe ser un valor anunciado por `controls.structured.styles`. `sighs` anuncia `positions: true`, así que admite `style_position` (`start`/`middle`/`end`); `neutral` y `excited` no lo admiten.
- `dialects` está en `false` en el despliegue actual: **no** se envía `dialect` junto con controles estructurados.
- El estilo estructurado afecta a las palabras siguientes; los tags en línea (por ejemplo `[suspiro]`) se escriben dentro de `text` y se leen de `controls.structured.inline_tags`. No se inventan tags.
- El `voice_id` es explícito y no se sustituye: la prueba devolvió `X-Voice-Id=v_aaasbr3650tioh` y `X-Sol-Warning` vacío (sin `voice_mismatch`).
- `style` es por solicitud, **no** un default global: un suspiro no es apropiado para todas las explicaciones de pago. Los defaults de demografía sí se configuran en `.env` (`SOL_TTS_COUNTRY`, `SOL_TTS_GENDER`, `SOL_TTS_AGE`).
- `stream=false` no desactiva el streaming en Sol. Para el proxy se usa `speech.create()` (descarga completa); para guardar en archivo se usa `speech.stream()` con `save()`.

## Seguridad

- `SOL_API_KEY` se lee solo desde el entorno del servidor (`SolSettings.from_env`). Nunca aparece en código, respuestas, logs, repositorio, bundles ni variables `NEXT_PUBLIC_*`.
- El frontend se autentica contra **su propio backend** con `Authorization: Bearer <SOL_BACKEND_TOKEN>`; el backend exige además `X-Sol-User-Id` y aplica el límite por usuario. Sin esto, el proxy sería abierto y consumiría créditos.
- El guard de doble envío es local y en memoria: evita el doble clic concurrente en una instancia. **No** es idempotencia de Sol (TTS no la admite) y no cubre múltiples instancias.
- Las voces se eligen con `SOL_VOICE_ID` o con un ID real devuelto por `GET /v1/voices`. El código no inventa IDs ni sustituye una selección explícita. En este entorno se configuró `SOL_VOICE_ID=v_aaasbr3650tioh` (preset verificado: Colombia · Female · Young); una síntesis en vivo devolvió el mismo `X-Voice-Id`.
- No se reintentan TTS ni streams parciales; un stream cortado se descarta y se reporta como error.

## Configuración y ejecución

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt          # incluye buildsol>=0.1.1,<0.2, fastapi, uvicorn

cp .env.example .env
# Completar en .env: SOL_API_KEY y SOL_BACKEND_TOKEN. Nunca subir .env.

# Backend del proxy (para web/móvil)
uvicorn src.api.main:app --host 127.0.0.1 --port 8000 --reload

# Demo CLI con explicación hablada (opt-in)
SOL_DEMO_SPEAK=1 python -m src.demo.cli
```

Ejemplo de llamada autenticada (sin clave de Sol):

```bash
curl --fail-with-body -X POST http://127.0.0.1:8000/api/sol/speech \
  -H "Authorization: Bearer $SOL_BACKEND_TOKEN" \
  -H "X-Sol-User-Id: demo-user" \
  -H "Content-Type: application/json" \
  -d '{"text":"Vas a enviar 50 USDC a Ana. Comisión 0, red BELOTAG.","speed":1.0,"output_format":"mp3"}' \
  --output explicacion.mp3
```

Para texto mayor a 3 000 caracteres usar `split_speech_text()` de `src/sol/validation.py` y una request por frase. La API rechaza el exceso con 400 en lugar de truncar en silencio.

Con Docker Compose, el servicio `api` ya está declarado (`docker compose up api`) y hereda las variables `SOL_*` del entorno.

## Verificación

- `python -m pytest tests/ -q` — 24 pruebas en verde. Incluye respuestas binarias y errores del SDK con `httpx.MockTransport` (SDK real, red simulada), mapeo de errores, límites por usuario, fail-closed sin clave y protección contra doble envío.
- **Prueba en vivo (2026-11-29, con `SOL_API_KEY` configurada):** `synthesize()` devolvió HTTP 200, `Content-Type: audio/mpeg`, 36 096 bytes y un `X-Request-Id`; `afinfo` reconoció el archivo como MP3 mono a 24 kHz con 2,256 s de duración (audio reproducible). `create_live_session(language="es")` devolvió `sol-transcribe-v1`, `expires_in=60`, `max_seconds=300`, URL `wss://…` y `audio_format` PCM16LE 16 kHz mono. El proxy respondió 200 con audio binario en `/api/sol/speech` y 200 con `url` + token en `/api/sol/live-sessions`, sin exponer la clave. No se abrió ningún WebSocket ni se envió audio en vivo: eso requiere el micrófono del navegador.

### Limitaciones pendientes

- Controles estructurados verificados en vivo con la plantilla de la documentación: `country=CO`, `gender=female`, `age=young`, `style=sighs`, `voice_id=v_aaasbr3650tioh` → 200, 178 944 bytes, `X-Voice-Id` igual al solicitado, sin `X-Sol-Warning`, audio MP3 de 11,184 s (`request_id=tts_1r2mo4n2vhn2xu4htf`). `style=sighs` no se fijó como default global porque es dependiente del contenido.
- La sesión en vivo se creó y se validó su contrato, pero **no se transcriptó audio real**: falta el flujo de micrófono del frontend con WebSocket.
- `SOL_BACKEND_TOKEN` sigue vacío en `.env`: el proxy solo se probó con un token temporal inyectado en el proceso. Configurarlo en `.env` es obligatorio para el frontend.
- El límite por usuario y el guard de duplicados son en memoria: en despliegue multi-instancia hay que moverlos a un store compartido.
- Quechua: traducción `es → qu` y voz del catálogo pendientes de decidir con el equipo; el PRD lo describe como demostración inclusiva, no como requisito del flujo de pagos.
- `GET /v1/balance` reporta saldo de **voz** (caracteres), no el saldo USD compartido de transcripción y traducción; no se codificaron cuotas ni promesas de latencia.
