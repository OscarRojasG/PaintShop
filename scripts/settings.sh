#!/usr/bin/env bash
# Loads the paths of settings.env and settings.local.env (repository root); environment variables take precedence.
# Defines ROOT (repository), DATA_DIR, INSTANCES_DIR, EXPERIMENTS_DIR and LOGS_DIR as absolute paths. Sourced by the
# experiment scripts.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
_settings_load() {
    local file=$1 key value
    [[ -f "$file" ]] || return 0
    while IFS='=' read -r key value; do
        key="${key%%#*}"; key="${key// /}"
        [[ -z "$key" ]] && continue
        value="${value%%#*}"; value="${value%"${value##*[![:space:]]}"}"
        [[ -n "${!key+set}" && -n "${_settings_env[$key]:-}" ]] && continue  # set in the environment
        printf -v "$key" '%s' "$value"
    done < "$file"
}
declare -A _settings_env
for _k in DATA_DIR INSTANCES_DIR EXPERIMENTS_DIR LOGS_DIR; do [[ -n "${!_k+set}" ]] && _settings_env[$_k]=1; done
_settings_load "$ROOT/settings.env"
_settings_load "$ROOT/settings.local.env"
_abs() { if [[ "$2" = /* ]]; then realpath -m "$2"; else realpath -m "$1/$2"; fi; }
DATA_DIR="$(_abs "$ROOT" "$DATA_DIR")"
INSTANCES_DIR="$(_abs "$DATA_DIR" "$INSTANCES_DIR")"
EXPERIMENTS_DIR="$(_abs "$DATA_DIR" "$EXPERIMENTS_DIR")"
LOGS_DIR="$(_abs "$DATA_DIR" "$LOGS_DIR")"
export DATA_DIR INSTANCES_DIR EXPERIMENTS_DIR LOGS_DIR
