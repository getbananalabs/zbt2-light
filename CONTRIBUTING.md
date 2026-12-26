# Contributing

Thank you for helping with ZBT-2 Light. Bug reports, ideas and pull requests are all welcome.

## Report a problem

Open an [issue](https://github.com/getbananalabs/zbt2-light/issues) and include:

- your version of Home Assistant and of ZBT-2 Light,
- the diagnostics file: open the integration in **Settings > Devices & services** and choose **Download diagnostics** from the menu. It does not contain the serial number of your adapter or the name of your light. Home Assistant adds its own version, your time zone, details of your system and the list of your custom integrations,
- what you expected and what happened.

A security problem goes through a private report instead, see [SECURITY.md](SECURITY.md).

## Change the code

```bash
dev/setup.sh
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/mypy
.venv/bin/python -m pytest --cov
```

The tests use the real bellows library with simulated answers, so you need no adapter. To try the integration in a real Home Assistant without hardware, run `.venv/bin/python dev/run_demo.py CONFIG_DIR`.

A pull request passes the same checks in CI. A change in behavior comes with a test, a new text goes into both `translations/en.json` and `translations/cs.json`, and a change that users notice adds a line to `CHANGELOG.md`.

## Work with an AI agent

If you use Claude Code, Codex, Copilot or another coding agent, it finds its instructions in [AGENTS.md](AGENTS.md): what each file does, the checks to run and the rules that keep the Zigbee network safe. You are responsible for the change you submit, whoever wrote it.

To have an AI assistant write automations for your own home, paste the text from [Ask an AI assistant](README.md#ask-an-ai-assistant) into the chat.
