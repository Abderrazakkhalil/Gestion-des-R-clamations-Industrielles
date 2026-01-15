# ocr_service.py
# ----------------------------
# Module de reconnaissance de texte OCR
# Supporte: Français, Arabe, Anglais
# LECTURE LIGNE PAR LIGNE
# ----------------------------

import easyocr
import numpy as np
from typing import Dict, List, Tuple
import re

# ----------------------------
# 🔹 Initialisation des lecteurs OCR (lazy loading)
# ----------------------------
_reader_fr_en = None
_reader_ar_en = None

def get_reader_fr_en():
    """Initialisation lazy du lecteur français/anglais"""
    global _reader_fr_en
    if _reader_fr_en is None:
        print("[OCR] Initialisation du lecteur FR/EN...")
        _reader_fr_en = easyocr.Reader(['fr', 'en'], gpu=False, verbose=False)
    return _reader_fr_en

def get_reader_ar_en():
    """Initialisation lazy du lecteur arabe/anglais"""
    global _reader_ar_en
    if _reader_ar_en is None:
        print("[OCR] Initialisation du lecteur AR/EN...")
        _reader_ar_en = easyocr.Reader(['ar', 'en'], gpu=False, verbose=False)
    return _reader_ar_en


# ----------------------------
# 🔹 Détection de la langue
# ----------------------------
def detect_language(text: str) -> str:
    """Détecte la langue dominante dans un texte"""
    if not text:
        return "unknown"
    
    arabic_pattern = re.compile(r'[\u0600-\u06FF]')
    french_pattern = re.compile(r'[àâäéèêëïîôùûüÿçÀÂÄÉÈÊËÏÎÔÙÛÜŸÇ]')
    
    arabic_count = len(arabic_pattern.findall(text))
    french_count = len(french_pattern.findall(text))
    
    if arabic_count > 0:
        return "ar"
    elif french_count > 0:
        return "fr"
    else:
        return "en"


# ----------------------------
# 🔹 Regroupement par lignes
# ----------------------------
def group_text_by_lines(results: List[Tuple], line_threshold: int = 15) -> List[List[Tuple]]:
    """
    Regroupe les textes détectés par ligne en fonction de leur position Y
    
    Args:
        results: Liste de tuples (bbox, text, confidence)
        line_threshold: Seuil de pixels pour considérer que deux textes sont sur la même ligne
        
    Returns:
        Liste de lignes, chaque ligne contenant plusieurs détections
    """
    if not results:
        return []
    
    # Extraire les coordonnées Y centrales de chaque bounding box
    results_with_y = []
    for bbox, text, conf in results:
        # Calculer le Y central de la bounding box
        y_coords = [point[1] for point in bbox]
        y_center = sum(y_coords) / len(y_coords)
        x_left = min([point[0] for point in bbox])
        results_with_y.append((y_center, x_left, bbox, text, conf))
    
    # Trier par position Y
    results_with_y.sort(key=lambda x: x[0])
    
    # Regrouper en lignes
    lines = []
    current_line = [results_with_y[0]]
    
    for i in range(1, len(results_with_y)):
        current_y = results_with_y[i][0]
        previous_y = results_with_y[i-1][0]
        
        # Si la différence de Y est faible, c'est la même ligne
        if abs(current_y - previous_y) <= line_threshold:
            current_line.append(results_with_y[i])
        else:
            # Nouvelle ligne détectée
            lines.append(current_line)
            current_line = [results_with_y[i]]
    
    # Ajouter la dernière ligne
    if current_line:
        lines.append(current_line)
    
    # Trier chaque ligne par position X (gauche à droite)
    for line in lines:
        line.sort(key=lambda x: x[1])
    
    return lines


# ----------------------------
# 🔹 Fusion intelligente des résultats
# ----------------------------
def merge_results(results_fr_en: List, results_ar_en: List) -> List:
    """
    Fusionne les résultats de deux OCR en éliminant les doublons
    basé sur les coordonnées des bounding boxes
    """
    all_results = []
    seen_positions = set()
    
    def get_position_key(bbox):
        """Crée une clé unique basée sur la position"""
        x = int(bbox[0][0])
        y = int(bbox[0][1])
        return (x // 10, y // 10)  # Tolérance de 10 pixels
    
    # Ajouter les résultats FR/EN
    for result in results_fr_en:
        bbox, text, conf = result
        pos_key = get_position_key(bbox)
        if pos_key not in seen_positions:
            all_results.append(result)
            seen_positions.add(pos_key)
    
    # Ajouter les résultats AR/EN (sans doublons)
    for result in results_ar_en:
        bbox, text, conf = result
        pos_key = get_position_key(bbox)
        if pos_key not in seen_positions:
            all_results.append(result)
            seen_positions.add(pos_key)
    
    return all_results


# ----------------------------
# 🔹 Détection du sens de lecture (RTL/LTR)
# ----------------------------
def is_rtl_line(texts: List[str]) -> bool:
    """Détecte si une ligne est en écriture droite-à-gauche (arabe)"""
    combined = " ".join(texts)
    arabic_chars = len(re.findall(r'[\u0600-\u06FF]', combined))
    total_chars = len(re.sub(r'\s', '', combined))
    return arabic_chars > total_chars * 0.3  # 30% de caractères arabes


# ----------------------------
# 🔹 Fonction principale d'extraction
# ----------------------------
def extract_text(image_path: str) -> Dict:
    """
    Extrait le texte d'une image en multi-langues avec lecture ligne par ligne
    
    Args:
        image_path: Chemin vers l'image
        
    Returns:
        Dict contenant le texte extrait ligne par ligne, les langues et la confiance
    """
    try:
        # Obtenir les lecteurs
        reader_fr_en = get_reader_fr_en()
        reader_ar_en = get_reader_ar_en()
        
        # OCR français/anglais
        print(f"[OCR] Analyse FR/EN de {image_path}")
        results_fr_en = reader_fr_en.readtext(image_path)
        
        # OCR arabe/anglais
        print(f"[OCR] Analyse AR/EN de {image_path}")
        results_ar_en = reader_ar_en.readtext(image_path)
        
        # Fusionner intelligemment
        all_results = merge_results(results_fr_en, results_ar_en)
        
        if not all_results:
            return {
                "text": "",
                "lines": [],
                "languages": [],
                "confidence": 0.0
            }
        
        # Regrouper par lignes
        lines = group_text_by_lines(all_results, line_threshold=15)
        
        # Construire le texte final ligne par ligne
        text_lines = []
        all_confidences = []
        detected_languages = set()
        
        for line in lines:
            # Extraire textes et confidences de la ligne
            line_texts = [item[3] for item in line]
            line_confs = [item[4] for item in line]
            
            # Détecter si la ligne est RTL (arabe)
            if is_rtl_line(line_texts):
                # Inverser l'ordre pour l'arabe (droite vers gauche)
                line_texts = line_texts[::-1]
            
            # Joindre les textes de la ligne
            line_text = " ".join(line_texts)
            text_lines.append(line_text)
            
            # Collecter les confidences et langues
            all_confidences.extend(line_confs)
            for text in line_texts:
                lang = detect_language(text)
                if lang != "unknown":
                    detected_languages.add(lang)
        
        # Texte complet avec retours à la ligne
        full_text = "\n".join(text_lines)
        
        # Confiance moyenne
        avg_confidence = sum(all_confidences) / len(all_confidences) if all_confidences else 0.0
        
        print(f"[OCR] Extraction réussie: {len(lines)} lignes détectées")
        
        return {
            "text": full_text,
            "lines": text_lines,
            "languages": list(detected_languages),
            "confidence": round(avg_confidence, 2)
        }
    
    except Exception as e:
        print(f"[OCR ERROR] {e}")
        raise Exception(f"Erreur lors de l'extraction OCR: {str(e)}")