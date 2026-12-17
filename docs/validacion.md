# Validación y fuentes

## Qué se comprobó

En Linux con Python 3.12 y Node 24 se instalaron las dependencias, se compiló TypeScript y se generó la PWA de producción. Pasaron 25 pruebas pytest y un escenario Playwright en Chromium con tamaños móvil y escritorio. npm audit y pip-audit no encontraron vulnerabilidades conocidas en los paquetes auditados en esta ejecución. Se validó la configuración Compose y se compiló la imagen Docker con el almacén de certificados públicos del entorno montado temporalmente mediante BuildKit. El proceso de instalación doméstico no incluye esos certificados.

| Nivel | Evidencia y límites |
| --- | --- |
| HTTP simulado | FastAPI y un servidor ECP de bucle local. Rechazo 403, error 503, recuperación, validación de comandos, identificador de serie cambiado y borrado |
| Navegador | Chromium inicia sesión, vincula por IP, comprueba controles desactivados, ordena volumen y YouTube, confirma HDMI 2, ejecuta una rutina y recarga sin servidor. Se verifican las rutas recibidas en el simulador |
| Pruebas aisladas | Sony con respuestas RPC, Philips con JSON, Samsung con eventos simulados, rechazo de socket LG externo, enumeraciones Android y validación de paquetes. No prueban el emparejamiento físico ni la totalidad del protocolo |
| Red, persistencia y seguridad | Pérdida de transporte simulada y reconexión, sustitución de IP, varios dispositivos, reinicio del planificador, dos secuencias simultáneas, consentimiento de red, Host, Origin, límites, sesiones, WebSocket y errores de inicio de sesión |
| Pendiente | Hardware de todas las marcas, multicast en una LAN doméstica, Wi-Fi real interrumpida, WoL físico, modelos Vosk y Ollama, certificados del hogar, instalación PWA en cada plataforma, instalación nativa en Windows y macOS. El ensayo sin conexión simula pérdida del servidor desde el navegador |

Para reproducir en Linux o macOS tras instalar:

```sh
.venv/bin/python -m pip install -r tests/requirements.txt
(cd frontend && npx playwright install chromium)
bash scripts/check.sh
.venv/bin/pip-audit -r requirements.txt --no-deps --disable-pip
(cd frontend && npm audit)
```

El simulador solo existe en tests y usa loopback. La contraseña del escenario se genera aleatoriamente por ejecución. No hay un modo de demostración en producción. La integración de Starlette TestClient con httpx muestra un aviso de obsolescencia. Se debe revisar antes de actualizar Starlette.

## Protocolos estudiados

Se consultaron metadatos de PyPI y documentación o código de las bibliotecas publicadas. Una fecha de publicación sirve como señal de actividad y no garantiza mantenimiento futuro. Las versiones se describen según el registro consultado, sin garantizar que sean las últimas cuando se lea este documento.

| Fuente | Versión revisada, licencia y fecha de publicación | Decisión |
| --- | --- | --- |
| [rokuecp](https://github.com/ctalkington/python-rokuecp) y [guía de Home Assistant](https://www.home-assistant.io/integrations/roku/) | 0.19.5, MIT, 2025-06-14 | HTTP propio restringido a 8060 para query/device-info, query/apps, keypress y launch. El acceso directo al portal de documentación de Roku devolvió 403 en este entorno |
| [samsungtvws](https://github.com/xchwarze/samsung-tv-ws-api) | 3.0.7, LGPL-3.0, 2026-11-02 | Se revisó el formato de ms.remote.control y ms.channel.emit. Cliente WSS propio para restringir destinos y fijar huella |
| [aiowebostv](https://github.com/home-assistant-libs/aiowebostv) | 2.0.3, Apache-2.0, 2026-12-12 | Se importan el manifiesto y las constantes SSAP. Cliente propio para controlar redirecciones, certificados y la URL del puntero. Requiere Python 3.12 |
| [androidtvremote2](https://github.com/tronikos/androidtvremote2) | 0.3.3, Apache-2.0, 2026-11-08 | Cliente de producción para Remote Service v2. TLS, certificados y protocolo binario delegados a la biblioteca |
| [pybravia](https://github.com/Drafteed/pybravia) | 0.5.3, MIT, 2026-08-24 | Revisión de JSON-RPC e IRCC. Implementación restringida a servicios y acciones concretas con PSK |
| [ha-philipsjs](https://pypi.org/project/ha-philipsjs/) y [componente Philips](https://github.com/home-assistant/core/tree/dev/homeassistant/components/philips_js) | 3.3.0, MIT, 2026-10-14 | Solo se implementó el subconjunto HTTP de JointSPACE v1 |
| [hisensetv](https://github.com/newAM/hisensetv) | 0.3.0, MIT, 2022-03-15 | MQTT en desarrollo, versión antigua. No se incluyen credenciales de fabricante |
| [androidtv](https://github.com/JeffLIrion/python-androidtv/) | 0.0.75, MIT, 2024-11-10 | Excluida la dependencia de ADB y la depuración remota para Fire TV |

## Distribución y licencias

requirements.in enumera dependencias directas y requirements.txt fija también las transitivas del entorno Python. El frontend usa package-lock.json y npm ci. Los artefactos de distribución web incluyen avisos en /licenses.txt. FastAPI e ifaddr usan MIT. Uvicorn, httpx, websockets, python-dotenv y qrcode usan BSD-3-Clause. defusedxml declara PSFL, cryptography Apache-2.0 o BSD-3-Clause y zeroconf LGPL-2.1-or-later como biblioteca separada. React, Vite y Tailwind usan MIT. Lucide React declara ISC y contiene también avisos de Feather. TypeScript y Playwright usan Apache-2.0.

Para actualizar revisa las notas de versión, especialmente los cambios de protocolo y las API internas de websockets y aiowebostv. Regenera los archivos de bloqueo en un entorno limpio de Python 3.12, ejecuta los análisis y repite la prueba doméstica. No se han auditado manualmente todas las dependencias transitivas ni los modelos opcionales.

## Extensión iPhone

Diez pruebas adicionales en tests/test_iphone.py verifican el cliente directo y su cuaderno con un simulador basado en los mensajes protobuf de androidtvremote2, incluidos TLS con certificado de cliente, vinculación, ping, botones, apertura por paquete, reconexión, código incorrecto, cambio de huella y rechazo de destinos no locales. Se probó además la interfaz con Chromium y Jupyter clásico en Linux. No se ha usado hardware iOS ni TCL real. Las dependencias ipywidgets y nbformat solo se añaden al entorno de pruebas de desarrollo.
