"""OpenSearch service for vector embeddings and semantic search."""

from typing import Any, Dict, List, Optional
from opensearchpy import OpenSearch, helpers
import numpy as np

from src.config import get_settings


class OpenSearchService:
    """Service for OpenSearch vector database operations."""

    def __init__(self):
        """Initialize OpenSearch client."""
        settings = get_settings()
        
        self.client = OpenSearch(
            hosts=[{
                'host': settings.opensearch_host,
                'port': settings.opensearch_port
            }],
            http_auth=(settings.opensearch_user, settings.opensearch_password),
            use_ssl=settings.opensearch_use_ssl,
            verify_certs=settings.opensearch_verify_certs,
            ssl_show_warn=False
        )
        
        self.resort_index = "resort_embeddings"
        self.traveler_index = "traveler_profiles"
        self.negotiation_index = "negotiation_memory"
        self.reasoning_index = "reasoning_traces"

    def create_resort_index(self) -> bool:
        """Create resort embeddings index with vector field.

        Returns:
            True if created successfully
        """
        index_body = {
            "settings": {
                "index": {
                    "number_of_shards": 1,
                    "number_of_replicas": 0,
                    "knn": True,
                    "knn.algo_param.ef_search": 100
                }
            },
            "mappings": {
                "properties": {
                    "resort_id": {"type": "keyword"},
                    "name": {"type": "text"},
                    "location": {"type": "text"},
                    "country": {"type": "keyword"},
                    "description": {"type": "text"},
                    "amenities": {"type": "keyword"},
                    "vacation_type": {"type": "keyword"},
                    "rating": {"type": "float"},
                    "embedding": {
                        "type": "knn_vector",
                        "dimension": 384,  # sentence-transformers/all-MiniLM-L6-v2
                        "method": {
                            "name": "hnsw",
                            "space_type": "cosinesimil",
                            "engine": "nmslib",
                            "parameters": {
                                "ef_construction": 128,
                                "m": 24
                            }
                        }
                    }
                }
            }
        }

        try:
            if self.client.indices.exists(index=self.resort_index):
                print(f"Index {self.resort_index} already exists")
                return True
            
            response = self.client.indices.create(
                index=self.resort_index,
                body=index_body
            )
            print(f"Created index: {self.resort_index}")
            return response.get('acknowledged', False)
        
        except Exception as e:
            print(f"Error creating index: {e}")
            return False

    def create_traveler_index(self) -> bool:
        """Create traveler profiles index.

        Returns:
            True if created successfully
        """
        index_body = {
            "settings": {
                "index": {
                    "number_of_shards": 1,
                    "number_of_replicas": 0
                }
            },
            "mappings": {
                "properties": {
                    "traveler_id": {"type": "keyword"},
                    "preferences": {"type": "object"},
                    "past_selections": {"type": "keyword"},
                    "rejected_offers": {"type": "keyword"},
                    "feedback_summary": {"type": "text"},
                    "created_at": {"type": "date"},
                    "updated_at": {"type": "date"}
                }
            }
        }

        try:
            if self.client.indices.exists(index=self.traveler_index):
                return True
            
            response = self.client.indices.create(
                index=self.traveler_index,
                body=index_body
            )
            print(f"Created index: {self.traveler_index}")
            return response.get('acknowledged', False)
        
        except Exception as e:
            print(f"Error creating traveler index: {e}")
            return False

    def create_negotiation_index(self) -> bool:
        """Create negotiation memory index.

        Returns:
            True if created successfully
        """
        index_body = {
            "settings": {
                "index": {
                    "number_of_shards": 1,
                    "number_of_replicas": 0
                }
            },
            "mappings": {
                "properties": {
                    "negotiation_id": {"type": "keyword"},
                    "traveler_id": {"type": "keyword"},
                    "preferences": {"type": "object"},
                    "offers": {"type": "object"},
                    "selected_offer_id": {"type": "keyword"},
                    "substitutions_used": {"type": "keyword"},
                    "utility_improvement": {"type": "float"},
                    "rounds": {"type": "integer"},
                    "timestamp": {"type": "date"}
                }
            }
        }

        try:
            if self.client.indices.exists(index=self.negotiation_index):
                return True
            
            response = self.client.indices.create(
                index=self.negotiation_index,
                body=index_body
            )
            print(f"Created index: {self.negotiation_index}")
            return response.get('acknowledged', False)
        
        except Exception as e:
            print(f"Error creating negotiation index: {e}")
            return False

    def create_reasoning_index(self) -> bool:
        """Create reasoning traces index.

        Returns:
            True if created successfully
        """
        index_body = {
            "settings": {
                "index": {
                    "number_of_shards": 1,
                    "number_of_replicas": 0
                }
            },
            "mappings": {
                "properties": {
                    "trace_id": {"type": "keyword"},
                    "negotiation_id": {"type": "keyword"},
                    "agent_name": {"type": "keyword"},
                    "decision_point": {"type": "text"},
                    "reasoning": {"type": "text"},
                    "llm_used": {"type": "boolean"},
                    "timestamp": {"type": "date"}
                }
            }
        }

        try:
            if self.client.indices.exists(index=self.reasoning_index):
                return True
            
            response = self.client.indices.create(
                index=self.reasoning_index,
                body=index_body
            )
            print(f"Created index: {self.reasoning_index}")
            return response.get('acknowledged', False)
        
        except Exception as e:
            print(f"Error creating reasoning index: {e}")
            return False

    def index_resort(self, resort_data: Dict[str, Any], embedding: List[float]) -> bool:
        """Index a resort with its embedding.

        Args:
            resort_data: Resort information
            embedding: Vector embedding

        Returns:
            True if indexed successfully
        """
        try:
            document = {
                **resort_data,
                "embedding": embedding
            }
            
            response = self.client.index(
                index=self.resort_index,
                id=resort_data['resort_id'],
                body=document
            )
            
            return response.get('result') in ['created', 'updated']
        
        except Exception as e:
            print(f"Error indexing resort: {e}")
            return False

    def search_similar_resorts(
        self,
        query_embedding: List[float],
        filters: Optional[Dict[str, Any]] = None,
        size: int = 10
    ) -> List[Dict[str, Any]]:
        """Search for similar resorts using vector similarity.

        Args:
            query_embedding: Query vector
            filters: Optional filters (vacation_type, country, etc.)
            size: Number of results

        Returns:
            List of similar resorts
        """
        try:
            # Build query
            query = {
                "size": size,
                "query": {
                    "bool": {
                        "must": [
                            {
                                "knn": {
                                    "embedding": {
                                        "vector": query_embedding,
                                        "k": size
                                    }
                                }
                            }
                        ]
                    }
                }
            }

            # Add filters if provided
            if filters:
                filter_clauses = []
                for field, value in filters.items():
                    if isinstance(value, list):
                        filter_clauses.append({"terms": {field: value}})
                    else:
                        filter_clauses.append({"term": {field: value}})
                
                if filter_clauses:
                    query["query"]["bool"]["filter"] = filter_clauses

            response = self.client.search(
                index=self.resort_index,
                body=query
            )

            results = []
            for hit in response['hits']['hits']:
                result = hit['_source']
                result['score'] = hit['_score']
                results.append(result)

            return results

        except Exception as e:
            print(f"Error searching resorts: {e}")
            return []

    def store_negotiation_memory(self, negotiation_data: Dict[str, Any]) -> bool:
        """Store negotiation memory for learning.

        Args:
            negotiation_data: Negotiation information

        Returns:
            True if stored successfully
        """
        try:
            response = self.client.index(
                index=self.negotiation_index,
                id=negotiation_data['negotiation_id'],
                body=negotiation_data
            )
            
            return response.get('result') in ['created', 'updated']
        
        except Exception as e:
            print(f"Error storing negotiation memory: {e}")
            return False

    def store_reasoning_trace(self, trace_data: Dict[str, Any]) -> bool:
        """Store reasoning trace for audit.

        Args:
            trace_data: Reasoning trace information

        Returns:
            True if stored successfully
        """
        try:
            response = self.client.index(
                index=self.reasoning_index,
                id=trace_data['trace_id'],
                body=trace_data
            )
            
            return response.get('result') in ['created', 'updated']
        
        except Exception as e:
            print(f"Error storing reasoning trace: {e}")
            return False

    def health_check(self) -> bool:
        """Check if OpenSearch is healthy.

        Returns:
            True if healthy
        """
        try:
            health = self.client.cluster.health()
            return health['status'] in ['green', 'yellow']
        except Exception:
            return False


# Global instance
_opensearch_service: Optional[OpenSearchService] = None


def get_opensearch_service() -> OpenSearchService:
    """Get or create global OpenSearch service instance.

    Returns:
        OpenSearchService instance
    """
    global _opensearch_service
    if _opensearch_service is None:
        _opensearch_service = OpenSearchService()
    return _opensearch_service
