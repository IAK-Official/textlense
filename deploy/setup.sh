#!/usr/bin/env bash
# Installs TextLens on an Ubuntu server, or updates it. It is safe to run again.
# Run from the textlens folder:  bash deploy/setup.sh
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -f .env ] && ! sudo test -f /opt/textlens/.env; then
    echo "The .env file is missing. Create it first (see deploy/README.md)."
    exit 1
fi

echo "== 1/6 Extra memory on disk (swap), needed to build the website on 2 GB"
if [ ! -f /swapfile ]; then
    sudo fallocate -l 2G /swapfile
    sudo chmod 600 /swapfile
    sudo mkswap /swapfile
    echo "/swapfile none swap sw 0 0" | sudo tee -a /etc/fstab > /dev/null
fi
sudo swapon /swapfile 2> /dev/null || true  # fails harmlessly if it is already on

echo "== 2/6 Programs: Python, Nginx, Node.js"
sudo apt-get update
sudo apt-get install -y python3-venv nginx rsync curl
if ! command -v node > /dev/null; then
    curl -fsSL https://deb.nodesource.com/setup_24.x | sudo -E bash -
    sudo apt-get install -y nodejs
fi

echo "== 3/6 Copy the app to /opt/textlens"
# The app gets its own user without admin rights.
id textlens > /dev/null 2>&1 || sudo useradd --system --create-home --shell /usr/sbin/nologin textlens
sudo mkdir -p /opt/textlens
# --delete removes files that no longer exist in the project, except the ones made on the server.
sudo rsync -a --delete \
    --exclude .git --exclude .env --exclude backend/.venv --exclude backend/temp_data \
    --exclude frontend/node_modules --exclude frontend/.next \
    ./ /opt/textlens/
if [ -f .env ]; then sudo cp .env /opt/textlens/.env; fi
sudo chown -R textlens:textlens /opt/textlens
sudo chmod 600 /opt/textlens/.env  # only the app may read the Gemini key

echo "== 4/6 Python packages"
sudo -H -u textlens bash -c "cd /opt/textlens/backend && python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt"

echo "== 5/6 Build the website (a few minutes)"
sudo -H -u textlens bash -c "cd /opt/textlens/frontend && npm ci && npm run build"

echo "== 6/6 Start everything"
sudo cp deploy/textlens-backend.service deploy/textlens-frontend.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable textlens-backend textlens-frontend
sudo systemctl restart textlens-backend textlens-frontend
# Keep an existing Nginx file, because Certbot adds the HTTPS settings to it.
if [ ! -f /etc/nginx/sites-available/textlens ]; then
    sudo cp deploy/nginx.conf /etc/nginx/sites-available/textlens
    sudo ln -sf /etc/nginx/sites-available/textlens /etc/nginx/sites-enabled/textlens
    sudo rm -f /etc/nginx/sites-enabled/default
fi
sudo nginx -t
sudo systemctl reload nginx

for attempt in $(seq 30); do
    if curl -sf http://127.0.0.1:8000/api/health && curl -sf -o /dev/null http://127.0.0.1:3000; then
        echo
        echo "TextLens is running. Open http://YOUR-SERVER-IP in your browser."
        exit 0
    fi
    sleep 2
done
echo "TextLens did not start. Look at: sudo journalctl -u textlens-backend -u textlens-frontend -n 50"
exit 1
