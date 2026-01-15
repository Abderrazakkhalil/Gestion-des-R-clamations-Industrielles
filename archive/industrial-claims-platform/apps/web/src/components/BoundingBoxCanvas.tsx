'use client';

import React, { useRef, useState, useCallback, useEffect } from 'react';
import type { RawBoundingBox, ImageDimensions, DefectCategory, ApiPrediction } from '@/types/annotation';

// Category color mapping
const CATEGORY_COLORS: Record<string, string> = {
  'Maintenance': '#F97316',
  'Qualité': '#A855F7',
  'IT': '#3B82F6',
  'Logistique': '#22C55E',
  'SAV': '#EAB308',
  'HSE': '#EF4444',
  'Classification': '#6B7280',
};

interface BoundingBoxCanvasProps {
  imageUrl: string;
  predictedCategory: DefectCategory | null;
  apiPrediction: ApiPrediction | null;
  onBoxDrawn: (box: RawBoundingBox, dimensions: ImageDimensions) => void;
  onImageLoaded: (dimensions: ImageDimensions) => void;
}

/**
 * Composant Canvas pour le dessin de bounding boxes sur une image
 * Gère le dessin à la souris et au touch, avec conversion automatique
 * des coordonnées d'affichage vers les coordonnées naturelles de l'image
 */
export default function BoundingBoxCanvas({
  imageUrl,
  predictedCategory,
  apiPrediction,
  onBoxDrawn,
  onImageLoaded
}: BoundingBoxCanvasProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const imageRef = useRef<HTMLImageElement>(null);
  
  const [isDrawing, setIsDrawing] = useState(false);
  const [startPoint, setStartPoint] = useState<{ x: number; y: number } | null>(null);
  const [currentBox, setCurrentBox] = useState<RawBoundingBox | null>(null);
  const [drawnBox, setDrawnBox] = useState<RawBoundingBox | null>(null);
  const [imageDimensions, setImageDimensions] = useState<ImageDimensions | null>(null);

  /**
   * Récupère les coordonnées relatives à l'image depuis un événement souris/touch
   * Prend en compte le décalage du conteneur et le scroll
   */
  const getRelativeCoords = useCallback((clientX: number, clientY: number) => {
    if (!imageRef.current) return null;
    
    const rect = imageRef.current.getBoundingClientRect();
    const x = clientX - rect.left;
    const y = clientY - rect.top;
    
    // S'assurer que les coordonnées sont dans les limites de l'image
    return {
      x: Math.max(0, Math.min(x, rect.width)),
      y: Math.max(0, Math.min(y, rect.height))
    };
  }, []);

  /**
   * Gestion du chargement de l'image
   * Capture les dimensions naturelles et d'affichage
   */
  const handleImageLoad = useCallback(() => {
    if (!imageRef.current) return;
    
    const img = imageRef.current;
    const dimensions: ImageDimensions = {
      naturalWidth: img.naturalWidth,
      naturalHeight: img.naturalHeight,
      displayWidth: img.clientWidth,
      displayHeight: img.clientHeight
    };
    
    setImageDimensions(dimensions);
    onImageLoaded(dimensions);
  }, [onImageLoaded]);

  /**
   * Mise à jour des dimensions lors du redimensionnement de la fenêtre
   */
  useEffect(() => {
    const handleResize = () => {
      if (imageRef.current) {
        const img = imageRef.current;
        setImageDimensions(prev => prev ? {
          ...prev,
          displayWidth: img.clientWidth,
          displayHeight: img.clientHeight
        } : null);
      }
    };

    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  // ========== Gestion des événements souris ==========

  const handleMouseDown = useCallback((e: React.MouseEvent) => {
    e.preventDefault();
    const coords = getRelativeCoords(e.clientX, e.clientY);
    if (!coords) return;

    setIsDrawing(true);
    setStartPoint(coords);
    setCurrentBox(null);
    setDrawnBox(null);
  }, [getRelativeCoords]);

  const handleMouseMove = useCallback((e: React.MouseEvent) => {
    if (!isDrawing || !startPoint) return;
    
    const coords = getRelativeCoords(e.clientX, e.clientY);
    if (!coords) return;

    // Calcul de la bounding box (gère les directions de dessin inverses)
    const box: RawBoundingBox = {
      x: Math.min(startPoint.x, coords.x),
      y: Math.min(startPoint.y, coords.y),
      width: Math.abs(coords.x - startPoint.x),
      height: Math.abs(coords.y - startPoint.y)
    };
    
    setCurrentBox(box);
  }, [isDrawing, startPoint, getRelativeCoords]);

  const handleMouseUp = useCallback(() => {
    if (!isDrawing || !currentBox || !imageDimensions) {
      setIsDrawing(false);
      return;
    }

    // Validation: la boîte doit avoir une taille minimale
    if (currentBox.width > 10 && currentBox.height > 10) {
      setDrawnBox(currentBox);
      onBoxDrawn(currentBox, imageDimensions);
    }
    
    setIsDrawing(false);
    setStartPoint(null);
    setCurrentBox(null);
  }, [isDrawing, currentBox, imageDimensions, onBoxDrawn]);

  // ========== Gestion des événements touch ==========

  const handleTouchStart = useCallback((e: React.TouchEvent) => {
    if (e.touches.length !== 1) return;
    e.preventDefault();
    
    const touch = e.touches[0];
    const coords = getRelativeCoords(touch.clientX, touch.clientY);
    if (!coords) return;

    setIsDrawing(true);
    setStartPoint(coords);
    setCurrentBox(null);
    setDrawnBox(null);
  }, [getRelativeCoords]);

  const handleTouchMove = useCallback((e: React.TouchEvent) => {
    if (!isDrawing || !startPoint || e.touches.length !== 1) return;
    e.preventDefault();
    
    const touch = e.touches[0];
    const coords = getRelativeCoords(touch.clientX, touch.clientY);
    if (!coords) return;

    const box: RawBoundingBox = {
      x: Math.min(startPoint.x, coords.x),
      y: Math.min(startPoint.y, coords.y),
      width: Math.abs(coords.x - startPoint.x),
      height: Math.abs(coords.y - startPoint.y)
    };
    
    setCurrentBox(box);
  }, [isDrawing, startPoint, getRelativeCoords]);

  const handleTouchEnd = useCallback(() => {
    if (!isDrawing || !currentBox || !imageDimensions) {
      setIsDrawing(false);
      return;
    }

    if (currentBox.width > 10 && currentBox.height > 10) {
      setDrawnBox(currentBox);
      onBoxDrawn(currentBox, imageDimensions);
    }
    
    setIsDrawing(false);
    setStartPoint(null);
    setCurrentBox(null);
  }, [isDrawing, currentBox, imageDimensions, onBoxDrawn]);

  /**
   * Réinitialise la boîte dessinée
   */
  const handleClearBox = useCallback(() => {
    setDrawnBox(null);
    setCurrentBox(null);
  }, []);

  // La boîte à afficher (en cours de dessin ou finalisée)
  const displayBox = currentBox || drawnBox;
  
  // Use API prediction when available, fallback to local prediction
  const displayLabel = apiPrediction?.category || predictedCategory?.label || null;
  const boxColor = apiPrediction 
    ? (CATEGORY_COLORS[apiPrediction.category] || '#6B7280')
    : (predictedCategory?.color || '#6B7280');

  return (
    <div className="relative w-full" ref={containerRef}>
      {/* Conteneur avec aspect ratio préservé */}
      <div 
        className="relative w-full cursor-crosshair select-none touch-none"
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseUp}
        onTouchStart={handleTouchStart}
        onTouchMove={handleTouchMove}
        onTouchEnd={handleTouchEnd}
      >
        {/* Image */}
        <img
          ref={imageRef}
          src={imageUrl}
          alt="Image à annoter"
          className="w-full h-auto max-h-[60vh] object-contain rounded-lg"
          onLoad={handleImageLoad}
          draggable={false}
        />
        
        {/* Overlay pour la bounding box */}
        {displayBox && (
          <>
            {/* Rectangle de la bounding box */}
            <div
              className="absolute pointer-events-none"
              style={{
                left: `${displayBox.x}px`,
                top: `${displayBox.y}px`,
                width: `${displayBox.width}px`,
                height: `${displayBox.height}px`,
                border: `3px solid ${boxColor}`,
                backgroundColor: `${boxColor}20`,
                borderRadius: '4px'
              }}
            />
            
            {/* Label de la catégorie */}
            {displayLabel && (
              <div
                className="absolute pointer-events-none px-2 py-1 text-xs font-semibold text-white rounded-t"
                style={{
                  left: `${displayBox.x}px`,
                  top: `${displayBox.y - 24}px`,
                  backgroundColor: boxColor,
                  maxWidth: `${displayBox.width}px`,
                  overflow: 'hidden',
                  textOverflow: 'ellipsis',
                  whiteSpace: 'nowrap'
                }}
              >
                {displayLabel}
              </div>
            )}
          </>
        )}
      </div>

      {/* Bouton pour effacer la boîte */}
      {drawnBox && (
        <button
          onClick={handleClearBox}
          className="absolute top-2 right-2 bg-red-500 hover:bg-red-600 text-white px-3 py-1 rounded-lg text-sm font-medium shadow-lg transition-colors"
        >
          Effacer la zone
        </button>
      )}

      {/* Instructions */}
      {!drawnBox && (
        <div className="absolute bottom-2 left-2 right-2 text-center text-sm text-gray-500 bg-white/80 backdrop-blur-sm py-2 px-4 rounded-lg">
          Cliquez et faites glisser pour encadrer le défaut
        </div>
      )}
    </div>
  );
}
