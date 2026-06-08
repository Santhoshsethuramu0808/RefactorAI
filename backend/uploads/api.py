from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks, UploadFile, File, Form
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging
import uuid
from pathlib import Path
import json

from config.settings import settings
from pipelines.enhanced_rag_pipeline import EnhancedRAGPipeline

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Enhanced RAG Pipeline API",
    description="AI-powered document intelligence API with multi-modal support",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
import os as _os
_cors_origins = [o.strip() for o in _os.getenv('CORS_ORIGINS', 'http://localhost:3000').split(',') if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"],
)

# Security
security = HTTPBearer() if settings.ENABLE_AUTH else None

# Global pipeline instance
pipeline = None

# Pydantic models
class QueryRequest(BaseModel):
    question: str = Field(..., description="The question to ask")
    search_type: Optional[str] = Field("hybrid", description="Search type: semantic, keyword, hybrid")
    filters: Optional[Dict[str, Any]] = Field(None, description="Optional filters for search")
    user_id: Optional[str] = Field(None, description="User identifier for personalization")

class QueryResponse(BaseModel):
    answer: str
    sources: List[str]
    search_type: str
    query_expanded: bool
    cache_hit: bool
    response_time: float
    total_chunks_searched: int
    conversation_context_used: bool
    query_id: str

class DocumentUploadResponse(BaseModel):
    success: bool
    filename: str
    file_size: int
    content_type: str
    upload_id: str

class InitializationResponse(BaseModel):
    success: bool
    message: str
    documents_processed: Optional[int] = None
    chunks_created: Optional[int] = None
    ingestion_time: Optional[float] = None
    file_types: Optional[List[str]] = None

class AnalyticsResponse(BaseModel):
    total_queries: int
    total_documents: int
    total_chunks: int
    ingestion_time: float
    avg_query_time: float
    cache_performance: Dict[str, int]
    search_type_distribution: Dict[str, int]
    error_count: int
    cache_hit_rate: float
    document_info: Dict[str, Any]
    timestamp: str

class SummaryRequest(BaseModel):
    document_name: Optional[str] = Field(None, description="Specific document to summarize, or None for all")

class SummaryResponse(BaseModel):
    summary: str
    document: str
    chunks_processed: int

class HealthResponse(BaseModel):
    status: str
    components: Dict[str, str]
    timestamp: str
    version: str = "2.0.0"

class ExportResponse(BaseModel):
    data: Dict[str, Any]
    format: str
    timestamp: str

# Dependencies
def get_pipeline() -> EnhancedRAGPipeline:
    """Get or initialize the RAG pipeline"""
    global pipeline
    if pipeline is None:
        pipeline = EnhancedRAGPipeline()
    return pipeline

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    """Verify authentication token (simplified)"""
    if settings.ENABLE_AUTH:
        # In production, validate JWT token properly
        token = credentials.credentials
        if not token or token != "demo-token":  # Simplified check
            raise HTTPException(status_code=401, detail="Invalid authentication token")
        return token
    return "anonymous"

# Routes
@app.get("/", tags=["General"])
async def root():
    """API root endpoint"""
    return {
        "message": "Enhanced RAG Pipeline API",
        "version": "2.0.0",
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check(pipeline: EnhancedRAGPipeline = Depends(get_pipeline)):
    """System health check"""
    try:
        health = pipeline.health_check()
        return HealthResponse(**health)
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=500, detail="Health check failed")

@app.post("/initialize", response_model=InitializationResponse, tags=["Initialization"])
async def initialize_system(
    background_tasks: BackgroundTasks,
    force_reingest: bool = False,
    pipeline: EnhancedRAGPipeline = Depends(get_pipeline),
    token: str = Depends(verify_token)
):
    """Initialize or re-initialize the RAG system"""
    try:
        # Check if documents exist
        data_dir = Path('./data/raw')
        if not data_dir.exists():
            data_dir.mkdir(parents=True, exist_ok=True)

        documents_exist = any(data_dir.iterdir()) if data_dir.exists() else False

        if not documents_exist:
            raise HTTPException(status_code=400, detail="No documents found. Please upload documents first.")

        # Perform ingestion
        result = pipeline.ingest(force_reingest=force_reingest)

        return InitializationResponse(
            success=True,
            message="System initialized successfully" if not force_reingest else "System re-initialized",
            **result
        )

    except Exception as e:
        logger.error(f"Initialization failed: {e}")
        raise HTTPException(status_code=500, detail=f"Initialization failed: {str(e)}")

@app.post("/query", response_model=QueryResponse, tags=["Query"])
async def query_documents(
    request: QueryRequest,
    pipeline: EnhancedRAGPipeline = Depends(get_pipeline),
    token: str = Depends(verify_token)
):
    """Query the document collection"""
    try:
        result = pipeline.query(
            question=request.question,
            search_type=request.search_type,
            filters=request.filters
        )

        if 'error' in result:
            raise HTTPException(status_code=400, detail=result['error'])

        return QueryResponse(
            query_id=str(uuid.uuid4()),
            **result
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Query failed: {e}")
        raise HTTPException(status_code=500, detail=f"Query processing failed: {str(e)}")

@app.post("/upload", response_model=DocumentUploadResponse, tags=["Documents"])
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    pipeline: EnhancedRAGPipeline = Depends(get_pipeline),
    token: str = Depends(verify_token)
):
    """Upload a document for processing"""
    try:
        # Validate file type
        if file.filename:
            file_ext = file.filename.split('.')[-1].lower()
            if f'.{file_ext}' not in settings.SUPPORTED_FILE_TYPES:
                raise HTTPException(status_code=400, detail=f"Unsupported file type: {file_ext}")

        # Validate file size
        file_content = await file.read()
        if len(file_content) > settings.MAX_FILE_SIZE:
            raise HTTPException(status_code=400, detail=f"File too large. Maximum size: {settings.MAX_FILE_SIZE // (1024*1024)}MB")

        # Save file
        upload_dir = Path('./data/raw')
        upload_dir.mkdir(exist_ok=True)

        file_path = upload_dir / file.filename
        with open(file_path, 'wb') as f:
            f.write(file_content)

        # Mark system as needing re-initialization
        # In a real implementation, you might want to trigger background re-indexing

        return DocumentUploadResponse(
            success=True,
            filename=file.filename,
            file_size=len(file_content),
            content_type=file.content_type or "application/octet-stream",
            upload_id=str(uuid.uuid4())
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@app.get("/documents", tags=["Documents"])
async def get_documents_info(
    pipeline: EnhancedRAGPipeline = Depends(get_pipeline),
    token: str = Depends(verify_token)
):
    """Get information about ingested documents"""
    try:
        doc_info = pipeline.get_document_info()
        return doc_info
    except Exception as e:
        logger.error(f"Failed to get document info: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve document information")

@app.post("/summarize", response_model=SummaryResponse, tags=["Analysis"])
async def summarize_documents(
    request: SummaryRequest,
    pipeline: EnhancedRAGPipeline = Depends(get_pipeline),
    token: str = Depends(verify_token)
):
    """Generate document summary"""
    try:
        result = pipeline.summarize_document(request.document_name)

        if 'error' in result:
            raise HTTPException(status_code=400, detail=result['error'])

        return SummaryResponse(**result)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Summarization failed: {e}")
        raise HTTPException(status_code=500, detail=f"Summarization failed: {str(e)}")

@app.get("/analytics", response_model=AnalyticsResponse, tags=["Analytics"])
async def get_analytics(
    pipeline: EnhancedRAGPipeline = Depends(get_pipeline),
    token: str = Depends(verify_token)
):
    """Get system analytics"""
    try:
        analytics = pipeline.get_analytics()
        return AnalyticsResponse(**analytics)
    except Exception as e:
        logger.error(f"Failed to get analytics: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve analytics")

@app.post("/export", response_model=ExportResponse, tags=["Export"])
async def export_data(
    format_type: str = "json",
    pipeline: EnhancedRAGPipeline = Depends(get_pipeline),
    token: str = Depends(verify_token)
):
    """Export system data"""
    try:
        if format_type not in ["json", "text"]:
            raise HTTPException(status_code=400, detail="Invalid format. Use 'json' or 'text'")

        result = pipeline.export_data(format_type)

        if 'error' in result:
            raise HTTPException(status_code=400, detail=result['error'])

        return ExportResponse(
            data=result,
            format=format_type,
            timestamp=datetime.utcnow().isoformat()
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Export failed: {e}")
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")

@app.post("/cache/clear", tags=["Maintenance"])
async def clear_cache(
    pipeline: EnhancedRAGPipeline = Depends(get_pipeline),
    token: str = Depends(verify_token)
):
    """Clear search cache"""
    try:
        pipeline.clear_cache()
        return {"message": "Cache cleared successfully"}
    except Exception as e:
        logger.error(f"Cache clear failed: {e}")
        raise HTTPException(status_code=500, detail="Failed to clear cache")

# Webhook endpoints for integrations
@app.post("/webhooks/slack", tags=["Integrations"])
async def slack_webhook(payload: Dict[str, Any]):
    """Slack integration webhook"""
    try:
        # Extract question from Slack payload
        if "event" in payload and payload["event"].get("type") == "app_mention":
            text = payload["event"].get("text", "").replace("<@BOT_ID>", "").strip()

            if text:
                # Process query
                pipeline = get_pipeline()
                result = pipeline.query(text)

                # In a real implementation, you'd send response back to Slack
                return {
                    "response_type": "in_channel",
                    "text": result.get("answer", "Sorry, I couldn't process your request.")
                }

        return {"ok": True}

    except Exception as e:
        logger.error(f"Slack webhook failed: {e}")
        raise HTTPException(status_code=500, detail="Webhook processing failed")

@app.post("/webhooks/discord", tags=["Integrations"])
async def discord_webhook(payload: Dict[str, Any]):
    """Discord integration webhook"""
    try:
        # Similar to Slack webhook but for Discord
        # Implementation would depend on Discord's webhook format
        return {"message": "Discord webhook received"}
    except Exception as e:
        logger.error(f"Discord webhook failed: {e}")
        raise HTTPException(status_code=500, detail="Webhook processing failed")

# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return {
        "error": True,
        "message": exc.detail,
        "status_code": exc.status_code
    }

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}")
    return {
        "error": True,
        "message": "Internal server error",
        "status_code": 500
    }

if __name__ == "__main__":
    import uvicorn

    # Initialize pipeline on startup
    pipeline = EnhancedRAGPipeline()

    # Run server
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )