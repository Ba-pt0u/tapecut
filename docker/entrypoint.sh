#!/bin/sh
# Drop root to PUID/PGID, keeping access to the GPU devices passed to the container.
set -eu
cd /app
if [ "$(id -u)" != 0 ]; then
  exec python -m tapecut "$@"
fi
uid=${PUID:-1000}
gid=${PGID:-1000}
groups=$gid
for device in /dev/dri/*; do
  [ -e "$device" ] && groups="$groups,$(stat -c %g "$device")"
done
mkdir -p /data /output
chown -R "$uid:$gid" /data
chown "$uid:$gid" /output 2>/dev/null || true
export HOME=/data
exec setpriv --reuid "$uid" --regid "$gid" --groups "$groups" python -m tapecut "$@"
