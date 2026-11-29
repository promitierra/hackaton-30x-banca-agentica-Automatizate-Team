# Kipu — Pitch UC-01b · Anticipos con liquidación

**Status**: DRAFT — 2026-11-29. Pitch de 2 minutos alineado a UC-01b; falta revisión del equipo. Solo afirma lo que el código y los tests respaldan (ver «Lo que no decimos»). Reemplaza la versión freelancer, que sigue en el historial de git.

## El problema

Un negocio con equipo de campo le adelanta plata al vendedor para el viaje. Cuando vuelve, alguien revisa recibos a mano, calcula cuánto se gastó de verdad, cuánto se le debe de comisión y gira la diferencia. Es repetitivo y propenso a error: se paga dos veces, se reembolsa un gasto sin soporte, o nadie sabe qué se aprobó.

## La solución

**Kipu** (antes AutoPilot Financiero) es un agente de IA sobre Belo que **gira el anticipo y liquida el viaje**. El dueño define las reglas una sola vez; el agente ejecuta, explica cada movimiento y **pide permiso cuando sale plata**.

La clave: **el modelo no calcula ni aprueba**. Los montos los calcula código determinístico; la aprobación llega por la app, nunca por el modelo.

## Cómo funciona (la demo, 2 minutos)

```
1. «Envía el anticipo del viaje V-01 al vendedor»
   → el agente cita la regla del rol (1.000.000 COP) y pide aprobación.
2. El dueño aprueba → sale el anticipo, se abre el caso EMITIDO con su tx_id.
3. El vendedor presenta gastos → cada uno se clasifica: deducible o no, con motivo.
4. Liquidación «con utilidad»: gastos 1.200.000, venta 3.000.000
   → el exceso (20 %) supera la tolerancia (5 %) → pide aprobación.
5. El dueño aprueba → giro final de 380.000 COP, caso LIQUIDADO, con explicación.
6. Se intenta enviar el mismo anticipo otra vez → bloqueado, no mueve dinero, se explica.
```

## Los pilares del reto

| Pilar | Cómo lo resolvemos |
|---|---|
| Reglas claras | Un YAML: monto y comisión por rol, topes por categoría, tolerancia, umbral de giro y personas autorizadas. Cambiar un valor cambia el resultado sin tocar código |
| Control humano | El anticipo siempre pide aprobación. La liquidación la pide si hay exceso sobre la tolerancia, gastos no deducibles, saldo pendiente o un giro grande. Solo una operación pendiente a la vez |
| Transparencia | Cada movimiento se explica: qué hizo, por qué (regla aplicada), cuánta plata y `tx_id`. Rechazos y bloqueos también |

## Por qué se puede confiar

- **Dinero en `Decimal`, calculado por código.** El modelo solo redacta la explicación.
- **Idempotencia por clave de negocio** (`giro_anticipo:{viaje}`, `liquidacion:{caso}`): un reintento, incluso minutos después, no paga dos veces.
- **Estado explícito** `EMITIDO → LIQUIDADO`, con rollback si el giro falla.
- **Auditoría:** cada movimiento guarda `tx_id`, regla, aprobador y momento.
- **47 tests**, incluidos los 5 casos de liquidación (380.000 / 210.000 / 20.000 y dos límites) y la demo corre de punta a punta sin pasos ocultos.

## Stack

- **Agente:** Kipu (paquete `belo-agent`, contratos Markdown portables); la demo de referencia usa Claude (`claude-sonnet-4-6`) vía Anthropic SDK, Python.
- **Finanzas:** Belo MCP; la demo corre sobre un mock con la misma interfaz.
- **Core:** máquina de estados, idempotencia y reglas propias en Python + YAML.

## Lo que no decimos (y por qué)

- **No hay giro real con Belo todavía.** La demo usa el mock; con Belo real la aprobación sería la nativa de la app. Próximo paso: fondear una cuenta en COLt y girar por belotag.
- **«Deducible» es una regla de la demo**, no asesoría tributaria.
- **El saldo pendiente se registra, no se cobra.** Cobrarlo es un siguiente paso.
- **Sin persistencia:** los casos viven en memoria durante la demo.

## Próximos pasos

Giro real por belotag con aprobación nativa de Belo, persistencia de casos, cobro de saldos pendientes y soporte de recibos (OCR).

## Equipo

**Automatizate-Team** — Hackathon 30X × Makers · Noviembre 2026
