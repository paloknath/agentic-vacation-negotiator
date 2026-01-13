
import asyncio
import sys
import json
from pathlib import Path
from opensearchpy import AsyncOpenSearch
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.config import get_settings
from src.models.database import Resort
from src.services.llm_service import get_llm_service

async def main():
    settings = get_settings()
    
    print("1. Connecting to Database...")
    # 1. Connect to Postgres
    engine = create_async_engine(settings.database_url)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    print("2. Connecting to OpenSearch...")
    # 2. Connect to OpenSearch
    os_client = AsyncOpenSearch(
        hosts=[{'host': 'localhost', 'port': 9200}],
        http_auth=None,
        use_ssl=False,
        verify_certs=False,
        ssl_show_warn=False
    )
    
    # Check connection
    try:
        info = await os_client.info()
        print(f"Connected to OpenSearch: {info['version']['number']}")
    except Exception as e:
        print(f"Failed to connect to OpenSearch: {e}")
        return
    
    # 3. Create Index
    index_name = "rci-resorts"
    index_body = {
        "settings": {
            "index": {
                "knn": True
            }
        },
        "mappings": {
            "properties": {
                "embedding": {
                    "type": "knn_vector",
                    "dimension": 768 # Text-embedding-004
                },
                "text": {"type": "text"},
                "resort_id": {"type": "keyword"},
                "name": {"type": "text"},
                "location": {"type": "text"},
                "vacation_type": {"type": "keyword"}
            }
        }
    }
    
    exists = await os_client.indices.exists(index=index_name)
    if not exists:
        await os_client.indices.create(index=index_name, body=index_body)
        print(f"Index {index_name} created.")
    else:
        print(f"Index {index_name} already exists.")

    # 4. Fetch Resorts & Generate Embeddings
    print("4. Fetching Resorts & Indexing...")
    llm = get_llm_service()
    if not llm.enabled and not settings.gemini_api_key:
        print("Error: LLM service disabled or missing GEMINI_API_KEY")
        return

    async with async_session() as session:
        result = await session.execute(select(Resort))
        resorts = result.scalars().all()
        
        print(f"Found {len(resorts)} resorts to index.")
        
        count = 0
        for resort in resorts:
            # Construct text
            features_str = json.dumps(resort.features or {})
            amenities_str = ", ".join(resort.amenities or [])
            
            text = (
                f"{resort.name} in {resort.city}, {resort.state}. "
                f"{resort.description} "
                f"Type: {resort.vacation_type}. "
                f"Amenities: {amenities_str}. "
                f"Features: {features_str}"
            )
            
            # Get embedding
            try:
                # We need to manually enable the service if it was auto-disabled locally but we have keys
                # Actually helper methods in LLMService handle key check
                embedding = await llm.get_embedding(text)
                
                # Index
                doc = {
                    "resort_id": resort.id,
                    "name": resort.name,
                    "location": f"{resort.city}, {resort.state}",
                    "vacation_type": resort.vacation_type,
                    "text": text,
                    "embedding": embedding
                }
                
                await os_client.index(index=index_name, body=doc, id=resort.id)
                count += 1
                if count % 10 == 0:
                    print(f"Indexed {count}/{len(resorts)} resorts...")
                
            except Exception as e:
                print(f"Failed to index {resort.name}: {e}")

    print("Success! Data indexed.")
    await os_client.close()
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(main())
