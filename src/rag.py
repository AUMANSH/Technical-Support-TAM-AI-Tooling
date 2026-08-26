import os
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from src.config import KB_DIR

class KBRetriever:
    def __init__(self):
        self.documents = []
        self.vectorizer = TfidfVectorizer(stop_words='english')
        self.tfidf_matrix = None
        self._build_index()

    def _build_index(self):
        for filepath in KB_DIR.rglob('*.md'):
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Split on '---' horizontal rules
            chunks = [chunk.strip() for chunk in content.split('---') if chunk.strip()]
            for i, chunk in enumerate(chunks):
                self.documents.append({
                    'id': f"{filepath.name}_chunk_{i}",
                    'file': filepath.name,
                    'category': filepath.parent.name,
                    'content': chunk
                })
        
        if self.documents:
            corpus = [doc['content'] for doc in self.documents]
            self.tfidf_matrix = self.vectorizer.fit_transform(corpus)

    def retrieve(self, query: str, top_k: int = 3):
        if not self.documents or not query:
            return []
            
        query_vec = self.vectorizer.transform([query])
        similarities = cosine_similarity(query_vec, self.tfidf_matrix).flatten()
        top_indices = similarities.argsort()[-top_k:][::-1]
        
        results = []
        for idx in top_indices:
            if similarities[idx] > 0.05:  # Simple threshold to filter irrelevant
                results.append(self.documents[idx])
        return results

kb_retriever = KBRetriever()
