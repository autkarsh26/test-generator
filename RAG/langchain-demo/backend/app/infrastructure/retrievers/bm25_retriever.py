"""BM25 retriever."""

from typing import List, Dict, Any, Optional
import re
from collections import Counter

from app.domain.interfaces.retriever import Retriever


class BM25Retriever(Retriever):
    """Retriever using BM25 algorithm."""
    
    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.documents = []
        self.doc_freqs = {}
        self.avg_doc_len = 0
        self.num_docs = 0
    
    def index(self, documents: List[Dict[str, Any]]):
        """Index documents for BM25 search."""
        self.documents = documents
        self.num_docs = len(documents)
        
        # Calculate document frequencies
        self.doc_freqs = Counter()
        total_len = 0
        
        for doc in documents:
            content = doc.get("content", "")
            words = self._tokenize(content)
            total_len += len(words)
            
            # Count unique words per document
            unique_words = set(words)
            for word in unique_words:
                self.doc_freqs[word] += 1
        
        self.avg_doc_len = total_len / self.num_docs if self.num_docs > 0 else 1
    
    def _tokenize(self, text: str) -> List[str]:
        """Tokenize text."""
        text = text.lower()
        words = re.findall(r'\w+', text)
        return words
    
    def retrieve(
        self,
        query: str,
        k: int = 5,
        filter: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> List[Dict[str, Any]]:
        """Retrieve relevant documents."""
        if not self.documents:
            return []
        
        query_words = self._tokenize(query)
        
        # Calculate BM25 scores
        scores = []
        for i, doc in enumerate(self.documents):
            score = self._bm25_score(query_words, doc)
            scores.append((i, score))
        
        # Sort by score
        scores.sort(key=lambda x: x[1], reverse=True)
        
        # Return top k
        results = []
        for idx, score in scores[:k]:
            doc = self.documents[idx].copy()
            doc["score"] = score
            results.append(doc)
        
        return results
    
    def _bm25_score(self, query_words: List[str], doc: Dict[str, Any]) -> float:
        """Calculate BM25 score for a document."""
        content = doc.get("content", "")
        doc_words = self._tokenize(content)
        doc_len = len(doc_words)
        doc_word_counts = Counter(doc_words)
        
        score = 0.0
        for word in query_words:
            if word in doc_word_counts:
                tf = doc_word_counts[word]
                df = self.doc_freqs.get(word, 0)
                
                # IDF component
                idf = ((self.num_docs - df + 0.5) / (df + 0.5) + 1).__pow__(0.5)
                
                # TF component
                tf_component = (tf * (self.k1 + 1)) / (tf + self.k1 * (1 - self.b + self.b * (doc_len / self.avg_doc_len)))
                
                score += idf * tf_component
        
        return score
    
    def retrieve_with_scores(
        self,
        query: str,
        k: int = 5,
        filter: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> List[tuple[Dict[str, Any], float]]:
        """Retrieve relevant documents with similarity scores."""
        results = self.retrieve(query, k, filter, **kwargs)
        return [(doc, doc.get("score", 0)) for doc in results]