#!/bin/sh
set -eu
envsubst '$API_PUBLIC_URL $KEYCLOAK_PUBLIC_URL' < /opt/config.template.js > /usr/share/nginx/html/config.js

