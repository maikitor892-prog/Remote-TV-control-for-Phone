# Instalación en casa

## Preparar el ordenador

Elige una máquina que pueda seguir encendida. La suspensión detiene las tareas. Reserva su dirección en el DHCP del router si quieres conservar el mismo QR. Recomendamos reservar también la IP de cada TV.

1. Descarga [Python 3.12](https://www.python.org/downloads/) con pip y [Node.js 24 LTS](https://nodejs.org/). En Linux instala también el paquete de entornos virtuales de tu distribución, por ejemplo python3.12-venv en Ubuntu. En Windows incluye el lanzador py.
2. En GitHub pulsa **Code → Download ZIP** en la rama que contiene la aplicación. Extrae los archivos. Abre la carpeta donde están README.md e install.sh.
3. Linux y macOS: en Terminal ejecuta `bash install.sh` y luego `bash start.sh`. Si Python tiene otro nombre, usa `PYTHON=python3.12 bash install.sh`.
4. Windows: abre PowerShell en esa carpeta y ejecuta `.\install.ps1` y luego `.\start.ps1`. Si la política local impide ejecutar scripts, revisa su contenido y sigue la política de tu equipo. También puedes ejecutar directamente las órdenes de instalación del script y después `.\.venv\Scripts\python.exe -m backend`.
5. Introduce usuario y una contraseña única de 12 a 128 caracteres. Si el cortafuegos pregunta, autoriza solo la red privada. Vuelve a ejecutar el script de inicio después de reiniciar. Ctrl+C detiene el servicio.
6. Para crear otro perfil o restablecer una contraseña, detén el servidor y ejecuta `bash start.sh account` o `.\start.ps1 account`. Volver a usar el mismo nombre reemplaza su contraseña. Reinicia después.

No hace falta instalar nada en la TV. Comprueba la red y sigue la [guía del fabricante](compatibilidad.md). Si un punto de acceso aísla los clientes Wi-Fi, mueve ambos dispositivos a una red doméstica que permita comunicación entre ellos. No desactives el cortafuegos general.

## Ajustes opcionales

Copia .env.example como .env en la raíz y reinicia al cambiarlo. REMOTE_HOST acepta la IPv4 privada de una interfaz del equipo, no la IP de la TV. Dejarlo vacío activa la selección al arrancar. Se admiten los equipos del mismo segmento IPv4, con un máximo de /24 y sin cruzar VLAN. El puerto predeterminado es 8765. No configures reenvío de puertos, túneles públicos ni exposición por UPnP. Para diagnóstico solo en este ordenador se admite loopback, sin búsqueda ni control de TV.

## HTTPS y aplicación instalada

La URL HTTP de una IP privada permite usar el mando dentro de una red de confianza, pero otros participantes de esa red podrían leer o alterar su tráfico. Para proteger la sesión y habilitar micrófono y service worker, usa un certificado TLS de confianza válido para la IP del servidor. Localhost es una excepción de contexto seguro en el propio ordenador.

Una opción gratuita es [mkcert](https://github.com/FiloSottile/mkcert). Tras instalarlo, crea la carpeta .data con el primer arranque, detén el servidor y ejecuta lo siguiente sustituyendo IP_DEL_SERVIDOR por la IP real.

```sh
mkcert -install
mkcert -cert-file .data/server.pem -key-file .data/server-key.pem IP_DEL_SERVIDOR localhost 127.0.0.1
mkcert -CAROOT
```

En .env define TLS_CERT=.data/server.pem y TLS_KEY=.data/server-key.pem en líneas separadas. Transfiere **solo rootCA.pem** desde el directorio indicado, mediante un canal de confianza, a tus dispositivos. Comprueba su huella antes de confiar en él. Esta autoridad puede firmar certificados para cualquier sitio. Protege su clave y retira la confianza cuando ya no la uses. Nunca transfieras rootCA-key.pem ni server-key.pem. En iOS habilita también la confianza plena del certificado raíz en Ajustes → General → Información → Ajustes de confianza. En Android usa la administración de certificados de seguridad. Si no administras estos equipos consulta a su propietario. No ignores advertencias TLS.

Reinicia y abre el QR nuevo. En Safari de iPhone/iPad usa Compartir → Añadir a pantalla de inicio. En Chrome o Edge de Android, Windows, macOS o Linux usa Instalar aplicación o Añadir a pantalla de inicio. Safari reciente de Mac ofrece Añadir al Dock. Depende de la versión y del navegador. La caché guarda solo el programa. Al perder el servidor se muestra un aviso y no se encolan órdenes. El servidor y la TV deben seguir accesibles incluso sin Internet.

## Rutinas y voz

En Rutinas escribe un nombre y añade pasos. La espera se aplica **antes** de cada paso. Para encender y abrir YouTube prueba Wake-on-LAN con MAC autorizada, seguido de Abrir aplicación con una espera de 20 segundos. Ajusta la espera al tiempo de arranque. Para «Modo cine» crea una rutina con ese nombre y acciones compatibles, por ejemplo HDMI 1 y volumen 20. Es una escena personalizada, no un ajuste de imagen del fabricante. Para un atajo individual guarda un solo paso sin espera. La hora diaria es la del servidor y no la del móvil. Si ambas opciones de tiempo están vacías, la rutina es manual.

El asistente de texto funciona sin instalar modelos. Prueba «Sube el volumen», «Obre YouTube», «Switch to HDMI 2» o «Apaga la televisión dentro de 30 minutos». Comprueba la propuesta antes de pulsar Ejecutar. Los porcentajes y minutos deben estar en cifras. Las aplicaciones deben coincidir con el catálogo o los paquetes que hayas añadido.

- Para voz instala Vosk dentro del entorno virtual con `.venv/bin/python -m pip install vosk` (en Windows usa `.\.venv\Scripts\python.exe`). Descarga y descomprime un [modelo compatible](https://alphacephei.com/vosk/models), comprueba su licencia e indica la ruta de su carpeta en VOSK_MODEL. Hay un idioma activo a la vez. Instala el modelo adecuado para tu idioma. El navegador pide permiso al pulsar Hablar y envía cinco segundos de audio PCM de 16 kHz al servidor local. El reconocimiento depende del soporte de MediaRecorder y del formato de audio. Revisa y edita el texto si el dictado devuelve números escritos en letras. No se almacenan grabaciones.
- Para Ollama instala el servicio en el mismo ordenador y descarga un modelo local. Define OLLAMA_MODEL con su nombre instalado, evita modelos alojados en la nube y comprueba su licencia. El servicio debe escuchar en loopback, puerto 11434. El modelo propone texto y las reglas vuelven a analizarlo. Sin la casilla de Ollama no se consulta el servicio.

## Docker opcional en Linux

Usa Docker Engine y Compose v2 en un host de confianza. El contenedor necesita red de host para multicast. No se publica ningún puerto adicional. En .env define REMOTE_HOST con la IP doméstica del ordenador y TZ con la zona local, por ejemplo Europe/Madrid. Sin TZ se usa UTC. Ejecuta:

```sh
docker compose build
docker compose run --rm remote account
docker compose up -d
docker compose logs remote
```

El volumen remote-data conserva los datos y la clave. Para detener usa `docker compose down` sin borrar volúmenes. La configuración de ejemplo proporciona HTTP y las reglas locales. Para TLS o modelos adicionales recomendamos la instalación nativa. Docker Desktop puede limitar multicast o la visibilidad de interfaces. No uses la imagen con una red pública.

## Copias y actualización

Detén el proceso y haz una copia privada cifrada de .data completa, incluidos SQLite, vault.key y los certificados. Sin la clave no podrás restaurar los registros. La clave y la base de datos en el mismo ordenador no protegen contra alguien con acceso a toda la carpeta. En Windows limita los permisos de la carpeta a tu cuenta. Para actualizar sustituye solo el código, conserva .env y .data y vuelve a instalar antes de iniciar.
