# Compatibilidad y conexión

**Ningún modelo se ha verificado con hardware real.** La matriz indica qué intenta el software. Algunas API anuncian recursos y otras solo proporcionan un repertorio de teclas. La aplicación desactiva las funciones que sabe incompatibles. Un firmware puede ignorar teclas sin devolver error. «En línea» indica que el protocolo respondió o aceptó el envío, no que la pantalla esté encendida.

| Familia | Energía | Navegación / ajustes | Volumen / % | Canales / cifras | Multimedia | HDMI | Texto | Apps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Roku TV | ON y OFF | Sí / Info | Sí / — | Sí / literal | Alternar, avance, retroceso, repetición | Según catálogo | Literal | Catálogo |
| Roku reproductor | — | Sí / Info | — | — / literal | Como Roku TV | — | Literal | Catálogo |
| Samsung Tizen | Alternar | Sí / menú | Sí / — | Sí | Teclas | Selector | Sí | Si devuelve lista |
| LG webOS | OFF | Puntero seguro / menú | Sí / sí | Sí / puntero | SSAP | Según entradas | IME | Catálogo |
| Android TV | Despertar y reposo | Sí / sí | Sí / — | Teclas | Teclas | Teclas 1 a 4 | IME | Paquete manual |
| Google TV | Igual que Android TV con Remote Service v2 | Sí / sí | Sí / — | Teclas | Teclas | Teclas 1 a 4 | IME | Paquete manual |
| Sony BRAVIA IP | ON y OFF | Según IRCC | IRCC / altavoz | Según IRCC | Según IRCC | Según entradas | — | Catálogo |
| Xiaomi TV | Según sistema | Remote v2 si se incluye | Como Android | Como Android | Como Android | Como Android | Como Android | Como Android |
| Philips JointSPACE v1 | Standby | Sí / — | Sí / sí | Teclas | Teclas | — | — | — |
| Hisense | Según sistema | Roku o Android si se incluye | Según sistema | Según sistema | Según sistema | Según sistema | Según sistema | Según sistema |
| Hisense VIDAA, Fire OS, Philips v6 nativo | — | — | — | — | — | — | — | — |

Wake-on-LAN se ofrece al indicar la MAC en la ficha de cualquier equipo. Solo funcionará si el equipo acepta paquetes mágicos en reposo y el segmento permite broadcast UDP 9. Prueba Ethernet. Ni un enchufe sin corriente ni un adaptador Wi-Fi desconectado pueden recibir órdenes. El apagado grupal omite los equipos sin orden OFF explícita. Los gestos se traducen a flechas y OK. No hay cursor de ratón continuo.

Para Netflix, YouTube, Prime Video, Disney+, Spotify, Twitch, Apple TV o el navegador abre Apps, marca la estrella o crea un atajo en Rutinas. El mando usa los identificadores devueltos por la TV. No se suponen instalaciones ni identificadores universales. Si falta una app, revisa su instalación y actualiza Diagnóstico. En Android TV configura únicamente paquetes que hayas comprobado y ten presente que el sistema puede abrir la tienda o ignorar la solicitud.

## Vinculación

En la TV consulta Ajustes → Red y comprueba la IP. En Dispositivos pulsa Buscar en mi red o Añadir por IP. Confirma la dirección y el protocolo. Una detección es una sugerencia. Una respuesta Cast no prueba que exista control remoto. Las rutas de menú dependen del país y de la versión.

- **Roku**. En Settings → System → Advanced system settings → Control by mobile apps → Network access permite el control desde la red local. Usa Roku ECP. No tiene PIN. Algunos firmware restringen consultas y teclas. Revisa las [indicaciones de Home Assistant](https://www.home-assistant.io/integrations/roku/). Activa Fast TV Start si lo permite y necesitas encendido desde reposo.
- **Samsung**. Selecciona Tizen. Autoriza Universal Smart Remote en la pantalla. Si rechazaste el aviso, revisa el administrador de conexiones de dispositivos y elimina el rechazo antes de volver a vincular. Solo WSS 8002. No se utiliza el puerto antiguo sin cifrar. La primera conexión fija la huella TLS. Tras un cambio de certificado comprueba el equipo y vincúlalo de nuevo.
- **LG**. Activa LG Connect Apps o el control móvil. Selecciona LG webOS y acepta el aviso durante el intento. Solo se usa WSS 3001. Las flechas y el silencio necesitan que la TV ofrezca un socket de puntero seguro de la misma IP y puerto. Si lo rechaza quedan deshabilitados. Modelos antiguos con WS 3000 y versiones que rechazan el manifiesto firmado no están cubiertos.
- **Android TV y Google TV**. Actualiza Android TV Remote Service. Selecciona Remote v2, pulsa Solicitar código e introduce los seis caracteres en menos de dos minutos. Usa TLS en 6467 para vincular y 6466 para controlar. No es necesario activar depuración. Los botones de canal, HDMI y reposo dependen del fabricante.
- **Sony BRAVIA**. Si tiene Android o Google TV puedes usar Remote v2. Para la vía Sony activa Control IP, selecciona autenticación con clave previamente compartida y crea una PSK propia en la TV. Usa Sony BRAVIA PSK. La implementación usa HTTP 80 para JSON-RPC e IRCC, incluida la PSK. Utilízala solo en una LAN aislada de confianza y reserva la IP. No reutilices esa clave en otros sitios. Las opciones IRCC dependen de getRemoteControllerInfo.
- **Xiaomi**. Si usa Android TV o Google TV sigue los pasos de Remote v2. No se supone que MIUI TV sin ese servicio sea compatible.
- **Philips**. Los equipos antiguos con JointSPACE v1 accesible en 1925 permiten la opción Philips sin PIN. No expongas ese puerto. Si usa Android, prueba Remote v2. No se intenta sustituir el emparejamiento nativo de JointSPACE v6.
- **Hisense**. Elige Roku o Android según el sistema instalado. No se implementa el protocolo MQTT propietario de VIDAA. No sirven los pasos de Android en una TV solo VIDAA.
- **Fire TV**. No hay adaptador directo para Fire OS. El control mediante depuración ADB concedería permisos de consola innecesarios. No actives depuración para esta aplicación. Puedes manejar la TV anfitriona compatible y seleccionar el HDMI correspondiente, sin garantía de control del Fire TV.

## Prueba doméstica reproducible

1. Anota para uso privado modelo, firmware, sistema y hora. No publiques IP, MAC, números de serie, códigos o fotografías del QR.
2. Prueba búsqueda y entrada manual por separado. Rechaza una primera solicitud si el modelo lo permite. Comprueba que no se guarde el vínculo fallido. Autoriza de nuevo.
3. En Diagnóstico actualiza estado, revisa latencia, catálogo y capacidades. Comprueba primero flechas, Inicio y una sola pulsación de volumen. Distingue respuesta de red de efecto físico. Prueba después texto con el cuadro de búsqueda de la TV activo.
4. Abre una aplicación instalada. Crea una rutina de Inicio a un minuto, cierra el navegador y verifica el resultado en la TV. Mantén el servidor encendido.
5. Desconecta temporalmente la TV de la red. Verifica el error y restaura la red. El sondeo se repite aproximadamente cada 30 segundos. Si cambia la IP usa Dispositivos → Editar → Cambiar IP o volver a vincular. No se reasignan credenciales automáticamente.
6. Comprueba apagado, reposo y WoL al final. Verifica con una segunda TV que los modelos que solo alternan la energía quedan excluidos del apagado conjunto.
