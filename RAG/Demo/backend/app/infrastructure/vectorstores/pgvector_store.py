"""PostgreSQL vector store (pgvector)."""

from typing import List, Dict, Any, Optional
import psycopg2
from psycopg2.extras import execute_values

from app.domain.interfaces.vector_store import VectorStore
from app.config.secrets import secrets


class PGVectorStore(VectorStore):
    """Vector store using PostgreSQL with pgvector extension."""
    
    def __init__(
        self,
        table_name: str = "document_vectors",
        dimension: int = 1536
    ):
        self.table_name = table_name
        self.dimension = dimension
        self.conn = None
        
        self._connect()
        self._create_table()
    
    def _connect(self):
        """Connect to PostgreSQL."""
        if not secrets.database_url:
            raise ValueError("Database URL not configured")
        
        self.conn = psycopg2.connect(secrets.database_url)
        self.conn.autocommit = True
    
    def _create_table(self):
        """Create the vectors table."""
        with self.conn.cursor() as cur:
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS {self.table_name} (
                    id VARCHAR(255) PRIMARY KEY,
                    content TEXT,
                    title TEXT,
                    source_type VARCHAR(50),
                    metadata JSONB,
                    embedding vector({self.dimension})
                )
            """)
            
            # Create index for vector search
            cur.execute(f"""
                CREATE INDEX IF NOT EXISTS {self.table_name}_embedding_idx 
                ON {self.table_name} 
                USING hnsw (embedding vector_cosine_ops)
            """)
    
    def add_documents(self, documents: List[Dict[str, Any]], **kwargs) -> List[str]:
        """Add documents to the vector store."""
        values = []
        ids = []
        
        for i, doc in enumerate(documents):
            doc_id = doc.get("id", f"doc_{i}")
            ids.append(doc_id)
            
            embedding = doc.get("embedding")
            if embedding:
                embedding_str = "[" + ",".join(map(str, embedding)) + "]"
            else:
                embedding_str = "NULL"
            
            values.append((
                doc_id,
                doc.get("content", ""),
                doc.get("title", ""),
                doc.get("source_type", "text"),
                str(doc.get("metadata", {})),
                embedding_str
            ))
        
        with self.conn.cursor() as cur:
            execute_values(
                cur,
                f"""
                    INSERT INTO {self.table_name} (id, content, title, source_type, metadata, embedding)
                    VALUES %s
                    ON CONFLICT (id) DO UPDATE SET
                        content = EXCLUDED.content,
                        title = EXCLUDED.title,
                        metadata = EXCLUDED.metadata,
                        embedding = EXCLUDED.embedding
                """,
                values
            )
        
        return ids
    
    def similarity_search(
        self,
        query: str,
        k: int = 5,
        filter: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> List[Dict[str, Any]]:
        """Search for similar documents."""
        # Note: This requires query embedding - should be passed in kwargs
        query_embedding = kwargs.get("query_embedding")
        
        if query_embedding is None:
            raise ValueError("query_embedding is required for pgvector search")
        
        embedding_str = "[" + ",".join(map(str, query_embedding)) + "]"
        
        with self.conn.cursor() as cur:
            cur.execute(f"""
                SELECT id, content, title, source_type, metadata,
                       1 - (embedding <=> '{embedding_str}'::vector) as similarity
                FROM {self.table_name}
                ORDER BY embedding <=> '{embedding_str}'::vector
                LIMIT %s
            """, (k,))
            
            results = cur.fetchall()
        
        documents = []
        for row in results:
            documents.append({
                "id": row[0],
                "content": row[1],
                "metadata": {
                    "title": row[2],
                    "source_type": row[3],
                    **(row[4] if row[4] else {})
                },
                "score": row[5]
            })
        
        return documents
    
    def delete(self, document_ids: List[str], **kwargs) -> None:
        """Delete documents from the vector store."""
        with self.conn.cursor() as cur:
            for doc_id in document_ids:
                cur.execute(
                    f"DELETE FROM {self.table_name} WHERE id = %s",
                    (doc_id,)
                )
    
    def get_by_id(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Get a document by ID."""
        with self.conn.cursor() as cur:
            cur.execute(
                f"SELECT id, content, title, source_type, metadata FROM {self.table_name} WHERE id = %s",
                (document_id,)
            )
            row = cur.fetchone()
        
        if row:
            return {
                "id": row[0],
                "content": row[1],
                "metadata": {
                    "title": row[2],
                    "source_type": row[3],
                    **(row[4] if row[4] else {})
                }
            }
        
        return None
    
    def update(self, document_id: str, document: Dict[str, Any], **kwargs) -> None:
        """Update a document in the vector store."""
        embedding = document.get("embedding")
        if embedding:
            embedding_str = "[" + ",".join(map(str, embedding)) + "]"
        else:
            embedding_str = "NULL"
        
        with self.conn.cursor() as cur:
            cur.execute(f"""
                UPDATE {self.table_name}
                SET content = %s, title = %s, metadata = %s, embedding = %s
                WHERE id = %s
            """, (
                document.get("content", ""),
                document.get("title", ""),
                str(document.get("metadata", {})),
                embedding_str,
                document_id
            ))