# Pista — Execution Evidence

This document records selected observations from manual executions and automated tests. Terminal excerpts retain their original Spanish. All educational scenarios use fictitious inputs.

## 1. Multimodal input and pedagogical behavior

Inputs: [synthetic exercise image](samples/fractions.png) and [synthetic audio question](samples/question.wav).

```text
[demo-001] Tú: /image samples/fractions.png
Imagen adjuntada: fractions.png
[demo-001] Tú: /audio samples/question.wav
Audio adjuntado: question.wav
[demo-001] Tú: Ayúdame a explicar este ejercicio teniendo en cuenta la dificultad que te he comentado en el audio, sin darle la solución.
```

Selected response excerpt:

> Las fracciones tienen denominadores distintos porque los trozos no son del mismo tamaño. No podemos sumar directamente cuartos con quintos, igual que no sumaríamos piezas grandes con piezas pequeñas sin ponerlas primero en una unidad común.

Pista suggested equivalent fractions with denominator twenty and visual representations without revealing the final answer. The response combined the exercise with the learning difficulty described in the audio.

## 2. Conversation memory and isolation

```text
[demo-001] Tú: /thread demo-002
Conversación activa: demo-002
[demo-002] Tú: ¿Qué ejercicio te he mostrado anteriormente?
Pista: No me has mostrado ningún ejercicio en esta conversación.
[demo-002] Tú: /thread demo-001
Conversación activa: demo-001
[demo-001] Tú: ¿Recuerdas qué ejercicio estábamos trabajando?
Pista: Sí. Estábamos trabajando la suma **\( \frac{3}{4}+\frac{2}{5} \)**. Tu hijo sabe sumar fracciones con el mismo denominador, pero le cuesta cuando son distintos, y querías explicárselo **sin darle la solución**.
```

The second thread did not access the first thread's context. Returning to the original thread recovered information from both attachments. Automated tests additionally verify multimodal state persistence and thread isolation. Memory is process-local.

## 3. Educational resource tool

The read-only [catalog](data/educational_resources.json) contains curated educational resources.

In the manual demonstration, a request for interactive fraction resources returned:

- [Fracciones: Intro](https://phet.colorado.edu/es/simulations/fractions-intro)
- [Fracciones: Igualdades](https://phet.colorado.edu/es/simulations/fractions-equality)

```text
[demo-001] Tú: ¿Tienes algún recurso interactivo en tu catálogo para aprender logaritmos?
Pista: Ahora mismo, el catálogo no contiene recursos interactivos sobre logaritmos.
```

These responses are consistent with the catalog. Automated graph tests verify actual tool routing, empty results and validation errors; the terminal does not expose internal tool traces.

## 4. Text-to-speech

The [generated WAV response](outputs/response.wav) is retained from an earlier manual execution. It can be played directly without an API call. The `/tts` command generates audio from the latest assistant response. The text preparation step limits the spoken script to three sentences; generative audio does not guarantee verbatim delivery.

## 5. Background research

### Previous execution A — Christmas mathematics itinerary

[Saved report and cited sources](outputs/research.json).

The request asked for free Spanish-language mathematics resources for the first year of secondary school and a two-week Christmas study itinerary. The initial polling window ended while the task was pending. The `/research-status` command subsequently retrieved the completed report. A follow-up question requested three fraction resources from that report; Pista reused the existing findings without initiating another investigation.

### Previous execution B — Integer resources

[Saved report and cited sources](outputs/research_integers.json).

The second real execution validated progress feedback and completion within the initial polling window.

```text
[research-002] Tú: Realiza una investigación en profundidad sobre tres recursos educativos gratuitos en español para reforzar los números enteros en 1.º de ESO. Compara sus ventajas y limitaciones e incluye las fuentes consultadas.
Iniciando investigación en profundidad...
Investigación iniciada correctamente.
Consultando el estado de la investigación...
La investigación sigue en curso...
La investigación sigue en curso...
La investigación sigue en curso...
Investigación guardada: outputs/research.json
```

The report compared Aulaprende, Xunta de Galicia and GeoGebra/INTEF. The output was subsequently retained under a separate filename.

### Reviewing previous results without API calls

From the project directory, in PowerShell:

```powershell
$report = Get-Content outputs/research.json -Raw -Encoding UTF8 | ConvertFrom-Json
$report.result
$report.sources | Format-Table -AutoSize
```

Use `outputs/research_integers.json` to review the second report. These are previous real executions, not live research or simulated results. No additional research is needed for the demonstration. The application writes new completed reports to `outputs/research.json`; preserve the existing file before running new research.

## 6. Automated verification

Recorded result from the final regression run:

```text
94 passed in 1.67s
```

Run locally with `uv run pytest -v`.

| Test module | Coverage |
| --- | --- |
| `tests/test_graph.py` | Direct responses, memory, multimodal state, tool routing, research checkpointing, duplicate prevention, failure handling and resumption |
| `tests/test_main.py` | CLI commands, attachment handling and audio errors |
| `tests/test_multimodal.py` | Image formats, audio validation, transcription and audio generation |
| `tests/test_research.py` | Research creation, retrieval, polling limits, HTTP timeouts and citation extraction |
| `tests/test_tools.py` | Catalog lookup and argument validation |

Research failure and timeout scenarios are tested with controlled responses, not additional paid investigations. Polling exhaustion does not cancel the remote task. The configured polling window is 120 seconds with at most 30 attempts. The automated suite uses mocked provider interactions; the saved reports and audio are evidence of real executions.
