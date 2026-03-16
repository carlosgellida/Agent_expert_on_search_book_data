import fitz  # PyMuPDF
import ollama
import time
import re

class PDFSearchAgent:
    def __init__(self, pdf_path, model_name='llama3-r1-8B'):
        self.pdf_path = pdf_path
        self.model = model_name
        self.doc = fitz.open(pdf_path)
        self.log_file = "extraccion_pdf.log"
        
        with open(self.log_file, "w", encoding="utf-8") as f:
            f.write(f"=== LOG DE EXTRACCIÓN Y LLM: {self.pdf_path} ===\n\n")
            
        print(f"[INIT] Agente inicializado: {self.model}")
        print(f"[INIT] PDF cargado: {self.pdf_path} ({len(self.doc)} páginas absolutas)")

    def log_text(self, mensaje):
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(mensaje + "\n")

    def ask_llm(self, prompt, step_name="LLM_CALL", max_tokens=None):
        print(f"\n{'='*60}")
        print(f"[{step_name}] PROMPT ENVIADO...")
        
        self.log_text(f"\n{'='*80}\n🚀 INICIO DE LLAMADA: {step_name}\n{'='*80}\n>>> PROMPT:\n{prompt}\n")
        start_time = time.time()
        
        opciones_ollama = {'temperature': 0.1, 'repeat_penalty': 1.15}
        if max_tokens:
            opciones_ollama['num_predict'] = max_tokens
        else:
            opciones_ollama['num_predict'] = 4096 
            
        response = ollama.chat(
            model=self.model, 
            messages=[{'role': 'user', 'content': prompt}],
            options=opciones_ollama
        )
        
        elapsed_time = time.time() - start_time
        content = response['message']['content']
        self.log_text(f"\n<<< RESPUESTA CRUDA:\n{content}\n{'-'*80}")
        
        eval_count = response.get('eval_count', 0)
        eval_duration_sec = response.get('eval_duration', 1) / 1e9
        tps = eval_count / eval_duration_sec if eval_duration_sec > 0 else 0

        clean_content = re.sub(r'<think>.*?</think>', '', content, flags=re.DOTALL).strip()
        print(f"[{step_name}] Tiempo: {elapsed_time:.2f}s | Tokens: {eval_count} | Vel: {tps:.2f} t/s")
        return clean_content

    def get_index(self):
        print("\n[*] Extrayendo índice de metadatos del documento...")
        toc = self.doc.get_toc()
        if not toc:
            return "\n".join([self.doc[i].get_text() for i in range(min(5, len(self.doc)))])
        # Aclaramos explícitamente en el string que el número es la página ABSOLUTA
        return "\n".join([f"Nivel {t[0]}: {t[1]} (Pág Absoluta: {t[2]})" for t in toc])

    def extract_text_from_pages(self, pages, chunk_size=3):
        texto = ""
        paginas_a_leer = set()
        
        for p in pages:
            # Ya no sumamos ningún offset. 'p' es la página absoluta correcta.
            for i in range(chunk_size):
                paginas_a_leer.add(p + i)
        
        self.log_text("\n" + "="*80 + "\n[PASO 2] EXTRACCIÓN DE TEXTO\n" + "="*80)
        
        for p in sorted(paginas_a_leer):
            try:
                idx = max(0, p - 1) # fitz es base 0, la absoluta es base 1
                marcador = f"\n\n--- INICIO PÁGINA ABSOLUTA {p} ---\n"
                contenido = self.doc[idx].get_text()
                texto += marcador + contenido
                self.log_text(marcador + contenido)
            except IndexError:
                pass
                
        return texto

    def run_strategy(self, question):
        print(f"\n[START] Búsqueda: '{question}'")
        
        index = self.get_index()
        
        # Prompt fuertemente anclado para evitar alucinaciones de conocimiento previo
        p1 = (
            f"A continuación se presenta el índice completo de un libro:\n\n"
            f"{index}\n\n"
            f"Pregunta del usuario: '{question}'\n\n"
            f"ERES UN MOTOR DE BÚSQUEDA DETERMINISTA. TIENES PROHIBIDO USAR CONOCIMIENTO PREVIO.\n"
            f"1. Busca visualmente en el índice de arriba los temas clave de la pregunta.\n"
            f"2. Extrae EXACTAMENTE los números que aparecen dentro de '(Pág Absoluta: X)'.\n"
            f"3. Explica tu elección y, AL FINAL, escribe una línea exacta:\n"
            f"PÁGINAS: X, Y, Z\n"
        )
        
        respuesta_p1 = self.ask_llm(p1, step_name="PASO 1: SELECCIÓN", max_tokens=1500)
        
        match = re.search(r'P[AÁ]GINAS:\s*([\d,\s]+)', respuesta_p1, re.IGNORECASE)
        if match:
            numeros_str = match.group(1)
            paginas_absolutas = [int(n) for n in re.findall(r'\d+', numeros_str)][:3]
        else:
            numeros = re.findall(r'\d+', respuesta_p1)
            paginas_absolutas = [int(n) for n in numeros][-3:]
        
        if not paginas_absolutas:
            return "Error: No se identificaron páginas."
            
        print(f"[*] Páginas absolutas extraídas: {paginas_absolutas}")

        print(f"[*] Extrayendo texto y guardando en {self.log_file}...")
        contexto_real = self.extract_text_from_pages(paginas_absolutas, chunk_size=3)
        contexto_real = contexto_real[:12000] 

        p3 = (
            f"Basado ÚNICAMENTE en este texto extraído:\n\n{contexto_real}\n\n"
            f"Responde: '{question}'\n"
            f"Si no está, escribe 'INFORMACIÓN NO ENCONTRADA'."
        )
        final_resp = self.ask_llm(p3, step_name="PASO 3: SÍNTESIS FINAL", max_tokens=None)
        
        print("\n[FIN] Estrategia completada.")
        return final_resp

if __name__ == "__main__":
    agent = PDFSearchAgent("chapra.pdf", model_name="llama3-r1-8B") 
    respuesta = agent.run_strategy("¿Basado en este libro cúal es exactamente la diferencia entre el método de la secante y el método de la falsa posición?")
    print("\n" + "="*60 + "\nRESPUESTA FINAL:\n" + "="*60 + "\n" + respuesta)
