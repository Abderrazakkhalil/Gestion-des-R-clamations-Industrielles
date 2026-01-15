'use client';

import React, { useState } from 'react';
import { AlertTriangle, X, Check, Loader2, Flag } from 'lucide-react';
import { toast } from 'sonner';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// Available services/categories for correction - synchronized with backend
const AVAILABLE_SERVICES = [
  'Maintenance',
  'Qualité',
  'IT',
  'Logistique',
  'SAV',
  'HSE',
  'Classification',
];

interface FeedbackButtonProps {
  claimId: string;
  claimText: string;
  predictedCategory: string;
  operatorId: string;
  onFeedbackSubmitted?: () => void;
  variant?: 'icon' | 'button' | 'full';
  className?: string;
}

interface FeedbackStats {
  total_corrections: number;
  corrections_since_last_training: number;
  training_threshold: number;
  training_recommended: boolean;
}

export function FeedbackButton({
  claimId,
  claimText,
  predictedCategory,
  operatorId,
  onFeedbackSubmitted,
  variant = 'button',
  className = '',
}: FeedbackButtonProps) {
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [selectedService, setSelectedService] = useState('');
  const [notes, setNotes] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async () => {
    if (!selectedService) {
      toast.error('Veuillez sélectionner le service correct');
      return;
    }

    if (selectedService === predictedCategory) {
      toast.warning('Le service sélectionné est identique à la prédiction');
      return;
    }

    setIsSubmitting(true);

    try {
      const response = await fetch(`${API_BASE_URL}/feedback/submit`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          claim_id: claimId,
          original_text: claimText,
          predicted_label: predictedCategory,
          corrected_label: selectedService,
          operator_id: operatorId,
          notes: notes || undefined,
        }),
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Erreur lors de la soumission');
      }

      const result = await response.json();
      
      toast.success('Correction enregistrée avec succès');
      
      // Check if training is recommended
      if (result.training_recommended) {
        toast.info(
          `${result.corrections_since_training} corrections accumulées. Un réentraînement est recommandé.`,
          { duration: 5000 }
        );
      }

      setIsModalOpen(false);
      setSelectedService('');
      setNotes('');
      
      onFeedbackSubmitted?.();
    } catch (error) {
      console.error('Feedback submission error:', error);
      toast.error(error instanceof Error ? error.message : 'Erreur lors de la soumission');
    } finally {
      setIsSubmitting(false);
    }
  };

  const renderTrigger = () => {
    switch (variant) {
      case 'icon':
        return (
          <button
            onClick={() => setIsModalOpen(true)}
            className={`p-2 text-orange-600 hover:bg-orange-50 rounded-lg transition-colors ${className}`}
            title="Signaler une erreur de classification"
          >
            <Flag className="w-4 h-4" />
          </button>
        );
      case 'full':
        return (
          <button
            onClick={() => setIsModalOpen(true)}
            className={`flex items-center gap-2 px-4 py-2 text-orange-700 bg-orange-50 hover:bg-orange-100 border border-orange-200 rounded-lg transition-colors ${className}`}
          >
            <AlertTriangle className="w-4 h-4" />
            <span className="font-medium">Signaler une erreur de classification</span>
          </button>
        );
      default:
        return (
          <button
            onClick={() => setIsModalOpen(true)}
            className={`inline-flex items-center gap-2 px-3 py-1.5 text-sm text-orange-700 hover:bg-orange-50 rounded-lg transition-colors ${className}`}
          >
            <Flag className="w-3.5 h-3.5" />
            Signaler erreur
          </button>
        );
    }
  };

  return (
    <>
      {renderTrigger()}

      {/* Feedback Modal */}
      {isModalOpen && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm">
          <div className="bg-white rounded-2xl shadow-2xl max-w-lg w-full overflow-hidden">
            {/* Header */}
            <div className="px-6 py-4 border-b border-gray-100 bg-orange-50">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="p-2 bg-orange-100 rounded-lg">
                    <AlertTriangle className="w-5 h-5 text-orange-600" />
                  </div>
                  <div>
                    <h3 className="font-semibold text-gray-900">Signaler une erreur</h3>
                    <p className="text-sm text-gray-600">Corriger la classification automatique</p>
                  </div>
                </div>
                <button
                  onClick={() => setIsModalOpen(false)}
                  className="p-2 hover:bg-orange-100 rounded-lg transition-colors"
                >
                  <X className="w-5 h-5 text-gray-500" />
                </button>
              </div>
            </div>

            {/* Content */}
            <div className="p-6 space-y-5">
              {/* Current Prediction */}
              <div className="space-y-2">
                <label className="text-sm font-medium text-gray-700">Classification actuelle (IA)</label>
                <div className="px-4 py-3 bg-red-50 border border-red-200 rounded-xl">
                  <div className="flex items-center gap-2">
                    <span className="text-red-600 font-medium">{predictedCategory}</span>
                    <span className="text-xs text-red-500 bg-red-100 px-2 py-0.5 rounded-full">Incorrecte</span>
                  </div>
                </div>
              </div>

              {/* Correct Service Selection */}
              <div className="space-y-2">
                <label className="text-sm font-medium text-gray-700">Service correct *</label>
                <select
                  value={selectedService}
                  onChange={(e) => setSelectedService(e.target.value)}
                  className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-orange-500 focus:border-transparent transition-all"
                >
                  <option value="">Sélectionner le bon service...</option>
                  {AVAILABLE_SERVICES.filter(s => s !== predictedCategory).map((service) => (
                    <option key={service} value={service}>
                      {service}
                    </option>
                  ))}
                </select>
              </div>

              {/* Visual Comparison */}
              {selectedService && (
                <div className="flex items-center gap-4 p-4 bg-gray-50 rounded-xl">
                  <div className="flex-1 text-center">
                    <p className="text-xs text-gray-500 mb-1">Prédiction IA</p>
                    <p className="font-medium text-red-600 line-through">{predictedCategory}</p>
                  </div>
                  <div className="flex-shrink-0">
                    <div className="w-8 h-8 bg-green-100 rounded-full flex items-center justify-center">
                      <Check className="w-4 h-4 text-green-600" />
                    </div>
                  </div>
                  <div className="flex-1 text-center">
                    <p className="text-xs text-gray-500 mb-1">Correction</p>
                    <p className="font-medium text-green-600">{selectedService}</p>
                  </div>
                </div>
              )}

              {/* Notes (optional) */}
              <div className="space-y-2">
                <label className="text-sm font-medium text-gray-700">
                  Notes additionnelles <span className="text-gray-400">(optionnel)</span>
                </label>
                <textarea
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="Pourquoi cette classification est incorrecte..."
                  className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-orange-500 focus:border-transparent transition-all resize-none"
                  rows={2}
                />
              </div>

              {/* Claim Preview */}
              <div className="space-y-2">
                <label className="text-sm font-medium text-gray-500">Texte de la réclamation</label>
                <div className="px-4 py-3 bg-gray-50 rounded-xl text-sm text-gray-600 max-h-24 overflow-y-auto">
                  {claimText.length > 200 ? `${claimText.substring(0, 200)}...` : claimText}
                </div>
              </div>
            </div>

            {/* Footer */}
            <div className="px-6 py-4 border-t border-gray-100 bg-gray-50 flex items-center justify-between">
              <p className="text-xs text-gray-500">
                Cette correction sera utilisée pour améliorer le modèle IA
              </p>
              <div className="flex items-center gap-3">
                <button
                  onClick={() => setIsModalOpen(false)}
                  className="px-4 py-2 text-gray-700 hover:bg-gray-200 rounded-lg font-medium transition-colors"
                >
                  Annuler
                </button>
                <button
                  onClick={handleSubmit}
                  disabled={isSubmitting || !selectedService}
                  className="inline-flex items-center gap-2 px-4 py-2 bg-orange-600 hover:bg-orange-700 text-white font-medium rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {isSubmitting ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Envoi...
                    </>
                  ) : (
                    <>
                      <Check className="w-4 h-4" />
                      Soumettre correction
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}

export default FeedbackButton;
