#!/usr/bin/env bash
set -euo pipefail

# ---- Settings (change version here) ----
PYVER="${PYVER:-3.11.9}"         # Python we want
VENV_PATH="${VENV_PATH:-.venv}"  # where to create venv (relative to CWD)

# ---- Detect Ubuntu release for deps (bionic=18.04) ----
if command -v lsb_release >/dev/null 2>&1; then
  DISTRO="$(lsb_release -cs || true)"
else
  DISTRO=""
fi

# ---- Build deps (works on bionic too) ----
if command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update -y
  sudo apt-get install -y build-essential make \
    libssl-dev zlib1g-dev libbz2-dev libreadline-dev libsqlite3-dev \
    wget curl llvm libncursesw5-dev xz-utils tk-dev libxml2-dev \
    libxmlsec1-dev libffi-dev liblzma-dev
fi

# ---- Ensure pyenv is installed (but don't fail if it already is) ----
export PYENV_ROOT="${HOME}/.pyenv"
if [[ ! -d "$PYENV_ROOT" ]]; then
  curl https://pyenv.run | bash
fi
# shell integration (idempotent)
if ! grep -q 'PYENV_ROOT' "${HOME}/.bashrc"; then
  {
    echo 'export PYENV_ROOT="$HOME/.pyenv"'
    echo 'export PATH="$PYENV_ROOT/bin:$PATH"'
    echo 'eval "$(pyenv init -)"'
  } >> "${HOME}/.bashrc"
fi
export PATH="$PYENV_ROOT/bin:$PATH"
eval "$(pyenv init -)"

# ---- Install target Python if missing ----
if ! pyenv versions --bare | grep -Fxq "$PYVER"; then
  pyenv install "$PYVER"
fi
PYBIN="$PYENV_ROOT/versions/$PYVER/bin/python"
"$PYBIN" --version

# ---- Create/refresh venv for this project ----
if [[ -d "$VENV_PATH" ]]; then
  echo "Reusing existing venv at $VENV_PATH"
else
  "$PYBIN" -m venv "$VENV_PATH"
fi
source "$VENV_PATH/bin/activate"
python -V
pip install -U pip
echo "✅ venv ready at $VENV_PATH using $(python -V)"
