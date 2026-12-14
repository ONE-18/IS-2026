# Memoria · Sesión 5-1: contenido multimedia y streaming

## 1. Implementación

Se ha realizado el laboratorio en `5-1` mediante el proyecto Docker Compose `iss-5-1`. Los servicios permanentes son nginx, Wowza y el emisor FFmpeg. Las tareas de descarga, inspección multimedia y pruebas disponen de servicios auxiliares en Compose. No se han instalado paquetes en el anfitrión ni modificado contenedores de otras prácticas. Las instrucciones reproducibles y las diferencias deliberadas respecto al guion están en `README.md`.

La configuración de Wowza se copia de la imagen oficial indicada en el enunciado. `videodemanda` y `abr` utilizan StreamType `default`; `envivo` usa `live`. Los montajes conservan aplicaciones, configuración y contenido. `StartupStreams.xml` conecta `cam.stream` por RTP al arrancar, con URI `udp://0.0.0.0:5004`. Se verificó el directo después de reiniciar Wowza, con esa configuración persistente.

Las aplicaciones se crean por archivos reproducibles en lugar de usar los formularios del administrador, como pedía parte del guion. El emisor es FFmpeg en Compose en lugar de VLC en Windows. Estas adaptaciones permiten reconstruir la práctica; no deben presentarse como capturas de acciones manuales en el administrador o en VLC.

## 2. HTML5 y descarga progresiva

Los archivos originales contienen las siguientes pistas, medidas con ffprobe (`evidencias/ffprobe.json`):

| Archivo | Vídeo | Audio | Resolución |
|---|---|---|---|
| big_buck_bunny.mp4 | H.264 | AAC | 640×360 |
| big_buck_bunny.webm | VP8 | Vorbis | 640×360 |
| big_buck_bunny.ogv | Theora | Vorbis | 640×360 |

La página `/video5/` incluye las tres fuentes y permite forzar cada formato. Las dimensiones coinciden con las reales del vídeo. Se mantiene un enlace de descarga como fallback; no se usa Flash porque los navegadores modernos ya no lo admiten.

Se probó con Chromium headless 158 en Windows: MP4 y WebM avanzaron el tiempo y mostraron dimensiones 640×360 sin error. Con Ogg avanzó el tiempo, pero el elemento devolvió dimensiones 0×0: **no se considera vídeo reproducido correctamente**, aunque no apareciese un error de reproducción. Es necesario contrastarlo con Firefox y otros navegadores antes de generalizar. Evidencia: `evidencias/navegador-html5.json`.

Al avanzar por un archivo servido mediante descarga progresiva, el cliente puede solicitar solo un rango. Una prueba real envió `Range: bytes=1000-1999`; nginx respondió 206, cabecera Content-Range y exactamente 1000 bytes. Es la diferencia entre un acceso parcial al MP4 y un protocolo de streaming segmentado. La comprobación se ejecutó tanto desde el anfitrión como desde un contenedor Compose. Resultados: `http-tests.txt` y `http-compose-tests.txt`, tres pruebas correctas. No se ha capturado todavía la misma cabecera al hacer un seek manual con DevTools.

`/video5/videojs.html` usa Video.js y el MP4. Se comprobó avance del tiempo y resolución 640×360 sin errores en el navegador.

## 3. Vídeo bajo demanda

La aplicación `videodemanda` sirve `sample.mp4`, copiado del MP4 original. La dirección de cada cliente usa el host de ingser, no la IP interna del contenedor:

| Protocolo | URL (sustituir HOST por la dirección de ingser) |
|---|---|
| HLS | `http://HOST:1935/videodemanda/mp4:sample.mp4/playlist.m3u8` |
| MPEG-DASH | `http://HOST:1935/videodemanda/mp4:sample.mp4/manifest.mpd` |
| RTMP | `rtmp://HOST:1935/videodemanda/mp4:sample.mp4` |
| RTSP | `rtsp://HOST:1935/videodemanda/mp4:sample.mp4` |

Los cuatro protocolos se comprobaron realmente con ffprobe ejecutado en Compose: todos devolvieron código 0 y pistas H.264/AAC 640×360. RTSP se probó con transporte TCP para evitar la negociación de puertos UDP adicionales. Evidencias: `hls-ffprobe.json`, `dash-ffprobe.json`, `rtmp-ffprobe.json` y `rtsp-ffprobe.json`. La prueba agregada `protocolos.json` también verifica HLS, DASH, RTMP, RTSP, ABR y directo con código 0. Esto demuestra recepción multimedia mediante ffprobe, **no constituye una prueba realizada en VLC**.

HLS devolvió una lista de texto que empieza por `#EXTM3U`; DASH devolvió un manifiesto XML. Se guardaron en `abr-playlist.m3u8` y `vod-manifest.mpd`. El navegador no reproduce RTMP/RTSP de forma nativa. La apertura directa de un M3U8 depende del navegador y sistema: no es correcto afirmar que siempre se descarga, pues algunos admiten HLS nativo.

Se verificó HLS en `/videojsHLS/`: el tiempo avanzó sin error y se observaron solicitudes de playlist, chunklist y segmentos `.ts`. Evidencia: `navegador-hls.json`.

Se verificó MPEG-DASH con dash.js servido desde `/dash.html`, tanto bajo demanda como ABR: avance del tiempo, anchura 640 y sin error del elemento de vídeo. Evidencias: `dash.json` y `dash-abr.json`. No se probó la interfaz externa de referencia DASH-IF; usar el reproductor local HTTP evita el problema de mixed content con nuestro servidor HTTP. CORS y mixed content son restricciones distintas; no deben confundirse.

## 4. Vídeo en directo

El servicio `emisor` lee el `tv.mp4` original en tiempo real y en bucle. Transcodifica a H.264 y MP3 y envía RTP/MPEG-TS a `wowza:5004`. Wowza recibe mediante la aplicación `envivo` y publica HLS en `http://HOST:1935/envivo/cam.stream/playlist.m3u8`.

Se comprobó la reproducción en `/videojsHLS/envivo.html`: tiempo superior a 11 segundos, dimensiones 640×360 y sin error; se descargaron segmentos distintos y se renovó la lista en vivo. Evidencias: `directo.json` y `directo.png`. ffprobe también reconoció H.264, MP3 y datos timed_id3.

El archivo `tv.mp4` propuesto por el propio guion dura aproximadamente 19 min 55 s, no media hora. Se usa en bucle sin inventar un vídeo distinto, y la emisión puede continuar más de media hora. No se ha ejecutado una prueba continua de media hora.

## 5. Streaming adaptativo ABR

Se descargaron las cuatro calidades originales y se generó `conejo.smil` usando los bitrates medidos por tipo de pista (no por posición, porque algunos archivos tienen primero audio o contienen pistas de datos).

| Archivo | Resolución | Vídeo bit/s | Audio bit/s | Total bit/s |
|---|---|---:|---:|---:|
| conejo_300.mp4 | 212×120 | 170819 | 131804 | 302623 |
| conejo_450.mp4 | 320×180 | 344453 | 131804 | 476257 |
| conejo_750.mp4 | 476×268 | 644274 | 131804 | 776078 |
| conejo_1100.mp4 | 640×360 | 993719 | 131804 | 1125523 |

Los totales son los publicados por Wowza en la lista maestra real. El guion usa 131803 para el audio de conejo_750; en estos archivos ffprobe midió 131804, por eso el total real es 776078 y no el ejemplo 776077.

En modo automático el navegador eligió inicialmente 1125523 bit/s, correspondiente a `conejo_1100.mp4`. Se observaron solicitudes `media_…_b1125523_….ts`. Se verificaron cuatro niveles en el reproductor.

Se probó el selector visible de calidad: al seleccionar 120p y avanzar a otra posición, el vídeo pasó a anchura 212 y se solicitaron segmentos `media_…_b302623_….ts`, que corresponden a `conejo_300.mp4`. Evidencia de la interacción: `selector-ui.json`; captura: `selector-120p.png`. La prueba adicional por la API de niveles está en `abr-cambio-calidad.json`.

Se intentó activar pantalla completa desde automatización, pero el navegador headless no la concedió (`fullscreen: false`). Por tanto, no se concluye que se haya probado el cambio por pantalla completa. La calidad inicial ya era la más alta disponible. Queda la comprobación manual a pantalla completa y una prueba de adaptación a una limitación de ancho de banda; el cambio manual de calidad no demuestra por sí solo adaptación automática bajo congestión.

## 6. Cobertura y limitaciones

| Requisito del guion | Resultado / evidencia |
|---|---|
| Descargar formatos y excluir vídeos de Git | Hecho; `.gitignore` comprobado |
| Página HTML5 con todas las fuentes y tamaño real | Hecho; prueba HTTP y navegador |
| Comparar formatos en varios navegadores | Parcial: Chromium; Firefox/otros pendientes |
| Observar cabecera de acceso parcial | Probada por HTTP; captura DevTools manual pendiente |
| Video.js progresivo | Reproducción real comprobada |
| Instalar Wowza y responder en 8088/1935 | Comprobado HTTP 302/404; no sesión autenticada del administrador |
| Aplicaciones y volúmenes persistentes | Configuradas; VOD/ABR/directo funcionan tras reinicio |
| VOD por HLS/DASH/RTMP/RTSP | Recepción verificada con ffprobe; VLC manual pendiente |
| Reproductor DASH externo | No probado; cliente local dash.js sí comprobado |
| Móvil (opcional) | No probado |
| Página propia HLS | Reproducción real comprobada |
| Directo | Emisor Compose → RTP → Wowza → HLS → navegador comprobado |
| Cuatro calidades, ffprobe, SMIL | Hecho y manifiesto real verificado |
| ABR con Video.js y selector | Reproducción y cambio visible a 120p comprobados |
| Pantalla completa y congestión | Pendiente, sin simular resultados |

## 7. Estado operativo y precauciones

Se dejan nginx, Wowza y el emisor activos con Compose. La web está en `http://192.168.1.144/`. Los puertos de administración solo se publican en loopback; acceso mediante túnel SSH explicado en README. Credenciales aleatorias en carpeta privada, nunca en este informe.

El servidor mostró alrededor de 95–98 % de espera de E/S durante operaciones de creación y limpieza de contenedores. Docker tardó minutos en crear contenedores pequeños, mientras los servicios ya iniciados sí respondían. No se ha reiniciado Docker ni el sistema, ni modificado el almacenamiento del anfitrión. Los contenedores auxiliares pueden tardar en eliminarse aun después de terminar sus pruebas. No es un fallo que se deba ocultar aumentando indefinidamente los tiempos de las pruebas.

Rama: `practica/5-1-multimedia-compose`. No se han hecho commits ni push: quedan sujetos a revisión y aprobación humana. Las carpetas ajenas `6-1` y `7-1` se han preservado.
