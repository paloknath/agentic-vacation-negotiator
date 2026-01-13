"""Embedding service for generating vector embeddings."""

from typing import List, Optional
from sentence_transformers import SentenceTransformer
import numpy as np


class EmbeddingService:
    """Service for generating text embeddings."""

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        """Initialize embedding model.

        Args:
            model_name: Name of the sentence transformer model
        """
        self.model_name = model_name
        self.model: Optional[SentenceTransformer] = None
        self.dimension = 384  # all-MiniLM-L6-v2 dimension

    def _load_model(self) -> None:
        """Lazy load the model."""
        if self.model is None:
            print(f"Loading embedding model: {self.model_name}")
            self.model = SentenceTransformer(self.model_name)
            print("Model loaded successfully")

    def encode(self, text: str) -> List[float]:
        """Generate embedding for a single text.

        Args:
            text: Input text

        Returns:
            Embedding vector
        """
        self._load_model()
        embedding = self.model.encode(text, convert_to_numpy=True)
        return embedding.tolist()

    def encode_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts.

        Args:
            texts: List of input texts

        Returns:
            List of embedding vectors
        """
        self._load_model()
        embeddings = self.model.encode(texts, convert_to_numpy=True)
        return embeddings.tolist()

    def encode_resort(self, resort_data: dict) -> List[float]:
        """Generate embedding for a resort.

        Args:
            resort_data: Resort information

        Returns:
            Resort embedding vector
        """
        # Combine relevant fields for embedding
        text_parts = []
        
        if resort_data.get('name'):
            text_parts.append(resort_data['name'])
        
        if resort_data.get('location'):
            text_parts.append(resort_data['location'])
        
        if resort_data.get('country'):
            text_parts.append(resort_data['country'])
        
        if resort_data.get('description'):
            text_parts.append(resort_data['description'])
        
        if resort_data.get('vacation_type'):
            text_parts.append(f"{resort_data['vacation_type']} vacation")
        
        if resort_data.get('amenities'):
            amenities = resort_data['amenities']
            if isinstance(amenities, list):
                text_parts.append(", ".join(amenities))
            else:
                text_parts.append(str(amenities))
        
        # Combine all parts
        combined_text = ". ".join(text_parts)
        
        return self.encode(combined_text)

    def encode_preference(self, preferences: dict) -> List[float]:
        """Generate embedding for traveler preferences.

        Args:
            preferences: Traveler preferences

        Returns:
            Preference embedding vector
        """
        text_parts = []
        
        if preferences.get('destination'):
            text_parts.append(preferences['destination'])
        
        if preferences.get('vacation_type'):
            text_parts.append(f"{preferences['vacation_type']} vacation")
        
        if preferences.get('amenities_preferred'):
            amenities = preferences['amenities_preferred']
            if isinstance(amenities, list):
                text_parts.append(", ".join(amenities))
        
        if preferences.get('raw_request'):
            text_parts.append(preferences['raw_request'])
        
        combined_text = ". ".join(text_parts)
        
        return self.encode(combined_text)

    def similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """Calculate cosine similarity between two embeddings.

        Args:
            embedding1: First embedding
            embedding2: Second embedding

        Returns:
            Similarity score (0-1)
        """
        vec1 = np.array(embedding1)
        vec2 = np.array(embedding2)
        
        # Cosine similarity
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        similarity = dot_product / (norm1 * norm2)
        return float(similarity)


# Global instance
_embedding_service: Optional[EmbeddingService] = None


def get_embedding_service() -> EmbeddingService:
    """Get or create global embedding service instance.

    Returns:
        EmbeddingService instance
    """
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service
