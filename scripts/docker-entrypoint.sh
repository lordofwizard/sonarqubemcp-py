#!/bin/sh
set -e

# SonarQube MCP Server (Python port) — container entrypoint.
# Mirrors the upstream Java entrypoint: installs custom CA certs if any were
# mounted, then exec's the server so signals reach it directly.

/usr/local/bin/install-certificates

# exec so python becomes PID 1 (or child of tini) and receives SIGTERM directly.
exec python -m sonarqube_mcp
