/**
 * Types pour le système d'annotation YOLO
 * Ces types définissent la structure des données pour la conversion
 * des coordonnées de dessin vers le format YOLO standard.
 */

// Catégories de défauts avec leur class_id YOLO correspondant
export interface DefectCategory {
  id: number;
  name: string;
  label: string; // Label affiché à l'utilisateur (termes non-techniques)
  color: string; // Couleur pour la visualisation
  keywords: string[]; // Mots-clés pour la classification NLP simulée
}

// Coordonnées brutes du dessin (en pixels, depuis le coin haut-gauche)
export interface RawBoundingBox {
  x: number; // x_top_left en pixels
  y: number; // y_top_left en pixels
  width: number; // largeur en pixels
  height: number; // hauteur en pixels
}

// Annotation au format YOLO normalisé (valeurs entre 0 et 1)
export interface YoloAnnotation {
  class_id: number;
  x_center: number; // Centre X normalisé (0-1)
  y_center: number; // Centre Y normalisé (0-1)
  width: number; // Largeur normalisée (0-1)
  height: number; // Hauteur normalisée (0-1)
}

// Dimensions de l'image
export interface ImageDimensions {
  naturalWidth: number; // Largeur réelle de l'image
  naturalHeight: number; // Hauteur réelle de l'image
  displayWidth: number; // Largeur affichée (CSS)
  displayHeight: number; // Hauteur affichée (CSS)
}

// Payload final envoyé au backend
export interface ClaimSubmission {
  metadata: {
    description: string;
    timestamp: string; // ISO date
  };
  image: File | null;
  yolo_annotation: YoloAnnotation;
  yolo_string: string; // Format: "class_id x_center y_center width height"
}

// État de la classification prédite (local simulation)
export interface PredictedClassification {
  category: DefectCategory | null;
  confidence: number; // Confiance simulée (0-1)
}

// API-based prediction response from CamemBERT model
export interface ApiPrediction {
  category: string; // e.g., "Maintenance", "HSE", "Qualité"
  class_id: number;
  confidence: number;
  probabilities: Record<string, number>;
}

// Loading state for async operations
export type LoadingState = 'idle' | 'loading' | 'success' | 'error';
