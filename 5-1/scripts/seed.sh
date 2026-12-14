#!/bin/sh
set -eu
base=/usr/local/WowzaStreamingEngine
mkdir -p /seed/applications /seed/conf /seed/content
# Copiar solo en la primera ejecución; preservar cambios del administrador.
if [ ! -f /seed/conf/Server.xml ]; then
  cp -a "$base/conf/." /seed/conf/
  cp -a "$base/applications/." /seed/applications/
fi
for app in videodemanda abr envivo; do
  mkdir -p "/seed/applications/$app" "/seed/conf/$app"
  touch "/seed/applications/$app/.vacio"
  template=vod
  [ "$app" != envivo ] || template=live
  [ -f "/seed/conf/$app/Application.xml" ] || cp "$base/conf/$template/Application.xml" "/seed/conf/$app/"
done
touch /seed/content/.vacio
chown -R 1000:1000 /seed
