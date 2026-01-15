import type { 
  RawBoundingBox, 
  YoloAnnotation, 
  ImageDimensions,
  PredictedClassification,
  DefectCategory 
} from '@/types/annotation';
import { DEFECT_CATEGORIES, DEFAULT_CATEGORY } from '@/constants/categories';

/**
 * Limite une valeur entre un minimum et un maximum
 */
function clamp(value: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, value));
}

/**
 * Arrondit un nombre à un nombre spécifique de décimales
 */
function roundToDecimals(value: number, decimals: number): number {
  const factor = Math.pow(10, decimals);
  return Math.round(value * factor) / factor;
}

/**
 * Convertit les coordonnées de dessin brutes (pixels, coin haut-gauche)
 * vers le format YOLO normalisé (centre, valeurs 0-1)
 * 
 * FORMULE YOLO:
 * - x_center = (x_top_left + box_width / 2) / image_width
 * - y_center = (y_top_left + box_height / 2) / image_height
 * - width = box_width / image_width
 * - height = box_height / image_height
 * 
 * @param rawBox - Coordonnées brutes en pixels depuis le coin haut-gauche
 * @param imageDimensions - Dimensions naturelles de l'image (pas les dimensions CSS!)
 * @param classId - ID de la classe YOLO
 * @returns Annotation au format YOLO normalisé
 */
export function convertToYoloFormat(
  rawBox: RawBoundingBox,
  imageDimensions: ImageDimensions,
  classId: number
): YoloAnnotation {
  // IMPORTANT: On utilise les dimensions NATURELLES de l'image
  // pour garantir des coordonnées correctes même si l'image est redimensionnée en CSS
  const { naturalWidth, naturalHeight } = imageDimensions;

  // Calcul du centre de la bounding box
  // Le point (x, y) est le coin haut-gauche, on ajoute la moitié des dimensions
  const centerX = rawBox.x + rawBox.width / 2;
  const centerY = rawBox.y + rawBox.height / 2;

  // Normalisation entre 0 et 1 en divisant par les dimensions de l'image
  const x_center = clamp(centerX / naturalWidth, 0, 1);
  const y_center = clamp(centerY / naturalHeight, 0, 1);
  const width = clamp(rawBox.width / naturalWidth, 0, 1);
  const height = clamp(rawBox.height / naturalHeight, 0, 1);

  return {
    class_id: classId,
    x_center: roundToDecimals(x_center, 6),
    y_center: roundToDecimals(y_center, 6),
    width: roundToDecimals(width, 6),
    height: roundToDecimals(height, 6)
  };
}

/**
 * Convertit les coordonnées d'affichage (CSS) vers les coordonnées naturelles de l'image
 * Essentiel pour gérer le redimensionnement responsive de l'image
 * 
 * @param displayCoords - Coordonnées en pixels sur l'élément affiché
 * @param imageDimensions - Dimensions naturelles et d'affichage
 * @returns Coordonnées dans l'espace de l'image originale
 */
export function displayToNaturalCoords(
  displayCoords: RawBoundingBox,
  imageDimensions: ImageDimensions
): RawBoundingBox {
  const { naturalWidth, naturalHeight, displayWidth, displayHeight } = imageDimensions;
  
  // Calcul du ratio entre les dimensions naturelles et affichées
  const scaleX = naturalWidth / displayWidth;
  const scaleY = naturalHeight / displayHeight;

  return {
    x: displayCoords.x * scaleX,
    y: displayCoords.y * scaleY,
    width: displayCoords.width * scaleX,
    height: displayCoords.height * scaleY
  };
}

/**
 * Génère la chaîne YOLO pour l'export vers fichier .txt
 * Format: "class_id x_center y_center width height"
 * 
 * @param annotation - Annotation YOLO normalisée
 * @returns Chaîne formatée prête pour l'export
 */
export function generateYoloString(annotation: YoloAnnotation): string {
  return `${annotation.class_id} ${annotation.x_center} ${annotation.y_center} ${annotation.width} ${annotation.height}`;
}

/**
 * Simule une classification NLP basée sur les mots-clés
 * Dans un vrai système, cela serait remplacé par un appel API à un modèle NLP
 * 
 * @param description - Texte de description du défaut
 * @returns Catégorie prédite avec score de confiance
 */
export function simulateNLPClassification(description: string): PredictedClassification {
  if (!description || description.trim().length < 3) {
    return { category: null, confidence: 0 };
  }

  const normalizedText = description.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  
  let bestMatch: DefectCategory | null = null;
  let bestScore = 0;

  for (const category of DEFECT_CATEGORIES) {
    let score = 0;
    let matchCount = 0;

    for (const keyword of category.keywords) {
      const normalizedKeyword = keyword.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
      if (normalizedText.includes(normalizedKeyword)) {
        score += keyword.length; // Les mots-clés plus longs ont plus de poids
        matchCount++;
      }
    }

    // Bonus pour plusieurs correspondances
    if (matchCount > 1) {
      score *= 1 + (matchCount * 0.2);
    }

    if (score > bestScore) {
      bestScore = score;
      bestMatch = category;
    }
  }

  // Calcul d'un score de confiance simulé (entre 0.5 et 0.95)
  const confidence = bestMatch 
    ? Math.min(0.95, 0.5 + (bestScore / 50))
    : 0;

  return {
    category: bestMatch || DEFAULT_CATEGORY,
    confidence: roundToDecimals(confidence, 2)
  };
}
