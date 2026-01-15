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
  Check,
  Sparkles,
  AlertCircle,
  Loader2
} from 'lucide-react';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// ============================================================
// TYPES
// ============================================================

interface VisualObjectClass {
  id: string;
  name: string;
  display_name: string;
  description?: string;
  color: string;
}

interface BoundingBoxData {
  id: string;
  visualObjectClassId: string;
  className: string;
  displayName: string;
  color: string;
  xCenter: number;
  yCenter: number;
  width: number;
  height: number;
  confidence?: number;
  isAiGenerated: boolean;
}

interface RawBoundingBox {
  x: number;
  y: number;
  width: number;
  height: number;
}

interface ImageDimensions {
  naturalWidth: number;
  naturalHeight: number;
  displayWidth: number;
  displayHeight: number;
}

interface VisualAnnotatorProps {
  imageUrl: string;
  complaintType?: string;
  claimId?: string;
  onAnnotationsChange: (annotations: BoundingBoxData[]) => void;
  initialAnnotations?: BoundingBoxData[];
  allowAIAssist?: boolean;
}

// ============================================================
// COMPONENT
// ============================================================

export default function VisualAnnotator({
  imageUrl,
  complaintType,
  claimId,
  onAnnotationsChange,
  initialAnnotations = [],
  allowAIAssist = true
}: VisualAnnotatorProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const imageRef = useRef<HTMLImageElement>(null);
  
  // State
  const [isDrawing, setIsDrawing] = useState(false);
  const [startPoint, setStartPoint] = useState<{ x: number; y: number } | null>(null);
  const [currentBox, setCurrentBox] = useState<RawBoundingBox | null>(null);
  const [annotations, setAnnotations] = useState<BoundingBoxData[]>(initialAnnotations);
  const [imageDimensions, setImageDimensions] = useState<ImageDimensions | null>(null);
  const [zoom, setZoom] = useState(1);
  
  // Visual object classes - auto-assigned, no user selection
  const [objectClasses, setObjectClasses] = useState<VisualObjectClass[]>([]);
  const [selectedClassId, setSelectedClassId] = useState<string>('');
  // showClassPicker removed - user cannot change class
  const [editingBoxId, setEditingBoxId] = useState<string | null>(null);
  
  // Loading states
  const [isLoadingClasses, setIsLoadingClasses] = useState(true);
  const [isLoadingAI, setIsLoadingAI] = useState(false);
  const [aiError, setAiError] = useState<string | null>(null);
  const [maturityLevel, setMaturityLevel] = useState(0);

  // ========== Load Visual Object Classes ==========
  
  useEffect(() => {
    const fetchClasses = async () => {
      try {
        setIsLoadingClasses(true);
        
        // If complaint type is provided, get specific allowed objects
        const endpoint = complaintType 
          ? `${API_BASE_URL}/annotate/allowed-objects/${encodeURIComponent(complaintType)}`
          : `${API_BASE_URL}/visual/object-classes`;
        
        const response = await fetch(endpoint, {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('token')}`
          }
        });
        
        if (response.ok) {
          const data = await response.json();
          const classes = data.allowed_objects || data;
          setObjectClasses(Array.isArray(classes) ? classes : []);
          
          // Select first class by default
          if (classes.length > 0) {
            setSelectedClassId(classes[0].id);
          }
        }
      } catch (error) {
        console.error('Failed to load visual object classes:', error);
      } finally {
        setIsLoadingClasses(false);
      }
    };
    
    fetchClasses();
  }, [complaintType]);

  // ========== Check AI Maturity Status ==========
  
  useEffect(() => {
    const checkMaturity = async () => {
      try {
        const response = await fetch(`${API_BASE_URL}/annotate/maturity-status`, {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('token')}`
          }
        });
        
        if (response.ok) {
          const data = await response.json();
          setMaturityLevel(data.maturity_level || 0);
        }
      } catch (error) {
        console.error('Failed to check maturity status:', error);
      }
    };
    
    if (allowAIAssist) {
      checkMaturity();
    }
  }, [allowAIAssist]);

  // ========== Notify Parent of Changes ==========
  
  useEffect(() => {
    onAnnotationsChange(annotations);
  }, [annotations, onAnnotationsChange]);

  // ========== Get Selected Class ==========
  
  const selectedClass = objectClasses.find(c => c.id === selectedClassId);

  // ========== Coordinate Helpers ==========
  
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

  // ========== Convert Coordinates ==========
  
  const rawBoxToYolo = useCallback((box: RawBoundingBox): { xCenter: number; yCenter: number; width: number; height: number } | null => {
    if (!imageDimensions) return null;
    
    const xCenter = (box.x + box.width / 2) / imageDimensions.displayWidth;
    const yCenter = (box.y + box.height / 2) / imageDimensions.displayHeight;
    const width = box.width / imageDimensions.displayWidth;
    const height = box.height / imageDimensions.displayHeight;
    
    return { xCenter, yCenter, width, height };
  }, [imageDimensions]);

  const yoloToRawBox = useCallback((yolo: { xCenter: number; yCenter: number; width: number; height: number }): RawBoundingBox | null => {
    if (!imageDimensions) return null;
    
    const width = yolo.width * imageDimensions.displayWidth;
    const height = yolo.height * imageDimensions.displayHeight;
    const x = (yolo.xCenter * imageDimensions.displayWidth) - (width / 2);
    const y = (yolo.yCenter * imageDimensions.displayHeight) - (height / 2);
    
    return { x, y, width, height };
  }, [imageDimensions]);

  // ========== Mouse Events ==========

  const handleMouseDown = useCallback((e: React.MouseEvent) => {
    e.preventDefault();
    if (!selectedClass) return;
    
    const coords = getRelativeCoords(e.clientX, e.clientY);
    if (!coords) return;

    setIsDrawing(true);
    setStartPoint(coords);
    setCurrentBox(null);
    setEditingBoxId(null);
  }, [getRelativeCoords, selectedClass]);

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
    if (!isDrawing || !currentBox || !imageDimensions || !selectedClass) {
      setIsDrawing(false);
      return;
    }

    // Minimum box size validation
    if (currentBox.width > 15 && currentBox.height > 15) {
      const yoloCoords = rawBoxToYolo(currentBox);
      if (yoloCoords) {
        const newAnnotation: BoundingBoxData = {
          id: `ann-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`,
          visualObjectClassId: selectedClass.id,
          className: selectedClass.name,
          displayName: selectedClass.display_name,
          color: selectedClass.color,
          xCenter: yoloCoords.xCenter,
          yCenter: yoloCoords.yCenter,
          width: yoloCoords.width,
          height: yoloCoords.height,
          isAiGenerated: false
        };
        
        setAnnotations(prev => [...prev, newAnnotation]);
      }
    }
    
    setIsDrawing(false);
    setStartPoint(null);
    setCurrentBox(null);
  }, [isDrawing, currentBox, imageDimensions, selectedClass, rawBoxToYolo]);

  // ========== AI Assistance ==========

  const requestAIAssist = async () => {
    if (!imageDimensions || maturityLevel < 1) return;
    
    setIsLoadingAI(true);
    setAiError(null);
    
    try {
      // Fetch the image and create form data
      const imageResponse = await fetch(imageUrl);
      const imageBlob = await imageResponse.blob();
      
      const formData = new FormData();
      formData.append('image', imageBlob, 'image.jpg');
      formData.append('request_data', JSON.stringify({
        complaint_type: complaintType,
        image_width: imageDimensions.naturalWidth,
        image_height: imageDimensions.naturalHeight
      }));
      
      const response = await fetch(`${API_BASE_URL}/annotate/ai-assist`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: formData
      });
      
      if (response.ok) {
        const data = await response.json();
        
        if (data.suggested_boxes && data.suggested_boxes.length > 0) {
          // Convert AI suggestions to annotations
          const aiAnnotations: BoundingBoxData[] = data.suggested_boxes.map((box: any) => ({
            id: `ai-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`,
            visualObjectClassId: box.visual_object_class_id,
            className: box.class_name,
            displayName: box.display_name,
            color: box.color,
            xCenter: box.x_center,
            yCenter: box.y_center,
            width: box.width,
            height: box.height,
            confidence: box.confidence,
            isAiGenerated: true
          }));
          
          setAnnotations(prev => [...prev, ...aiAnnotations]);
        } else {
          setAiError('No objects detected');
        }
      } else {
        setAiError('AI analysis failed');
      }
    } catch (error) {
      console.error('AI assist error:', error);
      setAiError('Failed to get AI suggestions');
    } finally {
      setIsLoadingAI(false);
    }
  };

  // ========== Annotation Management ==========

  const handleDeleteAnnotation = useCallback((id: string) => {
    setAnnotations(prev => prev.filter(ann => ann.id !== id));
    setEditingBoxId(null);
  }, []);

  const handleUpdateAnnotationClass = useCallback((id: string, newClassId: string) => {
    const newClass = objectClasses.find(c => c.id === newClassId);
    if (!newClass) return;
    
    setAnnotations(prev => prev.map(ann => 
      ann.id === id 
        ? { 
            ...ann, 
            visualObjectClassId: newClass.id,
            className: newClass.name,
            displayName: newClass.display_name,
            color: newClass.color
          }
        : ann
    ));
    setEditingBoxId(null);
  }, [objectClasses]);

  const handleClearAll = useCallback(() => {
    setAnnotations([]);
    setEditingBoxId(null);
  }, []);

  const handleZoomIn = () => setZoom(prev => Math.min(prev + 0.25, 3));
  const handleZoomOut = () => setZoom(prev => Math.max(prev - 0.25, 0.5));
  const handleResetZoom = () => setZoom(1);

  // ========== Render ==========

  if (isLoadingClasses) {
    return (
      <div className="flex items-center justify-center h-64 bg-gray-100 rounded-xl">
        <Loader2 className="w-8 h-8 animate-spin text-blue-500" />
        <span className="ml-2 text-gray-600">Chargement des classes...</span>
      </div>
    );
  }

  if (objectClasses.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-64 bg-yellow-50 rounded-xl border border-yellow-200">
        <AlertCircle className="w-12 h-12 text-yellow-500 mb-2" />
        <p className="text-yellow-700 font-medium">Aucune classe d&apos;objets visuels disponible</p>
        <p className="text-yellow-600 text-sm mt-1">
          Contactez un administrateur pour configurer les classes.
        </p>
      </div>
    );
  }

  return (
    <div className="relative w-full space-y-4" ref={containerRef}>
      {/* Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-4 p-3 bg-gray-100 rounded-xl">
        {/* Class Display - No selection allowed, auto-assigned based on complaint type */}
        <div className="flex items-center gap-2">
          <Tag className="w-4 h-4 text-gray-500" />
          <span className="text-sm font-medium text-gray-600">Classe:</span>
          <div
            className="inline-flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm font-medium text-white"
            style={{ backgroundColor: selectedClass?.color || '#3B82F6' }}
          >
            {selectedClass?.display_name || 'Non définie'}
          </div>
          {complaintType && (
            <span className="text-xs text-gray-500">
              (associée à: {complaintType})
            </span>
          )}
        </div>

        {/* AI Assist Button */}
        {allowAIAssist && maturityLevel > 0 && (
          <button
            type="button"
            onClick={requestAIAssist}
            disabled={isLoadingAI || !imageDimensions}
            className="inline-flex items-center gap-2 px-3 py-1.5 bg-gradient-to-r from-purple-500 to-blue-500 text-white rounded-lg text-sm font-medium hover:from-purple-600 hover:to-blue-600 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
          >
            {isLoadingAI ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Sparkles className="w-4 h-4" />
            )}
            Détection IA
          </button>
        )}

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
            title="Réinitialiser"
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
            Effacer ({annotations.length})
          </button>
        )}
      </div>

      {/* AI Error Message */}
      {aiError && (
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg px-4 py-2 text-sm text-yellow-700">
          <AlertCircle className="w-4 h-4 inline mr-2" />
          {aiError}
        </div>
      )}

      {/* Canvas Container */}
      <div 
        className="relative overflow-auto bg-gray-900 rounded-xl max-h-[60vh]"
        style={{ cursor: selectedClass ? 'crosshair' : 'default' }}
      >
        <div 
          className="relative inline-block"
          style={{ transform: `scale(${zoom})`, transformOrigin: 'top left' }}
          onMouseDown={handleMouseDown}
          onMouseMove={handleMouseMove}
          onMouseUp={handleMouseUp}
          onMouseLeave={handleMouseUp}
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
            const isEditing = editingBoxId === ann.id;
            const rawBox = yoloToRawBox({
              xCenter: ann.xCenter,
              yCenter: ann.yCenter,
              width: ann.width,
              height: ann.height
            });
            
            if (!rawBox) return null;
            
            return (
              <div key={ann.id}>
                {/* Bounding Box */}
                <div
                  className="absolute cursor-pointer transition-all"
                  style={{
                    left: `${rawBox.x}px`,
                    top: `${rawBox.y}px`,
                    width: `${rawBox.width}px`,
                    height: `${rawBox.height}px`,
                    border: `2px ${ann.isAiGenerated ? 'dashed' : 'solid'} ${ann.color}`,
                    backgroundColor: `${ann.color}20`,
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
                    left: `${rawBox.x}px`,
                    top: `${Math.max(0, rawBox.y - 22)}px`,
                    backgroundColor: ann.color,
                  }}
                >
                  {ann.isAiGenerated && <Sparkles className="w-3 h-3" />}
                  {ann.displayName}
                  {ann.confidence && (
                    <span className="opacity-75 ml-1">({Math.round(ann.confidence * 100)}%)</span>
                  )}
                </div>
                
                {/* Delete Menu - only delete option, no class change */}
                {isEditing && (
                  <div
                    className="absolute z-10 bg-white rounded-lg shadow-xl border p-2"
                    style={{
                      left: `${rawBox.x + rawBox.width + 5}px`,
                      top: `${rawBox.y}px`,
                    }}
                    onClick={(e) => e.stopPropagation()}
                  >
                    <button
                      type="button"
                      onClick={() => handleDeleteAnnotation(ann.id)}
                      className="flex items-center gap-2 w-full px-3 py-2 rounded text-red-600 hover:bg-red-50 transition-colors"
                    >
                      <Trash2 className="w-4 h-4" />
                      <span className="text-sm font-medium">Supprimer</span>
                    </button>
                  </div>
                )}
              </div>
            );
          })}
          
          {/* Current Drawing Box */}
          {currentBox && selectedClass && (
            <>
              <div
                className="absolute pointer-events-none"
                style={{
                  left: `${currentBox.x}px`,
                  top: `${currentBox.y}px`,
                  width: `${currentBox.width}px`,
                  height: `${currentBox.height}px`,
                  border: `2px dashed ${selectedClass.color}`,
                  backgroundColor: `${selectedClass.color}15`,
                  borderRadius: '4px'
                }}
              />
              <div
                className="absolute pointer-events-none px-2 py-0.5 text-xs font-semibold text-white rounded-t"
                style={{
                  left: `${currentBox.x}px`,
                  top: `${Math.max(0, currentBox.y - 22)}px`,
                  backgroundColor: selectedClass.color,
                  opacity: 0.8
                }}
              >
                {selectedClass.display_name}
              </div>
            </>
          )}
        </div>
      </div>

      {/* Instructions */}
      <div className="text-center text-sm text-gray-500 bg-gray-50 py-2 px-4 rounded-lg">
        {annotations.length === 0 ? (
          <span>
            Sélectionnez un type d&apos;objet puis cliquez et faites glisser pour encadrer.
            {maturityLevel > 0 && ' Ou utilisez la détection IA.'}
          </span>
        ) : (
          <span>
            <strong>{annotations.length}</strong> annotation{annotations.length > 1 ? 's' : ''} • 
            Cliquez sur une annotation pour la modifier
          </span>
        )}
      </div>

      {/* Annotations Summary */}
      {annotations.length > 0 && (
        <div className="bg-white rounded-xl border p-4">
          <h4 className="text-sm font-semibold text-gray-700 mb-3">Objets annotés</h4>
          <div className="flex flex-wrap gap-2">
            {annotations.map((ann, index) => (
              <div
                key={ann.id}
                className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-sm font-medium text-white"
                style={{ backgroundColor: ann.color }}
              >
                {ann.isAiGenerated && <Sparkles className="w-3 h-3" />}
                <span>#{index + 1}</span>
                <span>{ann.displayName}</span>
                {ann.confidence && (
                  <span className="opacity-75">({Math.round(ann.confidence * 100)}%)</span>
                )}
                <button
                  type="button"
                  onClick={() => handleDeleteAnnotation(ann.id)}
                  className="hover:bg-white/20 rounded-full p-0.5 transition-colors"
                >
                  <X className="w-3 h-3" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Maturity Level Indicator */}
      {allowAIAssist && (
        <div className="text-xs text-gray-400 text-center">
          Mode d&apos;annotation: {
            maturityLevel === 0 ? 'Manuel' :
            maturityLevel === 1 ? 'Assisté par IA' :
            'Semi-automatique'
          }
        </div>
      )}
    </div>
  );
}
