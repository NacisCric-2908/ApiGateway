# 5. Git y GitHub, explicado fácil

## 5.1 Las ideas básicas

| Palabra | Qué es, fácil |
|---|---|
| **Git** | Un programa que guarda la **historia** del código: cada cambio con quién lo hizo, cuándo y por qué |
| **GitHub** | La página web donde se guarda esa historia en la nube y donde el equipo revisa los cambios |
| **Repositorio (repo)** | Una carpeta de proyecto con su historia. Cada servicio tiene el suyo |
| **Commit** | Una "foto" de los cambios, con un mensaje que dice qué se hizo |
| **Rama (branch)** | Una copia paralela para trabajar sin dañar lo que ya funciona |
| **Merge (fusionar)** | Juntar una rama con otra |
| **Pull request (PR)** | Pedirle al equipo: "revisen mi rama y, si está bien, fusiónenla". Ahí corren las pruebas automáticas |
| **Fork** | Una copia de un repo **ajeno** en su propia cuenta, para proponerle cambios sin tener permiso de escribir en él |
| **CI** | Pruebas automáticas que GitHub corre en cada PR (si salen en rojo, no se fusiona) |
| **CD** | Despliegue automático a Azure cuando algo llega a `main` |

## 5.2 Las ramas que usamos

```mermaid
gitGraph
    commit id: "inicio"
    branch develop
    checkout develop
    commit id: "base"
    branch feature/openapi-303
    checkout feature/openapi-303
    commit id: "feat: conversor 3.0.3"
    commit id: "docs: contrato 3.0.3"
    checkout develop
    merge feature/openapi-303 id: "PR #1"
    branch docs/gateway-apim
    checkout docs/gateway-apim
    commit id: "docs: gateway real"
    checkout develop
    merge docs/gateway-apim id: "PR docs"
    checkout main
    merge develop id: "release → Azure (CD)"
```

| Rama | Para qué | Quién escribe en ella |
|---|---|---|
| `main` | Lo que está (o va a estar) en producción. Fusionar aquí **despliega** | Nadie directo: solo PR desde `develop` |
| `develop` | Donde se juntan los cambios terminados | Nadie directo: solo PR desde `feature/*`, `fix/*` o `docs/*` |
| `feature/algo` | Algo nuevo | Quien lo programa |
| `fix/algo` | Arreglar un error | Quien lo arregla |
| `docs/algo` | Solo documentación | Quien la escribe |

## 5.3 El día a día (los comandos)

```bash
# 0. Una sola vez: bajar el repo
git clone https://github.com/NacisCric-2908/ApiFlota.git
cd ApiFlota

# 1. Partir de develop actualizado
git checkout develop
git pull

# 2. Crear su rama
git checkout -b feature/clima-en-recomendacion

# 3. Trabajar... y guardar fotos pequeñas
git status                       # ¿qué cambié?
git add app/dominio/reglas.py    # elegir qué va en la foto
git commit -m "feat: penalizar vehículos sin techo si llueve"

# 4. Probar (todo corre en Docker)
make test

# 5. Subir la rama a GitHub
git push -u origin feature/clima-en-recomendacion

# 6. Abrir el PR hacia develop (o con el botón verde en GitHub)
gh pr create --base develop --title "feat: clima en la recomendación" --body "Qué cambia y cómo se probó"
```

Cuando el CI sale en verde y alguien lo revisa: **Merge pull request**. Después, para publicar en Azure: PR de `develop` → `main`.

## 5.4 Cómo escribir los commits

Formato *Conventional Commits*, en español: `tipo: qué se hizo`.

| Tipo | Cuándo | Ejemplo |
|---|---|---|
| `feat` | Algo nuevo | `feat: endpoint de alertas de flota` |
| `fix` | Arreglar un error | `fix: usar /liquidacion/liquidaciones al finalizar el viaje` |
| `docs` | Solo documentación | `docs: guía de Postman del clúster` |
| `test` | Solo pruebas | `test: caso de usuario sin saldo` |
| `refactor` | Reordenar sin cambiar lo que hace | `refactor: separar el cliente del gateway` |
| `chore` | Mantenimiento (versiones, dependencias) | `chore: versión 1.0.1` |

**Commits pequeños:** uno por idea. Si el mensaje necesita la palabra "y", probablemente son dos commits.

## 5.5 ¿Cómo arreglamos los repos de los otros equipos? (forks)

No teníamos permiso de escribir en los repos de Viajes y de Cuentas. Por eso:

```mermaid
sequenceDiagram
    participant O as Repo original<br/>(JonathanOSC/Viaje-y-Zonas)
    participant F as Nuestro fork<br/>(NacisCric-2908/Viaje-y-Zonas)
    participant L as Nuestro computador

    O->>F: 1. Fork (copia en nuestra cuenta)
    F->>L: 2. git clone
    L->>L: 3. git checkout -b fix/integracion-gateway-apim<br/>cambios + pruebas + commits
    L->>F: 4. git push
    F->>O: 5. Pull request (fork → original)
    Note over O: 6. El dueño revisa, aprueba el CI<br/>("Approve and run") y fusiona
```

| Repo | Dueño | Nuestro PR | Qué tiene que hacer el dueño |
|---|---|---|---|
| Viajes y zonas | `JonathanOSC` | [#47](https://github.com/JonathanOSC/Viaje-y-Zonas/pull/47) → `develop` | "Approve and run" del CI, revisar, fusionar, y luego `develop` → `main` |
| Cuentas | `aguapanela-a` | [#28](https://github.com/aguapanela-a/Rodar-Cuentas/pull/28) → `main` | "Approve and run" del CI, revisar y fusionar |

**¿Por qué el CI dice "waiting for approval"?** GitHub no corre automáticamente las pruebas de un PR que viene de un fork (por seguridad). El dueño del repo debe darle **Approve and run** en la pestaña *Checks* o *Actions*.

## 5.6 Los repos del clúster

| Repo | Qué es | Rama principal de trabajo |
|---|---|---|
| [NacisCric-2908/ApiFlota](https://github.com/NacisCric-2908/ApiFlota) | CRUD de Flota | `develop` → `main` |
| [NacisCric-2908/ApiFlotaMID](https://github.com/NacisCric-2908/ApiFlotaMID) | MID de Flota | `develop` → `main` |
| [NacisCric-2908/ApiGateway](https://github.com/NacisCric-2908/ApiGateway) | Gateway alternativo con tokens (KrakenD) y **esta guía** | `develop` → `main` |
| [JonathanOSC/Viaje-y-Zonas](https://github.com/JonathanOSC/Viaje-y-Zonas) | CRUD y MID de Viajes y zonas (dos servicios en un repo) | `develop` → `main` |
| [aguapanela-a/Rodar-Cuentas](https://github.com/aguapanela-a/Rodar-Cuentas) | CRUD y MID de Cuentas (dos servicios en un repo) | `main` |

## 5.7 Problemas comunes

| Problema | Solución |
|---|---|
| `git push` dice *rejected* | Alguien subió cambios antes. `git pull --rebase` y vuelva a hacer `git push` |
| Conflicto al fusionar (`<<<<<<<` en un archivo) | Abra el archivo, deje la versión correcta, borre las marcas, `git add` y `git commit` |
| Hice cambios en la rama equivocada (sin commit) | `git stash`, `git checkout <rama buena>`, `git stash pop` |
| Quiero ver la historia | `git log --oneline --graph -20` |
| Subí un secreto (contraseña, llave) | **Cámbielo de inmediato** en Azure: borrarlo del repo no basta, ya quedó en la historia |

Siguiente: [6-PREGUNTAS-DEL-PROFE.md](6-PREGUNTAS-DEL-PROFE.md).
