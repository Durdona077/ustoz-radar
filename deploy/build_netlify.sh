#!/usr/bin/env bash
# Builds ./dist for Netlify: static frontend + a proxy rule that forwards /api/* to the Python backend.
# Usage: bash deploy/build_netlify.sh https://your-backend.onrender.com
set -euo pipefail
BACKEND="${1:-${BACKEND_URL:-}}"
if [ -z "$BACKEND" ]; then echo "Usage: bash deploy/build_netlify.sh https://your-backend.onrender.com"; exit 1; fi
BACKEND="${BACKEND%/}"
cd "$(dirname "$0")/.."
rm -rf dist && mkdir -p dist/static
cp frontend/index.html dist/index.html
cp -r frontend/*.js frontend/*.css frontend/avatars dist/static/
# /api/* is proxied (status 200 = rewrite, so the browser stays on netlify.app and no CORS is needed)
cat > dist/_redirects <<EOT
/api/*  ${BACKEND}/api/:splat  200
EOT
echo "Built dist/ -> backend ${BACKEND}"
