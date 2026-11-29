# Belo MCP — herramientas y reglas de uso

> Servidor: `https://b2b.belo.app/mcp` (ver `.mcp.json`). Catálogo tomado de las definiciones del servidor el 2026-11-28; no contiene datos de ninguna cuenta.
> Reemplaza la tabla anterior de `docs/belo-api.md` (`get_balance`, `convert_currency`, `prepare_payment`, `get_transactions`), que no corresponde a los nombres reales.

El servidor opera sobre **una sola cuenta belo** (la que autorizó la conexión). Mueve dinero real.

## Reglas del servidor

1. **Dos pasos: preview y confirm.** El preview solo cotiza y no debita. El confirm ejecuta y es irreversible.
2. **Aprobación humana nativa.** `confirm_*` no ejecuta: responde `awaiting_approval` (con `approvalExpiresAt`) y la persona aprueba o rechaza en la app de belo. Si la cuenta no permite eso, devuelve un enlace de belo donde la persona revisa con precio fresco; se vuelve a llamar con `waitForApproval: true`. Un `failed` con `approval.status` `rejected` o `expired` no ejecutó nada.
3. **Mostrar la cotización antes de pedir aprobación:** destino, monto, comisión (`fee`), tipo de cambio, vencimiento (`expiresAt`) y `debits` (qué saldos pagan y cuánto sale de cada uno). Una aprobación previa no cubre una cotización nueva.
4. **Montos como string decimal** (`"1500.00"`) de punta a punta; nunca float.
5. **Liquidación asíncrona:** tras el confirm el estado es `pending`; se consulta `belo_get_transaction` hasta `success` o `failed`. Ante timeout, no reintentar a ciegas: leer primero la transacción.
6. **Idempotencia propia del servidor:** el agente no elige ni pasa llave; repetir un confirm devuelve la respuesta *original*, no el estado actual. Es una capa distinta de la del core (`src/core/idempotency.py`), que protege antes de llamar al MCP.
7. **Contactos ≠ destinos verificados.** Pagar solo vía preview aprobado; si un nombre coincide con varios, preguntar. Una clave pix se paga solo con `belo_preview_pix_payout`.
8. **Fuera de alcance:** cobros (checkout/belo pay), mover dinero hacia o desde bóvedas, pagos a `CBU_USD`, `BREB`, `INTERNATIONAL_ACCOUNT`.
9. **Fallas:** decir si se movió dinero, la causa en palabras del usuario y la acción que desbloquea.

## Herramientas

| Herramienta | Tipo | Parámetros | Permiso |
|---|---|---|---|
| `belo_get_balances` | lectura | — | `account:read` |
| `belo_get_transfer_networks` | lectura | `currency` | `transfers:read` |
| `belo_get_deposit_addresses` | lectura | `currency?` | `deposits:read` |
| `belo_list_transactions` | lectura | `currency?`, `type?` (`deposit`/`withdrawal`/`swap`/`transfer`/`pix_payout`), `from?`, `to?`, `page?`, `limit?` ≤ 100 | `transactions:read` |
| `belo_get_transaction` | lectura | `transactionId` | `transactions:read` |
| `belo_list_contacts` | lectura | `search?`, `addressType?` | `contacts:read` |
| `belo_get_contact` | lectura | `contactId` | `contacts:read` |
| `belo_list_vaults` / `belo_get_vault` | lectura | `currencyCode?` / `vaultId` | `vaults:read` |
| `belo_preview_transfer` | cotiza | `address`, `addressType`, `currency`, `quoteAmount`, `quoteCurrency?` | `transfers:initiate` |
| `belo_confirm_transfer` | **mueve fondos** | `transactionId`, `waitForApproval?` | `transfers:initiate` |
| `belo_preview_swap` | cotiza | `pairCode` (`"USDT/ARGt"`), `quoteAmount`, `quoteCurrency`, `type` (`BUY`/`SELL`) | `swaps:execute` |
| `belo_confirm_swap` | **mueve fondos** | `transactionId`, `waitForApproval?` | `swaps:execute` |
| `belo_find_pix_recipient` | lectura (cuota por cuenta) | `address` | `pix:read` |
| `belo_get_pix_payout_price` | lectura | `brlAmount?` | `pix:read` |
| `belo_preview_pix_payout` | cotiza | `address`, `amount` (BRL) | `pix:write` |
| `belo_confirm_pix_payout` | **mueve fondos** | `transactionId`, `waitForApproval?` | `pix:write` |
| `belo_accept_pix_payout_terms` | aceptación legal | `acceptedTerms: true`, `requestId?`, `waitForApproval?` | `pix:write` |

### Notas por herramienta

- **`belo_get_transfer_networks`:** llamarla *antes* de `belo_preview_transfer` para elegir un `addressType` con `available: true` y un monto entre `minAmount` y `maxAmount`. `BELOTAG` siempre figura (belo→belo, fee 0, instantáneo); las redes on-chain solo si la cuenta lo habilita.
- **`belo_preview_transfer`:** `addressType` puede ser on-chain (`BASE`, `POLYGON`, `TRON`, `ARBITRUM_ONE`, …), retiro en pesos (`CVU`, `CBU`, `ALIAS`, `QR`) o interno (`BELOTAG`, `EMAIL`, `USER`, `DEPAY_QR`). El destino se valida en el preview. Pesos argentinos = `ARGt`.
- **`belo_get_balances`:** incluye `yield` (tasa anual como string, ausente si no rinde) y `earned` (siempre presente).
- **`belo_preview_swap`:** devuelve `price`, ambas piernas y `expiresAt`; confirmar pronto o recotizar. No asumir una duración fija de la cotización: leer `expiresAt`.
- **Pix:** requiere aceptar los términos una sola vez (decisión explícita de la persona, nunca para destrabar una falla). Mostrar `recipientName` y `brlAmount` en la aprobación.
- **Movimientos de tarjeta:** el servidor los documenta fuera de las transacciones; este catálogo no expone herramientas de tarjeta.

## Estados de una transacción

`awaiting_approval` → (aprobada) `pending` → `success` | `failed`. Rechazo o expiración de la aprobación → `failed` sin ejecutar.

## Mapeo con el adaptador agnóstico

Ver la tabla de [`MVP_SPEC.md`](MVP_SPEC.md) §2. `MockBeloClient` aún no implementa el par preview/confirm ni el estado `awaiting_approval`; agregarlo es parte del trabajo del adaptador.
