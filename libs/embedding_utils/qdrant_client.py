"""
Qdrant vector database manager for Svaraloka Music Lab.
"""

import uuid
from typing import Dict, Any, List, Optional

from qdrant_client import QdrantClient
from qdrant_client.models import (
    VectorParams,
    Distance,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)


COLLECTION_NAME = "svaraloka_tracks"
DEFAULT_VECTOR_DIM = 128


class QdrantManager:
    """Manages Qdrant vector database operations for music embeddings."""

    def __init__(
        self,
        url: str = "http://localhost:6333",
        collection_name: str = COLLECTION_NAME,
        vector_dim: int = DEFAULT_VECTOR_DIM,
    ):
        self.client = QdrantClient(url=url)
        self.collection_name = collection_name
        self.vector_dim = vector_dim
        self._ensure_collection()

    def _ensure_collection(self):
        """Create collection if it doesn't exist."""
        collections = self.client.get_collections().collections
        names = [c.name for c in collections]

        if self.collection_name not in names:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=self.vector_dim,
                    distance=Distance.COSINE,
                ),
            )

    def index_track(
        self,
        track_id: str,
        embedding: list,
        metadata: Dict[str, Any],
    ) -> str:
        """
        Index a music track embedding with metadata.

        Args:
            track_id: Unique track identifier.
            embedding: Embedding vector (list of floats).
            metadata: Track metadata (title, tags, bpm, etc.).

        Returns:
            Track ID.
        """
        point = PointStruct(
            id=track_id if isinstance(track_id, int) else str(uuid.uuid5(uuid.NAMESPACE_DNS, track_id)).int >> 64,
            vector=embedding,
            payload={
                "track_id": track_id,
                "title": metadata.get("title", ""),
                "tags": metadata.get("tags", []),
                "mood_tags": metadata.get("mood_tags", []),
                "bpm": metadata.get("bpm", 0),
                "duration": metadata.get("duration", 0),
                "dominant_frequency": metadata.get("dominant_frequency", 0),
                "file_path": metadata.get("file_path", ""),
                "category": metadata.get("category", "meditation"),
            },
        )

        self.client.upsert(
            collection_name=self.collection_name,
            points=[point],
        )

        return track_id

    def search(
        self,
        query_embedding: list,
        limit: int = 10,
        tags_filter: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Search for similar tracks by embedding vector.

        Args:
            query_embedding: Query embedding vector.
            limit: Maximum results.
            tags_filter: Optional tag filter.

        Returns:
            List of matched tracks with scores.
        """
        search_filter = None
        if tags_filter:
            search_filter = Filter(
                must=[
                    FieldCondition(
                        key="tags",
                        match=MatchValue(value=tag),
                    )
                    for tag in tags_filter
                ]
            )

        results = self.client.search(
            collection_name=self.collection_name,
            query_vector=query_embedding,
            limit=limit,
            query_filter=search_filter,
        )

        return [
            {
                "track_id": hit.payload.get("track_id", ""),
                "title": hit.payload.get("title", ""),
                "tags": hit.payload.get("tags", []),
                "mood_tags": hit.payload.get("mood_tags", []),
                "bpm": hit.payload.get("bpm", 0),
                "duration": hit.payload.get("duration", 0),
                "file_path": hit.payload.get("file_path", ""),
                "score": hit.score,
            }
            for hit in results
        ]

    def get_all_tracks(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get all indexed tracks."""
        result = self.client.scroll(
            collection_name=self.collection_name,
            limit=limit,
        )
        return [
            {
                "track_id": point.payload.get("track_id", ""),
                "title": point.payload.get("title", ""),
                "tags": point.payload.get("tags", []),
                **point.payload,
            }
            for point in result[0]
        ]

    def delete_track(self, track_id: str) -> bool:
        """Delete a track by ID."""
        point_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, track_id)).int >> 64
        self.client.delete(
            collection_name=self.collection_name,
            points_selector=[point_id],
        )
        return True

    def get_collection_info(self) -> Dict[str, Any]:
        """Get collection statistics."""
        info = self.client.get_collection(self.collection_name)
        return {
            "name": self.collection_name,
            "vectors_count": info.vectors_count,
            "points_count": info.points_count,
            "status": str(info.status),
        }
