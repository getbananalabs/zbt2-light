# Changelog

## 0.3.3

A smaller download. The integration works and looks the same.

- The icons are compressed without loss, so the integration takes 117 kB instead of 200 kB
- Less duplicate code

## 0.3.2

Replaces 0.3.1. The integration works the same.

- The tests pass with the beta of Home Assistant 2027.1

## 0.3.1

- State of your home no longer says that all is well when an urgent entity is unavailable or unknown. The light then pulses orange. To get the change, open **Settings > Automations & scenes > Blueprints** and choose **Re-import blueprint** from the menu of the blueprint
- The YAML example of the state of the home in the README does the same
- The README says what not to rely on the light for, and what it can tell people outside
- The README says that the look and timing of the effects follow ha-zbt2-led
- A diagnostics file no longer contains the name of the light. The README says what Home Assistant adds to the file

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
