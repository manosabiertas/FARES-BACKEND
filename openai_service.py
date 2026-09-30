"""
Servicio para manejar el chat con OpenAI Assistant
Incluye extracción de citas y matching con fuentes locales
"""

import json
import os
import logging
from typing import List, Optional
from openai import OpenAI
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# Configurar logging
logger = logging.getLogger(__name__)


class Citation:
    def __init__(self, file_id: str, file_name: str, quote: str, text: str, download_link: Optional[str] = None):
        self.file_id = file_id
        self.file_name = file_name
        self.quote = quote
        self.text = text
        self.download_link = download_link


class ChatResponse:
    def __init__(self, thread_id: str, assistant_message: str, citations: List[Citation]):
        self.thread_id = thread_id
        self.assistant_message = assistant_message
        self.citations = citations


class SourceLinker:
    def _remove_extension(self, filename: str) -> str:
        """Remover la extensión del archivo"""
        if '.' in filename:
            return filename.rsplit('.', 1)[0]
        return filename

    def __init__(self, json_path: str = "fuente_agente_v2.json"):
        """Cargar archivo JSON con referencias a fuentes"""
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                self.reference_data = json.load(f)

            # Crear diccionarios de lookup para búsqueda O(1)
            self.file_to_link = {}
            self.file_to_title = {}
            self.file_no_ext_to_link = {}
            self.file_no_ext_to_title = {}
            valid_items = 0
            invalid_items = 0

            for i, item in enumerate(self.reference_data):
                if isinstance(item, dict) and "file" in item and "link" in item and "title" in item:
                    file_name = item["file"]
                    self.file_to_link[file_name] = item["link"]
                    self.file_to_title[file_name] = item["title"]

                    # Guardar también sin extensión para matching flexible
                    file_no_ext = self._remove_extension(file_name)
                    self.file_no_ext_to_link[file_no_ext] = item["link"]
                    self.file_no_ext_to_title[file_no_ext] = item["title"]

                    valid_items += 1
                else:
                    logger.warning(f"Invalid item at index {i}: {item}")
                    invalid_items += 1

            logger.info(f"Loaded {len(self.reference_data)} total items, {valid_items} valid, {invalid_items} invalid")

        except FileNotFoundError:
            logger.error(f"Reference file not found: {json_path}")
            self.reference_data = []
            self.file_to_link = {}
            self.file_to_title = {}
            self.file_no_ext_to_link = {}
            self.file_no_ext_to_title = {}
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON: {e}")
            self.reference_data = []
            self.file_to_link = {}
            self.file_to_title = {}
            self.file_no_ext_to_link = {}
            self.file_no_ext_to_title = {}

    def get_download_link(self, filename: str) -> Optional[str]:
        """Obtener link de descarga para un archivo específico"""
        # Primero intentar match exacto
        if filename in self.file_to_link:
            return self.file_to_link[filename]

        # Si no hay match exacto, intentar sin extensión
        filename_no_ext = self._remove_extension(filename)
        if filename_no_ext in self.file_no_ext_to_link:
            return self.file_no_ext_to_link[filename_no_ext]

        # Intentar con prefijos de carpeta
        prefixes = ["articulos - ", "audios - ", "libros - ", "videos - ", "contemplaciones - ", "articulos_revistas - "]
        for prefix in prefixes:
            full_key = prefix + filename_no_ext
            if full_key in self.file_no_ext_to_link:
                return self.file_no_ext_to_link[full_key]

        return None

    def get_title(self, filename: str) -> Optional[str]:
        """Obtener título legible para un archivo específico"""
        # Primero intentar match exacto
        if filename in self.file_to_title:
            return self.file_to_title[filename]

        # Si no hay match exacto, intentar sin extensión
        filename_no_ext = self._remove_extension(filename)
        if filename_no_ext in self.file_no_ext_to_title:
            return self.file_no_ext_to_title[filename_no_ext]

        # Intentar con prefijos de carpeta
        prefixes = ["articulos - ", "audios - ", "libros - ", "videos - ", "contemplaciones - ", "articulos_revistas - "]
        for prefix in prefixes:
            full_key = prefix + filename_no_ext
            if full_key in self.file_no_ext_to_title:
                return self.file_no_ext_to_title[full_key]

        return None


class OpenAIService:
    def __init__(self):
        """Inicializar servicio de OpenAI (Responses API)"""
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        # Prompt creado en el dashboard a partir del antiguo Assistant (modelo, instrucciones y file_search)
        self.prompt_id = os.getenv("PROMPT_ID")
        # Alternativa sin prompt: configurar modelo, instrucciones y vector store por entorno
        self.model = os.getenv("OPENAI_MODEL")
        self.instructions = os.getenv("OPENAI_INSTRUCTIONS")
        self.vector_store_id = os.getenv("VECTOR_STORE_ID")
        self.source_linker = SourceLinker()

        if not self.prompt_id and not (self.model and self.vector_store_id):
            raise ValueError("Configurar PROMPT_ID, o bien OPENAI_MODEL y VECTOR_STORE_ID, en variables de entorno")

        logger.info(f"OpenAI service initialized with prompt: {self.prompt_id} / model: {self.model}")

    def _build_request(self, message: str, conversation_id: str) -> dict:
        """Armar los parámetros para responses.create"""
        params = {"conversation": conversation_id, "input": message}

        if self.prompt_id:
            params["prompt"] = {"id": self.prompt_id}
        if self.model:
            params["model"] = self.model
        if self.instructions:
            params["instructions"] = self.instructions
        # Si el prompt ya define file_search no se repite la herramienta
        if self.vector_store_id and not self.prompt_id:
            params["tools"] = [{"type": "file_search", "vector_store_ids": [self.vector_store_id]}]

        return params

    def chat(self, message: str, thread_id: Optional[str] = None) -> ChatResponse:
        """
        Enviar mensaje al asistente y obtener respuesta con citas.
        thread_id contiene el id de la conversación (conv_...) para mantener compatibilidad con el frontend.
        """
        try:
            # Los threads de la Assistants API (thread_...) ya no existen: se inicia una conversación nueva
            if thread_id and not thread_id.startswith("conv_"):
                logger.info(f"Ignoring legacy thread id: {thread_id}")
                thread_id = None

            # Crear conversación o usar existente
            if thread_id is None:
                conversation = self.client.conversations.create()
                thread_id = conversation.id
                logger.info(f"Created new conversation: {thread_id}")
            else:
                logger.info(f"Using existing conversation: {thread_id}")

            response = self.client.responses.create(**self._build_request(message, thread_id))
            logger.info(f"Response {response.id} status: {response.status}")

            if response.status == "failed":
                raise Exception(f"Response failed: {response.error}")

            if response.status != "completed":
                raise Exception(f"Response ended with unexpected status: {response.status}")

            # Procesar citas
            citations = []
            text_parts = []
            seen_files = {}  # Track de archivos ya citados para evitar duplicados

            for item in response.output:
                if item.type != "message":
                    continue

                for content in item.content:
                    if content.type != "output_text":
                        continue

                    text = content.text
                    # Marcadores a insertar por posición en el texto: {index: [marcadores]}
                    inserts = {}

                    for annotation in content.annotations or []:
                        if annotation.type != "file_citation":
                            continue

                        file_name = annotation.filename

                        # Obtener link de descarga y título
                        download_link = self.source_linker.get_download_link(file_name)
                        display_title = self.source_linker.get_title(file_name)

                        # Usar el título si existe, sino usar el file_name
                        citation_name = display_title if display_title else file_name

                        # Solo agregar cita si tiene download_link válido
                        if not download_link:
                            logger.warning(f"✗ Skipped citation (no link): {file_name}")
                            continue

                        if annotation.file_id in seen_files:
                            # Reusar el número de la primera aparición
                            marker = seen_files[annotation.file_id]
                            logger.info(f"↻ Duplicate citation reused: {citation_name} -> {marker}")
                        else:
                            # Nuevo número basado en el índice del array filtrado
                            new_number = len(citations) + 1
                            marker = f"[{new_number}]"
                            seen_files[annotation.file_id] = marker

                            citations.append(Citation(
                                file_id=annotation.file_id,
                                file_name=citation_name,  # Usar título en lugar de file_name
                                quote="",
                                text=marker,
                                download_link=download_link
                            ))
                            logger.info(f"✓ Citation {new_number}: {citation_name}")

                        markers = inserts.setdefault(annotation.index, [])
                        if marker not in markers:
                            markers.append(marker)

                    # Insertar marcadores de atrás hacia adelante para no desplazar los índices
                    for index in sorted(inserts, reverse=True):
                        text = text[:index] + "".join(inserts[index]) + text[index:]

                    text_parts.append(text)

            response_text = "".join(text_parts)

            if not response_text:
                raise Exception("No assistant response found")

            logger.info(f"Generated response with {len(citations)} citations")

            return ChatResponse(
                thread_id=thread_id,
                assistant_message=response_text,
                citations=citations
            )

        except Exception as e:
            logger.error(f"Error in chat: {str(e)}")
            raise


# Instancia global del servicio
openai_service = OpenAIService()