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
  <a href="#blueprints">Blueprints</a> |
  <a href="#use-it">Use it</a> |
  <a href="#ask-an-ai-assistant">AI assistant</a> |
  <a href="#security-and-privacy">Security</a> |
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
- **a flash** for notifications and **smooth transitions** between colors,
- **a blue pulse** while new Zigbee devices can join,
- **the last state after a restart** of Home Assistant or ZHA,
- **a night mode** that dims the light without touching your automations,
- **three blueprints** that need no YAML,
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

## Blueprints

Ready-made automations. Select the button, choose your entities and save.

### State of your home

Something urgent blinks red, something that waits for you pulses orange, a running appliance breathes blue, and gold says that all is well. An urgent entity that is unavailable or unknown counts as waiting for you, so the light pulses orange until it reports again. That can happen for a while after a restart.

<a href="https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fgetbananalabs%2Fzbt2-light%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fzbt2_light%2Fhome_status.yaml"><img src="https://my.home-assistant.io/badges/blueprint_import.svg" alt="Import the State of your home blueprint into Home Assistant" height="48"></a>

### Voice assistant

The light breathes while a voice assistant listens, thinks and speaks, then returns to the color it had before, or to the state of your home.

<a href="https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fgetbananalabs%2Fzbt2-light%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fzbt2_light%2Fvoice_assistant.yaml"><img src="https://my.home-assistant.io/badges/blueprint_import.svg" alt="Import the Voice assistant blueprint into Home Assistant" height="48"></a>

### Price of electricity

Green when electricity is cheap, gold when the price is normal and red when it is expensive, so you know when to run the dishwasher or charge the car. It works with any sensor that reports a price, and the light fades smoothly into the new color.

<a href="https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fgetbananalabs%2Fzbt2-light%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fzbt2_light%2Felectricity_price.yaml"><img src="https://my.home-assistant.io/badges/blueprint_import.svg" alt="Import the Price of electricity blueprint into Home Assistant" height="48"></a>

### Using them together

Each blueprint sets the color when something it watches changes, so the newest change wins. Use State of your home or Price of electricity for the everyday color, not both.

To combine State of your home with the voice assistant, choose your State of your home automation under **Afterwards, run** in the Voice assistant blueprint. Without it the light returns to the color it had before, even if something changed in the meantime.

### Before you rely on it

- **It is not a safety alarm.** The light helps you notice things. It does not replace a smoke, gas or water alarm: it shows nothing new while Home Assistant or ZHA is stopped, and it pulses blue instead of the state while the Zigbee network accepts new devices.
- **Others may see it too.** Through a window, a blinking red light can tell a stranger that the garage is open, and a light that waits for you for hours can suggest that nobody is home. Place the adapter where it cannot be seen from outside, and do not show whether an alarm is set or who is home.

## Settings

<table>
<tr>
<td width="38%">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/settings-dark.png">
  <img src="docs/images/settings-light.png" alt="Light settings with the speed of effects, the blue pulse for new devices and the night mode from 10 PM to 7 AM at 10% brightness">
</picture>
</td>
<td>

Open **Settings > Devices & services > ZBT-2 Light (unofficial)** and select the gear icon.

**Effect speed.** Normal, slower or slowest. Slower effects are calmer and send fewer commands to the adapter.

**Show when new devices can join.** On by default. While the Zigbee network accepts new devices, the light pulses blue, then shows its color again. After **Add device** in ZHA that is up to about 4 minutes, even when the device joined sooner. Your automations and the state of the light are not affected.

**Night mode.** Between the start and the end of the night, the light is never brighter than the level you choose. Your automations keep working as they are, and the state of the light still shows the brightness they asked for. The attribute `night_mode` says whether the night mode dims the light right now.

</td>
</tr>
</table>

## Use it

The entity is called `light.zbt_2_light` unless you rename it. These examples are for people who prefer YAML.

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
  - trigger: event
    event_type: automation_reloaded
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
      # A sensor that does not answer must not look like "all is well".
      - conditions:
          - condition: template
            value_template: "{{ states('binary_sensor.garage_door') in ['unavailable', 'unknown'] }}"
        sequence:
          - action: light.turn_on
            target:
              entity_id: light.zbt_2_light
            data:
              rgb_color: [255, 90, 0]
              brightness_pct: 40
              effect: pulse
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
<summary><b>Flash for a notification</b></summary>

The light flashes twice, or for 10 seconds with `long`, and then shows its color again. Its state does not change, so this works in any notification automation.

```yaml
action: light.turn_on
target:
  entity_id: light.zbt_2_light
data:
  flash: short
  rgb_color: [255, 255, 255]
```

</details>

<details>
<summary><b>Fade into a new color</b></summary>

```yaml
action: light.turn_on
target:
  entity_id: light.zbt_2_light
data:
  rgb_color: [0, 200, 60]
  effect: "off"
  transition: 5
```

A transition works into a steady color and when the light turns off. An effect starts at once.

</details>

<details>
<summary><b>Keep it dark</b></summary>

Turn the light off once. It stays off after restarts too, until an automation turns it on. State of your home does that whenever something it watches changes or automations reload, so turn that automation off as well.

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

## Ask an AI assistant

An AI assistant like Claude or ChatGPT can write automations for this light. Paste this into the chat first, so it knows how the light works:

```text
I use the ZBT-2 Light integration for Home Assistant (https://github.com/getbananalabs/zbt2-light).
- It controls the light at the tip of a Home Assistant Connect ZBT-2 with ZHA. My entity is light.zbt_2_light.
- Use light.turn_on with rgb_color, brightness or brightness_pct, effect, transition and flash (short or long). There is no color temperature.
- A flash returns to the previous state by itself. A transition works only into a steady color or off.
- Effects: "off" (steady, write it in quotes in YAML), breathe, pulse, blink. An effect stays until another one is chosen.
- The light changes at most twice a second. Do not send colors faster than that.
- The light cannot report what it shows. After a restart, resend the color when the light leaves the state unavailable.
- Night mode is set in the integration options. Automations do not need to change for it.
- Three blueprints exist: State of your home, Voice assistant and Price of electricity.
```

Replace the entity if you renamed it. To work on the code itself, agents find their instructions in [AGENTS.md](AGENTS.md).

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
| **The light pulses blue** | The Zigbee network accepts new devices, for up to about 4 minutes after **Add device**. The color returns by itself. You can turn this off in the settings |

To report a problem, open the integration in **Settings > Devices & services**, choose **Download diagnostics** from the menu and attach the file to an issue. It does not contain the serial number of your adapter or the name of your light. Home Assistant adds its own version, your time zone, details of your system and the list of your custom integrations, so look through it before you attach it.

## Keeping it working

The integration uses parts of ZHA and bellows that can change with any Home Assistant release. Every day, the tests run against the newest release and the beta, which comes out a week before each release. When they fail, an issue opens here automatically, so a fix can be ready by release day. GitHub pauses scheduled tests in a repository without activity for 60 days, so I check the workflow whenever I release. Each fix comes out as a new release in HACS, and Dependabot keeps the tools of the workflows up to date.

## Known limitations

- The adapter cannot say what it shows. Home Assistant remembers the last color it sent.
- Effects and transitions change in steps of half a second at the fastest. Smoother changes would need more commands, and the adapter shares its connection with your Zigbee network.
- The blue pulse appears when the adapter itself accepts new devices, as when you select **Add device** in ZHA. When you add a device through one particular router, the adapter does not know about it.
- With State of your home and Voice assistant together, a change in your home during a conversation shows its color right away and replaces the color of the voice assistant. Afterwards, run puts the right color back when the conversation ends.
- A command sent while the light is unavailable is lost, as with any other light. The example above shows how to catch up.
- The light keeps its last color while Home Assistant is stopped.

## Remove

1. Go to **Settings > Devices & services** and open **ZBT-2 Light (unofficial)**.
2. Choose **Delete** from the menu.
3. Remove the download in HACS, or delete the folder `custom_components/zbt2_light`, and restart Home Assistant.

The restart also gives the light back to the firmware of the adapter.

## Security and privacy

A custom integration runs inside Home Assistant with the same access as Home Assistant itself. Home Assistant neither reviews nor isolates it. This is what ZBT-2 Light does with that access, and how you can check it.

| | What it does |
|---|---|
| Network | Nothing. It opens no connections. It has no requirements, so Home Assistant installs no packages for it. |
| Adapter | It sends one command, "show this color", through the connection that ZHA already has. It sends nothing else, so it does not update firmware or change Zigbee settings. It listens to the messages of the adapter only for the status that the network opened or closed for new devices, and ignores all others. |
| Zigbee | One command at a time and at most two per second. A steady light sends nothing until something changes, unless it flashes, fades or shows that new devices can join. |
| Your system | It reads and writes no files and starts no programs. Home Assistant stores its settings and the last color. |
| Diagnostics | The bellows version, the state of the light and the last problem, without the serial number and without the name you gave the light. Home Assistant adds its own version, your time zone, details of your system and the list of your custom integrations, as in every diagnostics file. |

**Releases.** HACS installs the source code of the release you choose. There is no build step and no compiled code. Every change to `main` is checked by hassfest, the HACS validation, Ruff with its security rules, strict mypy and the tests. The workflows have read-only access to the code and use actions pinned to exact commits. The HACS validation and hassfest run in containers that their authors update.

**Check it yourself.** [`adapter.py`](custom_components/zbt2_light/adapter.py) is the only file that uses ZHA and bellows. Its `show` function is the only place that sends anything to the adapter, and `watch_joining` the only place that listens. This search for network, file and process access prints nothing:

```bash
grep -rnE "socket|aiohttp|httpx|requests|urllib|subprocess|eval\(|exec\(|open\(" --include='*.py' custom_components/zbt2_light
```

To compare your installation with a release, use the version you installed and the path of your configuration folder. No output means the files match:

```bash
git clone --depth 1 --branch v0.3.1 https://github.com/getbananalabs/zbt2-light
diff -r -x __pycache__ zbt2-light/custom_components/zbt2_light /config/custom_components/zbt2_light
```

To report a vulnerability, please follow [SECURITY.md](SECURITY.md) instead of opening a public issue.

## Contribute

Bug reports, ideas and pull requests are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) explains how to report a problem, run the tests and work with an AI agent.

## Thanks

[ha-zbt2-led](https://github.com/rubicon/ha-zbt2-led) by rubicon was the first integration for this light and showed that it can be done. The look and the timing of blink, pulse and breathe follow it. The code of ZBT-2 Light is separate. I wrote it so that the whole solution is in one place that I maintain and test against every release of Home Assistant, and so that it depends only on ZHA and bellows, which Home Assistant already includes.

Thanks also to the authors of [bellows](https://github.com/zigpy/bellows) for the command that controls the light.

## License

ZBT-2 Light is released under the [Apache License 2.0](LICENSE).

**Trademarks:** Home Assistant and Home Assistant Connect ZBT-2 are trademarks of their owners. They are used here only to say which product the software works with.

<p align="center"><sub>© 2026 🍌 <a href="https://bananalabs.twogether.one">Banana Labs</a>.</sub></p>
