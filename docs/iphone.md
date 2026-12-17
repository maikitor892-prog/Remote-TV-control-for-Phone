# Usar el iPhone como mando de una TCL con Google TV

Este mando experimental se ejecuta en el iPhone dentro de [Carnets – Jupyter](https://apps.apple.com/app/id1450994949), una aplicación gratuita. No requiere ordenador encendido, cuenta en Universal Smart Remote, servidor FastAPI, ADB ni nube. El teléfono establece una conexión TLS con la televisión por Wi-Fi.

**Estado de las pruebas.** El flujo de vinculación y las órdenes se han probado con un simulador TLS y con Jupyter en Linux. La captura muestra esa prueba. Falta comprobar Carnets en un iPhone real y el firmware concreto de tu TCL. Si quieres una alternativa inmediata, [Google TV para iOS](https://apps.apple.com/app/id746894884) también incluye un mando.

![Mando de iPhone en Jupyter conectado a una TV simulada](iphone.png)

## Primera vez

1. Instala **Carnets – Jupyter** en el iPhone. Su ficha indica que incluye ipywidgets y cryptography. No necesitas instalar paquetes con pip.
2. Descarga [Mando-TCL.ipynb](../mobile/Mando-TCL.ipynb) desde GitHub con el botón **Download raw file**. Si Safari intenta mostrar el texto, mantén pulsado el enlace de descarga y elige **Descargar archivo enlazado**. Guarda una copia en **Archivos → En mi iPhone**. Si has descargado el ZIP del proyecto completo, abre Archivos, toca el ZIP para extraerlo y busca el archivo dentro de mobile.
3. Enciende la TCL. Comprueba en la Play Store que Android TV Remote Service esté actualizado. Conecta la TV y el iPhone a la red doméstica. En la TV abre **Ajustes → Red e Internet → tu Wi-Fi** y localiza la dirección IPv4 de la televisión. En algunos modelos está en **Sistema → Información → Estado**.
4. Abre Carnets, busca **Mando-TCL.ipynb** y elige **Run All** en el menú **Cell** o **Run**. También puedes seleccionar la celda de código y pulsar ▶︎. Si se ve el código, el mando aparece debajo. El archivo contiene Python ejecutable. Usa solo una copia de confianza.
5. Introduce la IP de la TV y pulsa **Pedir código**. Permite el acceso a **Red local** en iOS. Si se interrumpe al dar permiso, vuelve a pulsar el botón.
6. Escribe en el iPhone los seis caracteres que muestra la TCL. Pulsa **Vincular** en menos de dos minutos. No envíes el código a nadie.
7. Prueba **Inicio**, una flecha y **Vol +**. Para salir pulsa **Desconectar**. La siguiente vez abre el archivo, ejecuta la celda y pulsa **Conectar**. Si cambia la IP, escribe la nueva antes de pulsar Conectar.

## Qué admite

- Una TV a la vez. Flechas, OK, Inicio, Atrás, Ajustes, volumen, silencio, canal, números, reproducción, selector de entrada, HDMI 1–4, reposo y despertar.
- El botón de apertura de paquetes se habilita si el servicio ofrece esa función. Introduce el identificador de un paquete Android instalado. El sistema decide si lo abre. No hay un catálogo automático.
- El firmware y la aplicación activa pueden ignorar algunas teclas. **Despertar** necesita que el servicio de red siga activo en reposo. No puede encender un televisor que haya desconectado la red.
- El mando usa una IP manual y funciona en primer plano. iOS puede suspender Carnets al bloquear el teléfono. Si ocurre, toca Desconectar y Conectar o ejecuta de nuevo la celda. La PWA, el asistente y las automatizaciones del servidor siguen siendo opciones independientes de la instalación en ordenador.

## Si no aparece el código

- Revisa **Ajustes → Privacidad y seguridad → Red local → Carnets** en el iPhone. Abre la app desde el móvil y asegúrate de que está activa.
- Usa una Wi-Fi de confianza sin aislamiento entre clientes. El mando admite IPv4 privadas con los tres primeros números iguales a los del iPhone (/24). Revisa la VPN y la IP de la TV. No abras puertos del router.
- Comprueba que Android TV Remote Service esté habilitado. Prueba con la app oficial de Google TV para distinguir una incidencia del servicio de una incompatibilidad del cliente experimental.
- Si la identidad TLS cambia, verifica la dirección y el equipo antes de pedir otro código. Si el fabricante usa certificados distintos para emparejamiento y control, el cliente rechazará la conexión por seguridad.
- Si solo aparece texto o botones antiguos, ejecuta **Run All**. Si faltan módulos o widgets, actualiza Carnets y usa el modo de cuaderno clásico.

## Privacidad y mantenimiento

La primera ejecución de la vinculación genera una identidad RSA propia en el contenedor de Carnets. El archivo PEM usa permisos restringidos y no se cifra con contraseña. La aplicación guarda la dirección y la huella SHA-256 de la TV en Library/Application Support/UniversalSmartRemote. No es el llavero de iOS. Otros cuadernos ejecutados en la misma app podrían acceder a esos archivos. No ejecutes cuadernos de origen desconocido. No compartas tu copia usada, sus salidas ni el estado de los widgets. Comparte únicamente la distribución limpia. Para quitar la identidad del teléfono usa **Desconectar → Eliminar vínculo local → Olvidar TV** y revoca el mando también en la televisión.

Los módulos mobile/remote_v2.py y mobile/controls.py generan el cuaderno mediante `python -m mobile.build_notebook`. Es un archivo autónomo sin descargas al ejecutarse. El cliente implementa un subconjunto de los mensajes de Remote v2 y de la [vinculación de Google](https://android.googlesource.com/platform/external/google-tv-pairing-protocol/+/refs/heads/master/). Los tests comparan las tramas con los esquemas de [androidtvremote2](https://github.com/tronikos/androidtvremote2). Se usa el puerto 6467 para el código en pantalla y 6466 para las teclas. Solo se envían órdenes después de comprobar la huella del certificado vinculado.
