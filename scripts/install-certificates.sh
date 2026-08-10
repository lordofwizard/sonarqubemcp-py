#!/bin/sh

# Certificate installation script for SonarQube MCP Server (Python port).
# Any *.crt files mounted under /usr/local/share/ca-certificates/ are installed
# into the system CA bundle so outbound HTTPS calls trust them.

CERT_DIR="/usr/local/share/ca-certificates/"

if [ -d "$CERT_DIR" ] && [ -n "$(ls -A "$CERT_DIR" 2>/dev/null)" ]; then
    echo "Installing custom certificates from $CERT_DIR..." >&2
    sudo /usr/sbin/update-ca-certificates >&2
    echo "Custom certificates installed successfully" >&2
fi
