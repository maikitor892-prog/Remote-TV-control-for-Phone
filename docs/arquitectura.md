# Decisión y plan previo

Un único proceso FastAPI sirve React/TypeScript compilado y la API en el mismo origen. Una página HTML sin compilación reduciría la instalación, pero perderíamos comprobación estática del contrato y componentes reutilizables. Tailwind para utilidades, CSS para el mando. SQLite evita otro servicio. No hacen falta Redis, un intermediario MQTT ni una cuenta en Internet. Un único trabajador controla sesiones de TV y planificador. La API REST recibe órdenes y WebSocket notifica cambios para que todos los mandos actualicen sus datos.

1. Configuración de red, persistencia, identidad y contrato de capacidades.
2. Descubrimiento bajo petición, validación de IP y autorización explícita.
3. Probar primero Roku ECP con HTTP simulado. Extender mediante clientes independientes según el sistema real. Estudiados rokuecp, pybravia, aiowebostv, androidtvremote2, samsungtvws, ha-philipsjs, hisensetv y androidtv.
4. PWA adaptable, accesos, diagnóstico y estados de fallo.
5. Secuencias y temporizadores persistentes con exclusión por TV.
6. Reglas multilingües y entrada local opcional.
7. Revisar sesiones, límites, secretos, orígenes, destinos y registros.
8. Simuladores, pruebas de navegador y CI.
9. Instalación nativa, Docker, matriz y comprobaciones domésticas.

Riesgos principales: cambios de firmware, autorización interactiva, suspensiones profundas, respuestas de red no fiables, credenciales en protocolos sin TLS, duplicar órdenes al reintentar, diferencias de hora local y permisos HTTPS del navegador. Evitar redirecciones y URL libres. No reintentar acciones con resultado incierto. No usar depuración ADB, claves de terceros ni credenciales de fábrica. No confundir aceptación de una orden con un cambio físico.

## Implementación y API

El proceso se inicia con python -m backend desde la raíz. backend/main.py crea la aplicación y su ciclo de vida. backend/hub.py mantiene una exclusión por dispositivo, guarda las capacidades derivadas de la vinculación y serializa las llamadas de usuario y de automatización. Un adaptador implementa probe, send y close. Los fabricantes que comparten sistema usan el mismo adaptador. Las respuestas y los tokens se mantienen separados. Las consultas completas se hacen al vincular y al actualizar Diagnóstico. El sondeo ligero intenta restablecer la conexión sin repetir acciones fallidas.

La especificación OpenAPI está en `/openapi.json` en la red autorizada. No se carga Swagger desde un CDN. Todas las rutas de datos requieren sesión salvo login. Para operaciones con cambios usa el Origin exacto de la URL mostrada, cabecera X-Remote con valor 1, JSON y la cookie sid que entrega login. Usa un cuerpo vacío JSON para las operaciones POST sin parámetros. No envíes credenciales en URLs.

| Método | Ruta | Entrada / resultado |
| --- | --- | --- |
| POST | /api/login, /api/logout | name y password para entrar. Invalida sid al salir |
| GET | /api/state | Dispositivos, perfil, capacidades, red, estado de rutinas y hora |
| PUT | /api/profile | last, favorites y shortcuts por usuario |
| POST | /api/discover | Búsqueda autorizada, resultados y protocolos que fallaron |
| POST | /api/pair | name, room, ip, protocol, consent verdadero, mac opcional y secret si procede. Remote v2 devuelve pin verdadero para solicitar segunda llamada con código. replace conserva el identificador de un equipo al cambiar la IP |
| PUT / DELETE | /api/devices/{uid} | Editar name, room y mac u olvidar vínculo |
| PUT | /api/devices/{uid}/packages | apps asocia identificadores de paquete Android a nombres |
| POST | /api/devices/{uid}/probe | Consulta completa |
| POST | /api/devices/{uid}/command | key y value como cadenas. Usa las keys y apps de state. El uid all solo admite off |
| POST | /api/routines | name, steps y daily en formato HH:MM o minutes. Cada paso añade device y delay en segundos a una orden |
| POST / DELETE | /api/routines/{uid} | Ejecutar o eliminar |
| POST | /api/interpret | device, text y ollama opcional. Devuelve una propuesta que debe confirmarse |
| POST | /api/voice | PCM mono int16 little-endian 16 kHz. Devuelve text |
| WS | /events | Notificación refresh sin secretos. El cliente responde ack y consulta state. Caduca con la sesión |

Los perfiles comparten TV y rutinas. Cada usuario de la casa tiene los mismos privilegios. Hasta 24 pasos por rutina. El planificador registra el inicio en SQLite antes del primer envío. Una excepción detiene los siguientes pasos. Si se reinicia el servidor se marca la secuencia como interrumpida. Las citas con más de 90 segundos de retraso se omiten. No se recuperan pasos a medias ni se ofrece ejecución exactamente una vez. Los intervalos permiten que otros mandos actúen entre pasos.

## Límites de confianza

- El servidor escucha en una sola dirección privada, ignora las cabeceras proxy y valida cliente, Host y Origin. Sin CORS abierto. Contraseñas con scrypt y sal aleatoria, sesiones opacas en memoria por 12 horas, HttpOnly, SameSite Strict y Secure con HTTPS. Reiniciar invalida las sesiones. Hay límites de tamaño, intentos y frecuencia por cliente. Los fallos se registran por clase, sin volcar datos del protocolo.
- Se aceptan direcciones IPv4 del segmento, sin nombres DNS ni URLs libres. Cada adaptador fija sus puertos y rutas. Se rechazan redirecciones HTTP y WebSocket. El XML se lee con defusedxml y hay límites de respuesta. SSDP usa M-SEARCH, incluyendo anuncios UPnP. No se siguen las URL LOCATION ni se abren puertos del router. mDNS busca servicios en la interfaz elegida. No se hace barrido de puertos.
- Los registros se cifran con Fernet. La clave se crea en el primer inicio en .data. La identidad Android se guarda en PEM local. Los participantes con acceso al directorio completo pueden leer los datos. Mantén la máquina protegida. Olvidar un equipo no revoca los permisos en la propia TV. Revócalos también allí.
- LG y Samsung fijan en la primera conexión la huella del certificado autofirmado. Verifica la IP antes de aceptar. Android depende del emparejamiento y la gestión TLS de androidtvremote2. Otros protocolos usan HTTP sin cifrar. Ni las respuestas de descubrimiento ni una IP son pruebas criptográficas de identidad. Si cambia una asignación DHCP puede ser necesario volver a vincular. No uses redes de invitados ni redes con participantes no fiables.
- La PWA no almacena sesiones en localStorage ni guarda respuestas de la API. Solo conserva la preferencia visual y recursos estáticos. Las funciones de voz y Ollama son opcionales. No hay telemetría.
