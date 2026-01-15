'use client';

import React, { useRef, useState, useCallback, useEffect } from 'react';
import { 
  ZoomIn, 
  ZoomOut, 
  RotateCcw, 
  Tag, 
  Trash2, 
  Plus,
  X,
  Check
} from 'lucide-react';
import type { RawBoundingBox, ImageDimensions } from '@/types/annotation';
import { convertToYoloFormat, displayToNaturalCoords, generateYoloString } from '@/utils/yoloConverter';

// Category options for annotation
const ANNOTATION_CATEGORIES = [
  { id: 0, name: 'Maintenance', color: '#F97316', bgColor: 'bg-orange-500' },
  { id: 1, name: 'Qualité', color: '#A855F7', bgColor: 'bg-purple-500' },
  { id: 2, name: 'IT', color: '#3B82F6', bgColor: 'bg-blue-500' },
  { id: 3, name: 'Logistique', color: '#22C55E', bgColor: 'bg-green-500' },
  { id: 4, name: 'SAV', color: '#EAB308', bgColor: 'bg-yellow-500' },
  { id: 5, name: 'HSE', color: '#EF4444', bgColor: 'bg-red-500' },
  { id: 6, name: 'Classification', color: '#6B7280', bgColor: 'bg-gray-500' },
];

interface AnnotationBox {
  id: string;
  rawBox: RawBoundingBox;
  categoryId: number;
  label: string;
}

interface ImageAnnotatorProps {
  imageUrl: string;
  predictedCategory?: string | null;
  onAnnotationsChange: (annotations: AnnotationBox[], yoloStrings: string[]) => void;
  initialAnnotations?: AnnotationBox[];
}

/**
 * Advanced Image Annotator Component
 * Allows users to draw multiple bounding boxes and assign labels
 */
export default function ImageAnnotator({
  imageUrl,
  predictedCategory,
  onAnnotationsChange,
  initialAnnotations = []
}: ImageAnnotatorProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const imageRef = useRef<HTMLImageElement>(null);
  
  const [isDrawing, setIsDrawing] = useState(false);
  const [startPoint, setStartPoint] = useState<{ x: number; y: number } | null>(null);
  const [currentBox, setCurrentBox] = useState<RawBoundingBox | null>(null);
  const [annotations, setAnnotations] = useState<AnnotationBox[]>(initialAnnotations);
  const [imageDimensions, setImageDimensions] = useState<ImageDimensions | null>(null);
  const [zoom, setZoom] = useState(1);
  // La catégorie est déterminée par la prédiction - non modifiable par l'utilisateur
  const selectedCategory = predictedCategory 
    ? ANNOTATION_CATEGORIES.find(c => c.name === predictedCategory)?.id ?? 0
    : 0;
  const [editingBoxId, setEditingBoxId] = useState<string | null>(null);

  // Notify parent of annotation changes
  useEffect(() => {
    if (imageDimensions) {
      const yoloStrings = annotations.map(ann => {
        const naturalCoords = displayToNaturalCoords(ann.rawBox, imageDimensions);
        const yoloAnnotation = convertToYoloFormat(naturalCoords, imageDimensions, ann.categoryId);
        return generateYoloString(yoloAnnotation);
      });
      onAnnotationsChange(annotations, yoloStrings);
    }
  }, [annotations, imageDimensions, onAnnotationsChange]);

  /**
   * Get coordinates relative to image
   */
  const getRelativeCoords = useCallback((clientX: number, clientY: number) => {
    if (!imageRef.current) return null;
    
    const rect = imageRef.current.getBoundingClientRect();
    const x = (clientX - rect.left) / zoom;
    const y = (clientY - rect.top) / zoom;
    
    return {
      x: Math.max(0, Math.min(x, rect.width / zoom)),
      y: Math.max(0, Math.min(y, rect.height / zoom))
    };
  }, [zoom]);

  /**
   * Handle image load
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
  }, []);

  /**
   * Handle window resize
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

  // ========== Mouse Events ==========

  const handleMouseDown = useCallback((e: React.MouseEvent) => {
    e.preventDefault();
    const coords = getRelativeCoords(e.clientX, e.clientY);
    if (!coords) return;

    setIsDrawing(true);
    setStartPoint(coords);
    setCurrentBox(null);
    setEditingBoxId(null);
  }, [getRelativeCoords]);

  const handleMouseMove = useCallback((e: React.MouseEvent) => {
    if (!isDrawing || !startPoint) return;
    
    const coords = getRelativeCoords(e.clientX, e.clientY);
    if (!coords) return;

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

    // Minimum box size validation
    if (currentBox.width > 15 && currentBox.height > 15) {
      const category = ANNOTATION_CATEGORIES[selectedCategory];
      const newAnnotation: AnnotationBox = {
        id: `ann-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`,
        rawBox: currentBox,
        categoryId: selectedCategory,
        label: category.name
      };
      
      setAnnotations(prev => [...prev, newAnnotation]);
    }
    
    setIsDrawing(false);
    setStartPoint(null);
    setCurrentBox(null);
  }, [isDrawing, currentBox, imageDimensions, selectedCategory]);

  // ========== Touch Events ==========

  const handleTouchStart = useCallback((e: React.TouchEvent) => {
    if (e.touches.length !== 1) return;
    e.preventDefault();
    
    const touch = e.touches[0];
    const coords = getRelativeCoords(touch.clientX, touch.clientY);
    if (!coords) return;

    setIsDrawing(true);
    setStartPoint(coords);
    setCurrentBox(null);
    setEditingBoxId(null);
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

    if (currentBox.width > 15 && currentBox.height > 15) {
      const category = ANNOTATION_CATEGORIES[selectedCategory];
      const newAnnotation: AnnotationBox = {
        id: `ann-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`,
        rawBox: currentBox,
        categoryId: selectedCategory,
        label: category.name
      };
      
      setAnnotations(prev => [...prev, newAnnotation]);
    }
    
    setIsDrawing(false);
    setStartPoint(null);
    setCurrentBox(null);
  }, [isDrawing, currentBox, imageDimensions, selectedCategory]);

  // ========== Annotation Management ==========

  const handleDeleteAnnotation = useCallback((id: string) => {
    setAnnotations(prev => prev.filter(ann => ann.id !== id));
    setEditingBoxId(null);
  }, []);

  // Note: handleUpdateAnnotationCategory supprimé - la catégorie est verrouillée à la prédiction

  const handleClearAll = useCallback(() => {
    setAnnotations([]);
    setEditingBoxId(null);
  }, []);

  const handleZoomIn = () => setZoom(prev => Math.min(prev + 0.25, 3));
  const handleZoomOut = () => setZoom(prev => Math.max(prev - 0.25, 0.5));
  const handleResetZoom = () => setZoom(1);

  const currentCategory = ANNOTATION_CATEGORIES[selectedCategory];

  return (
    <div className="relative w-full space-y-4" ref={containerRef}>
      {/* Toolbar */}
      <div className="flex items-center justify-between gap-4 p-3 bg-gray-100 rounded-xl">
        {/* Category Display - Locked to predicted category */}
        <div className="flex items-center gap-2">
          <Tag className="w-4 h-4 text-gray-500" />
          <span className="text-sm font-medium text-gray-600">Label:</span>
          <div
            className="inline-flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm font-medium text-white"
            style={{ backgroundColor: currentCategory.color }}
          >
            {currentCategory.name}
            <Check className="w-3 h-3" />
          </div>
          {predictedCategory && (
            <span className="text-xs text-gray-500">(automatique)</span>
          )}
        </div>

        {/* Zoom Controls */}
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleZoomOut}
            className="p-2 hover:bg-gray-200 rounded-lg transition-colors"
            title="Zoom arrière"
          >
            <ZoomOut className="w-4 h-4" />
          </button>
          <span className="text-sm text-gray-600 w-12 text-center">{Math.round(zoom * 100)}%</span>
          <button
            type="button"
            onClick={handleZoomIn}
            className="p-2 hover:bg-gray-200 rounded-lg transition-colors"
            title="Zoom avant"
          >
            <ZoomIn className="w-4 h-4" />
          </button>
          <button
            type="button"
            onClick={handleResetZoom}
            className="p-2 hover:bg-gray-200 rounded-lg transition-colors"
            title="Réinitialiser le zoom"
          >
            <RotateCcw className="w-4 h-4" />
          </button>
        </div>

        {/* Clear All */}
        {annotations.length > 0 && (
          <button
            type="button"
            onClick={handleClearAll}
            className="inline-flex items-center gap-1 px-3 py-1.5 text-sm font-medium text-red-600 hover:bg-red-50 rounded-lg transition-colors"
          >
            <Trash2 className="w-4 h-4" />
            Tout effacer ({annotations.length})
          </button>
        )}
      </div>

      {/* Canvas Container */}
      <div 
        className="relative overflow-auto bg-gray-900 rounded-xl max-h-[60vh]"
        style={{ cursor: 'crosshair' }}
      >
        <div 
          className="relative inline-block"
          style={{ transform: `scale(${zoom})`, transformOrigin: 'top left' }}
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
            className="max-w-full h-auto select-none"
            onLoad={handleImageLoad}
            draggable={false}
          />
          
          {/* Existing Annotations */}
          {annotations.map((ann) => {
            const category = ANNOTATION_CATEGORIES[ann.categoryId];
            const isEditing = editingBoxId === ann.id;
            
            return (
              <div key={ann.id}>
                {/* Bounding Box */}
                <div
                  className="absolute cursor-pointer"
                  style={{
                    left: `${ann.rawBox.x}px`,
                    top: `${ann.rawBox.y}px`,
                    width: `${ann.rawBox.width}px`,
                    height: `${ann.rawBox.height}px`,
                    border: `2px solid ${category.color}`,
                    backgroundColor: `${category.color}20`,
                    borderRadius: '4px'
                  }}
                  onClick={(e) => {
                    e.stopPropagation();
                    setEditingBoxId(isEditing ? null : ann.id);
                  }}
                />
                
                {/* Label */}
                <div
                  className="absolute pointer-events-none px-2 py-0.5 text-xs font-semibold text-white rounded-t flex items-center gap-1"
                  style={{
                    left: `${ann.rawBox.x}px`,
                    top: `${Math.max(0, ann.rawBox.y - 22)}px`,
                    backgroundColor: category.color,
                  }}
                >
                  {ann.label}
                </div>
                
                {/* Edit Menu - Only delete allowed, category is locked */}
                {isEditing && (
                  <div
                    className="absolute z-10 bg-white rounded-lg shadow-xl border p-2 min-w-[120px]"
                    style={{
                      left: `${ann.rawBox.x + ann.rawBox.width + 5}px`,
                      top: `${ann.rawBox.y}px`,
                    }}
                    onClick={(e) => e.stopPropagation()}
                  >
                    <p className="text-xs text-gray-500 mb-2 px-2">Label: {ann.label}</p>
                    <p className="text-xs text-gray-400 mb-2 px-2">(non modifiable)</p>
                    <button
                      type="button"
                      onClick={() => handleDeleteAnnotation(ann.id)}
                      className="flex items-center gap-2 w-full px-2 py-1.5 rounded text-red-600 hover:bg-red-50 transition-colors"
                    >
                      <Trash2 className="w-3 h-3" />
                      <span className="text-xs">Supprimer</span>
                    </button>
                  </div>
                )}
              </div>
            );
          })}
          
          {/* Current Drawing Box */}
          {currentBox && (
            <>
              <div
                className="absolute pointer-events-none"
                style={{
                  left: `${currentBox.x}px`,
                  top: `${currentBox.y}px`,
                  width: `${currentBox.width}px`,
                  height: `${currentBox.height}px`,
                  border: `2px dashed ${currentCategory.color}`,
                  backgroundColor: `${currentCategory.color}15`,
                  borderRadius: '4px'
                }}
              />
              <div
                className="absolute pointer-events-none px-2 py-0.5 text-xs font-semibold text-white rounded-t"
                style={{
                  left: `${currentBox.x}px`,
                  top: `${Math.max(0, currentBox.y - 22)}px`,
                  backgroundColor: currentCategory.color,
                  opacity: 0.8
                }}
              >
                {currentCategory.name}
              </div>
            </>
          )}
        </div>
      </div>

      {/* Instructions */}
      <div className="text-center text-sm text-gray-500 bg-gray-50 py-2 px-4 rounded-lg">
        {annotations.length === 0 ? (
          <span>Cliquez et faites glisser pour encadrer un défaut. Sélectionnez le label avant de dessiner.</span>
        ) : (
          <span>
            <strong>{annotations.length}</strong> annotation{annotations.length > 1 ? 's' : ''} • 
            Cliquez sur une annotation pour la modifier ou la supprimer
          </span>
        )}
      </div>

      {/* Annotations Summary */}
      {annotations.length > 0 && (
        <div className="bg-white rounded-xl border p-4">
          <h4 className="text-sm font-semibold text-gray-700 mb-3">Annotations enregistrées</h4>
          <div className="flex flex-wrap gap-2">
            {annotations.map((ann, index) => {
              const category = ANNOTATION_CATEGORIES[ann.categoryId];
              return (
                <div
                  key={ann.id}
                  className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-sm font-medium text-white"
                  style={{ backgroundColor: category.color }}
                >
                  <span>#{index + 1}</span>
                  <span>{ann.label}</span>
                  <button
                    type="button"
                    onClick={() => handleDeleteAnnotation(ann.id)}
                    className="hover:bg-white/20 rounded-full p-0.5 transition-colors"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
