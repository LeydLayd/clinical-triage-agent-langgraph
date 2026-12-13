# ✏️ SECCIÓN 1 · PROBLEMA Y ALCANCE (15 pts) · archivo: p1_alcance.py

PROYECTO = {
    # ── Nombre corto del proyecto
    "nombre": "Asistente de Triaje y Expediente Médico Preliminar",

    # ── Situación, brecha, impacto y necesidad
    "situacion": "En una clínica de atención primaria, el personal de enfermería realiza cuestionarios de rutina y captura signos vitales a mano antes de que el paciente pase a consulta.",
    "brecha":    "Transcribir las respuestas, verificar los medicamentos que toma el paciente y estructurar el expediente preliminar toma entre 15 y 20 minutos por consulta y suele tener omisiones.",
    "impacto":   "Se generan cuellos de botella en la sala de espera y el médico recibe expedientes incompletos o sin alertas claras sobre medicamentos actuales.",
    "necesidad": "Un agente que realice la entrevista de rutina, valide signos vitales, consulte alertas de medicamentos reportados y genere un expediente preliminar para guardarlo en base de datos solo tras aprobación humana.",

    # ── 3 tareas verificables: (tarea, ¿requiere aprobación humana?, razón)
    "tareas": [
        ("Valida los signos vitales del cuestionario de rutina y calcula el nivel de triaje preliminar", False, ""),
        ("Consulta en la API de OpenFDA las advertencias e interacciones de los medicamentos que reporta el paciente", False, ""),
        ("Guarda el expediente preliminar estructurado en Supabase mediante el servidor MCP", True,
         "Escribir un registro clínico en la base de datos es persistente; un dato erróneo de alergias o medicación puede afectar la atención médica."),
    ],

    # ── Lo que el agente NO hace
    "no_hace": [
        "No emite diagnósticos médicos ni prescribe tratamientos o dosis.",
        "No guarda ni sobrescribe expedientes en Supabase sin aprobación explícita del personal de salud.",
        "No inventa información farmacológica ni signos vitales: si la API externa no responde o falta un dato, lo reporta.",
    ],

    # ── Requisitos funcionales y no funcionales
    "requisitos_funcionales": [
        "Recopilar y validar datos básicos del cuestionario de rutina y signos vitales.",
        "Evaluar el nivel de prioridad clínica (triaje) mediante una herramienta propia con validación estricta.",
        "Consultar información oficial de medicamentos reportados usando una API REST externa (OpenFDA).",
        "Registrar el expediente preliminar en Supabase a través de un servidor MCP únicamente tras aprobación humana.",
    ],
    "requisitos_no_funcionales": [
        "Responder cada turno de entrevista en menos de 20 segundos utilizando el modelo gratuito de Gemini.",
        "Mantener el estado de la entrevista por hilo y recordar preferencias del profesional de salud entre reinicios.",
        "Seguridad y privacidad: redacción automática de CURP y teléfonos en los logs, y cero llaves expuestas en el repositorio.",
    ],
}

# ── Enlace de TU repositorio de GitHub (actualizar en la Etapa 7)
ENLACE_REPO = "https://github.com/LeydLayd/clinical-triage-agent-langgraph"
