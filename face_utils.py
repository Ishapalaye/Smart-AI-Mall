import io
import json
import numpy as np
import face_recognition
from PIL import Image
from db import get_connection


def get_embedding(image_bytes):
    """Photo bytes -> 128 numbers. Returns None if no face found."""
    img = np.array(Image.open(io.BytesIO(image_bytes)).convert("RGB"))
    encodings = face_recognition.face_encodings(img)
    if len(encodings) == 0:
        return None
    return encodings[0]


def find_customer(new_embedding, threshold=0.5):
    """Compare new face with all saved faces.
    Small distance = same person. Returns customer dict or None."""
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT customer_id, name, mobile, face_embedding FROM customers")
    rows = cur.fetchall()
    conn.close()

    if not rows:
        return None

    known = [np.array(json.loads(r["face_embedding"])) for r in rows]
    distances = face_recognition.face_distance(known, new_embedding)
    best = int(np.argmin(distances))

    if distances[best] <= threshold:
        return rows[best]
    return None