"""
Svaraloka Music Lab - Binaural Beat Engine
Generates stereo binaural beat audio files.
"""

import os
import sys
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import Optional

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "libs"))

from frequency_tools import BinauralGenerator, BRAINWAVE_TABLE

app = FastAPI(title="Svaraloka Binaural Engine", version="1.0.0")

OUTPUT_DIR = os.environ.get("OUTPUT_DIR", "/app/output")
binaural = BinauralGenerator(output_dir=OUTPUT_DIR)


class BinauralRequest(BaseModel):
    base_frequency: float = Field(200, ge=20, le=1000)
    beat_frequency: float = Field(6, ge=0.5, le=80)
    duration: int = Field(300, ge=5, le=3600)
    wave_type: Optional[str] = None
    title: Optional[str] = None
    volume: float = Field(0.8, ge=0.1, le=1.0)
    add_ambient: bool = True


@app.get("/health")
async def health():
    return {"status": "ok", "service": "binaural-engine"}


@app.get("/metrics")
async def metrics():
    return {"service": "binaural-engine", "binaural_beats_generated_total": 0}


@app.get("/brainwaves")
async def brainwaves():
    """Get brainwave frequency reference table."""
    return BRAINWAVE_TABLE


@app.post("/generate")
async def generate(request: BinauralRequest):
    """Generate a binaural beat audio file."""
    try:
        result = binaural.generate(
            base_frequency=request.base_frequency,
            beat_frequency=request.beat_frequency,
            duration=request.duration,
            wave_type=request.wave_type,
            title=request.title,
            volume=request.volume,
            add_ambient=request.add_ambient,
        )
        return {
            "status": "completed",
            **result,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")


@app.get("/download/{filename}")
async def download(filename: str):
    file_path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(file_path, media_type="audio/wav", filename=filename)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
