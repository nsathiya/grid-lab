#!/usr/bin/env bash
# Ingest ERCOT data (place CSV/parquet in data/raw first)
set -e
cd "$(dirname "$0")/.."
gridlabs ingest --source ercot --start 2022-01-01 --end 2024-12-31 --nodes HB_NORTH,HB_HOUSTON
