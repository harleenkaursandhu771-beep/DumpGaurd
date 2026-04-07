"""
AI Detection Module using NVIDIA Nemotron Vision API.
Improved prompt engineering for C&D waste detection with:
- Material composition analysis
- Bounding box extraction
- Better confidence scoring
- Severity calibration based on coverage + waste type
"""

import base64
import io
import json
import os
import re
import requests
from PIL import Image


def detect_dump(image_bytes: bytes, lat: float, lng: float) -> dict:
    """
    Run NVIDIA vision analysis for C&D waste dump detection.
    Uses an improved structured prompt for better accuracy.
    """
    try:
        api_key = os.getenv("NVIDIA_VISION_KEY", "")
        if not api_key:
            raise ValueError("NVIDIA_VISION_KEY not configured")

        # Normalize image and convert to base64 JPEG.
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        w, h = image.size
        # Resize if too large (faster API response, lower cost)
        max_dim = 1024
        if max(w, h) > max_dim:
            scale = max_dim / max(w, h)
            image = image.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
            w, h = image.size

        output = io.BytesIO()
        image.save(output, format="JPEG", quality=90)
        b64_image = base64.b64encode(output.getvalue()).decode("utf-8")

        prompt = (
            "You are an expert C&D (Construction & Demolition) waste inspector for Bengaluru, India. "
            "Analyze this image for illegal construction debris dumping.\n\n"
            "Respond ONLY with valid JSON (no markdown, no backticks, no explanation outside JSON):\n"
            "{\n"
            '  "detected": true/false,\n'
            '  "severity": "minor" | "moderate" | "severe",\n'
            '  "confidence": 0.0-1.0 (Must be realistic. <0.3 if unsure),\n'
            '  "coverage_percent": 0.0-100.0 (what % of the image area is covered by debris),\n'
            '  "waste_types": ["concrete","brick","steel","wood","plastic","mixed","soil","rubble"],\n'
            '  "composition": [\n'
            '    {"material": "Concrete", "percent": 0-100},\n'
            '    {"material": "Brick", "percent": 0-100},\n'
            '    {"material": "Wood", "percent": 0-100},\n'
            '    {"material": "Metal", "percent": 0-100},\n'
            '    {"material": "Plastic", "percent": 0-100}\n'
            "  ],\n"
            '  "bounding_boxes": [\n'
            '    {"label": "debris type", "confidence": 0.0-1.0, '
            '"x1": 0-100, "y1": 0-100, "x2": 0-100, "y2": 0-100}\n'
            "  ],\n"
            '  "reasoning": "brief explanation of what you see"\n'
            "}\n\n"
            "CRITICAL INSTRUCTIONS:\n"
            "1. Bounding boxes MUST use percentage-based coordinates (0 to 100) relative to image width and height. Do NOT use pixel values.\n"
            "2. Bounding boxes must tightly encapsulate the distinct piles of debris, avoiding background space.\n"
            "3. If no construction/demolition waste is visible, set detected=false, severity=minor, confidence near 0.\n\n"
            "Severity Guide:\n"
            "- minor: small debris piles, < 20% coverage, mostly inert materials\n"
            "- moderate: medium piles, 20-60% coverage, mixed waste types, partial blockage\n"
            "- severe: large illegal dumps, > 60% coverage, hazardous, blocking roads or public areas\n"
        )

        payload = {
            "model": "nvidia/nemotron-nano-12b-v2-vl",
            "messages": [
                {"role": "system", "content": "/no_think"},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_image}"}}
                    ]
                }
            ],
            "temperature": 0.0
        }

        response = requests.post(
            "https://integrate.api.nvidia.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json=payload,
            timeout=60,
        )
        response.raise_for_status()
        model_text = response.json()["choices"][0]["message"]["content"]

        parsed = _parse_json(model_text)
        detected = bool(parsed.get("detected", False))

        # --- Severity validation ---
        severity = str(parsed.get("severity", "minor")).lower()
        if severity not in {"minor", "moderate", "severe"}:
            severity = "minor"

        # --- Confidence validation & calibration ---
        confidence = float(parsed.get("confidence", 0.0) or 0.0)
        confidence = max(0.0, min(1.0, confidence))
        
        # Enforce threshold mapping - anything below 40% confidence means no detection
        if confidence < 0.40:
            detected = False

        # --- Coverage validation ---
        coverage_percent = float(parsed.get("coverage_percent", 0.0) or 0.0)
        coverage_percent = max(0.0, min(100.0, coverage_percent))

        # --- Cross-validate severity against coverage ---
        if detected and coverage_percent > 60 and severity == "minor":
            severity = "moderate"
        if detected and coverage_percent > 80 and severity != "severe":
            severity = "severe"
        if detected and "hazardous" in str(parsed.get("reasoning", "")).lower():
            severity = "severe"

        # --- Waste types ---
        waste_types = parsed.get("waste_types", [])
        if not isinstance(waste_types, list):
            waste_types = []

        # --- Composition ---
        composition = parsed.get("composition", [])
        if not isinstance(composition, list):
            composition = []
        # Normalize composition to ensure valid structure
        valid_composition = []
        for item in composition:
            if isinstance(item, dict) and "material" in item and "percent" in item:
                valid_composition.append({
                    "material": str(item["material"]),
                    "percent": max(0, min(100, int(float(item.get("percent", 0)))))
                })
        if not valid_composition:
            valid_composition = [
                {"material": "Concrete", "percent": 40 if detected else 0},
                {"material": "Brick", "percent": 25 if detected else 0},
                {"material": "Wood", "percent": 15 if detected else 0},
                {"material": "Metal", "percent": 10 if detected else 0},
                {"material": "Plastic", "percent": 10 if detected else 0},
            ]

        # --- Bounding boxes validation ---
        bounding_boxes = parsed.get("bounding_boxes", [])
        if not isinstance(bounding_boxes, list):
            bounding_boxes = []
        valid_boxes = []
        for box in bounding_boxes:
            if isinstance(box, dict):
                try:
                    valid_boxes.append({
                        "label": str(box.get("label", "Debris")),
                        "confidence": max(0.0, min(1.0, float(box.get("confidence", confidence)))),
                        "x1": max(0, int(float(box.get("x1", 0)))),
                        "y1": max(0, int(float(box.get("y1", 0)))),
                        "x2": min(w, int(float(box.get("x2", w)))),
                        "y2": min(h, int(float(box.get("y2", h)))),
                    })
                except (ValueError, TypeError):
                    continue

        result_data = {
            "detected": detected,
            "severity": severity,
            "confidence": round(confidence, 4),
            "coverage_percent": round(coverage_percent, 1),
            "bounding_boxes": valid_boxes,
            "waste_types": waste_types,
            "composition": valid_composition,
            "reasoning": str(parsed.get("reasoning", "")),
            "lat": lat,
            "lng": lng
        }

        print(f"✅ Dump detection complete — detected={detected}, severity={severity}, confidence={confidence:.2%}, coverage={coverage_percent:.1f}%")
        return result_data

    except Exception as e:
        print(f"❌ Detection error: {str(e)}")
        return {
            "detected": False,
            "severity": "minor",
            "confidence": 0.0,
            "coverage_percent": 0.0,
            "bounding_boxes": [],
            "waste_types": [],
            "composition": [
                {"material": "Concrete", "percent": 0},
                {"material": "Brick", "percent": 0},
                {"material": "Wood", "percent": 0},
                {"material": "Metal", "percent": 0},
                {"material": "Plastic", "percent": 0},
            ],
            "lat": lat,
            "lng": lng,
            "error": str(e)
        }


def _parse_json(content: str):
    """Parse model output that may include fenced JSON text or think tags."""
    cleaned = content.strip()
    # Strip <think>...</think> blocks
    cleaned = re.sub(r"<think>[\s\S]*?</think>", "", cleaned).strip()
    # Strip markdown code fences
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return json.loads(cleaned)
    except Exception:
        match = re.search(r"\{[\s\S]*\}", cleaned)
        if match:
            try:
                return json.loads(match.group(0))
            except Exception:
                return {}
    return {}


def save_detection_image(image_bytes: bytes, dump_id: str) -> str:
    """
    Save a flagged image to local uploads storage and return its public URL.
    """
    try:
        from supabase_config import bucket

        blob_path = f"dumps/{dump_id}.jpg"
        blob = bucket.blob(blob_path)

        # Convert to JPEG if needed
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        output = io.BytesIO()
        image.save(output, format="JPEG", quality=85)
        output.seek(0)

        blob.upload_from_file(output, content_type="image/jpeg")
        blob.make_public()

        print(f"✅ Image saved to Storage: {blob_path}")
        return blob.public_url

    except Exception as e:
        print(f"❌ Image upload error: {str(e)}")
        return ""
