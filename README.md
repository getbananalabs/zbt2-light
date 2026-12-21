<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/hero-dark.svg">
    <img src="docs/images/hero-light.svg" alt="ZBT-2 Light for Home Assistant. The tip of the adapter glows gold, blue, green or red depending on what happens at home." width="100%">
  </picture>
</p>

<p align="center">
  <img alt="Home Assistant 2026.12 or newer" src="https://img.shields.io/badge/Home%20Assistant-2026.12%2B-18bcf2">
  <a href="LICENSE"><img alt="Apache 2.0 license" src="https://img.shields.io/badge/license-Apache%202.0-c27c00"></a>
  <a href="https://github.com/getbananalabs/zbt2-light/actions/workflows/validate.yaml"><img alt="Validation" src="https://github.com/getbananalabs/zbt2-light/actions/workflows/validate.yaml/badge.svg"></a>
</p>

<p align="center">
  <a href="#what-you-get">What you get</a> |
  <a href="#install">Install</a> |
  <a href="#use-it">Use it</a> |
  <a href="#how-it-works">How it works</a> |
  <a href="#troubleshooting">Troubleshooting</a>
</p>

**Home Assistant Connect ZBT-2** has a color light at its tip. This integration turns it into a light entity, so your automations can use it to show what is going on at home: gold when all is well, blue while the dishwasher runs, red when a door stays open.

> [!NOTE]
> This is an independent project. It is not affiliated with or supported by Nabu Casa or the Open Home Foundation.

## What you get

<table>
<tr>
<td width="38%">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/controls-dark.png">
  <img src="docs/images/controls-light.png" alt="The light in Home Assistant with its brightness, colors and the effect Breathe">
</picture>
</td>
<td>

One light entity with

- **any color** and **brightness**,
- **four effects** for different levels of attention,
- **the last state after a restart** of Home Assistant or ZHA,
- **repair issues** that say what to do when the light cannot be controlled,
- **English and Czech** translations.

It works in dashboards, scenes, automations and voice assistants like any other light.

Everything stays on your computer. The integration does not use the network.

</td>
</tr>
</table>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/effects-dark.svg">
  <img src="docs/images/effects-light.svg" alt="Steady shows one color. Blink goes on and off once a second. Pulse dims to 20% every 3 seconds. Breathe fades to dark and back every 6 seconds.">
</picture>

## Before you start

You need Home Assistant **2026.12** or newer and a ZBT-2 that runs **Zigbee with ZHA**.

| ZBT-2 used for | Works |
|---|---|
| Zigbee with ZHA and the radio type EZSP, which is the usual one | Yes |
| Zigbee with ZHA and the radio type Ziggurat | No. It has no command for the light |
| Zigbee with Zigbee2MQTT | No. Zigbee2MQTT holds the connection to the adapter |
| Thread | No. The Thread firmware is different. See [zbt2-thread-led](https://github.com/rhys-saldanha/zbt2-thread-led) |

Other adapters, including ZBT-1, are not supported.

## Install

### 1. Add the files

**With HACS**

1. In HACS, open the menu in the top right corner and choose **Custom repositories**.
2. Paste `https://github.com/getbananalabs/zbt2-light`, choose the type **Integration** and select **Add**.
3. Find **ZBT-2 Light (unofficial)**, select **Download** and restart Home Assistant.

**Without HACS**

1. Copy the folder `custom_components/zbt2_light` to `custom_components` in your Home Assistant configuration folder.
2. Restart Home Assistant.

### 2. Add the light

1. Go to **Settings > Devices & services** and select **Add integration**.
2. Search for **ZBT-2 Light** and confirm the adapter it found.

There is nothing to fill in. The adapter keeps its current color until you use the light for the first time.

## Use it

The entity is called `light.zbt_2_light` unless you rename it.

<details open>
<summary><b>Show the state of your home</b></summary>
<br>

The first condition that is true wins, so put the most urgent one at the top.

```yaml
alias: State of the home
mode: restart
triggers:
  - trigger: state
    entity_id:
      - binary_sensor.garage_door
      - binary_sensor.dishwasher_running
  # Catch up after a restart. Home Assistant skips a light that is unavailable.
  - trigger: state
    entity_id: light.zbt_2_light
    from: unavailable
actions:
  - choose:
      - conditions:
          - condition: state
            entity_id: binary_sensor.garage_door
            state: "on"
        sequence:
          - action: light.turn_on
            target:
              entity_id: light.zbt_2_light
            data:
              rgb_color: [255, 0, 0]
              brightness_pct: 100
              effect: blink
      - conditions:
          - condition: state
            entity_id: binary_sensor.dishwasher_running
            state: "on"
        sequence:
          - action: light.turn_on
            target:
              entity_id: light.zbt_2_light
            data:
              rgb_color: [0, 80, 255]
              brightness_pct: 60
              effect: breathe
    default:
      - action: light.turn_on
        target:
          entity_id: light.zbt_2_light
        data:
          rgb_color: [255, 176, 0]
          brightness_pct: 40
          effect: "off"
```

</details>

<details>
<summary><b>Dim it at night</b></summary>

```yaml
alias: Dim the adapter at night
triggers:
  - trigger: time
    at: "22:00:00"
conditions:
  - condition: state
    entity_id: light.zbt_2_light
    state: "on"
actions:
  - action: light.turn_on
    target:
      entity_id: light.zbt_2_light
    data:
      brightness_pct: 10
```

</details>

<details>
<summary><b>Keep it dark</b></summary>

Turn the light off once. It stays off after restarts too.

```yaml
action: light.turn_off
target:
  entity_id: light.zbt_2_light
```

</details>

| Effect | Value in automations | Good for |
|---|---|---|
| Steady | `"off"` | Everyday states |
| Breathe | `breathe` | Something is running |
| Pulse | `pulse` | Something waits for you |
| Blink | `blink` | Something is urgent |

An effect stays until you choose another one. Write `"off"` in quotes, otherwise YAML reads it as false.

> [!TIP]
> If you turn off all lights at once in the evening, this one goes dark too. Leave it out of the area or list if you want to keep it.

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/how-it-works-dark.svg">
  <img src="docs/images/how-it-works-light.svg" alt="The integration turns the state of the light into colors. ZHA owns the connection to the adapter and passes them on, next to the Zigbee traffic.">
</picture>

The adapter understands one command: show this color. The integration sends it through the connection that ZHA already has and creates the effects itself. If something goes wrong with the light, only the light becomes unavailable.

ZHA has no official way to do this yet, so the integration uses an internal part of it. An update of Home Assistant can break the light until this integration is updated too. You would see a repair issue. The details are in [docs/protocol.md](docs/protocol.md).

## Troubleshooting

| What you see | What to do |
|---|---|
| **Zigbee Home Automation does not use a Home Assistant Connect ZBT-2** | Set up the adapter with ZHA first. Zigbee2MQTT and Thread are not supported |
| **The ZBT-2 firmware cannot control the light** | Open the ZBT-2 device in **Settings > Devices & services** and install the firmware update |
| **The ZBT-2 light does not work with this version of Home Assistant** | Look for an update of this integration, then open an issue |
| **ZHA does not use this ZBT-2** | If you replaced the adapter, delete the integration and add it again |
| **ZHA cannot control the ZBT-2 light** | ZHA uses the radio type Ziggurat. The light needs EZSP |
| **The light is unavailable** | ZHA is not running or the adapter does not answer. The light returns on its own |
| **The state is unknown** | Nobody has used the light yet. Turn it on or off |
| **The color changes back** | Another automation or integration controls the light as well |

To report a problem, open the integration in **Settings > Devices & services**, choose **Download diagnostics** from the menu and attach the file to an issue. It does not contain the serial number of your adapter.

## Known limitations

- The adapter cannot say what it shows. Home Assistant remembers the last color it sent.
- Effects change in steps of half a second. A smoother effect would send more commands over the line that Zigbee needs.
- A command sent while the light is unavailable is lost, as with any other light. The example above shows how to catch up.
- The light keeps its last color while Home Assistant is stopped.

## Remove

1. Go to **Settings > Devices & services** and open **ZBT-2 Light (unofficial)**.
2. Choose **Delete** from the menu.
3. Remove the download in HACS, or delete the folder `custom_components/zbt2_light`, and restart Home Assistant.

The restart also gives the light back to the firmware of the adapter.

## Contribute

```bash
dev/setup.sh
.venv/bin/python -m pytest
```

The tests use the real bellows library with simulated answers, so you need no adapter. To try the integration in a real Home Assistant without hardware, run `.venv/bin/python dev/run_demo.py CONFIG_DIR`.

## Thanks

To [ha-zbt2-led](https://github.com/rubicon/ha-zbt2-led) by rubicon, an earlier integration for the same light, and to the authors of [bellows](https://github.com/zigpy/bellows) for the command that controls it.

## License

ZBT-2 Light is released under the [Apache License 2.0](LICENSE).

**Trademarks:** Home Assistant and Home Assistant Connect ZBT-2 are trademarks of their owners. They are used here only to say which product the software works with.

<p align="center"><sub>© 2026 🍌 <a href="https://bananalabs.twogether.one">Banana Labs</a>, a <a href="https://www.twogether.one">Twogether.One</a> company.</sub></p>
