# Local PDF Search Agent 📚🤖

Un agente inteligente de búsqueda y síntesis de información en documentos PDF, ejecutado 100% en local. Este proyecto utiliza un enfoque RAG (Retrieval-Augmented Generation) diseñado específicamente para lidiar con libros técnicos extensos, resolviendo problemas comunes de alucinación y desalineación de paginación.

## 💻 Entorno y Hardware

Este proyecto está optimizado y probado para funcionar en hardware de consumo con recursos limitados:
* **Hardware:** Laptop con GPU NVIDIA GeForce RTX 3050.
* **Modelo:** `llama3-r1-8B` (DeepSeek-R1-Distill-Llama-8B).
* **Cuantización:** 4-bits (para caber en la VRAM de la RTX 3050 manteniendo un rendimiento de ~6 a 9 tokens/segundo).
* **Stack Core:** Python 3, `PyMuPDF` (fitz) para la manipulación del documento, y `Ollama` para la inferencia local.

## 🎯 Objetivo del Proyecto

El objetivo principal es construir un sistema determinista capaz de responder preguntas complejas basándose **estrictamente** en el contenido de un libro en PDF, evitando que el LLM use su conocimiento previo o invente respuestas. 

Específicamente, el proyecto busca resolver los siguientes retos del uso de LLMs locales:
1. **Saturación de Contexto:** Evitar inyectar un libro completo de 1000 páginas en la memoria del modelo.
2. **Control de Modelos R1:** Dominar las etiquetas de razonamiento (`<think>`) para evitar bucles infinitos de repetición y "amnesia" por límite de tokens.
3. **Mapeo de Paginación:** Sincronizar el índice lógico (metadatos) con las páginas absolutas reales del archivo PDF.

## 🛠️ Instalación y Configuración (Para principiantes)

Si eres nuevo en el mundo de los LLMs locales, sigue estos pasos para replicar este entorno exacto en tu máquina.

**1. Requisitos previos**
Asegúrate de tener instalados [Python 3](https://www.python.org/downloads/) y [Ollama](https://ollama.com/).

**2. Descarga del modelo cuantizado**
Descarga los pesos del modelo (en formato GGUF) directamente desde Hugging Face. Este archivo está optimizado para consumir poca memoria RAM/VRAM. Abre tu terminal y ejecuta:

```bash
wget -c https://huggingface.co/unsloth/DeepSeek-R1-Distill-Llama-8B-GGUF/resolve/main/DeepSeek-R1-Distill-Llama-8B-Q4_K_M.gguf
```

**3. Creación del modelo en Ollama**
En este repositorio encontrarás el archivo `Modelfile2`. Este archivo le da las instrucciones a Ollama sobre cómo cargar y utilizar el modelo que acabamos de descargar. Crea el modelo local ejecutando:

```bash
ollama create llama3-r1-8B -f Modelfile2
```

**4. Instalación de dependencias de Python**
Instala las librerías necesarias para leer el PDF y comunicarte con la API de Ollama:

```bash
pip install pymupdf ollama
```

## ⚙️ Arquitectura de la Estrategia (Pipeline de 3 Pasos)

El agente no lee el libro a ciegas. Sigue un flujo de trabajo automatizado imitando cómo un humano buscaría información:

1. **Paso 1 (Selección Algorítmica):** El script extrae el índice de metadatos (TOC) del PDF. El LLM analiza este índice y devuelve los números de página absoluta más relevantes para la consulta del usuario, utilizando anclaje estricto (Grounding) para evitar que adivine páginas.
2. **Paso 2 (Extracción de Contexto):** PyMuPDF navega a las páginas absolutas seleccionadas y extrae el texto exacto, aplicando lectura por bloques (*chunking*) para asegurar que las secciones no se corten.
3. **Paso 3 (Síntesis Final):** Se inyecta el texto real extraído en el prompt final. El modelo tiene prohibido usar conocimiento externo y sintetiza la respuesta basándose únicamente en la evidencia provista.

*Nota: Todo el proceso, incluyendo el flujo de pensamiento oculto del modelo, se registra en un archivo `extraccion_pdf.log` para auditoría y depuración.*

## 📈 Resultados Obtenidos

Hasta la fecha, el pipeline ha demostrado ser altamente efectivo en libros de ingeniería matemática pesada (ej. Métodos Numéricos):

* **Precisión de Extracción:** Logró identificar correctamente secciones específicas dentro de un índice de más de 280 entradas.
* **Mitigación de Alucinaciones:** Al prohibir el uso de conocimiento externo y forzar la lectura del texto extraído, el agente logró diferenciar con exactitud algorítmica y matemática conceptos complejos (ej. Método de la Secante vs. Falsa Posición), obteniendo síntesis de nivel de libro de texto.
* **Estabilidad de Inferencia:** La calibración de parámetros (`temperature: 0.1`, `repeat_penalty: 1.15`, y ventanas de tokens asimétricas) eliminó los cuelgues del sistema y los bucles de generación infinita característicos de los modelos R1 en hardware limitado.

## 🚀 Uso

Simplemente ejecuta el script en tu terminal. Asegúrate de tener tu archivo PDF (ej. `chapra.pdf`) en el mismo directorio.

```bash
python3 search_in_book.py
```
Revisa el archivo `extraccion_pdf.log` generado durante la ejecución para ver los prompts crudos y el proceso de razonamiento del modelo.