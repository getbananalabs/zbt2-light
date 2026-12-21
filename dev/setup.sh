#!/bin/sh
# Create .venv with Home Assistant and everything the tests need.
#
# The released test package pins an older Home Assistant than the one this
# integration requires, so the newer one is installed over it. Once a matching
# version is released, a plain requirements file will do.
set -eu
cd "$(dirname "$0")/.."

# Use "latest" for the newest release or "beta" for the newest beta.
HOME_ASSISTANT=${HOME_ASSISTANT:-2026.12.3}

"${PYTHON:-python3.14}" -m venv .venv
.venv/bin/pip install --quiet uv
install() { .venv/bin/uv pip install --quiet --python .venv/bin/python "$@"; }

install pytest-homeassistant-custom-component==0.13.375 pytest-cov ruff==0.17.8 mypy==2.5.0
if [ "$HOME_ASSISTANT" = latest ]; then
    install --no-deps --upgrade homeassistant
elif [ "$HOME_ASSISTANT" = beta ]; then
    install --no-deps --upgrade --prerelease allow homeassistant
else
    install --no-deps "homeassistant==$HOME_ASSISTANT"
fi
.venv/bin/python dev/requirements.py > .venv/requirements.txt
constraints=$(.venv/bin/python -c 'from importlib.util import find_spec as f; print(f("homeassistant").submodule_search_locations[0] + "/package_constraints.txt")')
install --requirement .venv/requirements.txt --constraint "$constraints"
