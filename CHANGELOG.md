# Changelog

## 0.3.0

- Flash: `flash: short` or `long` blinks the light and returns to its state, for notifications
- Transitions: a steady color fades into the next one
- The light pulses blue while the Zigbee network accepts new devices, up to about 4 minutes after Add device. You can turn this off in the settings
- Blueprint that shows the price of electricity

## 0.2.0

- Night mode: the light is never brighter than a level you choose between two times
- Effect speed: normal, slower or slowest
- Blueprint that shows the state of your home
- Blueprint that shows what a voice assistant does
- Daily tests against the newest Home Assistant release and beta
- The attribute `night_mode` says whether the night mode dims the light
- A security policy in SECURITY.md

## 0.1.0

First version.

- The Home Assistant Connect ZBT-2 light as an entity with color and brightness
- Effects: steady, blink, pulse and breathe
- The color returns after a restart of Home Assistant or ZHA
- Repair issues that explain why the light cannot be controlled
- English and Czech
