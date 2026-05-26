from sentence_transformers import SentenceTransformer
import numpy as np

class Embedder:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        print("Загрузка модели эмбеддингов (sentence-transformers, CPU)...")
        self.model = SentenceTransformer('intfloat/multilingual-e5-small', device='cpu')

    def encode(self, texts, batch_size=32):
        if isinstance(texts, str):
            texts = [texts]
        embeddings = self.model.encode(texts, batch_size=batch_size, convert_to_numpy=True)
        return embeddings

embedder = Embedder()