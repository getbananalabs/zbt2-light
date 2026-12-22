# Notes for coding agents

This file is for AI coding agents (Claude Code, Codex, Copilot and others) that work on this repository. People are welcome to read it too. To help a user set up the light in their own home, see [Ask an AI assistant](README.md#ask-an-ai-assistant) in the README instead.

## What this is

A Home Assistant custom integration, domain `zbt2_light`, that controls the color light at the tip of a Home Assistant Connect ZBT-2 adapter running Zigbee with ZHA. It talks to the adapter through the bellows connection that ZHA already holds. The protocol and the internal parts of ZHA and bellows it relies on are described in [docs/protocol.md](docs/protocol.md). Read it before you change `adapter.py`.

| File | Role |
| --- | --- |
| `custom_components/zbt2_light/adapter.py` | Finds the ZBT-2 behind ZHA, sends one color command and watches the network open for new devices |
| `custom_components/zbt2_light/effects.py` | Effects, flashes and fades as lists of colors, `FRAME` seconds apart |
| `custom_components/zbt2_light/light.py` | The light entity, flash, transition, the pulse for new devices, night mode, restore after restart, repair issues |
| `custom_components/zbt2_light/config_flow.py` | Setup and the options (effect speed, pulse for new devices, night mode) |
| `custom_components/zbt2_light/translations/` | `en.json` is the source, `cs.json` is the Czech translation |
| `blueprints/automation/zbt2_light/` | The State of your home, Voice assistant and Price of electricity blueprints, tested in `tests/test_blueprints.py` |
| `tests/` | pytest with `pytest-homeassistant-custom-component` and the real bellows |

## Set up and check

```bash
dev/setup.sh                  # .venv with Home Assistant, bellows and the tools
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/mypy
.venv/bin/python -m pytest --cov
```

`HOME_ASSISTANT=latest dev/setup.sh` or `HOME_ASSISTANT=beta dev/setup.sh` tests against the newest release or beta. CI runs the same commands (`.github/workflows/validate.yaml`) and, every day, against the latest release and the beta (`latest.yaml`).

No adapter is needed. The tests simulate the answers of the adapter. `.venv/bin/python dev/run_demo.py CONFIG_DIR` starts a real Home Assistant with a simulated ZBT-2.

## Rules

- **Every change passes ruff, mypy (strict) and the tests.** A change in behavior comes with a test.
- **Respect the serial line.** The light shares it with the Zigbee network. Never send more than one command per `FRAME` (0.5 s). Never open a connection of your own: without ZHA the light is unavailable.
- **Only ZHA and bellows.** Add no dependency outside what Home Assistant already ships.
- **No network access, no data collection.** The integration talks only to the local adapter. Keep it that way, see [SECURITY.md](SECURITY.md).
- **Strings live in translations.** Every new text goes into `en.json` and `cs.json`, and `tests/test_translations.py` checks that both have the same keys.
- **Language.** Code, comments, commit messages and documentation are in American English. Write plainly, without marketing words. Use a short dash (–), never an em dash.
- **Changelog and version.** A change that users notice adds a line to `CHANGELOG.md`. A release raises `version` in `manifest.json`.
- **Commits** have a short imperative subject. Do not add `Co-Authored-By` or other agent trailers.
- **Do not push, tag or release** unless the maintainer asks for it. Releases are immutable once published.

## Security

Report a vulnerability privately as described in [SECURITY.md](SECURITY.md), never in a public issue or pull request.
