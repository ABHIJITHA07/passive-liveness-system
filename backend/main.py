from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import time
from datetime import datetime
import logging
from model import LivenessAnalyzer

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="PassiveLiveness API",
    description="Image-based Passive Liveness & Spoof Detection System",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global analyzer instance
analyzer = None

@app.on_event("startup")
async def startup_event():
    """Initialize the analyzer on startup"""
    global analyzer
    try:
        logger.info("Initializing LivenessAnalyzer...")
        analyzer = LivenessAnalyzer()
        logger.info("LivenessAnalyzer initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize analyzer: {e}")
        raise


@app.get("/health", tags=["Health"])
async def health_check():
    """
    System health check endpoint
    
    Returns:
    - status: System status (healthy/unhealthy)
    - timestamp: Current server time
    - version: API version
    """
    try:
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "version": "1.0.0",
            "model_loaded": analyzer is not None
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=500, detail="System health check failed")


@app.post("/analyze", tags=["Analysis"])
async def analyze_image(file: UploadFile = File(...)):
    """
    Analyze uploaded image for liveness/spoof detection
    
    Args:
    - file: Image file (JPG or PNG)
    
    Returns:
    - prediction: "REAL" or "SPOOF"
    - spoof_score: Probability score (0-1)
    - confidence: Confidence percentage
    - explanations: List of human-readable reasons
    - image_hash: SHA256 hash of image
    - detailed_scores: Individual feature analysis scores
    """
    
    # Check if analyzer is initialized
    if analyzer is None:
        logger.error("Analyzer not initialized")
        raise HTTPException(status_code=500, detail="System not ready. Analyzer not initialized.")
    
    try:
        # Validate file type
        if file.filename is None:
            raise HTTPException(status_code=400, detail="No filename provided")
        
        content_type = file.content_type
        if content_type not in ['image/jpeg', 'image/png', 'image/jpg']:
            raise HTTPException(
                status_code=400, 
                detail=f"Unsupported file type: {content_type}. Only JPEG and PNG allowed."
            )
        
        # Read file
        logger.info(f"Processing image: {file.filename}")
        start_time = time.time()
        
        image_bytes = await file.read()
        
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Empty file provided")
        
        # Analyze image
        result = analyzer.analyze(image_bytes)
        
        inference_time = time.time() - start_time
        
        # Add metadata
        result["filename"] = file.filename
        result["file_size_bytes"] = len(image_bytes)
        result["inference_time_seconds"] = round(inference_time, 3)
        result["timestamp"] = datetime.now().isoformat()
        
        logger.info(f"Analysis complete for {file.filename}: {result['prediction']} (score: {result['spoof_score']})")
        
        return JSONResponse(status_code=200, content=result)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error analyzing image: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@app.get("/", tags=["Info"])
async def root():
    """API information endpoint"""
    return {
        "name": "PassiveLiveness API",
        "description": "Image-based Passive Liveness & Spoof Detection System",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "analyze": "/analyze",
            "docs": "/docs"
        }
    }


@app.get("/docs-custom", tags=["Info"])
async def custom_docs():
    """Custom documentation"""
    return {
        "title": "PassiveLiveness API Documentation",
        "endpoints": [
            {
                "method": "POST",
                "path": "/analyze",
                "description": "Analyze image for spoof detection",
                "parameters": {
                    "file": "Image file (JPG/PNG, max 10000x10000 pixels)"
                },
                "response": {
                    "prediction": "REAL or SPOOF",
                    "spoof_score": "0.0-1.0",
                    "confidence": "0-100%",
                    "explanations": "Array of reasons",
                    "image_hash": "SHA256 hash",
                    "detailed_scores": "Individual feature scores",
                    "inference_time_seconds": "Processing time"
                }
            },
            {
                "method": "GET",
                "path": "/health",
                "description": "Check system health",
                "response": {
                    "status": "System status",
                    "model_loaded": "True/False"
                }
            }
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
