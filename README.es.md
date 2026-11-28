# phonebox-desk-kit

**Convertí un celular Android viejo en un panel de escritorio para tu PC: reloj, música, agenda, mails de Gmail
clasificados con IA, estado de la PC, una botonera de atajos y un botón para silenciar el micrófono, todo en el
celular que tenés al lado del teclado.**

Está armado sobre [PhoneBox](https://github.com/ersinkoc/phonebox) de [@ersinkoc](https://github.com/ersinkoc), que
hace la parte pesada (la app de Android, el agente de la PC y más de 120 widgets). Este repo es mi configuración en un
Moto G9 Power: el diseño, los scripts que lo alimentan y los prompts paso a paso para que vos (o tu IA) lo armes en tu
celular y lo adaptes a tu gusto.

> 🇬🇧 [Read in English](README.md)

<p align="center"><img src="docs/photo-desk.jpg" alt="El celular en su soporte debajo del monitor, mostrando la botonera de atajos" width="520"></p>

![Inicio](docs/screenshots/1-inicio.png)

| Atajos | Mails | Facu |
|---|---|---|
| ![](docs/screenshots/2-atajos.png) | ![](docs/screenshots/3-mails.png) | ![](docs/screenshots/4-facu.png) |
| **Música** | **Dev** | **PC** |
| ![](docs/screenshots/5-musica.png) | ![](docs/screenshots/6-dev.png) | ![](docs/screenshots/7-pc.png) |

🎬 [Video recorriendo las páginas](docs/panel-demo.mp4) · la página Noche: ![](docs/screenshots/8-noche.png)

*(Las capturas usan mails inventados de `scripts/demo/push_demo.py`.)*

## Qué hace cada página

| Página | Qué muestra |
|---|---|
| **Inicio** | Reloj grande, clima, control de Spotify, próximo evento y los mails sin leer como tarjetas |
| **Atajos** | 16 botones que abren apps y sitios en la PC (Claude, Gmail, GitHub, Spotify, Docker…) y uno para **silenciar el micrófono**, con una franja "al aire" |
| **Mails** | Tus mails sin leer de Gmail como tarjetas y un contador, sin IA (etiquetas con IA opcionales: empresas, ofertas, alertas, accesos, LinkedIn, facu). **Tocás una tarjeta y se abre ese mail en Gmail en la PC; la deslizás y queda leído** |
| **Facu** | Agenda con Google Calendar + el calendario de Moodle de la facultad, "próximo", checklist diario y botón al campus |
| **Música** | El tema que suena, letra sincronizada, espectro y volumen de la PC |
| **Dev** | Sesiones de Claude Code (aprobar permisos desde el celular), cuota de Claude, CPU, GitHub, trackpad y dictado por voz a la PC |
| **PC** | Anillos de CPU, GPU y RAM, discos, gráfico de 90 s y las apps que más consumen, que se cierran con un toque |
| **Noche** | Un reloj digital grande con la fecha, la fase de la luna, el cuidado de la batería y el pronóstico de 7 días |

Las reglas cambian de página solas: VS Code adelante → Dev; un evento con "Parcial" o "Entrega" → Facu; Claude Code
pidiendo permiso → Dev. De 00:30 a 07:30 la pantalla pasa a un reloj nocturno tenue.

## Qué hay en el repo

```
config/layout.json              las 8 páginas, atajos, reglas, tema y modo noche (sin datos personales)
scripts/tools/apply_layout.py   aplica ese diseño sobre TU config de PhoneBox (conserva tus tokens y calendarios)
scripts/mails/                  reporte de Gmail: Gmail solo lectura → clasificación con IA → tarjetas (con tests)
scripts/widgets/                widgets HTML: tarjetas de mails (tocar o deslizar), reloj, luna, íconos
scripts/audio/                  silenciar/activar el micrófono predeterminado de Windows
scripts/demo/push_demo.py       mails inventados para probar el panel sin cuenta de Gmail
prompts/                        prompts paso a paso para una IA, con reglas de seguridad
docs/debloat.md                 dejar el celular solo como panel (reversible) + modo kiosco
```

## Requisitos

- PC con Windows 10/11 (los scripts de mails y micrófono son para Windows; PhoneBox también corre en Linux y macOS).
- Un Android 7+ con depuración USB y un cable USB.
- [PhoneBox](https://github.com/ersinkoc/phonebox) instalado (paso 1) y `adb`.
- Python 3.11+.
- Para el reporte de mails: una cuenta de Google y un proyecto de Google Cloud (gratis). Opcional:
  [Claude Code](https://docs.claude.com/en/docs/claude-code), solo si querés etiquetas con IA en los mails
  (`--classifier claude`; usa tu plan de Claude).

## Inicio rápido

1. **Instalá PhoneBox y conectá el celular**: [prompts/01-install-phonebox.md](prompts/01-install-phonebox.md) y
   [prompts/02-connect-phone.md](prompts/02-connect-phone.md).
2. **Cloná el repo y creá el entorno de Python**
   ```powershell
   git clone https://github.com/ramidisanto/phonebox-desk-kit.git
   cd phonebox-desk-kit
   py -m venv scripts\mails\.venv
   scripts\mails\.venv\Scripts\python -m pip install -r scripts\mails\requirements.txt
   scripts\mails\.venv\Scripts\python -m pytest        # 126 tests
   ```
3. **Aplicá el diseño** (primero en modo prueba: lista páginas, atajos y lo que te falta completar)
   ```powershell
   scripts\mails\.venv\Scripts\python scripts\tools\apply_layout.py --dry-run
   scripts\mails\.venv\Scripts\python scripts\tools\apply_layout.py
   ```
   Hace un respaldo de `%APPDATA%\PhoneBox\config.json`, conserva tus tokens, calendarios y clima, y lo carga en
   vivo. Después cambiá el atajo `lms` por la dirección del campus de tu facultad y sacá los de apps que no tengas.
4. **Probá los widgets de mails con datos de demo**: `scripts\mails\.venv\Scripts\python scripts\demo\push_demo.py`
5. **Opcional: el reporte real de Gmail**: ver la sección "Mail report" del [README en inglés](README.md#mail-report).
6. **Opcional: celular solo como panel + modo kiosco**: [docs/debloat.md](docs/debloat.md).

Los íconos nuevos de los atajos aparecen después de reiniciar la app de PhoneBox en el celular (la app los guarda en
memoria). Cómo hacerlo sin romper el modo kiosco: [docs/debloat.md](docs/debloat.md#restarting-the-phone-app-without-breaking-kiosk-mode).

## Armarlo con tu IA

Abrí la carpeta clonada en Claude Code (o Cursor, Copilot…) y pegale
[prompts/00-setup-this-kit.md](prompts/00-setup-this-kit.md). Guía a la IA para instalar PhoneBox, aplicar el diseño,
el calendario, el reporte de Gmail y el modo kiosco, preguntándote antes de cada paso y con las reglas de
[prompts/RULES.md](prompts/RULES.md). Los prompts numerados son las fases que seguí para armarlo de cero, por si
preferís diseñar tus propias páginas.

## Cómo funciona el reporte de mails

Corre cada 30 minutos y al iniciar sesión en Windows (en ese caso espera hasta 5 minutos a que responda el agente de
PhoneBox). Lee los metadatos de Gmail (remitente, asunto, fragmento, si está leído; nunca el cuerpo) y manda al panel
las tarjetas y el contador.

- **Sin IA por defecto** (`--classifier none`): los mails van sin etiqueta, cada mail nuevo sin leer vibra y el
  contador muestra "No leídos" / "Accesos". No se manda nada a ningún servicio de IA.
- **Con `--classifier claude`**: etiqueta solo los mails nuevos con `claude -p` **sin herramientas** (empresa, oferta,
  alerta, acceso, LinkedIn, facu, ruido), esconde el ruido y vibra solo con empresas, alertas y accesos. Usa tu plan
  de Claude en cada corrida con mails nuevos.
- En los dos modos, los mails de códigos o accesos solo muestran "Llegó un acceso de X": el asunto nunca se guarda ni
  se muestra, y una regla fija los detecta sin IA.
- **Tocá una tarjeta** y la PC abre ese mail en Gmail; **deslizala de costado** para descartarla. En los dos casos el
  mail queda **marcado como leído en Gmail** y la tarjeta desaparece. El celular solo conoce el número de tarjeta y la
  versión de la lista; un gesto sobre una lista que la PC ya reemplazó se rechaza ("La lista cambió") en vez de
  llegar a otro mail.
- El permiso de Gmail es `gmail.modify` y se usa para una sola cosa: sacar la marca `UNREAD` (lo podés volver a marcar
  como no leído en Gmail). Nunca borra, archiva, envía ni responde. Un token de una versión anterior (solo lectura)
  pide `main.py --auth` de nuevo.

## Adaptarlo

- **Páginas, atajos, reglas y tema**: editá `config/layout.json` y volvé a correr `apply_layout.py`, o usá el editor
  de PhoneBox en http://127.0.0.1:8765.
- **Categorías de mails** (modo `claude`): `AI_CATEGORIES` en `scripts/mails/mails/models.py`, textos en `panel.py`
  y definiciones en `classify.py`.
- **Widgets HTML**: corren en un iframe aislado y reciben datos con `phonebox.on('push', fn)`; cada valor llega como
  `{data, at, expiresAt}`. Usá `textContent`, nunca `innerHTML`, para lo que viene de afuera.

## Seguridad y privacidad

- Sin secretos en el repo: `secrets/` y `scripts/mails/data/` están en `.gitignore`, y el diseño no tiene tokens,
  links de calendario ni rutas mías.
- De Gmail solo se leen metadatos y la única escritura es marcar como leído; sin IA por defecto (la clasificación
  opcional corre sin herramientas); el texto de los mails se muestra como texto.
- Todo queda en tu PC y en el celular por USB. Lo único que sale: Gmail, la CLI de Claude (solo con `--classifier claude`) y la búsqueda de letras
  (LRCLIB, solo el título del tema).

## Créditos

- [PhoneBox](https://github.com/ersinkoc/phonebox) de [@ersinkoc](https://github.com/ersinkoc) (MIT).
- Armado con [Claude Code](https://docs.claude.com/en/docs/claude-code), fase por fase y con TDD.

## Licencia

[MIT](LICENSE)
