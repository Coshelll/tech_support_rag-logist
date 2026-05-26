import os
import pickle
from pathlib import Path
from typing import List, Tuple

import numpy as np
import faiss

from src.config import CHUNK_SIZE, CHUNK_OVERLAP, FAISS_INDEX_PATH, CHUNKS_PATH
from src.embedder import embedder

class VectorStore:
    def __init__(self):
        self.index = None
        self.chunks = []

    def _chunk_text(self, text: str, file_name: str) -> List[Tuple[str, dict]]:
        lines = text.split('\n')
        chunks = []
        current_chunk = ""
        
        for line in lines:
            if len(current_chunk) + len(line) + 1 > CHUNK_SIZE and current_chunk:
                chunks.append((current_chunk.strip(), {"source": file_name}))
                current_chunk = current_chunk[-CHUNK_OVERLAP:] + "\n" + line
            else:
                if current_chunk:
                    current_chunk += "\n" + line
                else:
                    current_chunk = line
        
        if current_chunk:
            chunks.append((current_chunk.strip(), {"source": file_name}))
        
        return chunks

    def load_documents(self, data_path: str = "data"):
        all_chunks = []
        data_dir = Path(data_path)
        
        for txt_file in data_dir.rglob("*.txt"):
            print(f"  Загрузка: {txt_file}")
            with open(txt_file, 'r', encoding='utf-8') as f:
                text = f.read()
            chunks = self._chunk_text(text, str(txt_file))
            all_chunks.extend(chunks)
        
        print(f"Всего получено чанков: {len(all_chunks)}")
        self.chunks = all_chunks
        return all_chunks

    def build_index(self):
        if not self.chunks:
            raise ValueError("Нет загруженных документов")
        
        texts = [chunk[0] for chunk in self.chunks]
        print("Создание эмбеддингов...")
        embeddings = embedder.encode(texts)
        
        dimension = embeddings.shape[1]
        
        # Нормализация для косинусного сходства
        faiss.normalize_L2(embeddings)
        
        self.index = faiss.IndexFlatIP(dimension)
        self.index.add(embeddings.astype('float32'))
        
        print(f"FAISS индекс создан. Размер: {self.index.ntotal} векторов")
        return self.index

    def save(self):
        if self.index is None:
            raise ValueError("Индекс не создан")
        faiss.write_index(self.index, FAISS_INDEX_PATH)
        with open(CHUNKS_PATH, 'wb') as f:
            pickle.dump(self.chunks, f)
        print(f"Индекс сохранён в {FAISS_INDEX_PATH}, чанки в {CHUNKS_PATH}")

    def load(self):
        if not os.path.exists(FAISS_INDEX_PATH) or not os.path.exists(CHUNKS_PATH):
            return False
        
        self.index = faiss.read_index(FAISS_INDEX_PATH)
        with open(CHUNKS_PATH, 'rb') as f:
            self.chunks = pickle.load(f)
        print(f"Индекс загружен: {self.index.ntotal} векторов")
        return True

    def search(self, query: str, top_k: int = 5) -> List[Tuple[str, dict, float]]:
        if self.index is None:
            return []
        
        query_embedding = embedder.encode([query])
        faiss.normalize_L2(query_embedding)
        
        scores, indices = self.index.search(query_embedding.astype('float32'), top_k)
        
        results = []
        for i, idx in enumerate(indices[0]):
            if idx != -1 and idx < len(self.chunks):
                text, metadata = self.chunks[idx]
                score = float(scores[0][i])
                results.append((text, metadata, score))
        return results

vector_store = VectorStore()