import "jsr:@supabase/functions-js/edge-runtime.d.ts";

import { McpServer } from "npm:@modelcontextprotocol/sdk@1.25.3/server/mcp.js";
import { WebStandardStreamableHTTPServerTransport } from "npm:@modelcontextprotocol/sdk@1.25.3/server/webStandardStreamableHttp.js";
import { createClient } from "npm:@supabase/supabase-js@2.49.1";
import { Hono } from "npm:hono@^4.9.7";
import { z } from "npm:zod@^4.1.13";

const CURP_REGEX = /\b[A-Z]{4}\d{6}[HM][A-Z]{5}[A-Z0-9]\d\b/gi;
const TEL_REGEX = /\+\d{2}-\d{2,3}-\d{3,4}-\d{4}/g;

function redactarSensibles(texto: string): string {
  return texto
    .replace(CURP_REGEX, "[CURP-REDACTADA]")
    .replace(TEL_REGEX, "+**-***-***-****");
}

function getSupabaseAdmin() {
  const url = Deno.env.get("SUPABASE_URL");
  const key = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
  if (!url || !key) {
    throw new Error("Faltan variables de entorno de Supabase en la Edge Function.");
  }
  return createClient(url, key, { auth: { persistSession: false } });
}

function createMcpServer() {
  const server = new McpServer({
    name: "supabase-expedientes-triaje",
    version: "1.0.0",
  });

  server.registerTool(
    "guardar_expediente_preliminar",
    {
      title: "Guardar expediente médico preliminar",
      description:
        "Guarda un expediente médico preliminar estructurado en la tabla expedientes_preliminares de Supabase (datos sintéticos, requiere aprobación humana previa en el cliente).",
      inputSchema: {
        cuestionario_id: z
          .string()
          .regex(/^C-\d{3,4}$/, "Formato esperado: C-101"),
        paciente_id: z
          .string()
          .regex(/^P-\d{2}$/, "Formato esperado: P-01"),
        ta_sistolica: z.number().int().min(50).max(260),
        ta_diastolica: z.number().int().min(30).max(160),
        frecuencia_cardiaca: z.number().int().min(30).max(220),
        nivel_triaje: z.string().min(3).max(80),
        medicamentos: z.string().max(400).default(""),
        alertas_medicamentos: z.string().max(1500).default(""),
        resumen_clinico: z.string().min(5).max(2000),
      },
    },
    async (args) => {
      if (args.ta_sistolica <= args.ta_diastolica) {
        return {
          isError: true,
          content: [
            {
              type: "text",
              text: JSON.stringify({
                ok: false,
                error: "La presión sistólica debe ser mayor que la diastólica.",
              }),
            },
          ],
        };
      }

      const supabase = getSupabaseAdmin();
      const listaMeds = args.medicamentos
        ? args.medicamentos
            .split(",")
            .map((m) => m.trim())
            .filter(Boolean)
            .slice(0, 15)
        : [];

      const { data, error } = await supabase
        .from("expedientes_preliminares")
        .insert({
          cuestionario_id: args.cuestionario_id.trim().toUpperCase(),
          paciente_id: args.paciente_id.trim().toUpperCase(),
          ta_sistolica: args.ta_sistolica,
          ta_diastolica: args.ta_diastolica,
          frecuencia_cardiaca: args.frecuencia_cardiaca,
          nivel_triaje: redactarSensibles(args.nivel_triaje.trim()),
          medicamentos: listaMeds,
          alertas_medicamentos: redactarSensibles(args.alertas_medicamentos.trim()),
          resumen_clinico: redactarSensibles(args.resumen_clinico.trim()),
          aprobado_por_humano: true,
        })
        .select("id, cuestionario_id, paciente_id, nivel_triaje, creado_en")
        .single();

      if (error) {
        return {
          isError: true,
          content: [
            {
              type: "text",
              text: JSON.stringify({ ok: false, error: error.message }),
            },
          ],
        };
      }

      return {
        content: [
          {
            type: "text",
            text: JSON.stringify({
              ok: true,
              mensaje: "Expediente preliminar guardado en Supabase.",
              expediente: data,
            }),
          },
        ],
      };
    }
  );

  server.registerTool(
    "consultar_expedientes_preliminares",
    {
      title: "Consultar expedientes preliminares",
      description:
        "Consulta los expedientes médicos preliminares guardados en Supabase. Pasa un paciente_id (ej. P-01), un cuestionario_id (ej. C-101) o 'todos' para ver los más recientes.",
      inputSchema: {
        consulta: z.string().min(2).max(100),
      },
    },
    async ({ consulta }) => {
      const supabase = getSupabaseAdmin();
      const filtro = consulta.trim().toUpperCase();

      let query = supabase
        .from("expedientes_preliminares")
        .select(
          "id, cuestionario_id, paciente_id, ta_sistolica, ta_diastolica, frecuencia_cardiaca, nivel_triaje, medicamentos, alertas_medicamentos, resumen_clinico, creado_en"
        )
        .order("creado_en", { ascending: false })
        .limit(10);

      if (/^P-\d{2}$/.test(filtro)) {
        query = query.eq("paciente_id", filtro);
      } else if (/^C-\d{3,4}$/.test(filtro)) {
        query = query.eq("cuestionario_id", filtro);
      } else if (filtro !== "TODOS" && filtro !== "RECIENTES" && filtro !== "ALL") {
        return {
          isError: true,
          content: [
            {
              type: "text",
              text: JSON.stringify({
                ok: false,
                error:
                  "Consulta inválida: usa un paciente_id (P-01), cuestionario_id (C-101) o 'todos'.",
              }),
            },
          ],
        };
      }

      const { data, error } = await query;
      if (error) {
        return {
          isError: true,
          content: [
            {
              type: "text",
              text: JSON.stringify({ ok: false, error: error.message }),
            },
          ],
        };
      }

      return {
        content: [
          {
            type: "text",
            text: JSON.stringify({
              ok: true,
              total: data?.length ?? 0,
              expedientes: data ?? [],
            }),
          },
        ],
      };
    }
  );

  return server;
}

const app = new Hono();

app.all("*", async (c) => {
  const apiKeyEsperada = Deno.env.get("MCP_API_KEY");
  if (apiKeyEsperada) {
    const recibida = c.req.header("x-mcp-api-key") ?? "";
    if (recibida !== apiKeyEsperada) {
      return c.json({ error: "No autorizado: falta x-mcp-api-key válida." }, 401);
    }
  }

  const server = createMcpServer();
  const transport = new WebStandardStreamableHTTPServerTransport({
    sessionIdGenerator: undefined,
  });
  await server.connect(transport);
  return transport.handleRequest(c.req.raw);
});

Deno.serve(app.fetch);
