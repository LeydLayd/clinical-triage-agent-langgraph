# Asistente de Triaje y Expediente Médico Preliminar

## Problema
En una clínica de atención primaria, el personal de enfermería realiza cuestionarios de rutina y captura signos vitales a mano antes de que el paciente pase a consulta. Transcribir las respuestas, verificar los medicamentos que toma el paciente y estructurar el expediente preliminar toma entre 15 y 20 minutos por consulta y suele tener omisiones.

## Qué hace el agente
- Valida los signos vitales del cuestionario de rutina y calcula el nivel de triaje preliminar
- Consulta en la API de OpenFDA las advertencias e interacciones de los medicamentos que reporta el paciente
- Guarda el expediente preliminar estructurado en Supabase mediante el servidor MCP **(requiere aprobación humana)**

## Qué NO hace
- No emite diagnósticos médicos ni prescribe tratamientos o dosis.
- No guarda ni sobrescribe expedientes en Supabase sin aprobación explícita del personal de salud.
- No inventa información farmacológica ni signos vitales: si la API externa no responde o falta un dato, lo reporta.

## Instalación (paso a paso)
1. `python -m venv .venv`
2. Activa el entorno: `source .venv/bin/activate` (macOS/Linux) o `.venv\Scripts\activate` (Windows)
3. `pip install -r requirements.txt`
4. Copia `env_example` a `.env` y pega TU llave de Gemini (el archivo `.env` NO se sube: está en `.gitignore`)
5. **Arranque:** `python src/main.py`

## Servicios externos
| Servicio | Tipo | Para qué |
|---|---|---|
| OpenFDA Drug Label API | API | Verificar advertencias e interacciones de los medicamentos reportados por el paciente. |
| Supabase MCP (Edge Function) | MCP | Guardar expedientes médicos preliminares tras aprobación humana y consultar expedientes en Supabase mediante protocolo MCP. |

## Modelo y proveedor
Gemini (`gemini-3.1-flash-lite`), nivel gratuito.

## Estructura
`src/` código (p1 a p5 = una sección de la rúbrica cada uno) · `supabase/functions/mcp-expedientes/` servidor MCP desplegado en Supabase · `reporte/` evidencia generada · `.gitignore` · `env_example` · `requirements.txt`

## Seguridad
Ninguna llave está en el código: se leen del `.env`. Los datos son sintéticos.
