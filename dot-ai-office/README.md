# DOT AI — Oficina de Inteligencia

Interfaz liviana y aislada para operar el motor Agentic ya existente en DOT.

## Qué hace esta versión

- Consulta `GET /api/fuentes/agentic/status` para verificar el motor y sus capacidades declaradas.
- Ejecuta análisis mediante `POST /api/fuentes/agentic`.
- Ofrece tres perfiles de misión: Director integral, Satelital y Agua/Hidrología.
- Solicita coordenadas y una instrucción en lenguaje natural.
- Presenta hallazgos, métricas, recomendaciones, advertencias y evidencias devueltas por el motor.
- Mantiene un historial local de hasta 20 misiones en el navegador (localStorage). No crea registros en el servidor.

## Cómo conectar

1. Abrir la oficina desde un entorno servido por el mismo dominio de la API DOT, o pegar en **Dirección base de la API DOT** el origen HTTPS del despliegue activo.
2. Presionar **Comprobar conexión**. Se consulta `/api/fuentes/agentic/status`.
3. Ingresar latitud y longitud, elegir el perfil y escribir la misión.
4. Presionar **Ejecutar misión en DOT**. Se envía JSON con `lat`, `lon` y `prompt` al endpoint existente `/api/fuentes/agentic`.

No se fija una URL de producción en el código para evitar apuntar accidentalmente a un despliegue incorrecto. Si la API no permite solicitudes desde el origen de esta página, el navegador informará un error CORS; en ese caso, servir la interfaz desde el mismo dominio es la opción recomendada.

## Qué significa cada agente hoy

- **Director DOT**: perfil de instrucciones para el análisis integral del motor `agentic_engine.py`.
- **Satelital**: prioriza la intención de pasturas y el catálogo de escenas disponible en el motor. No debe interpretarse como cálculo de NDVI raster ni clasificación de cultivos.
- **Hidrológico**: prioriza la intención agua y los conectores de lluvia/caudal. El caudal de GloFAS es modelado, no una lectura de nivel hidrométrico local.

Son perfiles de trabajo sobre el motor actual, no agentes LLM autónomos, procesos persistentes ni trabajadores en segundo plano. El motor actual usa reglas y conectores; las consultas se ejecutan durante la petición HTTP.

## Seguridad y límites

- No se agregaron dependencias, credenciales, tablas ni servicios pagos.
- La interfaz no guarda ni modifica lotes, archivos o configuración del servidor.
- Las coordenadas y la instrucción se envían a la API DOT al ejecutar una misión.
- El historial queda en el almacenamiento local del navegador y puede borrarse desde la configuración del navegador.
- Las consultas quedan sujetas a los límites de frecuencia y disponibilidad de los conectores ya existentes.
- No se incluyó generación de informes PDF ni acciones externas en esta interfaz.

## Próximos pasos antes de producción

1. Probar la interfaz contra el dominio activo correcto.
2. Servirla en el mismo dominio o revisar CORS de forma restrictiva.
3. Validar con coordenadas de prueba en distintas cuencas.
4. Añadir ejecución asíncrona persistente solo si hace falta y con infraestructura existente/gratuita.
5. Incorporar LLM/orquestación autónoma únicamente tras definir presupuesto, límites, auditoría y aprobación humana.

Abrir `index.html` para inspeccionar la interfaz. No requiere instalación.
