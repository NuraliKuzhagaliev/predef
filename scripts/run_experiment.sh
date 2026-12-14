#!/usr/bin/env sh
# POSIX equivalent of run_experiment.ps1 (not used by the Docker image; untested).
set -eu
cd "$(dirname "$0")/.."
python -m nids experiment "$@"
