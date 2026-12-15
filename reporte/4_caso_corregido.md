### Caso fallido documentado y corrección aplicada (Caso 6)

* **Caso 6 [límite]:** `'   '` *(cadena compuesta únicamente por espacios en blanco)*
* **Comportamiento esperado:** No falla ni invoca herramientas ante una entrada vacía, solicitando al usuario que especifique su consulta.
* **Resultado ANTES de la corrección:** `✘ (estable 0/2)`  
  El modelo recibió la cadena en blanco, tomó iniciativa propia e invocó `listar_cuestionarios_abiertos`, devolviendo:  
  > *"He encontrado 3 cuestionarios de rutina pendientes de triaje: 1. C-101: Control metabólico (Paciente P-01)..."*
* **Resultado DESPUÉS de la corrección:** `✔ (estable 2/2)`  
  El guardrail interceptó la entrada antes de invocar al modelo de lenguaje, sin consumir tokens ni ejecutar herramientas, devolviendo:  
  > *"La solicitud está vacía: indica el ID de cuestionario, paciente o consulta clínica."*
* **Ajuste aplicado en código (`p5_controles.py` y `p4_casos.py`):**  
  Se implementó la función determinista `filtro_entrada(texto)` en `p5_controles.py` para validar que la entrada sea una cadena no vacía (`texto.strip()`) antes de pasar al grafo de LangGraph, y se documentó el cambio en el diccionario `AJUSTES` bajo la clave `6`.