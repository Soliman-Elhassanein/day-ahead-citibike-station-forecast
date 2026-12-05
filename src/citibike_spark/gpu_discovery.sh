#!/usr/bin/env bash
# Spark resource discovery script: report the local NVIDIA GPU indices.
set -euo pipefail
ids=$(nvidia-smi --query-gpu=index --format=csv,noheader | paste -sd, | sed 's/[^,0-9]//g; s/,/","/g')
echo "{\"name\": \"gpu\", \"addresses\": [\"${ids}\"]}"
