#!/usr/bin/env bash
# Astribot SDK installer
#
# Downloads the matching wheels from this repository's GitHub Releases
# and installs them into a Python venv (or the active interpreter when
# --no-venv is given).
#
# Re-runs are idempotent: --upgrade reinstalls even at the same version.
#
# Usage:
#   ./scripts/install.sh                    install latest into ./venv
#   ./scripts/install.sh --no-venv          install into the active python
#   ./scripts/install.sh --python python3.10  use a specific python
#   ./scripts/install.sh --version v0.5.0   install a specific release
#   ./scripts/install.sh --offline          use ./.cache_wheels/ instead of GitHub
#   ./scripts/install.sh --download-only    populate ./.cache_wheels/ and exit
#   ./scripts/install.sh --arch aarch64     force architecture (default: auto)
#   ./scripts/install.sh --upgrade          reinstall even if same version
#   ./scripts/install.sh --help             show this message

set -euo pipefail

# ---------------------------------------------------------------------------
# Defaults
# ---------------------------------------------------------------------------
# NOTE: this default points at the test repository during pre-release.
# When the production repo (astribot_sdk_release) goes live, switch this
# default to it so customers don't need to set ASTRIBOT_RELEASE_REPO.
RELEASE_REPO="${ASTRIBOT_RELEASE_REPO:-Astribot-Dev/astribot_sdk_test}"
VENV_DIR="${ASTRIBOT_VENV:-./venv}"
CACHE_DIR="./.cache_wheels"

USE_VENV=1
PYTHON_BIN="python3"
RELEASE_TAG=""          # empty -> latest
OFFLINE=0
DOWNLOAD_ONLY=0
ARCH=""
UPGRADE=0

# ---------------------------------------------------------------------------
# Parse args
# ---------------------------------------------------------------------------
while [ "$#" -gt 0 ]; do
    case "$1" in
        --no-venv) USE_VENV=0; shift ;;
        --python) PYTHON_BIN="$2"; shift 2 ;;
        --version) RELEASE_TAG="$2"; shift 2 ;;
        --offline) OFFLINE=1; shift ;;
        --download-only) DOWNLOAD_ONLY=1; shift ;;
        --arch) ARCH="$2"; shift 2 ;;
        --upgrade) UPGRADE=1; shift ;;
        --help|-h) sed -n '2,22p' "$0"; exit 0 ;;
        *) echo "[install] unknown arg: $1" >&2; exit 2 ;;
    esac
done

# ---------------------------------------------------------------------------
# Detect host arch
# ---------------------------------------------------------------------------
if [ -z "${ARCH}" ]; then
    case "$(uname -m)" in
        x86_64) ARCH="x86_64" ;;
        aarch64|arm64) ARCH="aarch64" ;;
        *) echo "[install] unsupported arch: $(uname -m)" >&2; exit 3 ;;
    esac
fi

# ---------------------------------------------------------------------------
# Detect Python version
# ---------------------------------------------------------------------------
if ! command -v "${PYTHON_BIN}" >/dev/null 2>&1; then
    echo "[install] python interpreter not found: ${PYTHON_BIN}" >&2
    exit 4
fi
PY_TAG="$(${PYTHON_BIN} -c 'import sys; print(f"cp{sys.version_info.major}{sys.version_info.minor}")')"
echo "[install] target: ${PY_TAG} on linux_${ARCH}"

# ---------------------------------------------------------------------------
# Resolve release tag (latest if not given)
# ---------------------------------------------------------------------------
if [ "${OFFLINE}" -eq 0 ] && [ -z "${RELEASE_TAG}" ]; then
    if ! command -v gh >/dev/null 2>&1; then
        echo "[install] 'gh' CLI is required to resolve release info from a private repo." >&2
        echo "[install] Install with: https://cli.github.com/  then run 'gh auth login'." >&2
        exit 6
    fi
    # gh prints to stderr on auth/repo errors; capture both so we can show
    # the user the real reason instead of silently falling back.
    if ! GH_RELEASE_OUT="$(gh release view --repo "${RELEASE_REPO}" --json tagName -q .tagName 2>&1)"; then
        echo "[install] failed to query latest release of ${RELEASE_REPO}:" >&2
        echo "${GH_RELEASE_OUT}" >&2
        echo "[install] hints:" >&2
        echo "  - 'gh auth status' to verify login" >&2
        echo "  - 'gh repo view ${RELEASE_REPO}' to verify access" >&2
        echo "  - 'gh release list --repo ${RELEASE_REPO}' to see if any release exists" >&2
        echo "[install] or pass --version vX.Y.Z explicitly to skip auto-detection." >&2
        exit 5
    fi
    RELEASE_TAG="${GH_RELEASE_OUT}"
fi
if [ "${OFFLINE}" -eq 0 ]; then
    if [ -z "${RELEASE_TAG}" ]; then
        echo "[install] could not resolve latest release tag; please pass --version vX.Y.Z" >&2
        exit 5
    fi
    echo "[install] release: ${RELEASE_TAG}"
fi

# ---------------------------------------------------------------------------
# Download wheels (skip if --offline)
# ---------------------------------------------------------------------------
mkdir -p "${CACHE_DIR}"
if [ "${OFFLINE}" -eq 0 ]; then
    if ! command -v gh >/dev/null 2>&1; then
        echo "[install] 'gh' CLI is required to download from a private repo." >&2
        echo "[install] Install with: https://cli.github.com/  then 'gh auth login'." >&2
        exit 6
    fi
    echo "[install] downloading wheels from ${RELEASE_REPO} ${RELEASE_TAG}..."
    # Two patterns: one matches platform wheels (astribot_sdk / astribot_deps),
    # one matches pure-Python wheels (astribot_link is py3-none-any).
    gh release download "${RELEASE_TAG}" \
        --repo "${RELEASE_REPO}" \
        --dir "${CACHE_DIR}" \
        --pattern "astribot_*-${PY_TAG}-${PY_TAG}-linux_${ARCH}.whl" \
        --pattern "astribot_*-py3-none-any.whl" \
        --clobber
fi

if [ "${DOWNLOAD_ONLY}" -eq 1 ]; then
    echo "[install] wheels cached at ${CACHE_DIR}, exiting (--download-only)"
    exit 0
fi

# ---------------------------------------------------------------------------
# Verify cache has all 3 wheels
# ---------------------------------------------------------------------------
need=("astribot_deps" "astribot_link" "astribot_sdk")
for pkg in "${need[@]}"; do
    # Accept either a platform wheel (cp310-cp310-linux_x86_64) or a
    # pure-Python wheel (py3-none-any). astribot_link is currently pure
    # Python while astribot_sdk / astribot_deps are platform wheels.
    if ! ls "${CACHE_DIR}/${pkg}-"*-${PY_TAG}-${PY_TAG}-linux_${ARCH}.whl \
            "${CACHE_DIR}/${pkg}-"*-py3-none-any.whl >/dev/null 2>&1; then
        echo "[install] missing ${pkg} wheel for ${PY_TAG} linux_${ARCH} in ${CACHE_DIR}" >&2
        echo "[install] run again without --offline, or download manually." >&2
        exit 7
    fi
done

# ---------------------------------------------------------------------------
# Pick install python (venv or host)
# ---------------------------------------------------------------------------
if [ "${USE_VENV}" -eq 1 ]; then
    if [ ! -d "${VENV_DIR}" ]; then
        echo "[install] creating venv at ${VENV_DIR}"
        "${PYTHON_BIN}" -m venv "${VENV_DIR}"
    fi
    INSTALL_PY="${VENV_DIR}/bin/python"
else
    INSTALL_PY="${PYTHON_BIN}"
fi

# ---------------------------------------------------------------------------
# Install
# ---------------------------------------------------------------------------
PIP_FLAGS=("install" "--no-index" "--find-links" "${CACHE_DIR}")
if [ "${UPGRADE}" -eq 1 ]; then
    PIP_FLAGS+=("--force-reinstall" "--no-deps")  # reinstall in deps order below
fi

echo "[install] installing wheels with ${INSTALL_PY}"
"${INSTALL_PY}" -m pip --quiet install --upgrade pip
# Order matters: deps -> link -> sdk
"${INSTALL_PY}" -m pip "${PIP_FLAGS[@]}" "astribot_deps"
"${INSTALL_PY}" -m pip "${PIP_FLAGS[@]}" "astribot_link"
"${INSTALL_PY}" -m pip "${PIP_FLAGS[@]}" "astribot_sdk"

# ---------------------------------------------------------------------------
# Smoke test
# ---------------------------------------------------------------------------
echo "[install] running import smoke test..."
"${INSTALL_PY}" -c "import astribot_sdk; print(f'[install] astribot-sdk {astribot_sdk.__version__} OK')"

echo
if [ "${USE_VENV}" -eq 1 ]; then
    echo "[install] activate the venv with:"
    echo "    source ${VENV_DIR}/bin/activate"
fi
echo "[install] copy bundled examples with:"
echo "    astribot-examples copy ./my_examples"
