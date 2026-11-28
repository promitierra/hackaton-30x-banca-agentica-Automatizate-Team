# Belo API — Referencia para el hackaton

> Fuente oficial: https://www.belo.app/en-us/apis  
> Docs staging: https://b2b.stgbelo.app/docs  
> MCP: acceso vía cuenta Belo (ver `belo-mcp-setup.md`)

## Capacidades disponibles

| Módulo | Qué hace |
|--------|----------|
| **Accounts & Balances** | Cuentas multi-moneda por usuario: ARS, BRL, USDC, USDT y Twin stablecoins |
| **Local Collections** | CVU/alias (Argentina), Pix (Brasil), transferencias locales (Perú, Colombia, Bolivia) |
| **Conversion & FX** | Swap local currency ↔ USDT/USDC con cotización en tiempo real (bloqueable 40 seg) |
| **Cross-border Payments** | Pagos a cuentas bancarias, Pix o wallets crypto en LATAM via stablecoin rails |
| **KYC & Compliance** | Onboarding, verificación de identidad, monitoreo transaccional |
| **Cards** | Emisión de tarjetas Mastercard prepago vinculadas al saldo |
| **Webhooks** | Eventos firmados por cada cambio de estado + reportes diarios |

## Flujo típico de pago (lo que usa el agente)

```
1. Cliente paga via BeloPay link  →  Llega como depósito USDT
2. Depósito confirmado            →  Webhook notifica al agente
3. Agente aplica reglas           →  Split entre cuentas
4. Agente hace swap               →  USDT → ARS/COP/BRL según reglas del usuario
5. Agente paga gastos fijos       →  Transferencia a banco o CVU
6. Agente notifica al usuario     →  Resumen plain-language
```

## MCP de Belo — capacidades del agente

Según la documentación del hackaton y confirmación de Frontier Argentina:

| Herramienta MCP | Descripción |
|----------------|-------------|
| `get_balance` | Consulta saldos de las cuentas del usuario |
| `convert_currency` | Realiza swap entre monedas con cotización actual |
| `prepare_payment` | Prepara un pago — requiere aprobación del usuario antes de ejecutar |
| `get_transactions` | Historial de movimientos |

> **Importante**: El MCP de Belo está diseñado con HITL (Human-in-the-Loop) nativo: los pagos se _preparan_ por el agente pero _ejecuta_ el usuario.

## Variables de entorno requeridas

```env
BELO_API_KEY=          # API key de Belo (solicitar en b2b.belo.app)
BELO_MCP_URL=          # URL del MCP server de Belo
BELO_LIVE_MODE=false   # true para usar API real, false para mock
```

## Demo mode (sin credenciales)

El proyecto incluye `src/belo/mock.py` que simula todas las operaciones localmente. Para el hackaton, el mock es suficiente para la demo. Para conectar la API real, cambiar `BELO_LIVE_MODE=true` y agregar las credenciales.
