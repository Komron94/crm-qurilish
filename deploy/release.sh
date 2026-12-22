#!/bin/sh
set -eu
: "${APP_IMAGE:?Set APP_IMAGE to the image to deploy}"
docker compose pull app migrate
docker compose up -d --no-build --force-recreate migrate app
