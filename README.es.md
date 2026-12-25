# ProfileStudio

**Todo lo que necesitas para crear, personalizar y mantener tu perfil de GitHub.**

[English](README.md) · **Español**

Genera un README de perfil de GitHub pulido a partir de tus datos reales de GitHub: tarjetas SVG
con estadísticas en vivo, 13 temas inspirados en las herramientas que los desarrolladores usan a diario, modo claro y oscuro, y una **cabecera animada** opcional hecha con tu
propia imagen o GIF. Un agente de Claude Code te hace algunas preguntas de diseño, arma una vista
previa y publica cuando lo apruebas. ¿No usas Claude? El generador es un solo script de Python sin
dependencias.

[![Licencia: MIT](https://img.shields.io/badge/licencia-MIT-blue.svg)](LICENSE)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776ab.svg)
![Plugin de Claude Code](https://img.shields.io/badge/Claude%20Code-plugin-d97757.svg)

## Ejemplo en vivo

<a href="https://github.com/wmrDev"><img src="https://raw.githubusercontent.com/wmrDev/wmrDev/main/assets/header.svg" width="100%" alt="Cabecera de github.com/wmrDev: tema git, retrato pixel art animado"></a>

[github.com/wmrDev](https://github.com/wmrDev): tema git, en español, retrato pixel art animado.

## 13 temas, inspirados en las herramientas que usas a diario

| Tema | Oscuro | Claro |
|---|---|---|
| **terminal** · prompts de shell, un acento, variantes por distro de Linux | <img src="plugin/skills/github-profile/reference/styles/terminal-dark.jpg" alt="Tema terminal, oscuro"> | <img src="plugin/skills/github-profile/reference/styles/terminal-light.jpg" alt="Tema terminal, claro"> |
| **editor** · pestañas, números de línea, tus datos escritos como código | <img src="plugin/skills/github-profile/reference/styles/editor-dark.jpg" alt="Tema editor, oscuro"> | <img src="plugin/skills/github-profile/reference/styles/editor-light.jpg" alt="Tema editor, claro"> |
| **classic** · ventanas de escritorio de los 90 y barras de bloques | <img src="plugin/skills/github-profile/reference/styles/classic-dark.jpg" alt="Tema clásico, oscuro"> | <img src="plugin/skills/github-profile/reference/styles/classic-light.jpg" alt="Tema clásico, claro"> |
| **win11** · ventanas planas redondeadas, botones de título | <img src="plugin/skills/github-profile/reference/styles/win11-dark.jpg" alt="Tema Windows 11, oscuro"> | <img src="plugin/skills/github-profile/reference/styles/win11-light.jpg" alt="Tema Windows 11, claro"> |
| **macos** · semáforo, barra de título unificada | <img src="plugin/skills/github-profile/reference/styles/macos-dark.jpg" alt="Tema macOS, oscuro"> | <img src="plugin/skills/github-profile/reference/styles/macos-light.jpg" alt="Tema macOS, claro"> |
| **ide** · barra de herramientas, franja lateral, código estilo Kotlin | <img src="plugin/skills/github-profile/reference/styles/ide-dark.jpg" alt="Tema IDE, oscuro"> | <img src="plugin/skills/github-profile/reference/styles/ide-light.jpg" alt="Tema IDE, claro"> |
| **vim** · modo en la línea de estado, números de línea relativos, buffer markdown | <img src="plugin/skills/github-profile/reference/styles/vim-dark.jpg" alt="Tema Vim, oscuro"> | <img src="plugin/skills/github-profile/reference/styles/vim-light.jpg" alt="Tema Vim, claro"> |
| **notebook** · celdas numeradas, código de entrada y su salida | <img src="plugin/skills/github-profile/reference/styles/notebook-dark.jpg" alt="Tema notebook, oscuro"> | <img src="plugin/skills/github-profile/reference/styles/notebook-light.jpg" alt="Tema notebook, claro"> |
| **handheld** · pantalla de consola portátil de los 90: cuatro verdes, retrato recoloreado | <img src="plugin/skills/github-profile/reference/styles/handheld-dark.jpg" alt="Tema handheld, oscuro"> | <img src="plugin/skills/github-profile/reference/styles/handheld-light.jpg" alt="Tema handheld, claro"> |
| **crt** · pantalla de fósforo con líneas de barrido y brillo, ámbar o verde | <img src="plugin/skills/github-profile/reference/styles/crt-dark.jpg" alt="Tema CRT, oscuro"> | <img src="plugin/skills/github-profile/reference/styles/crt-light.jpg" alt="Tema CRT, claro"> |
| **browser** · barra de direcciones, títulos resaltados como en el inspector de elementos | <img src="plugin/skills/github-profile/reference/styles/browser-dark.jpg" alt="Tema Browser, oscuro"> | <img src="plugin/skills/github-profile/reference/styles/browser-light.jpg" alt="Tema Browser, claro"> |
| **sql** · consola de base de datos: títulos como consultas, tarjetas como sus resultados | <img src="plugin/skills/github-profile/reference/styles/sql-dark.jpg" alt="Tema SQL, oscuro"> | <img src="plugin/skills/github-profile/reference/styles/sql-light.jpg" alt="Tema SQL, claro"> |
| **git** · grafo de commits en el margen, títulos como commits con hash y refs | <img src="plugin/skills/github-profile/reference/styles/git-dark.jpg" alt="Tema Git, oscuro"> | <img src="plugin/skills/github-profile/reference/styles/git-light.jpg" alt="Tema Git, claro"> |

Cada tarjeta sigue sola el tema de GitHub de quien la mira. El tema terminal también tiene variantes
por distribución de Linux (`ubuntu`, `arch`, `debian`, `fedora`, `mint`, `cachyos`): su color y
`tu-usuario@archlinux: ~` en la barra de título; `crt` usa fósforo `amber` o `green`. `classic` y `handheld`
mantienen una paleta fija. Los temas se inspiran en esos sistemas y no usan logos.

## Qué incluye

- **Cabecera**: nombre, rol, bio y etiquetas, y a la derecha un GIF animado, una imagen fija, un
  panel estilo neofetch o nada.
- **Estilos de cabecera**, apagados por defecto: una banda `wave` (onda), `slice` (corte diagonal) o
  `rounded` (panel redondeado) detrás de tu nombre, que cada tema dibuja a su manera con tu acento
  (`header_style`), hasta cinco líneas cortas que se escriben una a una (`typing`) y un banner de
  cierre a juego (`footer`)
  ([detalles, en inglés](plugin/skills/github-profile/reference/configuration.md#header-style-typed-lines-and-footer)).
  Ideas de [capsule-render](https://github.com/kyechan99/capsule-render) y
  [readme-typing-svg](https://github.com/DenverCoder1/readme-typing-svg) (ambos MIT).
- **Enlaces de contacto**: una fila de botones bajo la cabecera (sitio web, blog, correo, RSS,
  LinkedIn, GitHub, Mastodon, YouTube y más), cada uno con su propio enlace.
- **Señal de perfil**: cuatro estadísticas en vivo a elección (repos, contribuciones, pull
  requests, estrellas, seguidores, proyectos en producción, revisiones, issues, respuestas
  aceptadas en discusiones, porcentaje de pull requests fusionados, repos ajenos en los que has
  contribuido y contribuciones históricas) y un nivel opcional según tu actividad pública,
  apagado por defecto.
- **Trabajo seleccionado**: cuatro tarjetas de proyecto con descripción, stack, estado, commits,
  último push y reparto de lenguajes. Un elemento destacado también puede ser un gist público, con sus
  archivos, estrellas y última actualización (`gist` en lugar de `repo`; idea de [github-stats-extended](https://github.com/stats-organization/github-stats-extended),
  MIT).
- **Contribuciones destacadas**, apagada por defecto: repositorios públicos de otros dueños con tus
  pull requests fusionados o commits, ordenados por estrellas (`"notable_contributions": true`;
  [detalles, en inglés](plugin/skills/github-profile/reference/configuration.md#notable-contributions)).
  Idea del plugin `notable` de [metrics](https://github.com/lowlighter/metrics) (MIT).
- **Stack de lenguajes** por bytes de código, en barras, dos columnas o dona (`languages_layout`; idea
  de [github-readme-stats](https://github.com/anuraghazra/github-readme-stats), MIT), y tus
  **herramientas** agrupadas por área, cada una con su logo.
- **Mapa de contribuciones** de las últimas 52 semanas, con semanas activas, racha actual y mayor
  racha histórica. Con `timezone` (`America/Santiago` o `-03:00`), "hoy" es tu día; con
  `streak_skip_days` eliges días de descanso que no cortan la racha. Ideas de
  [github-readme-streak-stats](https://github.com/DenverCoder1/github-readme-streak-stats) (MIT).
- **Hábitos de programación**, apagada por defecto: tus commits por hora y día de la semana en tu
  `timezone`, y los lenguajes principales de esos repositorios, a partir de tus repositorios
  públicos (`"coding_habits": true`;
  [detalles, en inglés](plugin/skills/github-profile/reference/configuration.md#coding-habits)).
  Muestra a qué horas sueles trabajar. Idea del plugin `habits` de
  [metrics](https://github.com/lowlighter/metrics) (MIT).
- **Logros**, apagada por defecto: hitos de tus datos públicos (estrellas, seguidores, años,
  lenguajes, pull requests, revisiones, proyectos de otros, organizaciones) con niveles del I al V,
  el progreso hacia el siguiente e insignias dibujadas para cada tema (`"achievements": true`;
  [detalles y umbrales, en inglés](plugin/skills/github-profile/reference/configuration.md#achievements)).
  Ideas de [github-profile-trophy](https://github.com/ryo-ma/github-profile-trophy) y del plugin
  `achievements` de [metrics](https://github.com/lowlighter/metrics) (ambos MIT).
- **Accesibilidad**: un informe de calidad tras cada ejecución (contraste, texto alternativo, peso
  de las imágenes, movimiento reducido) y un mapa de actividad apto para daltonismo.
- Inglés o español, `README.md` generado desde un solo `profile.json` y una actualización semanal
  opcional con una GitHub Action.

## Inicio rápido con Claude Code

```text
/plugin marketplace add ProfileStudio/ProfileStudio
/plugin install profilestudio@profilestudio
```

Luego basta con decir **"configura mi perfil de GitHub"**. El agente:

1. Revisa `gh`, Python y git, y lee tus datos públicos de GitHub. Si ya tienes un README de perfil
   escrito a mano, lo importa: los enlaces y las tecnologías pasan a las tarjetas y el resto se
   conserva tal como estaba, así no se pierde nada
   ([idea](https://github.com/maurodesouza/profile-readme-generator) de profile-readme-generator, de
   maurodesouza, MIT).
2. Pregunta el tema (13, con variantes por distro de Linux) y el modo de configuración, como un instalador:
   - **Rápida**: una sola pregunta más (¿tienes una imagen o GIF para la cabecera?). El agente elige
     tus proyectos, estadísticas y textos a partir de tus datos de GitHub y te muestra una vista previa.
   - **Personalizada**: eliges el idioma, los proyectos destacados, las estadísticas, la cabecera y
     cada texto.
3. Convierte tu GIF o imagen en una cabecera que funciona en ambos temas.
4. Arma una vista previa local. La apruebas, cambias algo o pasas de rápida a personalizada.
5. Respalda tu perfil actual y luego publica solo lo que apruebes.

### Respaldos

Antes de cada publicación, el agente guarda tu perfil tal como está en GitHub en una rama
`backup/<fecha>` de tu repositorio de perfil (README, imágenes y datos). Pide **"muestra los
respaldos de mi perfil"** o **"restaura mi perfil del 15 de noviembre"**: los lista con fecha y tema
y trae de vuelta el que elijas como un commit nuevo, después de respaldar el actual, así que no se
pierde nada. Sin Claude, dentro de tu repositorio de perfil:

```bash
python3 ruta/a/scripts/backup.py create           # guarda el perfil actual
python3 ruta/a/scripts/backup.py list             # muestra los respaldos
python3 ruta/a/scripts/backup.py restore 2026-11-15-1030 && git push
```

## Inicio rápido sin Claude

Necesitas Python 3.9+ y la [CLI de GitHub](https://cli.github.com) con sesión iniciada (`gh auth login`).

```bash
git clone https://github.com/ProfileStudio/ProfileStudio
gh repo create <tu-usuario>/<tu-usuario> --public --clone     # o clónalo si ya existe
cd <tu-usuario>
mkdir -p scripts data
cp ../ProfileStudio/plugin/skills/github-profile/scripts/generate.py scripts/
cp ../ProfileStudio/plugin/skills/github-profile/templates/profile.example.json data/profile.json
cp ../ProfileStudio/plugin/skills/github-profile/templates/gitignore .gitignore
# edita data/profile.json y luego:
python3 scripts/generate.py
```

Abre `preview.html` para revisarlo. Si ya tenías un perfil, guárdalo antes con
`python3 ../ProfileStudio/plugin/skills/github-profile/scripts/backup.py create`,
y luego haz commit y push de `README.md assets data scripts .gitignore`.
GitHub muestra en tu perfil el README de un repositorio público con el mismo nombre que tu cuenta.

Todas las opciones están en
[`configuration.md`](plugin/skills/github-profile/reference/configuration.md) (en inglés).

### Autocompletado y revisión

El ejemplo empieza con una línea `$schema` que apunta a
[`profile.schema.json`](schema/profile.schema.json), así que VS Code y otros editores sugieren
claves y valores y subrayan los errores mientras escribes. El generador comprueba las mismas reglas
antes de pedirle nada a GitHub y muestra todos los problemas de una vez (los mensajes están en
inglés):

```
data/profile.json has 3 errors:
  - Unknown theme 'termial'; use one of: terminal, editor, ... Did you mean 'terminal'?
  - tiels: unknown key. Did you mean 'tiles'?
  - projects[2].kind: unknown value 'production'; use one of: prod, proto. Did you mean 'prod'?
```

### Cabecera animada desde un GIF

Requiere Pillow (`python3 -m pip install --user pillow`).

```bash
python3 plugin/skills/github-profile/scripts/frames.py mi.gif data/portrait-sheet.png --bg white --native auto --height 450
```

- `--bg`: el fondo sólido de tu GIF (`white`, `black`), o `none` si ya es transparente.
- `--native auto`: detecta pixel art ampliado y lo mantiene nítido. Un retrato de 21 fotogramas
  quedó en menos de 100 KB.
- `--fade-sides 0.12 --colors 0`: suaviza una figura cortada por los bordes laterales.

Luego, en `profile.json`: `"portrait": "data/portrait-sheet.png"`,
`"portrait_frames": "data/portrait-sheet.json"`, `"portrait_width": 250`.

Para una imagen fija con fondo oscuro sólido, `scripts/cutout.py` quita el fondo.

## Tus propios colores

Los colores se cambian en `data/profile.json`, sin tocar el script, así sigues recibiendo las
actualizaciones:

- **Acento propio**: `"accent": {"light": "#4b5563", "dark": "#d4d8de"}` (o un solo `"#ff6600"`).
- **Ajustar un tema**: `theme_overrides` define fondo, barra de título, paneles, textos, colores de
  las cifras, colores de lenguajes y CSS adicional, por modo. `"color_scheme": "dark"` lo deja
  siempre oscuro.

El informe de calidad avisa cuando un color se lee mal. Todas las claves (en inglés):
[`configuration.md`](plugin/skills/github-profile/reference/configuration.md#custom-colors).

## Accesibilidad e informe de calidad

Cada ejecución termina con un informe breve: textos que se leen mal, imágenes sin texto alternativo
(o con uno larguísimo), imágenes de más de 1 MiB (3 MiB entre todas) y animaciones que ignoran
"reducir movimiento". Son avisos: nunca detienen la ejecución. Detalles (en inglés):
[`configuration.md`](plugin/skills/github-profile/reference/configuration.md#quality-report).

`"heatmap_palette": "colorblind"` dibuja el mapa de actividad con una escala de azules que cambia en
luminosidad, legible con cualquier tipo de daltonismo, en todos los temas. La idea de ofrecer
opciones para daltonismo viene de
[github-readme-streak-stats](https://github.com/DenverCoder1/github-readme-streak-stats) (MIT).

## Cómo funciona

- `generate.py` consulta las API REST y GraphQL de GitHub con tu sesión de `gh` y escribe archivos
  SVG simples. Nada queda alojado en servicios externos, así que nada puede caerse.
- GitHub muestra las imágenes del README como `<img>`. Dentro de un SVG el CSS sigue funcionando, así
  que cada tarjeta lleva colores `prefers-color-scheme` para ambos temas, y la animación de la
  cabecera es una hoja de sprites CSS que avanza un fotograma a la vez. Se detiene, igual que el
  cursor parpadeante de `crt`, para quien prefiere movimiento reducido.
- El texto en SVG no hace saltos de línea, así que el generador lo corta según un ancho estimado,
  con margen de seguridad.

## Bueno saber

- **Repos fijados**: solo los puedes fijar tú en tu perfil ("Customize your pins"); GitHub no
  tiene API para eso.
- **Trabajo privado**: aparece en el mapa solo si activas "Include private contributions on my
  profile" en tu configuración.
- **Actualización semanal**: mira [más abajo](#actualización-semanal).
- **¿Imágenes viejas después de un push?** Cada imagen lleva un hash del archivo (`?v=…`), así que
  las tarjetas nuevas se ven de inmediato; si alguna no, recarga con Ctrl+F5.
- **Insignia "hecho con"**: una insignia pequeña abajo a la derecha, con los colores de tu tema,
  enlaza a este generador. Se quita con `"made_with": false` en `profile.json`.
- **Los enlaces** van en `links` en `profile.json`, solo `https://` o `mailto:`. Un correo escrito
  ahí queda público. Los logos de marcas vienen de simple-icons; LinkedIn, cuyo logo se retiró de
  allí, usa un maletín genérico.
- **Arte de otra persona**: requiere un crédito visible (`credits` en `profile.json`).
- **Los logos de las herramientas** vienen de [simple-icons](https://github.com/simple-icons/simple-icons)
  (CC0-1.0) y son marcas de sus dueños. Solo se descargan los que usas, una vez, en `data/icons/`.
  Con `"toolkit_icons"` eliges el color del texto (por defecto), `"brand"` para los colores de cada
  marca o `false` para quitarlos.

## Actualización semanal

La Action `ProfileStudio/ProfileStudio@v2` regenera tus tarjetas con el generador 2.x más reciente y
crea un commit solo si cambiaron. El skill la configura; a mano, guarda
[`refresh-action.yml`](plugin/skills/github-profile/templates/refresh-action.yml) como
`.github/workflows/update-profile.yml`. **Mientras no se publique la etiqueta `v2`**, usa
[`update-profile.yml`](plugin/skills/github-profile/templates/update-profile.yml), que ejecuta el
`scripts/generate.py` de tu repositorio.

Necesita el secreto `PROFILE_TOKEN`: un token de solo lectura que creas tú (uno de grano fino con
acceso a repositorios públicos, más Contents: read en los privados que destaques). El `GITHUB_TOKEN`
del propio flujo solo pertenece al repositorio de tu perfil y podría publicar cifras más bajas, así
que solo se usa para el push. Sin el secreto, la ejecución se omite con un aviso.

| Entrada | Por defecto | |
|---|---|---|
| `token` | | El token de solo lectura. Obligatoria |
| `path` | `.` | Carpeta con `data/profile.json` |
| `commit` | `true` | Con `false` solo genera |
| `commit-message` | `chore: refresh profile cards` | |

Salidas: `changed`, `skipped` y `commit` (SHA del commit enviado). Un commit contiene solo `assets/`,
`README.md` y `data/icons/`. La fecha "Actualizado" de la tarjeta de señal es el día en que esa
tarjeta cambió por última vez. La idea de actualizar con una Action viene de
[github-readme-stats-action](https://github.com/stats-organization/github-readme-stats-action) y
[metrics](https://github.com/lowlighter/metrics) (ambos MIT).

Errores conocidos y cómo se resolvieron:
[`lessons.md`](plugin/skills/github-profile/reference/lessons.md) (en inglés).

## Estructura del repositorio

```
.claude-plugin/marketplace.json          marketplace de Claude Code
plugin/.claude-plugin/plugin.json        manifiesto del plugin
plugin/skills/github-profile/
├── SKILL.md                             flujo del agente y preguntas de configuración
├── scripts/generate.py                  generador (solo biblioteca estándar), creado desde profilestudio/
├── scripts/frames.py                    GIF → hoja de sprites animada (Pillow)
├── scripts/cutout.py                    quita un fondo oscuro (Pillow + numpy)
├── scripts/import_readme.py             propone claves de profile.json a partir de un README escrito a mano
├── templates/                           profile.example.json, workflows, .gitignore
└── reference/                           configuración, lecciones, capturas de estilos
action.yml, action/                      la GitHub Action de actualización
profilestudio/                           código fuente del generador, un módulo por tarjeta
tools/build_generator.py                 empaqueta profilestudio/ en generate.py
schema/profile.schema.json               JSON Schema de profile.json, creado por tools/build_schema.py
tests/                                   pruebas; consulta CONTRIBUTING.md (en inglés)
```

## Contribuir

Consulta [CONTRIBUTING.md](CONTRIBUTING.md) (en inglés) para el generador, los temas y las pruebas, y
[CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), [SECURITY.md](SECURITY.md) (informa de vulnerabilidades en privado),
[AI_POLICY.md](AI_POLICY.md) y el [CHANGELOG.md](CHANGELOG.md).

## Licencia

[MIT](LICENSE) © 2026 Walther Mora Rivera. Hecho con Claude Code.
