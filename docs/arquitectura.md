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
