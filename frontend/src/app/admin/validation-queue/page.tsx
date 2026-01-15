'use client';

import React, { useState, useEffect, useCallback } from 'react';
import {
  CheckCircle,
  XCircle,
  Edit3,
  ChevronLeft,
  ChevronRight,
  Image as ImageIcon,
  Eye,
  Loader2,
  AlertTriangle,
  Sparkles,
  Filter,
  RefreshCw
} from 'lucide-react';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

interface BoundingBox {
  id: string;
  class_name: string;
  display_name: string;
  color: string;
  x_center: number;
  y_center: number;
  width: number;
  height: number;
  confidence?: number;
  is_ai_generated: boolean;
}

interface AnnotatedImage {
  id: string;
  original_filename: string;
  stored_filename: string;
  image_path: string;
  image_width: number;
  image_height: number;
  complaint_type?: string;
  submitted_by: string;
  submitted_at: string;
  status: string;
  maturity_level: number;
  bounding_boxes: BoundingBox[];
}

export default function ValidationQueuePage() {
  const [images, setImages] = useState<AnnotatedImage[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedImage, setSelectedImage] = useState<AnnotatedImage | null>(null);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [reviewNotes, setReviewNotes] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [totalPending, setTotalPending] = useState(0);
  const [stats, setStats] = useState<any>(null);

  // Fetch validation queue
  const fetchQueue = useCallback(async () => {
    try {
      setIsLoading(true);
      setError(null);

      const response = await fetch(`${API_BASE_URL}/visual/validation-queue?limit=50`, {
        headers: {
          Authorization: `Bearer ${localStorage.getItem('auth_token')}`,
        },
      });

      if (!response.ok) {
        throw new Error('Failed to fetch validation queue');
      }

      const data = await response.json();
      setImages(data.images || []);
      setTotalPending(data.total_pending || 0);
      
      if (data.images && data.images.length > 0) {
        setSelectedImage(data.images[0]);
        setCurrentIndex(0);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred');
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Fetch stats
  const fetchStats = useCallback(async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/visual/stats`, {
        headers: {
          Authorization: `Bearer ${localStorage.getItem('auth_token')}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        setStats(data);
      }
    } catch (err) {
      console.error('Failed to fetch stats:', err);
    }
  }, []);

  useEffect(() => {
    fetchQueue();
    fetchStats();
  }, [fetchQueue, fetchStats]);

  // Handle review action
  const handleReview = async (status: 'approved' | 'rejected' | 'corrected') => {
    if (!selectedImage) return;

    setIsSubmitting(true);

    try {
      const response = await fetch(`${API_BASE_URL}/visual/images/${selectedImage.id}/review`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${localStorage.getItem('auth_token')}`,
        },
        body: JSON.stringify({
          status,
          review_notes: reviewNotes,
        }),
      });

      if (!response.ok) {
        throw new Error('Failed to submit review');
      }

      // Remove from list and move to next
      const newImages = images.filter((img) => img.id !== selectedImage.id);
      setImages(newImages);
      setTotalPending((prev) => prev - 1);
      setReviewNotes('');

      if (newImages.length > 0) {
        const nextIndex = Math.min(currentIndex, newImages.length - 1);
        setCurrentIndex(nextIndex);
        setSelectedImage(newImages[nextIndex]);
      } else {
        setSelectedImage(null);
      }

      // Refresh stats
      fetchStats();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Review failed');
    } finally {
      setIsSubmitting(false);
    }
  };

  // Navigation
  const goToNext = () => {
    if (currentIndex < images.length - 1) {
      const nextIndex = currentIndex + 1;
      setCurrentIndex(nextIndex);
      setSelectedImage(images[nextIndex]);
      setReviewNotes('');
    }
  };

  const goToPrevious = () => {
    if (currentIndex > 0) {
      const prevIndex = currentIndex - 1;
      setCurrentIndex(prevIndex);
      setSelectedImage(images[prevIndex]);
      setReviewNotes('');
    }
  };

  // Convert YOLO coords to CSS
  const getBoxStyle = (box: BoundingBox, containerWidth: number, containerHeight: number) => {
    const width = box.width * containerWidth;
    const height = box.height * containerHeight;
    const left = (box.x_center * containerWidth) - (width / 2);
    const top = (box.y_center * containerHeight) - (height / 2);

    return {
      left: `${left}px`,
      top: `${top}px`,
      width: `${width}px`,
      height: `${height}px`,
      border: `2px ${box.is_ai_generated ? 'dashed' : 'solid'} ${box.color}`,
      backgroundColor: `${box.color}20`,
    };
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-blue-500" />
        <span className="ml-2 text-gray-600">Chargement de la file de validation...</span>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-bold text-gray-900">
                🔍 File de validation des annotations
              </h1>
              <p className="text-gray-600 mt-1">
                Vérifiez et approuvez les annotations visuelles pour l&apos;entraînement
              </p>
            </div>
            <div className="flex items-center gap-4">
              <button
                onClick={() => {
                  fetchQueue();
                  fetchStats();
                }}
                className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
                title="Rafraîchir"
              >
                <RefreshCw className="w-5 h-5 text-gray-600" />
              </button>
              <div className="text-right">
                <div className="text-2xl font-bold text-orange-500">{totalPending}</div>
                <div className="text-xs text-gray-500">En attente</div>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Stats Bar */}
      {stats && (
        <div className="bg-white border-b">
          <div className="max-w-7xl mx-auto px-4 py-3">
            <div className="flex items-center gap-6 text-sm">
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-yellow-400" />
                <span>Non vérifiées: {stats.images_by_status?.unverified || 0}</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-green-400" />
                <span>Approuvées: {stats.images_by_status?.approved || 0}</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-blue-400" />
                <span>Corrigées: {stats.images_by_status?.corrected || 0}</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-red-400" />
                <span>Rejetées: {stats.images_by_status?.rejected || 0}</span>
              </div>
              <div className="ml-auto text-gray-500">
                Total: {stats.total_images || 0} images, {stats.total_bounding_boxes || 0} annotations
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Error Message */}
      {error && (
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="bg-red-50 border border-red-200 rounded-lg p-4 flex items-center gap-2">
            <AlertTriangle className="w-5 h-5 text-red-500" />
            <span className="text-red-700">{error}</span>
          </div>
        </div>
      )}

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 py-6">
        {images.length === 0 ? (
          <div className="bg-white rounded-2xl shadow-sm border p-12 text-center">
            <CheckCircle className="w-16 h-16 mx-auto text-green-500 mb-4" />
            <h2 className="text-xl font-semibold text-gray-900 mb-2">
              File de validation vide
            </h2>
            <p className="text-gray-600">
              Toutes les annotations ont été vérifiées. Revenez plus tard !
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Image Preview */}
            <div className="lg:col-span-2">
              <div className="bg-white rounded-2xl shadow-sm border overflow-hidden">
                {/* Navigation */}
                <div className="flex items-center justify-between px-4 py-3 bg-gray-50 border-b">
                  <button
                    onClick={goToPrevious}
                    disabled={currentIndex === 0}
                    className="p-2 hover:bg-gray-200 rounded-lg disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    <ChevronLeft className="w-5 h-5" />
                  </button>
                  <span className="text-sm text-gray-600">
                    {currentIndex + 1} / {images.length}
                  </span>
                  <button
                    onClick={goToNext}
                    disabled={currentIndex === images.length - 1}
                    className="p-2 hover:bg-gray-200 rounded-lg disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    <ChevronRight className="w-5 h-5" />
                  </button>
                </div>

                {/* Image with Annotations */}
                {selectedImage && (
                  <div className="relative bg-gray-900 flex items-center justify-center min-h-[400px]">
                    <div className="relative inline-block">
                      <img
                        src={`${API_BASE_URL}/static/visual_annotations/${selectedImage.stored_filename}`}
                        alt={selectedImage.original_filename}
                        className="max-w-full max-h-[500px] object-contain"
                        onError={(e) => {
                          // Fallback to alternative path
                          const target = e.target as HTMLImageElement;
                          if (!target.src.includes('/static/images/')) {
                            target.src = `${API_BASE_URL}/static/images/${selectedImage.stored_filename}`;
                          }
                        }}
                      />
                      
                      {/* Render Bounding Boxes */}
                      {selectedImage.bounding_boxes?.map((box) => (
                        <div
                          key={box.id}
                          className="absolute rounded"
                          style={getBoxStyle(box, selectedImage.image_width, selectedImage.image_height)}
                        >
                          {/* Label */}
                          <div
                            className="absolute -top-6 left-0 px-2 py-0.5 text-xs font-semibold text-white rounded-t flex items-center gap-1 whitespace-nowrap"
                            style={{ backgroundColor: box.color }}
                          >
                            {box.is_ai_generated && <Sparkles className="w-3 h-3" />}
                            {box.display_name}
                            {box.confidence && (
                              <span className="opacity-75">({Math.round(box.confidence * 100)}%)</span>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* Review Panel */}
            <div className="space-y-4">
              {/* Image Info */}
              {selectedImage && (
                <div className="bg-white rounded-2xl shadow-sm border p-4">
                  <h3 className="font-semibold text-gray-900 mb-3 flex items-center gap-2">
                    <ImageIcon className="w-5 h-5 text-blue-500" />
                    Informations
                  </h3>
                  <div className="space-y-2 text-sm">
                    <div className="flex justify-between">
                      <span className="text-gray-500">Fichier:</span>
                      <span className="font-medium truncate ml-2">{selectedImage.original_filename}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">Dimensions:</span>
                      <span>{selectedImage.image_width} × {selectedImage.image_height}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">Type:</span>
                      <span>{selectedImage.complaint_type || 'Non spécifié'}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">Soumis le:</span>
                      <span>{new Date(selectedImage.submitted_at).toLocaleString('fr-FR')}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">Annotations:</span>
                      <span className="font-semibold">{selectedImage.bounding_boxes?.length || 0}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">Mode:</span>
                      <span className="flex items-center gap-1">
                        {selectedImage.maturity_level > 0 && <Sparkles className="w-3 h-3 text-purple-500" />}
                        {selectedImage.maturity_level === 0 ? 'Manuel' : 
                         selectedImage.maturity_level === 1 ? 'Assisté IA' : 'Semi-auto'}
                      </span>
                    </div>
                  </div>
                </div>
              )}

              {/* Annotations List */}
              {selectedImage && selectedImage.bounding_boxes?.length > 0 && (
                <div className="bg-white rounded-2xl shadow-sm border p-4">
                  <h3 className="font-semibold text-gray-900 mb-3">Annotations</h3>
                  <div className="space-y-2 max-h-48 overflow-y-auto">
                    {selectedImage.bounding_boxes.map((box, idx) => (
                      <div
                        key={box.id}
                        className="flex items-center gap-2 px-3 py-2 rounded-lg"
                        style={{ backgroundColor: `${box.color}15` }}
                      >
                        <div
                          className="w-3 h-3 rounded-full flex-shrink-0"
                          style={{ backgroundColor: box.color }}
                        />
                        <span className="text-sm font-medium flex-1">{box.display_name}</span>
                        {box.is_ai_generated && (
                          <Sparkles className="w-3 h-3 text-purple-500" />
                        )}
                        {box.confidence && (
                          <span className="text-xs text-gray-500">
                            {Math.round(box.confidence * 100)}%
                          </span>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Review Notes */}
              <div className="bg-white rounded-2xl shadow-sm border p-4">
                <h3 className="font-semibold text-gray-900 mb-3">Notes de révision</h3>
                <textarea
                  value={reviewNotes}
                  onChange={(e) => setReviewNotes(e.target.value)}
                  placeholder="Ajoutez des notes optionnelles..."
                  className="w-full h-24 px-3 py-2 border rounded-lg resize-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                />
              </div>

              {/* Action Buttons */}
              <div className="bg-white rounded-2xl shadow-sm border p-4">
                <h3 className="font-semibold text-gray-900 mb-3">Actions</h3>
                <div className="space-y-2">
                  <button
                    onClick={() => handleReview('approved')}
                    disabled={isSubmitting}
                    className="w-full flex items-center justify-center gap-2 px-4 py-3 bg-green-500 hover:bg-green-600 text-white rounded-xl font-medium disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                  >
                    {isSubmitting ? (
                      <Loader2 className="w-5 h-5 animate-spin" />
                    ) : (
                      <CheckCircle className="w-5 h-5" />
                    )}
                    Approuver
                  </button>
                  
                  <button
                    onClick={() => handleReview('corrected')}
                    disabled={isSubmitting}
                    className="w-full flex items-center justify-center gap-2 px-4 py-3 bg-blue-500 hover:bg-blue-600 text-white rounded-xl font-medium disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                  >
                    <Edit3 className="w-5 h-5" />
                    Corriger & Approuver
                  </button>
                  
                  <button
                    onClick={() => handleReview('rejected')}
                    disabled={isSubmitting}
                    className="w-full flex items-center justify-center gap-2 px-4 py-3 bg-red-500 hover:bg-red-600 text-white rounded-xl font-medium disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                  >
                    <XCircle className="w-5 h-5" />
                    Rejeter
                  </button>
                </div>
                
                <p className="text-xs text-gray-500 mt-3 text-center">
                  Seules les images approuvées seront utilisées pour l&apos;entraînement
                </p>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
