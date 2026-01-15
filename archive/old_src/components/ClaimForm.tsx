'use client';

import React, { useState, useCallback, useMemo, useEffect } from 'react';
import Link from 'next/link';
import {
  Upload,
  Mic,
  CheckCircle2,
  FileImage,
  Send,
  X,
  Database
} from 'lucide-react';
import type {
  RawBoundingBox,
  ImageDimensions,
  YoloAnnotation,
  ClaimSubmission,
  PredictedClassification
} from '@/types/annotation';
import {
  convertToYoloFormat,
  displayToNaturalCoords,
  generateYoloString,
  simulateNLPClassification
} from '@/utils/yoloConverter';
import BoundingBoxCanvas from './BoundingBoxCanvas';

export default function ClaimForm() {
  const [description, setDescription] = useState('');
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [imageUrl, setImageUrl] = useState<string | null>(null);
  const [imageDimensions, setImageDimensions] = useState<ImageDimensions | null>(null);

  const [drawnBox, setDrawnBox] = useState<RawBoundingBox | null>(null);
  const [boxDimensions, setBoxDimensions] = useState<ImageDimensions | null>(null);

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitSuccess, setSubmitSuccess] = useState(false);

  const prediction: PredictedClassification = useMemo(() => {
    return simulateNLPClassification(description);
  }, [description]);

  const yoloAnnotation: YoloAnnotation | null = useMemo(() => {
    if (!drawnBox || !boxDimensions || !prediction.category) return null;
    const naturalCoords = displayToNaturalCoords(drawnBox, boxDimensions);
    return convertToYoloFormat(naturalCoords, boxDimensions, prediction.category.id);
  }, [drawnBox, boxDimensions, prediction.category]);

  const yoloString = useMemo(() => {
    return yoloAnnotation ? generateYoloString(yoloAnnotation) : null;
  }, [yoloAnnotation]);

  const handleImageUpload = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (!file.type.startsWith('image/')) {
      alert('Veuillez sélectionner une image valide');
      return;
    }

    setImageFile(file);
    setDrawnBox(null);
    setBoxDimensions(null);

    const url = URL.createObjectURL(file);
    setImageUrl(url);
  }, []);

  useEffect(() => {
    return () => {
      if (imageUrl) {
        URL.revokeObjectURL(imageUrl);
      }
    };
  }, [imageUrl]);

  const handleImageLoaded = useCallback((dimensions: ImageDimensions) => {
    setImageDimensions(dimensions);
  }, []);

  const handleBoxDrawn = useCallback((box: RawBoundingBox, dimensions: ImageDimensions) => {
    setDrawnBox(box);
    setBoxDimensions(dimensions);
  }, []);

  const handleRemoveImage = useCallback(() => {
    if (imageUrl) {
      URL.revokeObjectURL(imageUrl);
    }
    setImageFile(null);
    setImageUrl(null);
    setDrawnBox(null);
    setBoxDimensions(null);
    setImageDimensions(null);
  }, [imageUrl]);

  const handleSubmit = useCallback(async () => {
    if (!description.trim() || !imageFile || !yoloAnnotation || !yoloString) {
      alert('Veuillez compléter tous les champs et encadrer le défaut sur l\'image');
      return;
    }

    setIsSubmitting(true);

    const submission: ClaimSubmission = {
      metadata: {
        description: description.trim(),
        timestamp: new Date().toISOString()
      },
      image: imageFile,
      yolo_annotation: yoloAnnotation,
      yolo_string: yoloString
    };

    // Log de debug
    console.log('='.repeat(60));
    console.log('📦 SOUMISSION DE RÉCLAMATION');
    console.log('='.repeat(60));
    console.log(JSON.stringify({
      metadata: submission.metadata,
      image: {
        name: imageFile.name,
        size: imageFile.size
      },
      yolo_annotation: submission.yolo_annotation,
      yolo_string: submission.yolo_string
    }, null, 2));
    console.log('='.repeat(60));

    try {
      const formData = new FormData();
      formData.append('description', submission.metadata.description);
      formData.append('timestamp', submission.metadata.timestamp);
      formData.append('image', imageFile);
      formData.append('yolo_annotation', JSON.stringify(submission.yolo_annotation));
      formData.append('yolo_string', submission.yolo_string);

      const response = await fetch('/api/submit-claim', {
        method: 'POST',
        body: formData
      });

      if (!response.ok) {
        throw new Error('Erreur lors de la soumission');
      }

      const result = await response.json();
      console.log('✅ Sauvegardée:', result);

      setIsSubmitting(false);
      setSubmitSuccess(true);

      setTimeout(() => {
        setSubmitSuccess(false);
        setDescription('');
        handleRemoveImage();
      }, 3000);
    } catch (error) {
      console.error('❌ Erreur:', error);
      alert('Erreur lors de la sauvegarde. Vérifiez la console.');
      setIsSubmitting(false);
    }
  }, [description, imageFile, yoloAnnotation, yoloString, handleRemoveImage]);

  const isFormValid = description.trim().length >= 10 && imageFile && drawnBox && prediction.category;

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50 py-8 px-4">
      <div className="max-w-2xl mx-auto">
        {/* En-tête avec lien vers les données */}
        <div className="relative mb-8">
          <Link
            href="/submissions"
            className="absolute top-0 right-0 bg-slate-700 hover:bg-slate-800 text-white px-3 py-2 rounded-lg font-medium transition-colors flex items-center gap-2"
          >
            <Database className="w-4 h-4" />
            <span className="hidden sm:inline text-sm">Données</span>
          </Link>

          <div className="text-center">
            <h1 className="text-3xl font-bold text-gray-900 mb-2">
              Déclarer un sinistre
            </h1>
            <p className="text-gray-600">
              Décrivez le problème et identifiez la zone endommagée sur votre photo
            </p>
          </div>
        </div>

        {/* Formulaire */}
        <div className="bg-white rounded-2xl shadow-xl p-6 space-y-6">
          {/* Section 1: Description */}
          <div className="space-y-3">
            <label className="block text-sm font-semibold text-gray-700">
              1. Décrivez le problème
            </label>

            <div className="relative">
              <textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Ex: Mon pare-brise a été fissuré par un caillou..."
                className="w-full h-32 px-4 py-3 border border-gray-200 rounded-xl resize-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all text-gray-800 placeholder:text-gray-400"
              />

              <button
                type="button"
                className="absolute bottom-3 right-3 p-2 text-gray-400 hover:text-blue-500 hover:bg-blue-50 rounded-lg transition-colors"
                title="Dictée vocale (bientôt)"
              >
                <Mic className="w-5 h-5" />
              </button>
            </div>
          </div>

          {/* Section 2: Image */}
          <div className="space-y-3">
            <label className="block text-sm font-semibold text-gray-700">
              2. Ajoutez une photo du dommage
            </label>

            {!imageUrl ? (
              <label className="flex flex-col items-center justify-center w-full h-48 border-2 border-dashed border-gray-300 rounded-xl cursor-pointer hover:border-blue-400 hover:bg-blue-50/50 transition-all group">
                <div className="flex flex-col items-center justify-center pt-5 pb-6">
                  <Upload className="w-10 h-10 text-gray-400 group-hover:text-blue-500 mb-3 transition-colors" />
                  <p className="mb-2 text-sm text-gray-500">
                    <span className="font-semibold text-blue-600">Cliquez pour télécharger</span>
                    {' '}ou glissez-déposez
                  </p>
                  <p className="text-xs text-gray-400">PNG, JPG jusqu&apos;à 10MB</p>
                </div>
                <input
                  type="file"
                  className="hidden"
                  accept="image/*"
                  onChange={handleImageUpload}
                />
              </label>
            ) : (
              <div className="space-y-3">
                <div className="flex items-center justify-between bg-gray-50 rounded-lg px-4 py-2">
                  <div className="flex items-center gap-2 text-sm text-gray-600">
                    <FileImage className="w-4 h-4" />
                    <span className="truncate max-w-[200px]">{imageFile?.name}</span>
                  </div>
                  <button
                    onClick={handleRemoveImage}
                    className="p-1 text-gray-400 hover:text-red-500 hover:bg-red-50 rounded transition-colors"
                  >
                    <X className="w-5 h-5" />
                  </button>
                </div>

                <BoundingBoxCanvas
                  imageUrl={imageUrl}
                  predictedCategory={prediction.category}
                  onBoxDrawn={handleBoxDrawn}
                  onImageLoaded={handleImageLoaded}
                />
              </div>
            )}
          </div>

          {/* Bouton de soumission */}
          <button
            onClick={handleSubmit}
            disabled={!isFormValid || isSubmitting}
            className={`w-full py-4 px-6 rounded-xl font-semibold text-white transition-all flex items-center justify-center gap-2 ${
              isFormValid && !isSubmitting
                ? 'bg-blue-600 hover:bg-blue-700 shadow-lg shadow-blue-200 hover:shadow-xl hover:shadow-blue-300'
                : 'bg-gray-300 cursor-not-allowed'
            }`}
          >
            {isSubmitting ? (
              <>
                <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                <span>Envoi en cours...</span>
              </>
            ) : submitSuccess ? (
              <>
                <CheckCircle2 className="w-5 h-5" />
                <span>Réclamation envoyée !</span>
              </>
            ) : (
              <>
                <Send className="w-5 h-5" />
                <span>Valider ma réclamation</span>
              </>
            )}
          </button>

          {!isFormValid && description.length > 0 && (
            <p className="text-center text-sm text-gray-500">
              {!imageFile && 'Ajoutez une photo pour continuer'}
              {imageFile && !drawnBox && 'Encadrez le défaut sur l\'image'}
              {description.trim().length < 10 && description.trim().length > 0 && 'Description trop courte (min. 10 caractères)'}
            </p>
          )}
        </div>

        <p className="text-center text-xs text-gray-400 mt-6">
          Vos données sont traitées de manière sécurisée et confidentielle
        </p>
      </div>
    </div>
  );
}
