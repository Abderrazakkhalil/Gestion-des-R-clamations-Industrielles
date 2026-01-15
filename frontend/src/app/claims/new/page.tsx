'use client';

import React, { useState, useCallback, useEffect, useRef } from 'react';
import { useRequireRole, useAuth } from '@/contexts/AuthContext';
import { submitClaimAuthenticated, getMyClaims, Claim } from '@/lib/auth-api';
import { predictCategory } from '@/lib/api-client';
import { useDebounce } from '@/hooks/useDebounce';
import ImageAnnotator from '@/components/ImageAnnotator';
import {
  Send,
  Upload,
  Loader2,
  CheckCircle2,
  LogOut,
  FileText,
  Sparkles,
  AlertCircle,
  X,
  History,
  Image as ImageIcon,
  Mic,
  Square,
  Tag,
  Camera,
  MessageSquare,
  Volume2,
  FileImage,
  FileSearch
} from 'lucide-react';
import { toast } from 'sonner';

// Input mode type
type InputMode = 'text' | 'audio';

// File upload type
type UploadType = 'visual_proof' | 'document';

// Category color mapping
const CATEGORY_COLORS: Record<string, string> = {
  'Maintenance': 'bg-orange-100 text-orange-800 border-orange-300',
  'Qualité': 'bg-purple-100 text-purple-800 border-purple-300',
  'IT': 'bg-blue-100 text-blue-800 border-blue-300',
  'Logistique': 'bg-green-100 text-green-800 border-green-300',
  'SAV': 'bg-yellow-100 text-yellow-800 border-yellow-300',
  'HSE': 'bg-red-100 text-red-800 border-red-300',
  'Classification': 'bg-gray-100 text-gray-800 border-gray-300',
};

const STATUS_CONFIG = {
  pending: { label: 'En attente', color: 'bg-yellow-100 text-yellow-800' },
  in_progress: { label: 'En cours', color: 'bg-blue-100 text-blue-800' },
  resolved: { label: 'Résolu', color: 'bg-green-100 text-green-800' },
  rejected: { label: 'Rejeté', color: 'bg-red-100 text-red-800' },
};

interface AnnotationBox {
  id: string;
  rawBox: { x: number; y: number; width: number; height: number };
  categoryId: number;
  label: string;
}

export default function ClaimantNewClaimPage() {
  const { hasAccess, isLoading: authLoading } = useRequireRole('claimant', 'admin');
  const { user, logout } = useAuth();
  
  // Input mode: text or audio (mutually exclusive)
  const [inputMode, setInputMode] = useState<InputMode>('text');
  
  // Form state
  const [description, setDescription] = useState('');
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitSuccess, setSubmitSuccess] = useState(false);
  
  // Annotation state
  const [annotations, setAnnotations] = useState<AnnotationBox[]>([]);
  const [yoloStrings, setYoloStrings] = useState<string[]>([]);
  const [showAnnotator, setShowAnnotator] = useState(false);
  
  // Upload type state: visual_proof (with annotation) or document (for OCR)
  const [uploadType, setUploadType] = useState<UploadType>('visual_proof');
  
  // Audio recording state
  const [isRecording, setIsRecording] = useState(false);
  const [audioBlob, setAudioBlob] = useState<Blob | null>(null);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [transcribedText, setTranscribedText] = useState<string | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  
  // Prediction state
  const [prediction, setPrediction] = useState<{ category: string } | null>(null);
  const [isPredicting, setIsPredicting] = useState(false);
  
  // History state
  const [showHistory, setShowHistory] = useState(false);
  const [myClaims, setMyClaims] = useState<Claim[]>([]);
  const [isLoadingHistory, setIsLoadingHistory] = useState(false);
  
  const debouncedDescription = useDebounce(description, 500);
  const debouncedTranscribedText = useDebounce(transcribedText || '', 500);
  
  // The text to classify: either typed description or transcribed audio
  const textToClassify = inputMode === 'text' ? debouncedDescription : debouncedTranscribedText;

  // Fetch prediction when text changes (works for both modes)
  useEffect(() => {
    const fetchPrediction = async () => {
      if (textToClassify.trim().length < 10) {
        setPrediction(null);
        return;
      }

      setIsPredicting(true);
      try {
        const result = await predictCategory(textToClassify);
        setPrediction({ category: result.category });
      } catch (error) {
        console.error('Prediction error:', error);
      } finally {
        setIsPredicting(false);
      }
    };

    fetchPrediction();
  }, [textToClassify]);
  
  // Handle mode switch
  const handleModeSwitch = (mode: InputMode) => {
    if (mode === inputMode) return;
    
    // Reset data when switching modes
    if (mode === 'text') {
      // Switching to text: clear audio
      removeAudio();
      setTranscribedText(null);
    } else {
      // Switching to audio: clear text
      setDescription('');
    }
    setPrediction(null);
    setInputMode(mode);
  };

  // Fetch history
  const fetchHistory = useCallback(async () => {
    setIsLoadingHistory(true);
    try {
      const data = await getMyClaims();
      setMyClaims(data.claims);
    } catch (error) {
      console.error('Failed to fetch history:', error);
      toast.error('Erreur lors du chargement de l\'historique');
    } finally {
      setIsLoadingHistory(false);
    }
  }, []);

  useEffect(() => {
    if (showHistory && hasAccess) {
      fetchHistory();
    }
  }, [showHistory, hasAccess, fetchHistory]);

  // Handle image upload
  const handleImageUpload = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    // For visual proof, only images are allowed
    // For documents, images, PDFs, Word and Excel files are allowed
    const validImageTypes = ['image/jpeg', 'image/png', 'image/webp', 'image/gif'];
    const validDocTypes = [
      ...validImageTypes,
      'application/pdf',
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document', // .docx
      'application/msword', // .doc
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', // .xlsx
      'application/vnd.ms-excel', // .xls
    ];
    
    const allowedTypes = uploadType === 'visual_proof' ? validImageTypes : validDocTypes;
    
    // Also check by extension as fallback
    const extension = file.name.split('.').pop()?.toLowerCase();
    const validExtensions = ['pdf', 'doc', 'docx', 'xls', 'xlsx'];
    const isValidDoc = uploadType === 'document' && validExtensions.includes(extension || '');
    
    if (!allowedTypes.includes(file.type) && !isValidDoc) {
      const typesStr = uploadType === 'visual_proof' 
        ? 'images (JPG, PNG, WebP)' 
        : 'images, PDF, Word (.docx) ou Excel (.xlsx)';
      toast.error(`Veuillez sélectionner un fichier valide: ${typesStr}`);
      return;
    }

    setImageFile(file);
    
    // Create preview (for documents, we'll show a placeholder)
    const isDocument = [
      'application/pdf',
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      'application/msword',
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      'application/vnd.ms-excel',
    ].includes(file.type) || ['pdf', 'doc', 'docx', 'xls', 'xlsx'].includes(extension || '');
    
    if (isDocument) {
      // Show appropriate placeholder for each document type
      const ext = extension || 'pdf';
      const placeholders: Record<string, string> = {
        'pdf': '📄 PDF',
        'doc': '📝 Word',
        'docx': '📝 Word',
        'xls': '📊 Excel',
        'xlsx': '📊 Excel',
      };
      setImagePreview(`/doc-placeholder-${ext}`);
      setShowAnnotator(false); // No annotation for documents
    } else {
      const url = URL.createObjectURL(file);
      setImagePreview(url);
      // Only show annotator for visual proof mode
      setShowAnnotator(uploadType === 'visual_proof');
    }
    
    setAnnotations([]);
    setYoloStrings([]);
  }, [uploadType]);

  const handleRemoveImage = useCallback(() => {
    if (imagePreview && !imagePreview.startsWith('/')) {
      URL.revokeObjectURL(imagePreview);
    }
    setImageFile(null);
    setImagePreview(null);
    setShowAnnotator(false);
    setAnnotations([]);
    setYoloStrings([]);
  }, [imagePreview]);

  // Handle upload type change
  const handleUploadTypeChange = useCallback((type: UploadType) => {
    if (type !== uploadType && imageFile) {
      // If changing type with a file selected, reset the file
      handleRemoveImage();
    }
    setUploadType(type);
  }, [uploadType, imageFile, handleRemoveImage]);

  // Handle annotations change from ImageAnnotator
  const handleAnnotationsChange = useCallback((newAnnotations: AnnotationBox[], newYoloStrings: string[]) => {
    setAnnotations(newAnnotations);
    setYoloStrings(newYoloStrings);
  }, []);

  // Audio recording functions
  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mediaRecorder = new MediaRecorder(stream);
      mediaRecorderRef.current = mediaRecorder;
      audioChunksRef.current = [];

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      mediaRecorder.onstop = () => {
        const blob = new Blob(audioChunksRef.current, { type: 'audio/webm' });
        setAudioBlob(blob);
        const url = URL.createObjectURL(blob);
        setAudioUrl(url);
        stream.getTracks().forEach(track => track.stop());
      };

      mediaRecorder.start();
      setIsRecording(true);
      toast.info('Enregistrement en cours...');
    } catch (error) {
      console.error('Error starting recording:', error);
      toast.error("Impossible d'accéder au microphone");
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
      toast.success('Enregistrement terminé');
    }
  };

  const removeAudio = () => {
    if (audioUrl) {
      URL.revokeObjectURL(audioUrl);
    }
    setAudioBlob(null);
    setAudioUrl(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    // Validate based on input mode
    if (inputMode === 'text') {
      if (description.trim().length < 10) {
        toast.error('La description doit contenir au moins 10 caractères');
        return;
      }
    } else {
      if (!audioBlob) {
        toast.error('Veuillez enregistrer un message audio');
        return;
      }
      // Transcribed text will be validated on server side
    }

    setIsSubmitting(true);
    try {
      // Combine all YOLO annotations into a single string (only for visual proof)
      const yoloAnnotation = (uploadType === 'visual_proof' && yoloStrings.length > 0) 
        ? yoloStrings.join('\n') 
        : undefined;
      
      // For text mode: send description, no audio
      // For audio mode: send audio, backend will transcribe
      const result = await submitClaimAuthenticated(
        inputMode === 'text' ? description : '', // Empty if audio mode (backend will use transcription)
        imageFile || undefined,
        yoloAnnotation,
        inputMode === 'audio' ? (audioBlob || undefined) : undefined,
        uploadType // Pass the upload type to the backend
      );
      
      // Build success message
      let successDescription = `Catégorie: ${result.predicted_category}`;
      if (result.input_mode === 'audio' && result.transcribed_text) {
        successDescription += ` | Transcription: "${result.transcribed_text.substring(0, 50)}${result.transcribed_text.length > 50 ? '...' : ''}"`;
      }
      
      toast.success('Réclamation soumise avec succès !', {
        description: successDescription
      });
      
      setSubmitSuccess(true);
      
      // Reset form after delay
      setTimeout(() => {
        setDescription('');
        setPrediction(null);
        handleRemoveImage();
        removeAudio();
        setTranscribedText(null);
        setInputMode('text');
        setSubmitSuccess(false);
      }, 3000);
      
    } catch (error: any) {
      console.error('Submit error:', error);
      toast.error(error.response?.data?.detail || 'Erreur lors de la soumission');
    } finally {
      setIsSubmitting(false);
    }
  };

  if (authLoading || !hasAccess) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-5xl mx-auto px-4 py-4 flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Nouvelle Réclamation</h1>
            <p className="text-sm text-gray-500">Décrivez et annotez votre problème</p>
          </div>
          <div className="flex items-center gap-4">
            <button
              onClick={() => setShowHistory(!showHistory)}
              className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition-colors ${
                showHistory 
                  ? 'bg-blue-100 text-blue-700' 
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              <History className="w-4 h-4" />
              Historique
            </button>
            <div className="text-right">
              <p className="text-sm font-medium text-gray-900">{user?.full_name}</p>
              <p className="text-xs text-gray-500">Réclamateur</p>
            </div>
            <button
              onClick={logout}
              className="p-2 text-gray-500 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors"
            >
              <LogOut className="w-5 h-5" />
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-4 py-8">
        {showHistory ? (
          /* History View */
          <div className="bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden">
            <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between">
              <h3 className="text-lg font-semibold text-gray-900">Mes réclamations</h3>
              <button
                onClick={fetchHistory}
                disabled={isLoadingHistory}
                className="p-2 text-gray-500 hover:text-gray-700 rounded-lg"
              >
                <Loader2 className={`w-4 h-4 ${isLoadingHistory ? 'animate-spin' : ''}`} />
              </button>
            </div>
            
            {isLoadingHistory ? (
              <div className="p-12 text-center">
                <Loader2 className="w-8 h-8 animate-spin text-blue-600 mx-auto" />
              </div>
            ) : myClaims.length === 0 ? (
              <div className="p-12 text-center text-gray-500">
                <FileText className="w-12 h-12 mx-auto mb-4 text-gray-300" />
                <p>Vous n&apos;avez pas encore soumis de réclamation</p>
              </div>
            ) : (
              <div className="divide-y divide-gray-100">
                {myClaims.map((claim) => {
                  const statusConfig = STATUS_CONFIG[claim.status as keyof typeof STATUS_CONFIG];
                  return (
                    <div key={claim.id} className="p-4 hover:bg-gray-50">
                      <div className="flex items-start justify-between gap-4">
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center gap-2 mb-1">
                            <span className="text-xs font-mono text-gray-400">{claim.id}</span>
                            <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${statusConfig?.color}`}>
                              {statusConfig?.label}
                            </span>
                          </div>
                          <p className="text-sm text-gray-900 line-clamp-2">{claim.description}</p>
                          <div className="flex items-center gap-3 mt-2 text-xs text-gray-500">
                            <span className={`px-2 py-0.5 rounded-full ${CATEGORY_COLORS[claim.predicted_category] || 'bg-gray-100'}`}>
                              {claim.predicted_category}
                            </span>
                            <span>{new Date(claim.created_at).toLocaleDateString('fr-FR')}</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        ) : (
          /* New Claim Form */
          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Success State */}
            {submitSuccess && (
              <div className="bg-green-50 border border-green-200 rounded-2xl p-6 text-center">
                <CheckCircle2 className="w-12 h-12 text-green-500 mx-auto mb-3" />
                <h3 className="text-lg font-semibold text-green-800 mb-1">
                  Réclamation soumise !
                </h3>
                <p className="text-green-600">
                  Votre réclamation a été enregistrée et transmise au service concerné.
                </p>
              </div>
            )}

            {!submitSuccess && (
              <>
                {/* Input Mode Selector */}
                <div className="bg-white rounded-2xl shadow-sm p-6 border border-gray-100">
                  <h3 className="text-sm font-semibold text-gray-700 mb-4">
                    Comment souhaitez-vous décrire votre problème ?
                  </h3>
                  <div className="grid grid-cols-2 gap-4">
                    <button
                      type="button"
                      onClick={() => handleModeSwitch('text')}
                      className={`flex flex-col items-center p-6 rounded-xl border-2 transition-all ${
                        inputMode === 'text'
                          ? 'border-blue-500 bg-blue-50 text-blue-700'
                          : 'border-gray-200 hover:border-gray-300 text-gray-600'
                      }`}
                    >
                      <MessageSquare className={`w-8 h-8 mb-2 ${inputMode === 'text' ? 'text-blue-500' : 'text-gray-400'}`} />
                      <span className="font-medium">Saisie texte</span>
                      <span className="text-xs mt-1 text-gray-500">Écrivez votre description</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => handleModeSwitch('audio')}
                      className={`flex flex-col items-center p-6 rounded-xl border-2 transition-all ${
                        inputMode === 'audio'
                          ? 'border-blue-500 bg-blue-50 text-blue-700'
                          : 'border-gray-200 hover:border-gray-300 text-gray-600'
                      }`}
                    >
                      <Volume2 className={`w-8 h-8 mb-2 ${inputMode === 'audio' ? 'text-blue-500' : 'text-gray-400'}`} />
                      <span className="font-medium">Message vocal</span>
                      <span className="text-xs mt-1 text-gray-500">Sera transcrit automatiquement</span>
                    </button>
                  </div>
                </div>

                {/* Text Input Mode */}
                {inputMode === 'text' && (
                  <div className="bg-white rounded-2xl shadow-sm p-6 border border-gray-100">
                    <label className="block text-sm font-semibold text-gray-700 mb-3">
                      <FileText className="inline w-4 h-4 mr-2" />
                      Décrivez votre problème
                    </label>
                    <textarea
                      value={description}
                      onChange={(e) => setDescription(e.target.value)}
                      placeholder="Ex: La machine de production ligne 3 émet un bruit anormal depuis ce matin..."
                      className="w-full h-32 px-4 py-3 border border-gray-200 rounded-xl resize-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all text-gray-800 placeholder:text-gray-400"
                      disabled={isSubmitting}
                      required={inputMode === 'text'}
                      minLength={10}
                    />
                  
                  {/* Real-time Classification */}
                    <div className="mt-4 min-h-[32px]">
                      {isPredicting && (
                        <div className="flex items-center gap-2 text-sm text-gray-500">
                          <Loader2 className="w-4 h-4 animate-spin" />
                          Classification en cours...
                        </div>
                      )}
                      
                      {!isPredicting && prediction && (
                        <div className="flex items-center gap-2">
                          <Sparkles className="w-4 h-4 text-blue-500" />
                          <span className="text-sm text-gray-600">Classification automatique:</span>
                          <span className={`px-3 py-1 rounded-full text-sm font-medium border ${CATEGORY_COLORS[prediction.category] || 'bg-gray-100'}`}>
                            {prediction.category}
                          </span>
                        </div>
                      )}
                      
                      {!isPredicting && !prediction && description.length >= 10 && (
                        <div className="flex items-center gap-2 text-sm text-amber-600">
                          <AlertCircle className="w-4 h-4" />
                          Classification non disponible
                        </div>
                      )}
                    </div>
                  </div>
                )}

                {/* Audio Input Mode */}
                {inputMode === 'audio' && (
                  <div className="bg-white rounded-2xl shadow-sm p-6 border border-gray-100">
                    <label className="block text-sm font-semibold text-gray-700 mb-3">
                      <Mic className="inline w-4 h-4 mr-2" />
                      Enregistrez votre message vocal
                    </label>
                    <p className="text-xs text-gray-500 mb-4">
                      Votre message sera automatiquement transcrit puis analysé par notre système de classification.
                    </p>
                    
                    <div className="flex items-center gap-4">
                      {!audioUrl ? (
                        <button
                          type="button"
                          onClick={isRecording ? stopRecording : startRecording}
                          className={`inline-flex items-center gap-2 px-6 py-3 rounded-lg font-medium transition-colors ${
                            isRecording 
                              ? 'bg-red-500 hover:bg-red-600 text-white' 
                              : 'bg-blue-500 hover:bg-blue-600 text-white'
                          }`}
                        >
                          {isRecording ? (
                            <>
                              <Square className="w-5 h-5" />
                              Arrêter l&apos;enregistrement
                            </>
                          ) : (
                            <>
                              <Mic className="w-5 h-5" />
                              Démarrer l&apos;enregistrement
                            </>
                          )}
                        </button>
                      ) : (
                        <div className="flex-1 space-y-4">
                          <div className="flex items-center gap-4">
                            <audio src={audioUrl} controls className="flex-1 h-12" />
                            <button
                              type="button"
                              onClick={removeAudio}
                              className="p-2 text-red-500 hover:bg-red-50 rounded-lg transition-colors"
                            >
                              <X className="w-5 h-5" />
                            </button>
                          </div>
                          
                          {/* Info about transcription */}
                          <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
                            <p className="text-xs font-medium text-blue-700 mb-1">
                              <Volume2 className="inline w-3 h-3 mr-1" />
                              Audio prêt à être envoyé
                            </p>
                            <p className="text-xs text-blue-600">
                              Votre message sera automatiquement transcrit et classé lors de la soumission.
                            </p>
                          </div>
                        </div>
                      )}
                      
                      {isRecording && (
                        <span className="flex items-center gap-2 text-red-500 text-sm">
                          <span className="w-3 h-3 bg-red-500 rounded-full animate-pulse" />
                          Enregistrement en cours...
                        </span>
                      )}
                    </div>
                    
                    {/* Classification result for audio mode */}
                    {audioBlob && !isRecording && (
                      <div className="mt-4 min-h-[32px]">
                        {isPredicting && (
                          <div className="flex items-center gap-2 text-sm text-gray-500">
                            <Loader2 className="w-4 h-4 animate-spin" />
                            Classification en cours...
                          </div>
                        )}
                        
                        {!isPredicting && prediction && (
                          <div className="flex items-center gap-2">
                            <Sparkles className="w-4 h-4 text-blue-500" />
                            <span className="text-sm text-gray-600">Classification automatique:</span>
                            <span className={`px-3 py-1 rounded-full text-sm font-medium border ${CATEGORY_COLORS[prediction.category] || 'bg-gray-100'}`}>
                              {prediction.category}
                            </span>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                )}

                {/* Image Upload with Annotation */}
                <div className="bg-white rounded-2xl shadow-sm p-6 border border-gray-100">
                  <label className="block text-sm font-semibold text-gray-700 mb-3">
                    <Camera className="inline w-4 h-4 mr-2" />
                    Fichier joint 
                    <span className="text-gray-400 font-normal"> (optionnel)</span>
                  </label>
                  
                  {/* Upload Type Selector */}
                  <div className="flex gap-3 mb-4">
                    <button
                      type="button"
                      onClick={() => handleUploadTypeChange('visual_proof')}
                      className={`flex-1 flex items-center gap-2 px-4 py-3 rounded-xl border-2 transition-all ${
                        uploadType === 'visual_proof'
                          ? 'border-blue-500 bg-blue-50 text-blue-700'
                          : 'border-gray-200 hover:border-gray-300 text-gray-600'
                      }`}
                    >
                      <FileImage className={`w-5 h-5 ${uploadType === 'visual_proof' ? 'text-blue-500' : 'text-gray-400'}`} />
                      <div className="text-left">
                        <span className="font-medium text-sm">Preuve Visuelle / Photo</span>
                        <p className="text-xs text-gray-500">Image avec annotation possible</p>
                      </div>
                    </button>
                    <button
                      type="button"
                      onClick={() => handleUploadTypeChange('document')}
                      className={`flex-1 flex items-center gap-2 px-4 py-3 rounded-xl border-2 transition-all ${
                        uploadType === 'document'
                          ? 'border-blue-500 bg-blue-50 text-blue-700'
                          : 'border-gray-200 hover:border-gray-300 text-gray-600'
                      }`}
                    >
                      <FileSearch className={`w-5 h-5 ${uploadType === 'document' ? 'text-blue-500' : 'text-gray-400'}`} />
                      <div className="text-left">
                        <span className="font-medium text-sm">Document / Rapport</span>
                        <p className="text-xs text-gray-500">OCR extraction automatique</p>
                      </div>
                    </button>
                  </div>
                  
                  {!imagePreview ? (
                    <label className="flex flex-col items-center justify-center w-full h-48 border-2 border-dashed border-gray-300 rounded-xl cursor-pointer hover:border-blue-400 hover:bg-blue-50/50 transition-all">
                      <Upload className="w-10 h-10 text-gray-400 mb-3" />
                      <p className="text-sm text-gray-500 text-center">
                        <span className="font-semibold text-blue-600">Cliquez pour télécharger</span>
                        <br />
                        <span className="text-xs">
                          {uploadType === 'visual_proof' 
                            ? 'ou glissez-déposez une image' 
                            : 'ou glissez-déposez un document'}
                        </span>
                      </p>
                      <p className="text-xs text-gray-400 mt-2">
                        {uploadType === 'visual_proof' 
                          ? 'PNG, JPG, WebP jusqu\'à 10MB' 
                          : 'PNG, JPG, PDF, Word, Excel jusqu\'à 10MB'}
                      </p>
                      <input
                        type="file"
                        className="hidden"
                        accept={uploadType === 'visual_proof' ? 'image/*' : 'image/*,.pdf,.doc,.docx,.xls,.xlsx'}
                        onChange={handleImageUpload}
                        disabled={isSubmitting}
                      />
                    </label>
                  ) : (
                    <div className="space-y-4">
                      {/* Document mode info banner */}
                      {uploadType === 'document' && (
                        <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
                          <p className="text-xs font-medium text-blue-700 mb-1">
                            <FileSearch className="inline w-3 h-3 mr-1" />
                            Mode Document (OCR)
                          </p>
                          <p className="text-xs text-blue-600">
                            Le texte sera extrait automatiquement et enrichira votre réclamation.
                          </p>
                        </div>
                      )}
                      
                      {/* Toggle between view and annotate - only for visual proof */}
                      <div className="flex items-center justify-between">
                        {uploadType === 'visual_proof' && (
                          <div className="flex items-center gap-2">
                            <button
                              type="button"
                              onClick={() => setShowAnnotator(true)}
                              className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                                showAnnotator 
                                  ? 'bg-blue-100 text-blue-700' 
                                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                              }`}
                            >
                              <Tag className="w-4 h-4" />
                              Annoter
                            </button>
                            <button
                              type="button"
                              onClick={() => setShowAnnotator(false)}
                              className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                                !showAnnotator 
                                  ? 'bg-blue-100 text-blue-700' 
                                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                              }`}
                            >
                              <ImageIcon className="w-4 h-4" />
                              Aperçu
                            </button>
                          </div>
                        )}
                        {uploadType === 'document' && <div />}
                        <button
                          type="button"
                          onClick={handleRemoveImage}
                          className="inline-flex items-center gap-1 px-3 py-1.5 text-sm font-medium text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                        >
                          <X className="w-4 h-4" />
                          Supprimer le fichier
                        </button>
                      </div>
                      
                      {uploadType === 'visual_proof' && showAnnotator ? (
                        <ImageAnnotator
                          imageUrl={imagePreview}
                          predictedCategory={prediction?.category}
                          onAnnotationsChange={handleAnnotationsChange}
                          initialAnnotations={annotations}
                        />
                      ) : (
                        <div className="relative">
                          {imageFile?.type === 'application/pdf' ? (
                            <div className="flex flex-col items-center justify-center p-12 bg-gray-100 rounded-xl">
                              <FileText className="w-16 h-16 text-gray-400 mb-4" />
                              <p className="font-medium text-gray-700">{imageFile.name}</p>
                              <p className="text-sm text-gray-500 mt-1">Document PDF</p>
                            </div>
                          ) : (
                            <img
                              src={imagePreview}
                              alt="Aperçu"
                              className="w-full max-h-[400px] object-contain rounded-xl bg-gray-100"
                            />
                          )}
                          {uploadType === 'visual_proof' && annotations.length > 0 && (
                            <div className="absolute bottom-2 left-2 bg-white/90 backdrop-blur-sm rounded-lg px-3 py-1.5 text-sm font-medium text-gray-700">
                              {annotations.length} annotation{annotations.length > 1 ? 's' : ''} enregistrée{annotations.length > 1 ? 's' : ''}
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  )}
                </div>

                {/* Submission Summary */}
                {((inputMode === 'text' && description.length >= 10) || (inputMode === 'audio' && audioBlob) || imageFile) && (
                  <div className="bg-blue-50 rounded-2xl p-4 border border-blue-100">
                    <h4 className="text-sm font-semibold text-blue-800 mb-2">Résumé de la soumission</h4>
                    <div className="flex flex-wrap gap-3">
                      {inputMode === 'text' && description.length >= 10 && (
                        <span className="inline-flex items-center gap-1 px-2 py-1 bg-white rounded-lg text-xs text-gray-600">
                          <FileText className="w-3 h-3" />
                          Description texte ({description.length} caractères)
                        </span>
                      )}
                      {inputMode === 'audio' && audioBlob && (
                        <span className="inline-flex items-center gap-1 px-2 py-1 bg-white rounded-lg text-xs text-gray-600">
                          <Mic className="w-3 h-3" />
                          Message vocal {transcribedText ? '(transcrit)' : '(sera transcrit)'}
                        </span>
                      )}
                      {prediction && (
                        <span className={`inline-flex items-center gap-1 px-2 py-1 rounded-lg text-xs ${CATEGORY_COLORS[prediction.category]}`}>
                          <Sparkles className="w-3 h-3" />
                          {prediction.category}
                        </span>
                      )}
                      {imageFile && uploadType === 'visual_proof' && (
                        <span className="inline-flex items-center gap-1 px-2 py-1 bg-white rounded-lg text-xs text-gray-600">
                          <FileImage className="w-3 h-3" />
                          Photo ({annotations.length} annotation{annotations.length !== 1 ? 's' : ''})
                        </span>
                      )}
                      {imageFile && uploadType === 'document' && (
                        <span className="inline-flex items-center gap-1 px-2 py-1 bg-purple-100 text-purple-700 rounded-lg text-xs">
                          <FileSearch className="w-3 h-3" />
                          Document (OCR automatique)
                        </span>
                      )}
                    </div>
                  </div>
                )}

                {/* Submit Button */}
                <button
                  type="submit"
                  disabled={isSubmitting || (inputMode === 'text' ? description.trim().length < 10 : !audioBlob)}
                  className="w-full py-4 bg-blue-600 hover:bg-blue-700 text-white font-semibold rounded-xl transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2 shadow-lg shadow-blue-500/25"
                >
                  {isSubmitting ? (
                    <>
                      <Loader2 className="w-5 h-5 animate-spin" />
                      {inputMode === 'audio' ? 'Transcription et envoi en cours...' : 'Envoi en cours...'}
                    </>
                  ) : (
                    <>
                      <Send className="w-5 h-5" />
                      Soumettre la réclamation
                    </>
                  )}
                </button>
              </>
            )}
          </form>
        )}
      </main>
    </div>
  );
}
