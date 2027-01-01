#!/usr/bin/env bash
# 従来の呼び出し元からも同じ手順で同期する。
set -euo pipefail

exec python3 -I "$(dirname "$0")/skills_sync.py" "$@"
