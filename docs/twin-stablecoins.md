# Twin Stablecoins — Integración con el agente

> Fuente oficial: https://docs.twin.finance  
> Hackaton Notion: https://twinfinance.notion.site/hackathon-belo-twin-stablecoins

## Qué es Twin

Twin emite stablecoins respaldadas 1:1 por monedas locales de LATAM. Son ERC-20 deployados en 4 redes EVM, transferibles entre cadenas via LayerZero. Belo es el primer integrador productivo de Twin (distribuyendo ARGt a sus +3M usuarios).

## Tokens disponibles

| Token | Moneda | País | Decimales |
|-------|--------|------|-----------|
| **ARGt** | Peso argentino (ARS) | 🇦🇷 Argentina | 18 |
| **BRAt** | Real brasileño (BRL) | 🇧🇷 Brasil | 18 |
| **MEXt** | Peso mexicano (MXN) | 🇲🇽 México | 18 |
| **COLt** | Peso colombiano (COP) | 🇨🇴 Colombia | 18 |
| **PERt** | Sol peruano (PEN) | 🇵🇪 Perú | 18 |
| **CHLt** | Peso chileno (CLP) | 🇨🇱 Chile | 18 |
| **BOLt** | Boliviano (BOB) | 🇧🇴 Bolivia | 18 |
| **PRYt** | Guaraní (PYG) | 🇵🇾 Paraguay | 18 |
| **URYt** | Peso uruguayo (UYU) | 🇺🇾 Uruguay | 18 |
| **VENt** | Bolívar (VES) | 🇻🇪 Venezuela | 18 |

## Redes soportadas

| Red | Chain ID | LayerZero EID | Explorer |
|-----|----------|---------------|---------|
| Base | 8453 | 30184 | basescan.org |
| Polygon | 137 | 30109 | polygonscan.com |
| Arbitrum One | 42161 | 30110 | arbiscan.io |
| Ethereum | 1 | 30101 | etherscan.io |

## Contratos clave (Base — recomendado para demo)

| Token | Dirección |
|-------|-----------|
| ARGt | `0xf016413834E6D1A14F3D628B11D6Ef725a6bdbDD` |
| BRAt | `0xFEE29845569570F8e0119291dff77B7b93283aaB` |
| COLt | `0xD70ad085684b2A9f4B5d54D7BDB2ecA37a273216` |
| MEXt | `0x59863989d080B22476DB95656d0C3CC18be92214` |
| USDC | `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913` |

Oracle (precios): `0x2152C44D14B6D0A2831eF929F3f1B529F9163c45`

## Cómo los usa el agente

El agente puede usar los Twin stablecoins para:

1. **Reservar moneda local**: cobrar USDC y convertir a COLt/ARGt para gastos locales
2. **Split multi-moneda**: 50% USDC (ahorro), 30% COLt (gastos locales), 20% USDC (impuestos)
3. **Yield en ARS**: ARGt da hasta 28% APY via Belo — el agente puede mover fondos ahí automáticamente
4. **Cross-border**: el agente recibe en USDC y paga en la moneda local del país del freelancer

## Valor diferencial para el hackaton

Usar Twin + Belo juntos permite a nuestro agente hablar en la moneda del usuario, no solo en USDC. Un freelancer colombiano piensa en COP, paga en COP y necesita que el agente entienda eso — COLt lo hace posible sin salir del ecosistema DeFi.
