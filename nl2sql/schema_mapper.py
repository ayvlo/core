"""Schema Mapper with Vector Embeddings."""
from typing import Dict, List, Any, Optional
import logging
import os

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    SentenceTransformer = None

try:
    import pinecone
    PINECONE_AVAILABLE = True
except ImportError:
    PINECONE_AVAILABLE = False
    pinecone = None

logger = logging.getLogger(__name__)


class SchemaMapper:
    """
    Schema Mapper with Vector Embeddings.
    
    Uses vector database to find relevant tables/columns for queries.
    Prevents hallucination by grounding queries in actual schema.
    """
    
    def __init__(self, vector_db_type: str = "pinecone"):
        """
        Initialize schema mapper.
        
        Args:
            vector_db_type: Vector database type (pinecone, weaviate)
        """
        self.vector_db_type = vector_db_type
        
        # Initialize embedding model
        if SENTENCE_TRANSFORMERS_AVAILABLE:
            self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
            logger.info("Initialized sentence transformer for embeddings")
        else:
            self.embedding_model = None
            logger.warning("Sentence transformers not available - using mock")
        
        # Initialize vector database
        self.vector_db = None
        if vector_db_type == "pinecone" and PINECONE_AVAILABLE:
            try:
                pinecone.init(
                    api_key=os.getenv('PINECONE_API_KEY', ''),
                    environment=os.getenv('PINECONE_ENVIRONMENT', 'us-east-1')
                )
                self.index_name = os.getenv('PINECONE_INDEX_NAME', 'nl2sql-schema')
                self.vector_db = pinecone.Index(self.index_name) if self.index_name else None
                logger.info("Initialized Pinecone vector database")
            except Exception as e:
                logger.warning(f"Could not initialize Pinecone: {e}")
        
        # In-memory schema cache (fallback)
        self.schema_cache: Dict[str, Any] = {}
    
    async def get_relevant_tables(
        self,
        entities: List[str],
        intent: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get relevant tables for entities using vector search.
        
        Args:
            entities: Entity names from query
            intent: Query intent (optional)
            
        Returns:
            Dictionary with relevant schema information
        """
        if not entities:
            return {'tables': []}
        
        # Build search query
        search_query = ' '.join(entities)
        if intent:
            search_query = f"{intent} {search_query}"
        
        # Get embeddings
        if self.embedding_model:
            query_embedding = self.embedding_model.encode(search_query).tolist()
        else:
            query_embedding = self._mock_embedding(search_query)
        
        # Search vector database
        if self.vector_db:
            try:
                results = self.vector_db.query(
                    vector=query_embedding,
                    top_k=5,
                    include_metadata=True
                )
                
                # Extract relevant tables from results
                relevant_tables = []
                for match in results.get('matches', []):
                    metadata = match.get('metadata', {})
                    if metadata.get('type') == 'table':
                        relevant_tables.append(metadata)
                
                return {'tables': relevant_tables}
            
            except Exception as e:
                logger.error(f"Error querying vector database: {e}")
        
        # Fallback: use schema cache or mock
        return self._get_relevant_tables_from_cache(entities)
    
    def _get_relevant_tables_from_cache(self, entities: List[str]) -> Dict[str, Any]:
        """Get relevant tables from cache (fallback)."""
        # Mock schema for demonstration
        mock_tables = [
            {
                'name': 'customers',
                'columns': [
                    {'name': 'id', 'type': 'integer'},
                    {'name': 'name', 'type': 'varchar'},
                    {'name': 'email', 'type': 'varchar'},
                    {'name': 'created_at', 'type': 'timestamp'}
                ]
            },
            {
                'name': 'orders',
                'columns': [
                    {'name': 'id', 'type': 'integer'},
                    {'name': 'customer_id', 'type': 'integer'},
                    {'name': 'amount', 'type': 'decimal'},
                    {'name': 'created_at', 'type': 'timestamp'}
                ]
            },
            {
                'name': 'sales',
                'columns': [
                    {'name': 'id', 'type': 'integer'},
                    {'name': 'product', 'type': 'varchar'},
                    {'name': 'revenue', 'type': 'decimal'},
                    {'name': 'date', 'type': 'date'}
                ]
            }
        ]
        
        # Filter by entities
        relevant = []
        for table in mock_tables:
            table_name = table['name'].lower()
            if any(entity.lower() in table_name for entity in entities):
                relevant.append(table)
        
        return {'tables': relevant if relevant else mock_tables[:1]}
    
    def _mock_embedding(self, text: str) -> List[float]:
        """Generate mock embedding for testing."""
        # Simple hash-based embedding
        import hashlib
        hash_obj = hashlib.md5(text.encode())
        hash_hex = hash_obj.hexdigest()
        
        # Convert to 384-dim vector (MiniLM dimension)
        embedding = []
        for i in range(0, len(hash_hex), 2):
            val = int(hash_hex[i:i+2], 16) / 255.0
            embedding.append(val)
        
        # Pad to 384 dimensions
        while len(embedding) < 384:
            embedding.append(0.0)
        
        return embedding[:384]
    
    async def index_schema(
        self,
        schema: Dict[str, Any]
    ):
        """
        Index database schema into vector database.
        
        Args:
            schema: Database schema dictionary
        """
        if not self.vector_db or not self.embedding_model:
            logger.warning("Cannot index schema - vector DB or embedding model not available")
            return
        
        try:
            vectors_to_upsert = []
            
            for table in schema.get('tables', []):
                table_name = table.get('name', '')
                table_description = table.get('description', table_name)
                
                # Generate embedding
                text = f"{table_name} {table_description}"
                embedding = self.embedding_model.encode(text).tolist()
                
                # Prepare metadata
                metadata = {
                    'type': 'table',
                    'name': table_name,
                    'description': table_description,
                    'columns': table.get('columns', [])
                }
                
                vectors_to_upsert.append({
                    'id': f"table_{table_name}",
                    'values': embedding,
                    'metadata': metadata
                })
                
                # Also index columns
                for column in table.get('columns', []):
                    col_name = column.get('name', '')
                    col_type = column.get('type', '')
                    
                    col_text = f"{table_name} {col_name} {col_type}"
                    col_embedding = self.embedding_model.encode(col_text).tolist()
                    
                    vectors_to_upsert.append({
                        'id': f"column_{table_name}_{col_name}",
                        'values': col_embedding,
                        'metadata': {
                            'type': 'column',
                            'table': table_name,
                            'name': col_name,
                            'data_type': col_type
                        }
                    })
            
            # Upsert to Pinecone
            if self.vector_db and vectors_to_upsert:
                self.vector_db.upsert(vectors=vectors_to_upsert)
                logger.info(f"Indexed {len(vectors_to_upsert)} schema entities")
        
        except Exception as e:
            logger.error(f"Error indexing schema: {e}")

