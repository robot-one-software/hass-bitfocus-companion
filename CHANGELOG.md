# Changelog

## 0.8.0

- **Change Companion's address.** If the computer running Companion gets a
  new IP address (or Companion moves to another machine), open the
  integration's menu and choose **Reconfigure**, then enter the new address
  and satellite port. Home Assistant tests the address before saving and
  reconnects straight away; buttons, variables, their entities and the
  device stay as they are. If you had set a separate HTTP host, the same
  screen lets you correct or clear it.

## 0.7.1

- **Brand icon.** The integration now ships Companion's icon, so it shows
  in HACS and in Home Assistant 2026.3 or newer.
- **One-click install.** The README has *Open in HACS* and *Add integration*
  buttons.
- HACS and hassfest validation run on every push, ahead of the request to
  list the integration in HACS by default.

## 0.7.0

- **Automatic sync (opt-in).** *Entity settings* can add a button entity for
  every Companion button automatically, at start and whenever a button is
  created in Companion, named after its rendered text; and remove the
  entities of buttons deleted in Companion. Both switches are off by default.

## 0.6.7

- **Add buttons names preset buttons after what Companion draws.** Buttons
  whose text is a variable template (module presets, e.g. the Home Assistant
  module's `$(NOCE:entity.…)`) were named after the template. The picker now
  looks at the rendered button for a moment and uses that text; templates are
  never used as names.

## 0.6.6

- **Fast-changing variables raise a recorder notice.** A variable sensor
  that changes 60 times within five minutes (levels, meters, timecode) is
  listed in a Repairs notice with the exact recorder exclude lines, like
  button images are.

## 0.6.5

- The page scan no longer offers Companion's page up / page down / page
  number keys (the catalogue picker already left them out). Pressing them
  from Home Assistant has no effect, since they act on the surface that
  presses them.

## 0.6.4

- The recorder glob in the button-images Repairs notice is derived from the
  image entity ids that actually exist (their common prefix) instead of the
  server title, which differs when the device was renamed before the
  entities were created.

## 0.6.3

- The button-images Repairs notice now lists the exact image entity ids of the
  server as a paste-ready `entities:` block, alongside the glob, and says that
  a restart is needed and what "excluded" looks like afterwards.

## 0.6.2

- **Actions take entities.** *Press button*, *Button down*, *Button up* and
  *Rotate encoder* now offer the integration's button entities (and a
  button's image entity) as their target, so a dashboard card can pick a
  button from a list instead of typing page, row and column. Position fields
  moved under a collapsed *By position* section for buttons without entities.
  A *rotate left* / *rotate right* entity implies the direction.
- The button-images Repairs notice links to the README section.

## 0.6.1

- Button images are delivered at most 5 frames a second per button (always the
  latest frame) and their attributes are no longer written to the history
  database. A Repairs notice shows the recorder lines to add when the image
  entities are still being recorded, so history does not fill up with frames.
- README: how to show a button's face on a dashboard and press it on tap.

## 0.6.0

- **Button images (opt-in).** *Configure → Entity settings* can add an
  `image.` entity per button that serves the button's face exactly as Companion
  draws it, meters included, refreshed whenever Companion redraws it. Pick 72,
  96 or 144 px. The `button.` entity's `image_entity` attribute names its image.
  Companion streams PNG (API 1.12+); older servers send raw pixels, which are
  converted. Off by default, so nothing changes unless you turn it on.

## 0.5.0

- **Add buttons (pick from Companion).** Lists every real button Companion
  has across all pages that is not in Home Assistant yet, labelled with page,
  position and text, with page navigation buttons left out. Tick to add; names
  come from the button text.
- **Rotary buttons.** Buttons with rotary actions are detected and marked
  `rotary: true`; each also gets *rotate left* and *rotate right* button
  entities, so a dial on a dashboard can turn Companion encoders. Existing
  buttons learn their rotary flag on the first start after the update.
- The page scan no longer asks for the grid size; it is now the fallback for
  installs where the admin API cannot be read and covers up to 8 rows by 16
  columns on its own.

## 0.4.1

- Fix: the page-map watch dropped and reconnected every 30 seconds, because
  Companion's admin API sends a plain-text keepalive `PING` that was not being
  answered. This also made the "page map is not reachable" Repairs notice
  appear even though moves were being followed. The watch now answers the
  keepalive, and the notice only appears after the watch has been down for
  90 seconds.

## 0.4.0

- **One entity per button.** The button entity now carries the live text,
  first-line label, colours, pressed state, type, position and control id as
  attributes. The text sensor is off by default; turn it on under *Configure →
  Entity settings* if you want text history. Existing text sensors are removed
  unless that option is on.
- **Moved buttons are followed.** Each button is tracked by Companion's stable
  control id, read from the page map. Move a button to another position or page
  in Companion and the Home Assistant entity, its history and your dashboard
  bindings carry on; the integration resubscribes and updates the stored
  position by itself. Existing buttons are migrated in place on upgrade. A
  deleted button becomes unavailable with `exists: false`.
- A Repairs notice explains when the page map cannot be read (then buttons are
  tracked by position only).

## 0.3.0

- **Pick variables from a list.** *Configure → Add variables* now shows the
  connections Companion knows, with variable counts, then a searchable list of
  that connection's variables with their current values and descriptions. Tick
  the ones you want. A filter box narrows very large connections (Companion's
  own Home Assistant connection can have thousands). The list comes from the
  same internal API Companion's admin page uses; it is read only while you are
  picking, never at runtime.
- The paste-a-name route stays as *Add variables by name*.

## 0.2.1

- *HTTP API settings* gains an optional **HTTP host**, for Companion installs
  whose web interface listens on a different address than the satellite
  connection uses (a VPN address, for example). Errors now show the exact URL
  that was tried.

## 0.2.0

- **Variables.** Pick Companion variables by name under *Configure → Add
  variables* and each becomes a sensor, polled over Companion's HTTP API (every
  second by default, adjustable). Give a unit such as dB for numeric sensors with
  history graphs. Custom variables work too (`custom:name`).
- New service `bitfocus_companion.set_custom_variable` for writing values back,
  the building block for sliders and faders.
- *Configure → HTTP API settings* sets the port and poll interval and tests the
  connection. A Repairs notice explains when Companion's HTTP API is not
  reachable (Companion listens on localhost unless its launcher says otherwise).

## 0.1.1

- Fix: the connection to Companion dropped and reconnected every few seconds.
  Companion closes a satellite socket that is silent for 5 seconds; the
  keepalive now runs every 2 seconds.
- Entities no longer flip to unavailable on a brief drop; they wait 5 seconds
  for the reconnect first. The Connected sensor still reflects the socket at once.
- New **Add buttons from a page** option: scan a Companion page and tick the
  buttons to add, named after their text, instead of entering positions one by one.
- Fix: a button could be subscribed twice during startup.

## 0.1.0

First version, built for testing.

- Discovers Companion servers on the network (mDNS) or adds them by address.
- Presses, holds, releases and rotates any Companion button by page/row/column
  through the `bitfocus_companion.press`, `down`, `up` and `rotate` services.
- Optional button entities (press) and text sensors (live text, colours,
  pressed state) for buttons you pick in the integration's options.
- A `bitfocus_companion_button` event whenever a watched button is pressed or
  released from anywhere, including a Stream Deck.
- Connectivity sensor per server, automatic reconnect, and a Repairs notice
  when Companion's Button Subscriptions API is switched off.
