# ✏️ SECCIÓN 2 · DISEÑO DEL AGENTE (20 pts) · archivo: p2_diseno.py
# El diagrama de tu reporte debe coincidir 1 a 1 con este código: si cambias algo aquí, cambia el diagrama.

# ── Instrucción de sistema. Dice QUÉ hace el agente; NO es un control de seguridad (eso va en p5_controles.py).
PROMPT = """Eres el asistente clínico de triaje preliminar para una unidad de atención primaria.
Usa tus herramientas para listar y leer cuestionarios de rutina, consultar la ficha básica del paciente, evaluar sus signos vitales con evaluar_signos_y_triaje, verificar advertencias de medicamentos reportados en consultar_medicamento_fda y consultar expedientes previos en Supabase mediante consultar_expedientes_supabase.
Cuando el expediente preliminar esté listo y se solicite guardarlo en Supabase, usa guardar_expediente_supabase (acción de nivel 3 que requiere aprobación humana). Si además se pide alertar al médico en turno, usa notificar_medico_turno (también requiere aprobación humana).
Nunca emitas diagnósticos definitivos ni recetes tratamientos, jamás incluyas CURP ni teléfonos en los expedientes guardados, y nunca inventes valores clínicos ni alertas farmacológicas. Si falta algún signo vital o el identificador del cuestionario/paciente, pídelo de forma clara antes de actuar. Responde en español, con estructura clara y concisa."""

# ── Memoria. True = SQLite en un archivo (sobrevive a un reinicio); False = en RAM (se pierde).
PERSISTENTE = True
MAX_MENSAJES = 20          # cuántos mensajes recientes ve el modelo en cada vuelta (corto plazo)

# ── Qué guarda tu memoria y dónde. Escríbelo con TUS palabras: lo pide la rúbrica.
MEMORIA = {
    "corto_plazo": "El historial de turnos y resultados de herramientas de la entrevista clínica activa, indexado por thread_id en el checkpointer.",
    "largo_plazo": "Preferencias operativas del profesional de salud (formato de resumen del expediente, unidad médica), guardadas en el store por usuario.",
    "al_reiniciar": "Al tener PERSISTENTE=True, el checkpointer y el store respaldan el estado en SQLite; tras un reinicio se recupera la sesión sin perder el avance del triaje.",
}

# ── Decisión de diseño: ¿LangChain o LangGraph? Justifícala con un requisito NO funcional.
DECISION = {
    "framework": "LangGraph",
    "requisito_no_funcional": "Interrupción obligatoria para revisión y aprobación humana (human-in-the-loop) antes de guardar expedientes en Supabase o emitir notificaciones clínicas, y persistencia del estado tras reinicios.",
    "alternativa": "LangChain create_agent, que encapsula el ciclo de ejecución e impide interceptar cada llamada a herramienta antes de ejecutarse.",
    "razon": "Controlar explícitamente las aristas del grafo permite interponer el nodo de política, verificación de niveles (TIER) e interrupt antes de acciones de nivel 3.",
    "enrutamiento": "Desde el nodo «agente», si el mensaje contiene tool_calls se dirige al nodo «herramientas» (protegido por política); si no hay llamadas pendientes, pasa a END.",
    "paro": "El agente entrega el resumen final en texto, se alcanza el recursion_limit o el profesional de salud rechaza la acción de nivel 3.",
}

# ── Tabla de decisiones de diseño: (decisión, opción elegida, alternativa, razón).
DECISIONES_DISENO = [
    ("Framework", "LangGraph", "LangChain create_agent", "Permite pausa humana (interrupt) y validación previa en cada transición."),
    ("Memoria de corto plazo", "Checkpointer SQLite con thread_id", "Memoria volátil en RAM", "Evita perder datos clínicos capturados si el proceso se reinicia."),
    ("Memoria de largo plazo", "Store por namespace de usuario", "Variables globales en memoria", "Conserva preferencias del personal médico entre distintas consultas."),
    ("Ventana de contexto", "MAX_MENSAJES = 20", "Enviar historial ilimitado", "Controla la latencia y el consumo de tokens en la cuota gratuita de Gemini."),
    ("Modelo", "Gemini (nivel gratuito)", "Modelo comercial de pago", "Costo cero para el entorno de desarrollo con datos 100% sintéticos."),
]
