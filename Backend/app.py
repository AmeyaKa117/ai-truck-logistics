from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn
from typing import List, Dict, Any
import json
import base64
from datetime import datetime
import io
from PIL import Image
import numpy as np
import cv2
import hashlib
from pathlib import Path
import sqlite3
import logging

# Import our custom modules (we'll create these next)
from models.detection import DamageDetector
from models.comparison import ImageComparator
from models.plate_reader import PlateReader

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(title="Truck Damage Detection API", version="0.1.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # React frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize models
damage_detector = DamageDetector()
image_comparator = ImageComparator()
plate_reader = PlateReader()

# Simple SQLite database setup
def init_db():
    conn = sqlite3.connect('truck_damage.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS inspections
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  truck_id TEXT,
                  license_plate TEXT,
                  timestamp TEXT,
                  image_before TEXT,
                  image_after TEXT,
                  damages_detected TEXT,
                  status TEXT)''')
    conn.commit()
    conn.close()

init_db()

@app.get("/")
async def root():
    return {"message": "Truck Damage Detection API", "status": "running"}

@app.post("/api/upload/before")
async def upload_before_image(file: UploadFile = File(...)):
    """Upload 'before' image of truck"""
    try:
        # Read image
        contents = await file.read()
        image = Image.open(io.BytesIO(contents))
        
        # Convert to numpy array for processing
        img_array = np.array(image)
        
        # Detect license plate
        plate_text = plate_reader.read_plate(img_array)
        
        # Run initial damage detection (baseline)
        damages = damage_detector.detect(img_array)
        
        # Generate unique ID for this inspection
        inspection_id = hashlib.md5(contents).hexdigest()[:8]
        
        # Save to database
        conn = sqlite3.connect('truck_damage.db')
        c = conn.cursor()
        
        # Convert image to base64 for storage
        img_base64 = base64.b64encode(contents).decode('utf-8')
        
        c.execute("""INSERT INTO inspections 
                     (truck_id, license_plate, timestamp, image_before, status)
                     VALUES (?, ?, ?, ?, ?)""",
                  (inspection_id, plate_text, datetime.now().isoformat(), 
                   img_base64, 'before_uploaded'))
        conn.commit()
        inspection_db_id = c.lastrowid
        conn.close()
        
        return JSONResponse({
            "status": "success",
            "inspection_id": inspection_id,
            "db_id": inspection_db_id,
            "license_plate": plate_text,
            "initial_damages": len(damages),
            "message": "Before image uploaded successfully"
        })
        
    except Exception as e:
        logger.error(f"Error uploading before image: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/upload/after/{inspection_id}")
async def upload_after_image(inspection_id: str, file: UploadFile = File(...)):
    """Upload 'after' image and run comparison"""
    try:
        # Read image
        contents = await file.read()
        image = Image.open(io.BytesIO(contents))
        img_array = np.array(image)
        
        # Get before image from database
        conn = sqlite3.connect('truck_damage.db')
        c = conn.cursor()
        c.execute("SELECT image_before FROM inspections WHERE truck_id = ?", 
                  (inspection_id,))
        result = c.fetchone()
        
        if not result:
            raise HTTPException(status_code=404, detail="Inspection not found")
        
        # Decode before image
        before_img_base64 = result[0]
        before_img_bytes = base64.b64decode(before_img_base64)
        before_image = Image.open(io.BytesIO(before_img_bytes))
        before_array = np.array(before_image)
        
        # Detect damages in after image
        after_damages = damage_detector.detect(img_array)
        before_damages = damage_detector.detect(before_array)
        
        # Compare images
        differences = image_comparator.compare(before_array, img_array)
        
        # Find new damages
        new_damages = []
        for damage in after_damages:
            is_new = True
            for old_damage in before_damages:
                if damage_detector.is_same_damage(damage, old_damage):
                    is_new = False
                    break
            if is_new:
                new_damages.append(damage)
        
        # Update database
        after_img_base64 = base64.b64encode(contents).decode('utf-8')
        damages_json = json.dumps({
            "before_count": len(before_damages),
            "after_count": len(after_damages),
            "new_damages": len(new_damages),
            "damages": [d.dict() if hasattr(d, 'dict') else d for d in new_damages]
        })
        
        c.execute("""UPDATE inspections 
                     SET image_after = ?, damages_detected = ?, status = ?
                     WHERE truck_id = ?""",
                  (after_img_base64, damages_json, 'completed', inspection_id))
        conn.commit()
        conn.close()
        
        return JSONResponse({
            "status": "success",
            "inspection_id": inspection_id,
            "before_damages": len(before_damages),
            "after_damages": len(after_damages),
            "new_damages": len(new_damages),
            "alert": len(new_damages) > 0,
            "damage_details": new_damages,
            "message": f"Found {len(new_damages)} new damages"
        })
        
    except Exception as e:
        logger.error(f"Error uploading after image: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/inspections")
async def get_all_inspections():
    """Get all inspections from database"""
    try:
        conn = sqlite3.connect('truck_damage.db')
        c = conn.cursor()
        c.execute("""SELECT id, truck_id, license_plate, timestamp, 
                            damages_detected, status 
                     FROM inspections ORDER BY timestamp DESC""")
        
        inspections = []
        for row in c.fetchall():
            damages_data = json.loads(row[4]) if row[4] else {}
            inspections.append({
                "id": row[0],
                "truck_id": row[1],
                "license_plate": row[2],
                "timestamp": row[3],
                "damages": damages_data,
                "status": row[5]
            })
        
        conn.close()
        return JSONResponse({"inspections": inspections})
        
    except Exception as e:
        logger.error(f"Error fetching inspections: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/inspection/{inspection_id}")
async def get_inspection_details(inspection_id: str):
    """Get detailed inspection data including images"""
    try:
        conn = sqlite3.connect('truck_damage.db')
        c = conn.cursor()
        c.execute("""SELECT * FROM inspections WHERE truck_id = ?""", 
                  (inspection_id,))
        row = c.fetchone()
        conn.close()
        
        if not row:
            raise HTTPException(status_code=404, detail="Inspection not found")
        
        damages_data = json.loads(row[6]) if row[6] else {}
        
        return JSONResponse({
            "id": row[0],
            "truck_id": row[1],
            "license_plate": row[2],
            "timestamp": row[3],
            "image_before": row[4],  # Base64 encoded
            "image_after": row[5],   # Base64 encoded
            "damages": damages_data,
            "status": row[7]
        })
        
    except Exception as e:
        logger.error(f"Error fetching inspection details: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/detect-damage")
async def detect_damage_only(file: UploadFile = File(...)):
    """Quick damage detection without comparison"""
    try:
        contents = await file.read()
        image = Image.open(io.BytesIO(contents))
        img_array = np.array(image)
        
        # Detect damages
        damages = damage_detector.detect(img_array)
        
        # Detect license plate
        plate_text = plate_reader.read_plate(img_array)
        
        # Draw bounding boxes on image
        annotated_img = damage_detector.draw_boxes(img_array, damages)
        
        # Convert annotated image to base64
        pil_img = Image.fromarray(annotated_img)
        buffered = io.BytesIO()
        pil_img.save(buffered, format="PNG")
        img_base64 = base64.b64encode(buffered.getvalue()).decode('utf-8')
        
        return JSONResponse({
            "status": "success",
            "damages_count": len(damages),
            "license_plate": plate_text,
            "damages": damages,
            "annotated_image": img_base64
        })
        
    except Exception as e:
        logger.error(f"Error detecting damage: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/stats")
async def get_statistics():
    """Get overall statistics"""
    try:
        conn = sqlite3.connect('truck_damage.db')
        c = conn.cursor()
        
        # Total inspections
        c.execute("SELECT COUNT(*) FROM inspections")
        total = c.fetchone()[0]
        
        # Completed inspections
        c.execute("SELECT COUNT(*) FROM inspections WHERE status = 'completed'")
        completed = c.fetchone()[0]
        
        # Inspections with damage
        c.execute("""SELECT COUNT(*) FROM inspections 
                     WHERE damages_detected IS NOT NULL 
                     AND damages_detected != '{}'""")
        with_damage = c.fetchone()[0]
        
        conn.close()
        
        return JSONResponse({
            "total_inspections": total,
            "completed_inspections": completed,
            "inspections_with_damage": with_damage,
            "damage_rate": (with_damage / completed * 100) if completed > 0 else 0
        })
        
    except Exception as e:
        logger.error(f"Error fetching statistics: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)