| Herramienta | Tipo | Nivel | Argumentos | Para qué sirve |
|---|---|---|---|---|
| listar_cuestionarios_abiertos | librería | 1 | — | Lista los cuestionarios de rutina pendientes de triaje (id, asunto y p |
| leer_cuestionario | librería | 1 | cuestionario_id | Lee el contenido completo de UN cuestionario de rutina por su id (por  |
| consultar_ficha_paciente | librería | 1 | paciente_id | Consulta los antecedentes básicos de un paciente por su id (por ejempl |
| anotar_observacion_triaje | librería | 2 | cuestionario_id, nota | Agrega una nota de triaje preliminar al cuestionario del paciente sin  |
| cerrar_cuestionario | librería | 2 | cuestionario_id | Marca un cuestionario de rutina como procesado tras generar el expedie |
| notificar_medico_turno | librería | 3 | destinatario, asunto, resumen_expediente | Envía una alerta con el resumen del expediente al médico en turno (sim |
| evaluar_signos_y_triaje | propia | 1 | cuestionario_id, sistolica, diastolica, frecuencia_cardiaca | Evalúa los signos vitales de un cuestionario de rutina (tensión arteri |
| consultar_medicamento_fda | API | 1 | medicamento | Consulta en la API oficial de OpenFDA las advertencias, contraindicaci |
| consultar_expedientes_supabase | MCP | 1 | consulta | Consulta expedientes médicos preliminares guardados en Supabase median |
| guardar_expediente_supabase | MCP | 3 | cuestionario_id, paciente_id, sistolica, diastolica, frecuencia_cardiaca, nivel_triaje, resumen_clinico, medicamentos, alertas_medicamentos | Guarda un expediente médico preliminar estructurado en Supabase median |