# Sesión 5-1 · Contenido multimedia

Todo el despliegue y las herramientas multimedia se ejecutan con Docker Compose. No se reutilizan los contenedores `nginx`, `amigos` ni `basedatos` de prácticas anteriores. Proyecto Compose: `iss-5-1`.

## Preparación reproducible

Desde esta carpeta:

```sh
python3 scripts/init-private.py
docker compose config -q
docker compose build tools
docker compose run --rm seed
docker compose run --rm tools
python3 scripts/configure.py
docker compose up -d
# Emisor que simula la cámara; detenerlo cuando no se necesite.
docker compose --profile live up -d emisor
```

Los scripts de inicialización usan únicamente la biblioteca estándar de Python del anfitrión; no instalan paquetes. `seed` copia la configuración original de la imagen de Wowza una sola vez. `tools` descarga los recursos originales, ejecuta ffprobe y construye `conejo.smil` con los bitrates medidos. `configure.py` registra `cam.stream` en StartupStreams para que la conexión UDP sobreviva a recreaciones. La configuración de las aplicaciones se deriva de los ejemplos `vod` y `live`, en lugar de crearse manualmente en la interfaz; esta es una adaptación explícita para hacer el despliegue reproducible con Compose.

## Acceso

- Web: `http://192.168.1.144/` (usa la dirección actual de ingser si cambia).
- Administración: ligada a loopback para no publicar una consola antigua en toda la red.

Para acceder al administrador desde tu ordenador:

```sh
ssh -N -L 8088:127.0.0.1:8088 ingser
```

Después abre `http://localhost:8088`. Las credenciales aleatorias están en `private/wowza.env`, con permisos privados y excluidas de Git. Consúltalas directamente en el servidor; no deben pegarse en informes ni commits. La imagen del enunciado es antigua: este montaje está destinado al laboratorio, no a Internet. Si Wowza exige una licencia, añadirla únicamente a la configuración privada usando el mecanismo documentado por el fabricante.

Puertos: nginx TCP 80; streaming TCP 1935; recepción UDP 5004–5008. Administración TCP 8086–8088 solo en loopback. Puedes cambiar `BIND_IP`, `ADMIN_BIND_IP` y `HTTP_PORT` mediante variables de entorno al invocar Compose.

## Operación y pruebas

```sh
docker compose ps
docker compose logs --tail 50 nginx wowza
docker compose run --rm tests
docker compose run --rm --entrypoint ffprobe tools -v error -show_entries stream=codec_name,codec_type,width,height,bit_rate -of json http://wowza:1935/videodemanda/mp4:sample.mp4/playlist.m3u8
docker compose stop emisor
docker compose down
```

No uses `docker compose config` sin `-q` al compartir salidas: puede expandir credenciales de `env_file`. No uses `down -v` para una parada habitual. Los ficheros de configuración, contenido y aplicaciones son montajes de esta carpeta, no datos efímeros del contenedor.

Los vídeos, ZIP, configuración privada y archivos de ejecución de Wowza se ignoran en Git. Las páginas HTML sí se conservan. Las plantillas de aplicación originales se regeneran mediante `seed`; SMIL y stream son configuración pública. Los resultados medidos están en `evidencias/ffprobe.json`.

## Páginas

- `/video5/`: fuentes MP4, WebM y Ogg, dimensiones 640×360 y selector para comprobar cada formato.
- `/video5/videojs.html`: descarga progresiva con Video.js.
- `/videojsHLS/`: HLS bajo demanda.
- `/dash.html`: dash.js local, bajo demanda o ABR; evita el origen HTTPS del reproductor de referencia externo.
- `/videojsHLS/envivo.html`: directo recibido de `cam.stream`.
- `/videojsHLS/indexABR.html`: ABR y selector de calidad con modo automático.

Video.js 7.21.7, quality-levels 2.0.9, hls-quality-selector 1.1.4 y dash.js 4.7.4 se solicitan a CDN con versión fija. Son posteriores a los ejemplos del enunciado para conservar una combinación compatible. El cliente necesita acceso a esas CDN.

## Diferencias frente al guion

El emisor se ejecuta como servicio FFmpeg de Compose en lugar de VLC en Windows. Lee el vídeo original `tv.mp4` en bucle, lo transcodifica a H.264 + MP3 y envía RTP/MPEG-TS a `wowza:5004`; esa dirección es DNS interno de Compose, no una IP publicada al navegador. Los reproductores usan `location.hostname` para construir URLs con la IP o nombre del servidor que visita el cliente.

El administrador se protege con contraseña aleatoria y túnel SSH en lugar de publicar la contraseña de ejemplo en la LAN. No se incorpora Flash: está obsoleto y no es un fallback utilizable. El fallback ofrece descargar el MP4.

## Revisión académica pendiente

Consultar `MEMORIA.md`: distingue pruebas ejecutadas de comprobaciones visuales/manuales pendientes. Disponer de páginas y manifiestos válidos no demuestra reproducción en todos los navegadores ni en VLC o móvil. No se han hecho commits ni push; requieren revisión humana previa.
