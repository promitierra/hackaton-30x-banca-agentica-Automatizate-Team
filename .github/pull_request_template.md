## ¿Qué cambia?

<!-- Una línea por cambio. Qué hace este PR, no cómo. -->

-

## ¿Por qué?

<!-- La razón del cambio: bug, requerimiento del pitch, decisión de arquitectura. -->

## Hito

<!-- Marcá el hito al que contribuye este PR. -->

- [ ] H1 · MVP agente ✅
- [ ] H2 · Core + Docs ✅
- [ ] H3 · Frontend / UI
- [ ] H3b · Construye en Público
- [ ] H4 · Demo Day

## Evidencia

<!-- Pegá el output del smoke test o pytest. Sin evidencia no se mergea. -->

```
# Smoke test (requerido si tocaste src/)
python3 -c "
from pathlib import Path
from src.belo.mock import MockBeloClient
from src.rules.engine import RuleEngine
from src.agent.tools import AgentTools
t = AgentTools(MockBeloClient(), RuleEngine(Path('config/rules.example.yaml')))
import json; r = json.loads(t.execute('receive_income', {'amount': 1000.0, 'source': 'CI'}))
assert r['splits'][0]['status'] == 'confirmed'
print('OK')
"
```

<details>
<summary>Output</summary>

```
<!-- Pegar el output aquí -->
```

</details>

## Checklist

- [ ] Commits en formato Conventional Commits (`feat(agent): …`, `fix(core): …`)
- [ ] Smoke test o pytest en verde
- [ ] `CHANGELOG.md` actualizado bajo `[No Publicado]` si el cambio es visible
- [ ] No hay secretos, API keys ni valores hardcodeados en el código
- [ ] Revisión solicitada a al menos un miembro de [CODEOWNERS](.github/CODEOWNERS)

## Tipo de cambio

- [ ] `funcionalidad` — nueva capacidad
- [ ] `corrección` — bug fix
- [ ] `documentación` — solo docs
- [ ] `mantenimiento` — refactor / config / deps
- [ ] `pruebas` — solo tests
