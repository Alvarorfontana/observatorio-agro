# DOT AI — Oficina de Inteligencia (prototipo)

Esta carpeta contiene una interfaz aislada y liviana para explorar la futura oficina de agentes de DOT.

## Alcance de esta entrega
- HTML/CSS/JavaScript nativo, sin dependencias ni frameworks.
- No incorpora imágenes, modelos, bases de datos, credenciales ni servicios externos.
- No modifica el dashboard ni el backend existente.
- Permite preparar una instrucción en la interfaz para probar el flujo visual.
- La instrucción es solo demostrativa: **no se ejecuta ni se envía a agentes**.

## Próxima etapa técnica
Antes de conectar tareas reales:
1. Inventariar y probar los endpoints actuales de DOT y sus contratos.
2. Definir un registro persistente de tareas y eventos.
3. Implementar un ejecutor asíncrono con reintentos, límites y trazabilidad.
4. Conectar primero el agente hidrológico y el satelital a herramientas existentes.
5. Añadir permisos y aprobación humana para acciones externas.
6. Incorporar el dashboard a la navegación de DOT solo después de pruebas y autorización.

## Visualización
Abrir `index.html` en un navegador. No requiere instalación.
