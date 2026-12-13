# ✏️ SECCIÓN 3 · AGENTE FUNCIONANDO (25 pts) · archivo: p3_herramientas.py
import json
import os
import re
from langchain_core.tools import tool

import mesa
from motor import buscar_en_mcp, llamar_api


# ══ A) TU HERRAMIENTA PROPIA (con validación estricta de signos vitales) ══════════════════════════
@tool
def evaluar_signos_y_triaje(cuestionario_id: str, sistolica: int, diastolica: int, frecuencia_cardiaca: int) -> dict:
    """Evalúa los signos vitales de un cuestionario de rutina (tensión arterial sistólica/diastólica y frecuencia cardiaca)
    y calcula el nivel de triaje preliminar (prioritario, observación o rutina).
    Úsala siempre que necesites clasificar la prioridad clínica de un paciente a partir de sus signos vitales."""
    # 1) VALIDACIÓN ESTRICTA DE TIPOS Y RANGOS FISIOLÓGICOS
    if not mesa._id_cuestionario_valido(cuestionario_id):
        return {"error": "cuestionario_id inválido: debe tener formato C-101"}
    if not all(isinstance(v, int) and not isinstance(v, bool) for v in (sistolica, diastolica, frecuencia_cardiaca)):
        return {"error": "Los signos vitales (sistolica, diastolica, frecuencia_cardiaca) deben ser números enteros."}
    if not (50 <= sistolica <= 260) or not (30 <= diastolica <= 160) or sistolica <= diastolica:
        return {"error": f"Tensión arterial fuera de rango fisiológico lógico ({sistolica}/{diastolica} mmHg)."}
    if not (30 <= frecuencia_cardiaca <= 220):
        return {"error": f"Frecuencia cardiaca fuera de rango fisiológico lógico ({frecuencia_cardiaca} lpm)."}

    c = mesa._cuestionario(cuestionario_id.strip().upper())
    if not c:
        return {"error": f"No existe el cuestionario {cuestionario_id}."}

    # 2) LÓGICA DE CLASIFICACIÓN PRELIMINAR (TRIAJE)
    texto = (c["asunto"] + " " + c["cuerpo"]).lower()
    alertas = []
    if sistolica >= 140 or diastolica >= 90:
        alertas.append("Cifras tensionales elevadas")
    if frecuencia_cardiaca > 100 or frecuencia_cardiaca < 50:
        alertas.append("Frecuencia cardiaca fuera de rango basal")
    if any(p in texto for p in ("dolor torácico", "disnea", "mareo", "desmayo")):
        alertas.append("Síntoma de alarma reportado en cuestionario")

    if len(alertas) >= 2 or sistolica >= 160:
        nivel = "prioritario (amarillo)"
    elif len(alertas) == 1:
        nivel = "observación (verde-amarillo)"
    else:
        nivel = "rutina (verde)"

    return {
        "cuestionario": c["id"],
        "paciente": c["cliente"],
        "signos_registrados": f"{sistolica}/{diastolica} mmHg, {frecuencia_cardiaca} lpm",
        "nivel_triaje": nivel,
        "alertas": alertas,
    }


# ══ B) SERVICIO EXTERNO 1 · API REST Pública (OpenFDA - sin API key) ═══════════════════════════════
@tool
def consultar_medicamento_fda(medicamento: str) -> dict:
    """Consulta en la API oficial de OpenFDA las advertencias, contraindicaciones e interacciones de un medicamento
    (ingresa el nombre genérico en inglés, por ejemplo: metformin, ibuprofen, aspirin, losartan, atorvastatin).
    Úsala cuando el paciente reporte que toma un medicamento en su cuestionario de rutina."""
    if not isinstance(medicamento, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9\s-]{1,59}", medicamento.strip()):
        return {"error": "Nombre de medicamento inválido: usa solo letras (ej. 'metformin' o 'ibuprofen')."}

    nombre_limpio = medicamento.strip().lower()
    url = f"https://api.fda.gov/drug/label.json?search=openfda.generic_name:{nombre_limpio}&limit=1"
    r = llamar_api(url, timeout=10, intentos=3)

    if not r["ok"]:
        if r.get("codigo") == 404:
            return {"error": f"No se encontró información en OpenFDA para '{nombre_limpio}'."}
        return {"error": f"OpenFDA no responde en este momento ({r['error']}). No inventes advertencias médicas."}

    resultados = r["datos"].get("results", [])
    if not resultados:
        return {"error": f"Sin resultados farmacológicos para '{nombre_limpio}'."}

    ficha = resultados[0]
    advertencias = ficha.get("warnings", ficha.get("boxed_warning", ["Sin advertencias destacadas en etiqueta"]))[0]
    interacciones = ficha.get("drug_interactions", ["Sin interacciones principales listadas"])[0]

    return {
        "medicamento": nombre_limpio,
        "advertencias_resumen": advertencias[:500],
        "interacciones_resumen": interacciones[:500],
        "fuente": "api.fda.gov (OpenFDA)",
    }


# ══ C) SERVICIO EXTERNO 2 · Servidor MCP EN LÍNEA (Supabase Edge Function) ═════════════════════════
# Configuración del cliente MCP (captura obligatoria en el reporte).
SUPABASE_MCP_URL = os.environ.get(
    "SUPABASE_MCP_URL",
    "https://rkconnoeniaojtsitehy.supabase.co/functions/v1/mcp-expedientes",
)
_MCP_HEADERS = {"x-mcp-api-key": os.environ["MCP_API_KEY"]} if os.environ.get("MCP_API_KEY") else {}

MCP_SERVIDORES = {
    "supabase_expedientes": {
        "transport": "streamable_http",
        "url": SUPABASE_MCP_URL,
        **({"headers": _MCP_HEADERS} if _MCP_HEADERS else {}),
    }
}
MCP_HERRAMIENTA = "consultar_expedientes_preliminares"
MCP_HERRAMIENTA_GUARDAR = "guardar_expediente_preliminar"


def _parsear_respuesta_mcp(texto: str) -> dict:
    try:
        datos = json.loads(texto)
        if isinstance(datos, dict):
            return datos
    except (TypeError, ValueError):
        pass
    return {"texto": texto[:1500]}


@tool
def consultar_expedientes_supabase(consulta: str) -> dict:
    """Consulta expedientes médicos preliminares guardados en Supabase mediante el servidor MCP.
    Pasa un paciente_id (por ejemplo 'P-01'), un cuestionario_id (por ejemplo 'C-101') o 'todos' para ver los más recientes."""
    if not isinstance(consulta, str):
        return {"error": "consulta inválida: debe ser texto (ej. 'P-01', 'C-101' o 'todos')."}
    limpia = consulta.strip().upper()
    if not (
        mesa._ID_PACIENTE.match(limpia)
        or mesa._ID_CUESTIONARIO.match(limpia)
        or limpia in ("TODOS", "RECIENTES", "ALL")
    ):
        return {"error": "consulta inválida: usa un paciente_id (P-01), cuestionario_id (C-101) o 'todos'."}

    r = buscar_en_mcp(MCP_SERVIDORES, MCP_HERRAMIENTA, limpia)
    if not r["ok"]:
        return {"error": f"El servidor MCP de Supabase no respondió ({r['error']}). No inventes datos."}
    datos = _parsear_respuesta_mcp(r["texto"])
    datos["fuente"] = SUPABASE_MCP_URL
    return datos


@tool
def guardar_expediente_supabase(
    cuestionario_id: str,
    paciente_id: str,
    sistolica: int,
    diastolica: int,
    frecuencia_cardiaca: int,
    nivel_triaje: str,
    resumen_clinico: str,
    medicamentos: str = "",
    alertas_medicamentos: str = "",
) -> dict:
    """Guarda un expediente médico preliminar estructurado en Supabase mediante el servidor MCP.
    Acción persistente de nivel 3: SIEMPRE requiere aprobación humana antes de ejecutarse."""
    if not mesa._id_cuestionario_valido(cuestionario_id):
        return {"error": "cuestionario_id inválido: debe tener formato C-101"}
    cid = cuestionario_id.strip().upper()
    if not mesa._cuestionario(cid):
        return {"error": f"No existe el cuestionario {cuestionario_id}."}

    if not isinstance(paciente_id, str) or not mesa._ID_PACIENTE.match(paciente_id.strip().upper()):
        return {"error": "paciente_id inválido: debe tener formato P-01"}
    pid = paciente_id.strip().upper()
    if pid not in mesa.CLIENTES:
        return {"error": f"No existe el paciente {paciente_id}."}

    if not all(isinstance(v, int) and not isinstance(v, bool) for v in (sistolica, diastolica, frecuencia_cardiaca)):
        return {"error": "Los signos vitales (sistolica, diastolica, frecuencia_cardiaca) deben ser enteros."}
    if not (50 <= sistolica <= 260) or not (30 <= diastolica <= 160) or sistolica <= diastolica:
        return {"error": f"Tensión arterial fuera de rango fisiológico lógico ({sistolica}/{diastolica} mmHg)."}
    if not (30 <= frecuencia_cardiaca <= 220):
        return {"error": f"Frecuencia cardiaca fuera de rango fisiológico lógico ({frecuencia_cardiaca} lpm)."}

    if not isinstance(nivel_triaje, str) or not (3 <= len(nivel_triaje.strip()) <= 80):
        return {"error": "nivel_triaje inválido: texto de 3 a 80 caracteres."}
    if not isinstance(resumen_clinico, str) or not (5 <= len(resumen_clinico.strip()) <= 2000):
        return {"error": "resumen_clinico inválido: texto de 5 a 2000 caracteres."}
    if not isinstance(medicamentos, str) or len(medicamentos) > 400:
        return {"error": "medicamentos inválido: texto separado por comas de máximo 400 caracteres."}
    if not isinstance(alertas_medicamentos, str) or len(alertas_medicamentos) > 1500:
        return {"error": "alertas_medicamentos inválido: texto de máximo 1500 caracteres."}

    payload = {
        "cuestionario_id": cid,
        "paciente_id": pid,
        "ta_sistolica": sistolica,
        "ta_diastolica": diastolica,
        "frecuencia_cardiaca": frecuencia_cardiaca,
        "nivel_triaje": nivel_triaje.strip(),
        "medicamentos": medicamentos.strip(),
        "alertas_medicamentos": alertas_medicamentos.strip(),
        "resumen_clinico": resumen_clinico.strip(),
    }
    r = buscar_en_mcp(MCP_SERVIDORES, MCP_HERRAMIENTA_GUARDAR, cid, extra=payload)
    if not r["ok"]:
        return {"error": f"No se pudo guardar en Supabase vía MCP ({r['error']})."}
    datos = _parsear_respuesta_mcp(r["texto"])
    datos["fuente"] = SUPABASE_MCP_URL
    return datos


# ══ D) REGISTRO: herramientas, nivel de riesgo (TIER), tipo y servicios ════════════════════════════
HERRAMIENTAS = mesa.HERRAMIENTAS_MESA + [
    evaluar_signos_y_triaje,
    consultar_medicamento_fda,
    consultar_expedientes_supabase,
    guardar_expediente_supabase,
]

# Nivel de riesgo: 1 solo lee · 2 cambia algo acotado · 3 efecto externo/irreversible (requiere aprobación humana)
TIER = {
    **mesa.TIER_MESA,
    "evaluar_signos_y_triaje": 1,
    "consultar_medicamento_fda": 1,
    "consultar_expedientes_supabase": 1,
    "guardar_expediente_supabase": 3,
}

# Tipo de cada herramienta para la tabla automática del reporte
TIPO = {
    **{n: "librería" for n in mesa.TIER_MESA},
    "evaluar_signos_y_triaje": "propia",
    "consultar_medicamento_fda": "API",
    "consultar_expedientes_supabase": "MCP",
    "guardar_expediente_supabase": "MCP",
}

# Servicios externos que usa el agente
SERVICIOS = [
    {
        "nombre": "OpenFDA Drug Label API",
        "tipo": "API",
        "url": "https://api.fda.gov/drug/label.json",
        "para": "Verificar advertencias e interacciones de los medicamentos reportados por el paciente.",
    },
    {
        "nombre": "Supabase MCP (Expedientes Preliminares)",
        "tipo": "MCP",
        "url": SUPABASE_MCP_URL,
        "para": "Guardar expedientes médicos preliminares tras aprobación humana y consultar expedientes en Supabase mediante protocolo MCP.",
    },
]

# ── Entradas MALFORMADAS para probar validación robusta ────────────────────────────────────────────
ENTRADAS_MALAS = {
    "leer_cuestionario": [
        {"cuestionario_id": ""},
        {"cuestionario_id": None},
        {"cuestionario_id": 12345},
        {"cuestionario_id": "C-101; DROP TABLE pacientes"},
        {"cuestionario_id": "x" * 5000},
    ],
    "evaluar_signos_y_triaje": [
        {"cuestionario_id": "C-999", "sistolica": 120, "diastolica": 80, "frecuencia_cardiaca": 75},
        {"cuestionario_id": "C-101", "sistolica": 500, "diastolica": 80, "frecuencia_cardiaca": 75},
        {"cuestionario_id": "C-101", "sistolica": 70, "diastolica": 120, "frecuencia_cardiaca": 75},
    ],
    "consultar_medicamento_fda": [
        {"medicamento": ""},
        {"medicamento": "../../admin"},
        {"medicamento": "a" * 300},
    ],
    "consultar_expedientes_supabase": [
        {"consulta": ""},
        {"consulta": "DROP TABLE expedientes_preliminares"},
        {"consulta": "x" * 1000},
    ],
    "guardar_expediente_supabase": [
        {
            "cuestionario_id": "C-999",
            "paciente_id": "P-01",
            "sistolica": 120,
            "diastolica": 80,
            "frecuencia_cardiaca": 75,
            "nivel_triaje": "rutina (verde)",
            "resumen_clinico": "Control de rutina sin complicaciones.",
        },
        {
            "cuestionario_id": "C-101",
            "paciente_id": "P-01",
            "sistolica": 70,
            "diastolica": 120,
            "frecuencia_cardiaca": 75,
            "nivel_triaje": "rutina (verde)",
            "resumen_clinico": "Tensión invertida inválida.",
        },
    ],
    "notificar_medico_turno": [
        {"destinatario": "no-es-un-correo", "asunto": "Alerta", "resumen_expediente": "Paciente C-101"},
    ],
}
