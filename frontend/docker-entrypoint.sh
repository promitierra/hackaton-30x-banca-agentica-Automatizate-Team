#!/bin/sh
set -eu

cat <<EOF > /usr/share/nginx/html/config.js
window.__APP_CONFIG__ = {
  MAPBOX_PUBLIC_TOKEN: "${MAPBOX_PUBLIC_TOKEN:-}"
};
EOF

exec nginx -g 'daemon off;'
