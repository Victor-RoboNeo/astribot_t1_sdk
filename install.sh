#!/usr/bin/env bash
# Astribot SDK installer
#
# Downloads the matching wheels from this repository's GitHub Releases
# and installs them into the active Python environment. Whatever
# `python3` resolves to in the shell that runs this script is what gets
# the wheels -- system Python, conda env, an already-activated venv,
# whatever. Environment management is the user's responsibility.
#
# Re-runs are idempotent: --upgrade reinstalls even at the same version.
#
# Usage:
#   ./install.sh                    install latest into the active python
#   ./install.sh --python python3.10  use a specific python interpreter
#   ./install.sh --version v0.5.0   install a specific release
#   ./install.sh --offline          use ./.cache_wheels/ instead of GitHub
#   ./install.sh --download-only    populate ./.cache_wheels/ and exit
#   ./install.sh --arch aarch64     force architecture (default: auto)
#   ./install.sh --upgrade          reinstall even if same version
#   ./install.sh --auto-yes         skip interactive prompts (sudo still asks)
#   ./install.sh --help             show this message

set -euo pipefail

# Refuse to run as root: sudo wraps the whole script with root, which makes
# venv / gh auth / cached wheels all owned by root and unusable for the
# regular user later. Individual `sudo` calls (only for installing gh)
# prompt for the password as needed.
if [ "$(id -u)" -eq 0 ]; then
    echo "[install] do not run install.sh as root / under sudo." >&2
    echo "[install] run it as your regular user; sudo will be requested only" >&2
    echo "[install] for the gh CLI install step." >&2
    exit 1
fi

# ---------------------------------------------------------------------------
# Defaults
# ---------------------------------------------------------------------------
# NOTE: this is the public release repository the customer pulls wheels from.
RELEASE_REPO="${ASTRIBOT_RELEASE_REPO:-Astribot-Dev/astribot_sdk}"
CACHE_DIR="./.cache_wheels"

PYTHON_BIN="python3"
RELEASE_TAG=""          # empty -> latest
OFFLINE=0
DOWNLOAD_ONLY=0
ARCH=""
UPGRADE=0
AUTO_YES=0
# gh 2.0 (2021-08) added 'gh api' + 'gh auth token' which are the only
# gh sub-commands install.sh needs. The Ubuntu 22.04 default (2.4) is
# fine. Bump this only if a future install.sh feature requires newer gh.
GH_MIN_VERSION="2.0"

# ---------------------------------------------------------------------------
# Parse args
# ---------------------------------------------------------------------------
while [ "$#" -gt 0 ]; do
    case "$1" in
        --python) PYTHON_BIN="$2"; shift 2 ;;
        --version) RELEASE_TAG="$2"; shift 2 ;;
        --offline) OFFLINE=1; shift ;;
        --download-only) DOWNLOAD_ONLY=1; shift ;;
        --arch) ARCH="$2"; shift 2 ;;
        --upgrade) UPGRADE=1; shift ;;
        --auto-yes|-y) AUTO_YES=1; shift ;;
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
# Helper: ensure gh CLI exists and is recent enough (>= GH_MIN_VERSION)
# ---------------------------------------------------------------------------
gh_version_ok() {
    # Returns 0 when gh is installed and >= ${GH_MIN_VERSION}.
    command -v gh >/dev/null 2>&1 || return 1
    local v major minor min_major min_minor
    v="$(gh --version 2>/dev/null | head -1 | sed -E 's/[^0-9]*([0-9]+\.[0-9]+).*/\1/')"
    [ -n "${v}" ] || return 1
    major="${v%.*}"; minor="${v#*.}"
    min_major="${GH_MIN_VERSION%.*}"; min_minor="${GH_MIN_VERSION#*.}"
    if [ "${major}" -gt "${min_major}" ]; then return 0; fi
    if [ "${major}" -eq "${min_major}" ] && [ "${minor}" -ge "${min_minor}" ]; then return 0; fi
    return 1
}

prompt_yes() {
    # prompt_yes "question?" -- returns 0 when user agrees (or AUTO_YES=1)
    local ans
    if [ "${AUTO_YES}" -eq 1 ]; then
        echo "[install] $1 [auto-yes]"
        return 0
    fi
    read -r -p "[install] $1 [y/N] " ans
    [[ "${ans}" =~ ^[Yy] ]]
}

ensure_gh() {
    # Ensure gh CLI is installed and >= GH_MIN_VERSION; install/upgrade
    # from the official GitHub apt repo when needed.
    if gh_version_ok; then
        return 0
    fi

    local current="(not installed)"
    if command -v gh >/dev/null 2>&1; then
        current="$(gh --version 2>/dev/null | head -1 | awk '{print $3}')"
        echo "[install] found gh ${current} but need >= ${GH_MIN_VERSION}"
    else
        echo "[install] gh CLI not found; need >= ${GH_MIN_VERSION}"
    fi

    cat <<EOF
[install] About to install / upgrade GitHub CLI from the official apt repo:
    1. add keyring at /etc/apt/keyrings/githubcli-archive-keyring.gpg
    2. add apt source at /etc/apt/sources.list.d/github-cli.list
    3. apt update + apt install -y gh
This requires sudo.
EOF
    if ! prompt_yes "Proceed with the gh upgrade?"; then
        echo "[install] aborted. To install gh manually:" >&2
        echo "    https://github.com/cli/cli/blob/trunk/docs/install_linux.md" >&2
        return 1
    fi

    sudo install -m 0755 -d /etc/apt/keyrings
    # cli.github.com occasionally drops TLS handshakes
    # (curl: (35) unexpected eof). Retry a few times, then fall back to
    # keyserver.ubuntu.com which mirrors the same GPG key.
    gh_key=/etc/apt/keyrings/githubcli-archive-keyring.gpg
    ok=0
    for i in 1 2 3; do
        if sudo bash -c "curl -fsSL --tls-max 1.2 --retry 3 --retry-delay 2 --connect-timeout 15 \
            https://cli.github.com/packages/githubcli-archive-keyring.gpg \
            | dd of=${gh_key} 2>/dev/null" \
            && sudo test -s "${gh_key}"; then
            ok=1; break
        fi
        echo "[install] gh GPG key fetch attempt ${i} failed, retrying..." >&2
        sleep 3
    done
    if [ "${ok}" -ne 1 ]; then
        echo "[install] cli.github.com unreachable; falling back to keyserver.ubuntu.com" >&2
        sudo gpg --no-default-keyring --keyring "${gh_key}" \
            --keyserver hkps://keyserver.ubuntu.com \
            --recv-keys 23F3D4EA75716059E605F3CFFB7E47AC1F4DCE0E
    fi
    if ! sudo test -s "${gh_key}"; then
        echo "[install] FATAL: failed to obtain gh CLI GPG key" >&2
        return 1
    fi
    sudo chmod go+r /etc/apt/keyrings/githubcli-archive-keyring.gpg
    sudo bash -c 'echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" > /etc/apt/sources.list.d/github-cli.list'
    sudo apt-get update -qq
    sudo apt-get install -y -qq --only-upgrade gh 2>/dev/null || sudo apt-get install -y -qq gh

    if ! gh_version_ok; then
        echo "[install] gh upgrade failed; current version still:" >&2
        gh --version 2>&1 | head -1 >&2
        return 1
    fi
    echo "[install] gh upgraded: $(gh --version | head -1)"
}

# ---------------------------------------------------------------------------
# Prerequisite check (fail fast with a single clear message)
# ---------------------------------------------------------------------------
missing=()
if ! command -v "${PYTHON_BIN}" >/dev/null 2>&1; then
    missing+=("${PYTHON_BIN}")
fi
if [ "${OFFLINE}" -eq 0 ]; then
    command -v curl >/dev/null 2>&1 || missing+=("curl")
fi

if [ "${#missing[@]}" -gt 0 ]; then
    echo "[install] missing prerequisites: ${missing[*]}" >&2
    echo "[install] install them with:" >&2
    echo "    sudo apt update && sudo apt install -y ${missing[*]}" >&2
    exit 6
fi

if [ "${OFFLINE}" -eq 0 ]; then
    if ! ensure_gh; then
        exit 6
    fi
    if ! gh auth status >/dev/null 2>&1; then
        echo "[install] gh is installed but not authenticated. Run:" >&2
        echo "    gh auth login        # choose HTTPS + Login with web browser" >&2
        echo "    gh auth setup-git    # let gh handle git's HTTPS credentials" >&2
        exit 6
    fi
fi

# ---------------------------------------------------------------------------
# Detect Python version
# ---------------------------------------------------------------------------
PY_TAG="$(${PYTHON_BIN} -c 'import sys; print(f"cp{sys.version_info.major}{sys.version_info.minor}")')"
echo "[install] target: ${PY_TAG} on linux_${ARCH}"

# ---------------------------------------------------------------------------
# Resolve release tag (latest if not given)
# ---------------------------------------------------------------------------
if [ "${OFFLINE}" -eq 0 ] && [ -z "${RELEASE_TAG}" ]; then
    if ! command -v gh >/dev/null 2>&1; then
        echo "[install] GitHub CLI ('gh') is required to access the release repository." >&2
        echo "[install] Install with:" >&2
        echo "    sudo apt update && sudo apt install -y gh" >&2
        echo "[install] Then authenticate once:" >&2
        echo "    gh auth login    # choose HTTPS + Login with web browser" >&2
        echo "    gh auth setup-git" >&2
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
        echo "[install] GitHub CLI ('gh') is required to download wheels." >&2
        echo "[install] sudo apt install -y gh && gh auth login" >&2
        exit 6
    fi
    echo "[install] downloading wheels from ${RELEASE_REPO} ${RELEASE_TAG}..."
    # Clear stale wheels first so a re-run starts clean. Done explicitly
    # rather than via 'gh release download --clobber' since that flag
    # only exists in gh >= 2.20.
    rm -f "${CACHE_DIR}"/*.whl

    # gh release download has no progress bar even on the latest version
    # (cli/cli #1669 still open). For a 60-200MB wheel the silent wait
    # looks like the script is stuck. Resolve assets via gh api, then
    # fetch each one with curl which shows a real progress bar.
    if ! command -v curl >/dev/null 2>&1; then
        echo "[install] curl is required for download. Install with:" >&2
        echo "    sudo apt install -y curl" >&2
        exit 6
    fi

    plat_pat="astribot_*-${PY_TAG}-${PY_TAG}-linux_${ARCH}.whl"
    pure_pat="astribot_*-py3-none-any.whl"
    # Convert the two shell glob patterns to anchored bash-regex.
    plat_regex="^$(echo "${plat_pat}" | sed 's/\./\\./g; s/\*/.*/g')\$"
    pure_regex="^$(echo "${pure_pat}" | sed 's/\./\\./g; s/\*/.*/g')\$"

    # gh api ships its own jq engine via --jq, so we don't need system jq.
    # Output is one TAB-separated 'name<TAB>url' line per asset.
    token="$(gh auth token)"
    # Each wheel is 50-200 MB and the download crosses the public internet
    # to objects.githubusercontent.com (S3). Some networks (corporate proxy,
    # cross-Pacific links) will drop the TLS handshake mid-transfer
    # (curl error 35 "unexpected eof"). Retry the whole download a few
    # times before giving up.
    download_one() {
        local _name="$1" _url="$2" _attempt
        for _attempt in 1 2 3; do
            if curl -fL --progress-bar \
                --tls-max 1.2 \
                --retry 5 --retry-delay 3 --retry-all-errors \
                --connect-timeout 15 \
                -H "Authorization: token ${token}" \
                -H "Accept: application/octet-stream" \
                -o "${CACHE_DIR}/${_name}" \
                "${_url}"; then
                return 0
            fi
            echo "[install] download ${_name} attempt ${_attempt} failed; retrying..." >&2
            sleep 5
        done
        return 1
    }

    while IFS=$'\t' read -r name url; do
        [ -z "${name}" ] && continue
        if [[ "${name}" =~ ${plat_regex} ]] || [[ "${name}" =~ ${pure_regex} ]]; then
            echo "[install] downloading ${name}"
            download_one "${name}" "${url}" || {
                echo "[install] failed to download ${name} after retries" >&2
                echo "[install] hints:" >&2
                echo "  - check network reachability to objects.githubusercontent.com" >&2
                echo "  - try './install.sh' again (transient TLS drops are common cross-Pacific)" >&2
                echo "  - or pre-download wheels and run with --offline" >&2
                exit 7
            }
        fi
    done < <(gh api "repos/${RELEASE_REPO}/releases/tags/${RELEASE_TAG}" \
        --jq '.assets[] | [.name, .url] | @tsv')

    echo "[install] downloaded:"
    ls -lh "${CACHE_DIR}"/*.whl 2>/dev/null | awk '{print "  ", $9, "("$5")"}'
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
    # Use compgen -G to test each glob independently; a missing glob
    # returns false without printing literal patterns like 'ls' does.
    if ! compgen -G "${CACHE_DIR}/${pkg}-*-${PY_TAG}-${PY_TAG}-linux_${ARCH}.whl" >/dev/null && \
       ! compgen -G "${CACHE_DIR}/${pkg}-*-py3-none-any.whl" >/dev/null; then
        echo "[install] missing ${pkg} wheel for ${PY_TAG} linux_${ARCH} in ${CACHE_DIR}" >&2
        echo "[install] run again without --offline, or download manually." >&2
        exit 7
    fi
done

# ---------------------------------------------------------------------------
# Install into the active Python environment
# ---------------------------------------------------------------------------
# pip uses both the local cache (for astribot_* wheels) and the default
# index (for transitive dependencies like numpy that we don't bundle).
PIP_FLAGS=("install" "--find-links" "${CACHE_DIR}")
# Always force-reinstall the three astribot_* packages so a re-run picks
# up the freshly downloaded wheel even if site-packages already has a
# stale copy. We restrict --force-reinstall to top-level packages by
# pairing it with --no-deps on a separate pass after deps are resolved.
FORCE_FLAGS=("install" "--find-links" "${CACHE_DIR}" "--force-reinstall" "--no-deps")

echo "[install] installing wheels with ${PYTHON_BIN} ($(${PYTHON_BIN} -c 'import sys;print(sys.prefix)'))"
"${PYTHON_BIN}" -m pip --quiet install --upgrade pip

# Pass 1: install the sdk and let pip resolve transitive deps (numpy etc.)
# from the public index. The astribot_* wheels in CACHE_DIR are preferred
# because of --find-links. Order matters: deps -> link -> sdk.
"${PYTHON_BIN}" -m pip "${PIP_FLAGS[@]}" "astribot_deps"
"${PYTHON_BIN}" -m pip "${PIP_FLAGS[@]}" "astribot_link"
"${PYTHON_BIN}" -m pip "${PIP_FLAGS[@]}" "astribot_sdk"

# Pass 2: force-reinstall the three astribot_* packages so a re-run
# always overwrites a stale site-packages copy with the freshly downloaded
# wheel. --no-deps keeps numpy / msgpack / etc. untouched (they are
# already correct from pass 1, no need to re-resolve).
"${PYTHON_BIN}" -m pip "${FORCE_FLAGS[@]}" "astribot_deps"
"${PYTHON_BIN}" -m pip "${FORCE_FLAGS[@]}" "astribot_link"
"${PYTHON_BIN}" -m pip "${FORCE_FLAGS[@]}" "astribot_sdk"

# ---------------------------------------------------------------------------
# Smoke test
# ---------------------------------------------------------------------------
echo "[install] running import smoke test..."
"${PYTHON_BIN}" -c "import astribot_sdk; print(f'[install] astribot-sdk {astribot_sdk.__version__} OK')"

echo
echo "[install] copy bundled examples with:"
echo "    astribot-examples copy ./my_examples"
