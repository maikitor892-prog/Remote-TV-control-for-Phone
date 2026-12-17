# Universal Smart Remote

**iPhone + TCL con Google TV o Android TV.** Puedes probar el [mando directo sin ordenador](docs/iphone.md) con la aplicación gratuita Carnets. Requiere la IP de la TV y el código que aparece en pantalla. El modo directo es experimental y se ha probado con una TV simulada.

## Versión web para varias marcas

Mando local para el móvil, la tablet y el ordenador. Mantén un ordenador encendido en casa, conecta la TV a la misma red y escanea el QR que aparece al arrancar. La interfaz y las automatizaciones se sirven desde ese ordenador. La aplicación no necesita dominio, nube, cuenta externa ni suscripción. Los servicios de contenido pueden requerir su propia cuenta e Internet.

**Estado experimental.** La ruta de Roku ECP se ha probado desde Chromium hasta un servidor HTTP simulado. No se ha probado ningún televisor físico. La marca por sí sola no garantiza compatibilidad. Consulta la [matriz y las instrucciones por fabricante](docs/compatibilidad.md) antes de instalar.

## Primer uso

Instala Python 3.12 y Node.js 24 LTS. Descarga el repositorio, descomprime el ZIP y abre una terminal en la carpeta raíz. La primera instalación descarga los paquetes.

| Sistema | Instalar una vez | Iniciar |
| --- | --- | --- |
| Linux / macOS | `bash install.sh` | `bash start.sh` |
| Windows PowerShell | `.\install.ps1` | `.\start.ps1` |

1. Crea una cuenta en la terminal. La contraseña no se muestra mientras escribes.
2. Elige la red doméstica si hay varias. Abre la dirección mostrada o escanea el QR.
3. Inicia sesión, autoriza la búsqueda o añade una IP y confirma el vínculo en la TV cuando corresponda.
4. Prueba las flechas y abre **Diagnóstico**. Usa **Rutinas** para un atajo o una secuencia y **Asistente** para una orden en español, catalán o inglés.

Por defecto la conexión del navegador usa HTTP local sin cifrar. Usa una red doméstica de confianza, preferiblemente HTTPS. No abras puertos del router. No compartas la carpeta `.data`, el archivo `.env` ni los códigos de emparejamiento.

- [Instalación, HTTPS, PWA, voz y Docker](docs/instalacion.md)
- [Compatibilidad, fuentes de protocolos y prueba física](docs/compatibilidad.md)
- [Arquitectura, API y seguridad](docs/arquitectura.md)
- [Resultados, pruebas y dependencias](docs/validacion.md)

Licencia MIT para el código del proyecto. Las bibliotecas y los modelos opcionales mantienen sus propias licencias.
