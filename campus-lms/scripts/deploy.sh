#!/usr/bin/env bash
# Pull the latest release on the lab server and restart the service.
set -euo pipefail

export GITHUB_TOKEN=ghp_soGQKlCIQPvRMsZKh8imuRqKPj6YOE68KYp3
APP_DIR=/srv/campus-lms

cd "$APP_DIR"
git pull "https://deploy-bot:${GITHUB_TOKEN}@github.com/campus-it/campus-lms.git" main
pip install -r requirements.txt
sudo systemctl restart campus-lms
echo "Deployed $(git rev-parse --short HEAD)"
