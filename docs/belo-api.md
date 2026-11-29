# Belo API — Referencia para el hackaton

> Fuente oficial: https://www.belo.app/en-us/apis  
> Docs staging: https://b2b.stgbelo.app/docs  
> MCP: acceso vía cuenta Belo (herramientas y reglas en [`belo-mcp-tools.md`](belo-mcp-tools.md))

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

Catálogo real en [`belo-mcp-tools.md`](belo-mcp-tools.md). Resumen:

| Herramienta MCP | Descripción |
|----------------|-------------|
| `belo_get_balances` | Saldos por moneda (con rendimiento) |
| `belo_get_transfer_networks` | Redes, mínimos, máximos y comisión por moneda |
| `belo_preview_swap` → `belo_confirm_swap` | Conversión entre monedas con cotización |
| `belo_preview_transfer` → `belo_confirm_transfer` | Transferencia belo→belo, on-chain o retiro en pesos |
| `belo_preview_pix_payout` → `belo_confirm_pix_payout` | Pago a clave pix |
| `belo_list_transactions` / `belo_get_transaction` | Historial y estado de una transacción |

> **Importante**: El MCP de Belo tiene HITL nativo: el agente _cotiza_ (preview) y el _confirm_ queda en `awaiting_approval` hasta que la persona aprueba en la app de Belo.

## Variables de entorno requeridas

```env
BELO_API_KEY=          # API key de Belo (solicitar en b2b.belo.app)
BELO_MCP_URL=          # URL del MCP server de Belo
BELO_LIVE_MODE=false   # reservado: hoy no cambia nada, el único cliente es el mock
```

## Demo mode (sin credenciales)

El proyecto incluye `src/belo/mock.py` que simula todas las operaciones localmente. Para el hackaton, el mock es suficiente para la demo. El cambio al MCP real todavía no existe: `BELO_API_KEY` y `BELO_LIVE_MODE` hoy no tienen efecto y el cliente real es un siguiente paso.
