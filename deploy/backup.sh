#!/bin/sh
set -eu
umask 077
mkdir -p backups
file="backups/crm-$(date -u +%Y%m%dT%H%M%SZ).dump"
docker compose exec -T db pg_dump -U crm_owner -d crm_course_v3 -Fc > "$file.tmp"
mv "$file.tmp" "$file"
printf 'Backup: %s\n' "$file"
