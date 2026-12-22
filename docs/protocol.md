# How the light is controlled

This page is for people who want to change the integration or use the light elsewhere.

## The command

The Zigbee firmware of ZBT-2 speaks EZSP, the serial protocol of Silicon Labs. Nabu Casa extends it with its own commands called XNCP, which travel inside the EZSP command `customFrame`.

| Part | Value |
|---|---|
| Request | ID `0x0F00`, a status byte `00`, then red, green and blue. The color 1, 2, 3 is `00 0F 00 01 02 03` |
| Response | ID `0x8F00` and a status byte, `00` means accepted. The whole response is `00 8F 00` |
| Byte order | Little-endian |
| Support | Bit 31 of the firmware features, `LED_CONTROL` in bellows |

There is no command that reads the current color, and none for effects or brightness. The integration scales the color itself and sends the frames of an effect one after another.

bellows, the library that ZHA uses, has this command as `SetLedStateReq` since version 1.3.0. Home Assistant ships that version since 2026.12.

## The way to the adapter

Only one program can hold the serial port, and that is ZHA. The integration therefore uses its open connection:

```text
get_zha_gateway(hass).application_controller._ezsp.send_xncp_frame(...)
```

To see when the network opens for new devices, it registers a callback with `add_callback` and removes it with `remove_callback` when the entity goes away or ZHA opens a new connection. It reacts only to `stackStatusHandler` and its first argument.

`_ezsp` and `_xncp_features` are private, and the arguments of the callbacks can change with bellows. All access to them is in [`adapter.py`](../custom_components/zbt2_light/adapter.py), so a change in Home Assistant needs a fix in one place. Until then the light becomes unavailable and Home Assistant shows a repair issue. ZHA does not notice anything.

ZHA can also run ZBT-2 with the radio type Ziggurat. It does not use EZSP, so the light cannot be controlled there.

## Load on the serial line

The light shares the line with Zigbee. These rules keep its part small:

- Colors go out at most every 0.5 seconds.
- One task sends all of them and waits for each answer, so there is never more than one command on the way.
- Changes that come faster are merged and only the last one is sent.
- A color that the adapter already shows is not sent again.
- A command that gets no answer is given up after 15 seconds, and after any error the integration waits 30 seconds.

bellows sends one command at a time and orders the waiting ones by priority. `customFrame` has the normal priority, so a color can go ahead of Zigbee messages that are already waiting. That costs them one short exchange over USB, at most twice a second.

## Effects

| Effect | Levels, 0.5 seconds each at normal speed |
|---|---|
| `off` | 100% |
| `blink` | 100%, 0% |
| `pulse` | A wave of 6 levels from 100% to 20% |
| `breathe` | A wave of 12 levels from 100% to 0% |

The setting **Effect speed** makes each level last 1 or 1.5 seconds instead. The night mode lowers the brightness of every level before it is sent.

## Flash, transitions and new devices

These are shown on top of the state of the light, which does not change.

- **Flash.** `short` is 2 blinks and `long` is 10 blinks, one per second. Then the light continues where its state is.
- **Transition.** A change into a steady color or off is split into steps of 0.5 seconds between the color shown last and the new one. A change into an effect starts at once.
- **New devices.** When the adapter opens the network, it reports `stackStatusHandler` with `EmberStatus.NETWORK_OPENED` (0x9C) before EZSP 14 or `sl_Status.ZIGBEE_NETWORK_OPENED` (0x0C18) from EZSP 14, and the matching `CLOSED` status when it closes it. The integration pulses blue in between, with the effect speed of the settings and at most for 260 seconds. ZHA opens the network for 254 seconds at most. When a device joins through one particular router, the adapter itself stays closed and nothing is shown.

The night mode lowers the brightness of all of them, also of a fade that is running when the night starts. The newest command stops a flash or a fade. A flash or a pulse on a light that has never been used ends dark, and its state stays `unknown`.

## Restarts

ZHA resets the adapter whenever it opens the connection. The integration follows the state of the ZHA entry and sends the color again over every new connection.

A new light has the state `unknown` and sends nothing. The adapter shows what its firmware wants until somebody uses the light for the first time.
