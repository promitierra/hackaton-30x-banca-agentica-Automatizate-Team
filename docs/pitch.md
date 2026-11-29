# AutoPilot Financiero — Pitch

## El problema

Un freelancer en LATAM que cobra en dólares, paga en pesos, ahorra en USDC y tiene 5 suscripciones activas toma entre 30 y 60 minutos por quincena haciendo lo mismo a mano: separar la plata, pagar lo que vence, revisar si algo raro cobró. Es repetitivo, tedioso y se cometen errores.

## La solución

**AutoPilot Financiero** es un agente de IA que corre sobre Belo y maneja esas tareas automáticamente. La persona define sus reglas una sola vez. El agente ejecuta, explica y pide permiso cuando algo importante necesita pasar.

## ¿A quién le sirve?

Freelancers y emprendedores de LATAM que:
- Manejan ingresos irregulares en más de una moneda
- Tienen gastos fijos y suscripciones recurrentes
- Quieren ahorrar y generar rendimientos sin pensar en eso todos los días

Mercado potencial: más de 12 millones de trabajadores independientes en Argentina, Colombia, México y Perú.

## Cómo funciona

```
1. Llega un pago  →  El agente lo divide según tus reglas (ej: 50% operativa, 30% ahorro, 20% impuestos)
2. Llega un cobro  →  Si está en tu lista aprobada y dentro del límite: paga. Si no: te avisa y pide OK.
3. Cierre del día  →  El agente manda un resumen en lenguaje simple de todo lo que hizo y por qué.
```

## Los tres pilares del reto — cumplidos

| Requisito | Cómo lo resolvemos |
|-----------|-------------------|
| Reglas claras | Archivo YAML: porcentajes, límites, lista de comercios autorizados |
| Control humano | Toda operación > umbral configurable requiere aprobación explícita antes de ejecutarse |
| Transparencia | Resumen en lenguaje simple después de cada acción: qué hice, por qué, con cuánta plata |

## Demo

La demo muestra tres escenarios de punta a punta:
1. Recepción de ingreso → split automático entre cuentas
2. Pago de suscripción conocida → ejecución automática con explicación
3. Cobro desconocido → solicitud de aprobación → usuario aprueba/rechaza → ejecución y resumen

## Stack

- **Agente:** Belo Agent (`belo-agent`), paquete Pi con contratos Markdown portables a Claude, Codex, OpenCode y Pi; la demo de referencia usa Claude Sonnet 4.6 (`claude-sonnet-4-6`) vía Anthropic SDK
- **Finanzas:** Belo MCP / API (modo mock para demo)
- **Reglas:** motor propio en Python + YAML configurable por el usuario

## Por qué Belo

Belo ya tiene todos los productos que el agente necesita: cuenta multi-moneda, rendimientos, stablecoins, pagos. La banca agéntica es el siguiente paso natural — este agente demuestra cómo se ve ese paso en producción.

## Equipo

**Automatizate-Team** — Hackathon 30X × Makers · Noviembre 2026
