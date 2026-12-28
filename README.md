# Bitfocus Companion for Home Assistant

Brings **[Bitfocus Companion](https://bitfocus.io/companion)** into Home Assistant.
Press any Companion button from an automation, a dashboard or a voice assistant,
and watch its live text and colour. The same buttons keep working on your Stream
Deck; Home Assistant is simply another surface looking at them.

Companion drives 700+ devices (ATEM switchers, RØDECaster consoles, OBS, vMix,
lighting desks, audio mixers, PTZ cameras and more). With this integration all of
them become reachable from Home Assistant through the Companion buttons you have
already built.

Built by the [Dashable](https://dashable.app) team. Community project, not
affiliated with Bitfocus.

[![Open your Home Assistant instance and open this repository inside HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=robot-one-software&repository=hass-bitfocus-companion&category=integration)
[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=bitfocus_companion)

---

## What you get

| In Home Assistant | What it does |
|---|---|
| **Services** `bitfocus_companion.press`, `down`, `up`, `rotate` | Act on any button by page / row / column. No setup per button. |
| **Button entities** | One per Companion button you choose. Pressing it presses the Companion button. |
| **Text sensors** | Live text of each chosen button, with background colour, text colour and pressed state as attributes. |
| **Button images** (opt-in) | The face of each chosen button exactly as Companion draws it, meters included, as an `image.` entity for picture cards and image widgets. |
| **Variable sensors** | Any Companion variable you name (ATEM fader gain, RØDECaster levels, tally, timecode, custom variables), polled every second. |
| **Service** `bitfocus_companion.set_custom_variable` | Write a value into a Companion custom variable, for sliders and faders. |
| **Event** `bitfocus_companion_button` | Fired when a chosen button is pressed or released anywhere, Stream Deck included. Use it as an automation trigger. |
| **Connected** binary sensor | Per server, so you can see when Companion is down. |

Everything is local. Home Assistant talks to Companion over its satellite protocol
on your network; nothing goes through the cloud.

## What you need

- Home Assistant 2024.12 or newer with [HACS](https://hacs.xyz).
- Bitfocus Companion **4.3 or newer** (5.x recommended), reachable from the
  Home Assistant machine on TCP port 16622 (the satellite port, on by default).
- One switch flipped in Companion: **Settings → Protocols → Enable Button
  Subscriptions API**. Without it Companion refuses button access and the
  integration shows a Repairs notice telling you so.
- For **variables** only: Companion's HTTP API must be reachable from Home
  Assistant. Companion listens on localhost by default. In the Companion
  launcher window (the small Companion app, not the web settings) change the
  interface it listens on from 127.0.0.1 to **all interfaces (0.0.0.0)**, or to
  the address Home Assistant can reach. Port 8000 unless you changed it. If you
  pick a single address that differs from the one the integration discovered,
  enter it as the HTTP host under **Configure → HTTP API settings**.

## Install

1. Open the repository in HACS with the button below, or search HACS for
   *Bitfocus Companion*. Then click **Download**.

   [![Open your Home Assistant instance and open this repository inside HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=robot-one-software&repository=hass-bitfocus-companion&category=integration)

   If neither finds it, choose **Custom repositories** in HACS and add
   `https://github.com/robot-one-software/hass-bitfocus-companion` as an
   **Integration**.
2. Restart Home Assistant.
3. Companion usually shows up on its own under **Settings → Devices & services**
   as a discovered device. Click **Configure**. If it does not appear, use the
   button below or click **Add integration**, search for *Bitfocus Companion*
   and enter the host.

   [![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=bitfocus_companion)

Several Companion servers can be added; each one is its own device.

## Choose buttons (optional)

Services work for any button without further setup. If you also want entities,
open the integration's **Configure** menu:

- **Add buttons (pick from Companion)** lists every button on every Companion
  page that is not in Home Assistant yet, with page, position and text. Page
  navigation buttons are left out. Tick the ones you want; each is named after
  its text.
- **Scan a page for buttons** is the fallback when Companion's admin API is not
  reachable: it subscribes to every position on one page and lists what it finds.

Companion's page up / page down / page number keys are left out of both lists:
they change the page of the surface that presses them, and a press from Home
Assistant has no surface, so they would do nothing. If you added one by
position earlier, remove it under *Remove buttons*.
- **Add one button by position** takes a page, row and column (rows and columns
  start at 0, pages at 1) and an optional name.

Rotary buttons (Companion buttons with rotary actions, for Stream Deck+ dials)
are detected: their entity carries `rotary: true` and two more button entities,
*rotate left* and *rotate right*, turn the encoder one step each.

Each chosen button becomes one `button.<server>_<name>` entity. Pressing it
presses the Companion button. Its attributes carry the live state: `text`,
`label` (first line), `background_color`, `text_color`, `pressed`,
`button_type`, `font_size`, the current `page`, `row` and `column`, and
Companion's `control_id`. Bind a dashboard label to `text` and it follows
whatever Companion shows. *Configure → Entity settings* can add a text sensor
per button as well, for history.

### Button images

Turn on *Also create an image of each button* in
*Configure → Entity settings* and every chosen button also gets an
`image.<server>_<name>_image` entity holding the button's face exactly as
Companion draws it, audio meters and all, refreshed on every redraw (72, 96 or
144 px, at most 5 frames a second). The `button.` entity's `image_entity`
attribute names it. Off by default.

Each frame is a state change, so with images on, keep them out of the history
database. Home Assistant raises a Repairs notice with the exact lines, taken
from the entity ids that exist; they look like this:

```yaml
recorder:
  exclude:
    entity_globs:
      - "image.dungeon_bitfocus_*"
```

To show a button's face on a dashboard and press it on tap, use a picture
entity card bound to the image entity, with *Press button* as its tap action
aimed at that same image entity (the integration's actions accept a button's
image entity as a target):

```yaml
type: picture-entity
entity: image.companion_watsons_mbp_facecam_image
show_name: false
show_state: false
tap_action:
  action: perform-action
  perform_action: bitfocus_companion.press
  target:
    entity_id: image.companion_watsons_mbp_facecam_image
```

**Automatic sync (optional).** *Configure → Entity settings* has two switches,
both off by default. *Automatically add new Companion buttons* creates a
button entity for every button Companion has that is not in Home Assistant
yet, now and whenever one is added later, named after what Companion draws on
it (page navigation keys are skipped). *Automatically remove buttons deleted
in Companion* drops the entities of buttons that no longer exist instead of
leaving them unavailable. With auto-add on, a button you remove here on
purpose comes back; turn auto-add off first if you want a curated list.

**Moving buttons in Companion is fine.** Buttons are tracked by Companion's
stable control id, so dragging one to another position or page keeps the same
Home Assistant entity; the integration follows it and updates its stored
position. Copies are new buttons. Deleting a button makes its entity
unavailable with `exists: false`. Entity names are set when you add a button
and, as usual in Home Assistant, can be renamed any time without affecting the
entity id.

## Variables (optional)

**Configure → Add variables**: pick a connection (the list and counts come from
Companion), optionally type part of a name to narrow it, then tick variables
from a searchable list that shows each one's current value and description.

**Configure → Add variables by name** is the paste route: one name per line, as
shown in Companion's Variables tab (`combo1_livelevelL`), or full references
like `$(atem:program_input)` or `custom:fader`. Companion is asked for each one
before it is saved, so typos are caught immediately.

Give a unit (for example `dB`) when the values are numbers: the sensor then gets
a history graph and works in numeric conditions. Leave it blank for text such
as input names or timecode.

Each variable becomes `sensor.<server>_<connection>_<variable>` and is polled
every second (change this under **Configure → HTTP API settings**).

Audio levels and meters change on every poll, and Home Assistant records
every change. When a variable sensor has changed 60 times within five minutes,
a Repairs notice lists the exact sensors to add to the recorder's exclude list
(the same treatment as button images). Excluded sensors still show live values
on dashboards; they just keep no history.

## Use it

The actions `bitfocus_companion.press`, `down`, `up` and `rotate` take a
**target**: pick one of the integration's button entities (or a button's
image entity, handy for picture cards) and the action goes to that Companion
button wherever it currently sits. A *rotate left* / *rotate right* entity
implies its direction. Buttons without an entity are reachable under
*By position* with page, row and column (and *server* when more than one
Companion is set up).

Press a button from an automation or script, by entity:

```yaml
action: bitfocus_companion.press
target:
  entity_id: button.companion_watsons_mbp_facecam
```

or by position:

```yaml
action: bitfocus_companion.press
data:
  page: 1
  row: 0
  column: 2
```

Hold and release (for buttons with separate press and release actions):

```yaml
action: bitfocus_companion.down
data: { page: 1, row: 0, column: 2 }
# ...later
action: bitfocus_companion.up
data: { page: 1, row: 0, column: 2 }
```

Turn an encoder button three steps left:

```yaml
action: bitfocus_companion.rotate
data: { page: 2, row: 0, column: 0, direction: left, amount: 3 }
```

With more than one Companion server, add `server: "<name as shown in Home Assistant>"`.

Write a custom variable (the usual way to drive a fader: a Companion Trigger
watches the variable and runs the device action):

```yaml
action: bitfocus_companion.set_custom_variable
data: { name: fader_level, value: -12.5 }
```

Trigger an automation from a Stream Deck press:

```yaml
triggers:
  - trigger: event
    event_type: bitfocus_companion_button
    event_data:
      page: 1
      row: 0
      column: 2
      pressed: true
```

### In Dashable (or any dashboard)

Give a dashboard button the tap action **Perform action** →
`bitfocus_companion.press` with the page, row and column, or point it at the
`button.` entity you created. Bind the button's label or colour to the matching
button entity's `text` and `background_color` attributes to mirror Companion's
feedback, or, with button images on, show the `image.` entity for the full
Companion rendering. The image URL in the entity's `entity_picture` attribute
stays the same between frames (its token rotates every five minutes), so a
widget must reload it whenever the image entity's state changes, for example
by appending the state to the URL, as Home Assistant's own cards do.

## Troubleshooting

- **Repairs says "Enable button subscriptions"**: in Companion open
  **Settings → Protocols** and turn on **Enable Button Subscriptions API**.
  Home Assistant reconnects by itself.
- **Not discovered**: Companion announces itself over mDNS from version 5.0.
  Add it manually with the host or IP. If Home Assistant runs in Docker, mDNS
  needs host networking.
- **"Could not reach Companion's satellite port"**: confirm Companion is running
  and that port 16622 is not firewalled. The satellite listener is on by default
  under **Settings → Protocols**.
- **Entities unavailable**: the server is disconnected or subscriptions are off.
  The **Connected** sensor tells you which.
- **Companion's IP address changed** (everything unavailable, or the
  integration says it is retrying setup): open **Settings → Devices &
  services → Bitfocus Companion**, open the menu (⋮) on the server and choose
  **Reconfigure**. Enter the new address; Home Assistant tests it, saves it
  and reconnects. Nothing else changes. Giving the computer a fixed address
  on your router avoids this next time.
- **Variable sensors unavailable / "HTTP API is not reachable"**: Companion's
  web interface is bound to localhost or to an address Home Assistant cannot
  reach. Set the launcher to all interfaces, or enter the right host and port
  under **Configure → HTTP API settings**. The error shows the URL that was tried.
- **Menu items without labels after an update**: the browser is showing cached
  translations from the previous version. Hard-refresh the Home Assistant page
  (Cmd/Ctrl+Shift+R) or open it in a private window.

## Not yet included

Push updates faster than once per second, and number entities for custom
variables so sliders can bind to an entity instead of calling a service.

The variable picker reads Companion's internal admin API (the one its own web
page uses) because Companion has no public endpoint that lists variables. If a
future Companion changes that API the picker shows a clear error and the
by-name route still works.

## Development

```bash
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -r requirements-test.txt
.venv/bin/python -m pytest
```

The tests run against a small fake Companion server (`tests/conftest.py`), so no
real Companion is needed.

## License

MIT. Companion is a trademark of Bitfocus AS. The integration icon is the
Companion application icon, taken from the MIT-licensed
[bitfocus/companion](https://github.com/bitfocus/companion) repository and used
to identify what this integration connects to.
