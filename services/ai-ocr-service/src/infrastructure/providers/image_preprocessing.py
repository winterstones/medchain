import cv2
import numpy as np

def enhance_image_for_ocr(file_bytes: bytes) -> bytes:
    """
    Traite une image brute avec OpenCV pour améliorer considérablement
    la lisibilité par des moteurs d'OCR traditionnels (comme Tesseract).
    
    1. Conversion en niveaux de gris.
    2. Filtre Bilatéral (bruit réduit, bords conservés).
    3. Seuillage adaptatif (texte noir sur fond blanc).
    """
    # 1. Convertir les bytes en tableau NumPy (compréhensible par OpenCV)
    np_arr = np.frombuffer(file_bytes, np.uint8)
    img_bgr = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    
    if img_bgr is None:
        # En cas d'échec de lecture, on renvoie les bytes originaux
        return file_bytes
        
    # 2. Passage en niveaux de gris
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    
    # 3. Réduction du bruit (Bilateral Filter)
    gray = cv2.bilateralFilter(gray, 7, 60, 60)
    
    # 4. Seuillage adaptatif (Binarisation locale)
    # THRESH_BINARY: Le texte devient noir (0), le fond blanc (255)
    # block_size = 41, C = 11 (valeurs empiriques issues des recherches Kaggle)
    thr = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY, 41, 11
    )
    
    # 5. Ré-encodage en bytes (format PNG sans perte)
    success, encoded_image = cv2.imencode('.png', thr)
    if success:
        return encoded_image.tobytes()
    else:
        return file_bytes
