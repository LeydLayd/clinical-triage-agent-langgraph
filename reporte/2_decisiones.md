| Decisión | Opción elegida | Alternativa | Razón |
|---|---|---|---|
| Framework | LangGraph | LangChain create_agent | Permite pausa humana (interrupt) y validación previa en cada transición. |
| Memoria de corto plazo | Checkpointer SQLite con thread_id | Memoria volátil en RAM | Evita perder datos clínicos capturados si el proceso se reinicia. |
| Memoria de largo plazo | Store por namespace de usuario | Variables globales en memoria | Conserva preferencias del personal médico entre distintas consultas. |
| Ventana de contexto | MAX_MENSAJES = 20 | Enviar historial ilimitado | Controla la latencia y el consumo de tokens en la cuota gratuita de Gemini. |
| Modelo | Gemini (nivel gratuito) | Modelo comercial de pago | Costo cero para el entorno de desarrollo con datos 100% sintéticos. |