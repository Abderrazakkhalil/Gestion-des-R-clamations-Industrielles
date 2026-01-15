'use client';

import React, { useEffect, useState, useCallback, useRef } from 'react';
import { useRequireRole, useAuth } from '@/contexts/AuthContext';
import { 
  getOperatorDashboard, 
  resolveClaim,
  updateClaimStatus,
  OperatorDashboard, 
  Claim,
  SLAInfo,
  TodoItem
} from '@/lib/auth-api';
import { TaskProgressTracker } from '@/components/TaskProgressTracker';
import DocumentPreview, { getFileType, getFileTypeLabel } from '@/components/DocumentPreview';
import FeedbackButton from '@/components/FeedbackButton';
import {
  FileText,
  Clock,
  CheckCircle2,
  Loader2,
  LogOut,
  RefreshCw,
  AlertTriangle,
  PlayCircle,
  CheckCheck,
  XCircle,
  Eye,
  X,
  Image as ImageIcon,
  Volume2,
  Maximize2,
  Tag,
  Calendar,
  MessageSquare,
  ChevronDown,
  ChevronUp,
  Pause,
  Play,
  AlertOctagon,
  Shield,
  ListTodo,
  Target,
  Timer
} from 'lucide-react';
import { toast } from 'sonner';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// Category color mapping
const CATEGORY_COLORS: Record<string, { bg: string; text: string; border: string }> = {
  'Maintenance': { bg: 'bg-orange-100', text: 'text-orange-800', border: 'border-orange-300' },
  'Qualité': { bg: 'bg-purple-100', text: 'text-purple-800', border: 'border-purple-300' },
  'IT': { bg: 'bg-blue-100', text: 'text-blue-800', border: 'border-blue-300' },
  'Logistique': { bg: 'bg-green-100', text: 'text-green-800', border: 'border-green-300' },
  'SAV': { bg: 'bg-yellow-100', text: 'text-yellow-800', border: 'border-yellow-300' },
  'HSE': { bg: 'bg-red-100', text: 'text-red-800', border: 'border-red-300' },
  'Classification': { bg: 'bg-gray-100', text: 'text-gray-800', border: 'border-gray-300' },
};

const STATUS_CONFIG = {
  pending: { 
    label: 'En attente', 
    color: 'bg-yellow-100 text-yellow-800 border-yellow-300',
    icon: Clock 
  },
  in_progress: { 
    label: 'En cours', 
    color: 'bg-blue-100 text-blue-800 border-blue-300',
    icon: Loader2 
  },
  resolved: { 
    label: 'Résolu', 
    color: 'bg-green-100 text-green-800 border-green-300',
    icon: CheckCircle2 
  },
  rejected: { 
    label: 'Rejeté', 
    color: 'bg-red-100 text-red-800 border-red-300',
    icon: XCircle 
  },
};

// SLA Criticality color mapping
const CRITICALITY_COLORS: Record<string, { bg: string; text: string; border: string; icon: string }> = {
  'Critical': { bg: 'bg-red-100', text: 'text-red-800', border: 'border-red-400', icon: '🔴' },
  'High': { bg: 'bg-orange-100', text: 'text-orange-800', border: 'border-orange-400', icon: '🟠' },
  'Medium': { bg: 'bg-yellow-100', text: 'text-yellow-800', border: 'border-yellow-400', icon: '🟡' },
  'Low': { bg: 'bg-green-100', text: 'text-green-800', border: 'border-green-400', icon: '🟢' },
};

// SLA Risk color mapping
const RISK_COLORS: Record<string, { bg: string; text: string }> = {
  'High': { bg: 'bg-red-50', text: 'text-red-700' },
  'Medium': { bg: 'bg-yellow-50', text: 'text-yellow-700' },
  'Low': { bg: 'bg-green-50', text: 'text-green-700' },
};

// Priority color mapping for todo items
const PRIORITY_COLORS: Record<string, string> = {
  'Urgente': 'text-red-600 bg-red-50',
  'Haute': 'text-orange-600 bg-orange-50',
  'Normale': 'text-blue-600 bg-blue-50',
  'Basse': 'text-gray-600 bg-gray-50',
};

// Extend Claim type to include audio_path
interface ExtendedClaim extends Claim {
  audio_path?: string;
}

// Claim Detail Modal Component
interface ClaimDetailModalProps {
  claim: ExtendedClaim;
  onClose: () => void;
  onResolve: (claimId: string) => void;
  onTakeCharge: (claimId: string) => void;
  isProcessing: boolean;
  operatorId: string;
}

function ClaimDetailModal({ claim, onClose, onResolve, onTakeCharge, isProcessing, operatorId }: ClaimDetailModalProps) {
  const [isPlaying, setIsPlaying] = useState(false);
  const [showFullImage, setShowFullImage] = useState(false);
  const audioRef = useRef<HTMLAudioElement>(null);
  const statusConfig = STATUS_CONFIG[claim.status as keyof typeof STATUS_CONFIG];
  const StatusIcon = statusConfig?.icon || Clock;
  const categoryColors = CATEGORY_COLORS[claim.predicted_category] || CATEGORY_COLORS['Classification'];

  // Construct image URL
  const imageUrl = claim.image_path 
    ? `${API_BASE_URL}/static/${claim.image_path}`
    : null;

  // Audio URL from claim data
  const audioUrl = claim.audio_path 
    ? `${API_BASE_URL}/static/${claim.audio_path}`
    : null;

  const toggleAudio = () => {
    if (audioRef.current) {
      if (isPlaying) {
        audioRef.current.pause();
      } else {
        audioRef.current.play();
      }
      setIsPlaying(!isPlaying);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm">
      <div className="bg-white rounded-2xl shadow-2xl max-w-4xl w-full max-h-[90vh] overflow-hidden">
        {/* Header */}
        <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between bg-gray-50">
          <div className="flex items-center gap-3">
            <span className="text-sm font-mono text-gray-500">{claim.id}</span>
            <span className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium border ${statusConfig?.color}`}>
              <StatusIcon className="w-3 h-3" />
              {statusConfig?.label}
            </span>
          </div>
          <button
            onClick={onClose}
            className="p-2 hover:bg-gray-200 rounded-lg transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="overflow-y-auto max-h-[calc(90vh-180px)]">
          <div className="p-6 space-y-6">
            {/* Category and Date */}
            <div className="flex flex-wrap items-center gap-4">
              <span className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-semibold border ${categoryColors.bg} ${categoryColors.text} ${categoryColors.border}`}>
                <Tag className="w-4 h-4" />
                {claim.predicted_category}
              </span>
              <span className="flex items-center gap-2 text-sm text-gray-500">
                <Calendar className="w-4 h-4" />
                {new Date(claim.created_at).toLocaleDateString('fr-FR', {
                  day: 'numeric',
                  month: 'long',
                  year: 'numeric',
                  hour: '2-digit',
                  minute: '2-digit'
                })}
              </span>
            </div>

            {/* Description */}
            <div className="bg-gray-50 rounded-xl p-5">
              <div className="flex items-center gap-2 mb-3">
                <MessageSquare className="w-5 h-5 text-gray-400" />
                <h3 className="font-semibold text-gray-700">Description du problème</h3>
              </div>
              <p className="text-gray-800 leading-relaxed whitespace-pre-wrap">
                {claim.description}
              </p>
            </div>

            {/* Document/Image Section - Enhanced with DocumentPreview */}
            {claim.image_path && (
              <div className="bg-gray-50 rounded-xl p-5">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2">
                    {getFileType(claim.image_path) === 'image' ? (
                      <>
                        <ImageIcon className="w-5 h-5 text-blue-500" />
                        <h3 className="font-semibold text-gray-700">
                          {claim.label_path ? '📷 Preuve visuelle (annotée)' : '📷 Preuve visuelle'}
                        </h3>
                      </>
                    ) : (
                      <>
                        <FileText className="w-5 h-5 text-purple-500" />
                        <h3 className="font-semibold text-gray-700">
                          📄 Document / Rapport ({getFileTypeLabel(getFileType(claim.image_path))})
                        </h3>
                      </>
                    )}
                  </div>
                </div>
                
                {/* Use DocumentPreview component */}
                <DocumentPreview
                  filePath={claim.image_path}
                  uploadType={claim.label_path ? 'visual_proof' : 'document'}
                  size="large"
                  showModal={true}
                />
                
                {claim.label_path && (
                  <p className="mt-3 text-xs text-gray-500 flex items-center gap-1 bg-blue-50 rounded-lg px-3 py-2">
                    <Tag className="w-3 h-3 text-blue-500" />
                    Cette image contient des annotations YOLO pour l'analyse
                  </p>
                )}
              </div>
            )}

            {/* Audio Section */}
            {audioUrl && (
              <div className="bg-gray-50 rounded-xl p-5">
                <div className="flex items-center gap-2 mb-3">
                  <Volume2 className="w-5 h-5 text-gray-400" />
                  <h3 className="font-semibold text-gray-700">Message audio</h3>
                </div>
                <div className="flex items-center gap-4 p-4 bg-white rounded-xl border border-gray-200">
                  <button
                    onClick={toggleAudio}
                    className="w-12 h-12 flex items-center justify-center bg-blue-600 hover:bg-blue-700 text-white rounded-full transition-colors shadow-lg shadow-blue-500/25"
                  >
                    {isPlaying ? (
                      <Pause className="w-5 h-5" />
                    ) : (
                      <Play className="w-5 h-5 ml-0.5" />
                    )}
                  </button>
                  <audio
                    ref={audioRef}
                    src={audioUrl}
                    onEnded={() => setIsPlaying(false)}
                    className="flex-1"
                    controls
                  />
                </div>
              </div>
            )}

            {/* SLA Information Section */}
            {claim.sla && (
              <div className={`rounded-xl p-5 border-2 ${CRITICALITY_COLORS[claim.sla.criticality]?.border || 'border-gray-300'} ${CRITICALITY_COLORS[claim.sla.criticality]?.bg || 'bg-gray-50'}`}>
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center gap-2">
                    <AlertOctagon className={`w-5 h-5 ${CRITICALITY_COLORS[claim.sla.criticality]?.text || 'text-gray-600'}`} />
                    <h3 className={`font-semibold ${CRITICALITY_COLORS[claim.sla.criticality]?.text || 'text-gray-700'}`}>
                      Informations SLA
                    </h3>
                  </div>
                  <span className={`inline-flex items-center gap-1 px-3 py-1 rounded-full text-sm font-bold ${CRITICALITY_COLORS[claim.sla.criticality]?.bg} ${CRITICALITY_COLORS[claim.sla.criticality]?.text}`}>
                    {CRITICALITY_COLORS[claim.sla.criticality]?.icon} Criticité: {claim.sla.criticality}
                  </span>
                </div>
                
                <div className="grid grid-cols-2 gap-4 mb-4">
                  <div className="bg-white/70 rounded-lg p-3">
                    <div className="flex items-center gap-2 text-gray-500 text-xs mb-1">
                      <Timer className="w-3 h-3" />
                      Délai de résolution
                    </div>
                    <p className="font-semibold text-gray-900">{claim.sla.sla_delay_hours}h</p>
                  </div>
                  <div className="bg-white/70 rounded-lg p-3">
                    <div className="flex items-center gap-2 text-gray-500 text-xs mb-1">
                      <Calendar className="w-3 h-3" />
                      Deadline
                    </div>
                    <p className="font-semibold text-gray-900">
                      {new Date(claim.sla.sla_deadline).toLocaleDateString('fr-FR', {
                        day: 'numeric',
                        month: 'short',
                        hour: '2-digit',
                        minute: '2-digit'
                      })}
                    </p>
                  </div>
                  <div className="bg-white/70 rounded-lg p-3">
                    <div className="flex items-center gap-2 text-gray-500 text-xs mb-1">
                      <Shield className="w-3 h-3" />
                      Niveau de risque
                    </div>
                    <span className={`inline-flex px-2 py-0.5 rounded text-sm font-medium ${RISK_COLORS[claim.sla.sla_risk]?.bg} ${RISK_COLORS[claim.sla.sla_risk]?.text}`}>
                      {claim.sla.sla_risk}
                    </span>
                  </div>
                  <div className="bg-white/70 rounded-lg p-3">
                    <div className="flex items-center gap-2 text-gray-500 text-xs mb-1">
                      <Target className="w-3 h-3" />
                      Profil opérateur
                    </div>
                    <p className="font-semibold text-gray-900 text-sm">{claim.sla.operator_profile}</p>
                  </div>
                </div>

                {/* Justification */}
                <div className="bg-white/70 rounded-lg p-3 mb-4">
                  <div className="flex items-center gap-2 text-gray-500 text-xs mb-1">
                    <MessageSquare className="w-3 h-3" />
                    Justification IA
                  </div>
                  <p className="text-gray-700 text-sm">{claim.sla.justification}</p>
                </div>

                {/* Interactive Task Progress Tracker */}
                {claim.status !== 'resolved' && claim.status !== 'rejected' && (
                  <div className="bg-white/70 rounded-lg p-3">
                    <div className="flex items-center gap-2 text-gray-500 text-xs mb-3">
                      <ListTodo className="w-3 h-3" />
                      Suivi des tâches (cliquez pour mettre à jour)
                    </div>
                    <TaskProgressTracker 
                      claimId={claim.id} 
                      readonly={claim.status === 'pending'}
                    />
                  </div>
                )}

                {/* Static Todo List for resolved/rejected claims */}
                {(claim.status === 'resolved' || claim.status === 'rejected') && claim.sla.todo_list && claim.sla.todo_list.length > 0 && (
                  <div className="bg-white/70 rounded-lg p-3">
                    <div className="flex items-center gap-2 text-gray-500 text-xs mb-3">
                      <ListTodo className="w-3 h-3" />
                      Liste des tâches (historique)
                    </div>
                    <ul className="space-y-2">
                      {claim.sla.todo_list.map((todo, idx) => (
                        <li key={idx} className="flex items-start gap-3 p-2 bg-gray-50 rounded-lg">
                          <span className={`inline-flex px-2 py-0.5 rounded text-xs font-medium ${PRIORITY_COLORS[todo.priority] || 'bg-gray-100 text-gray-600'}`}>
                            {todo.priority}
                          </span>
                          <div className="flex-1">
                            <p className="text-sm text-gray-800">{todo.task}</p>
                            <p className="text-xs text-gray-500 mt-0.5">⏱️ {todo.deadline_hours}h</p>
                          </div>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}

            {/* Resolution Notes */}
            {claim.resolution_notes && (
              <div className="bg-green-50 rounded-xl p-5 border border-green-200">
                <div className="flex items-center gap-2 mb-3">
                  <CheckCircle2 className="w-5 h-5 text-green-600" />
                  <h3 className="font-semibold text-green-800">Notes de résolution</h3>
                </div>
                <p className="text-green-700">
                  {claim.resolution_notes}
                </p>
                {claim.resolved_at && (
                  <p className="mt-2 text-xs text-green-600">
                    Résolu le {new Date(claim.resolved_at).toLocaleDateString('fr-FR', {
                      day: 'numeric',
                      month: 'long',
                      year: 'numeric',
                      hour: '2-digit',
                      minute: '2-digit'
                    })}
                  </p>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Footer Actions */}
        <div className="px-6 py-4 border-t border-gray-100 bg-gray-50 flex items-center justify-between">
          {/* Feedback Button - Left side */}
          <FeedbackButton
            claimId={claim.id}
            claimText={claim.description}
            predictedCategory={claim.predicted_category}
            operatorId={operatorId}
            variant="button"
          />
          
          {/* Action Buttons - Right side */}
          <div className="flex items-center gap-3">
            <button
              onClick={onClose}
              className="px-4 py-2 text-gray-700 hover:bg-gray-200 rounded-lg font-medium transition-colors"
            >
              Fermer
            </button>
            
            {claim.status === 'pending' && (
              <button
                onClick={() => onTakeCharge(claim.id)}
                disabled={isProcessing}
                className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white font-medium rounded-lg transition-colors disabled:opacity-50"
              >
                {isProcessing ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <PlayCircle className="w-4 h-4" />
                )}
                Prendre en charge
              </button>
            )}
            
            {claim.status === 'in_progress' && (
              <button
                onClick={() => onResolve(claim.id)}
                disabled={isProcessing}
                className="inline-flex items-center gap-2 px-4 py-2 bg-green-600 hover:bg-green-700 text-white font-medium rounded-lg transition-colors disabled:opacity-50"
              >
                {isProcessing ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <CheckCheck className="w-4 h-4" />
                )}
                Marquer comme résolu
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Fullscreen Image Modal */}
      {showFullImage && imageUrl && (
        <div 
          className="fixed inset-0 z-60 bg-black/90 flex items-center justify-center p-4"
          onClick={() => setShowFullImage(false)}
        >
          <button
            onClick={() => setShowFullImage(false)}
            className="absolute top-4 right-4 p-2 bg-white/10 hover:bg-white/20 rounded-lg transition-colors"
          >
            <X className="w-6 h-6 text-white" />
          </button>
          <img
            src={imageUrl}
            alt="Image en plein écran"
            className="max-w-full max-h-full object-contain"
            onClick={(e) => e.stopPropagation()}
          />
        </div>
      )}
    </div>
  );
}

// Claim Card Component
interface ClaimCardProps {
  claim: ExtendedClaim;
  onViewDetails: (claim: ExtendedClaim) => void;
  onStartProgress: (claimId: string) => void;
  onResolve: (claimId: string) => void;
  isProcessing: boolean;
}

function ClaimCard({ claim, onViewDetails, onStartProgress, onResolve, isProcessing }: ClaimCardProps) {
  const [isExpanded, setIsExpanded] = useState(false);
  const statusConfig = STATUS_CONFIG[claim.status as keyof typeof STATUS_CONFIG];
  const StatusIcon = statusConfig?.icon || Clock;
  const categoryColors = CATEGORY_COLORS[claim.predicted_category] || CATEGORY_COLORS['Classification'];
  const criticalityColors = claim.sla ? CRITICALITY_COLORS[claim.sla.criticality] : null;

  const imageUrl = claim.image_path 
    ? `${API_BASE_URL}/static/${claim.image_path}`
    : null;

  return (
    <div className={`bg-white rounded-xl border-2 overflow-hidden hover:shadow-md transition-shadow ${criticalityColors ? criticalityColors.border : 'border-gray-200'}`}>
      {/* SLA Banner - if critical or high */}
      {claim.sla && (claim.sla.criticality === 'Critical' || claim.sla.criticality === 'High') && (
        <div className={`px-4 py-2 flex items-center justify-between ${criticalityColors?.bg}`}>
          <div className="flex items-center gap-2">
            <AlertOctagon className={`w-4 h-4 ${criticalityColors?.text}`} />
            <span className={`text-sm font-bold ${criticalityColors?.text}`}>
              {criticalityColors?.icon} Criticité {claim.sla.criticality}
            </span>
          </div>
          <span className={`text-xs font-medium ${criticalityColors?.text}`}>
            ⏱️ Deadline: {new Date(claim.sla.sla_deadline).toLocaleDateString('fr-FR', {
              day: 'numeric',
              month: 'short',
              hour: '2-digit',
              minute: '2-digit'
            })}
          </span>
        </div>
      )}
      
      {/* Header */}
      <div className="p-4 border-b border-gray-100">
        <div className="flex items-start justify-between gap-4">
          <div className="flex-1 min-w-0">
            <div className="flex flex-wrap items-center gap-2 mb-2">
              <span className="text-xs font-mono text-gray-400">{claim.id}</span>
              <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium border ${statusConfig?.color}`}>
                <StatusIcon className="w-3 h-3" />
                {statusConfig?.label}
              </span>
              <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium ${categoryColors.bg} ${categoryColors.text}`}>
                {claim.predicted_category}
              </span>
              {/* SLA Badge */}
              {claim.sla && (
                <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium ${criticalityColors?.bg} ${criticalityColors?.text}`}>
                  {criticalityColors?.icon} SLA: {claim.sla.sla_delay_hours}h
                </span>
              )}
            </div>
            
            {/* Description Preview/Full */}
            <p className={`text-gray-900 text-sm ${isExpanded ? '' : 'line-clamp-2'}`}>
              {claim.description}
            </p>
            
            {claim.description.length > 150 && (
              <button
                onClick={() => setIsExpanded(!isExpanded)}
                className="inline-flex items-center gap-1 text-xs text-blue-600 hover:text-blue-700 mt-1"
              >
                {isExpanded ? (
                  <>
                    <ChevronUp className="w-3 h-3" />
                    Réduire
                  </>
                ) : (
                  <>
                    <ChevronDown className="w-3 h-3" />
                    Voir plus
                  </>
                )}
              </button>
            )}
            
            {/* SLA Info Mini */}
            {claim.sla && (
              <div className="flex flex-wrap items-center gap-3 mt-2 p-2 bg-gray-50 rounded-lg">
                <span className={`text-xs font-medium ${RISK_COLORS[claim.sla.sla_risk]?.text}`}>
                  <Shield className="w-3 h-3 inline mr-1" />
                  Risque: {claim.sla.sla_risk}
                </span>
                <span className="text-xs text-gray-600">
                  <ListTodo className="w-3 h-3 inline mr-1" />
                  {claim.sla.todo_list?.length || 0} tâches
                </span>
              </div>
            )}
            
            {/* Meta Info */}
            <div className="flex flex-wrap items-center gap-4 mt-3 text-xs text-gray-500">
              <span className="flex items-center gap-1">
                <Calendar className="w-3 h-3" />
                {new Date(claim.created_at).toLocaleDateString('fr-FR', {
                  day: 'numeric',
                  month: 'short',
                  hour: '2-digit',
                  minute: '2-digit'
                })}
              </span>
              {claim.image_path && (
                <span className={`flex items-center gap-1 ${
                  getFileType(claim.image_path) === 'image' 
                    ? 'text-blue-600' 
                    : 'text-purple-600'
                }`}>
                  {getFileType(claim.image_path) === 'image' ? (
                    <>
                      <ImageIcon className="w-3 h-3" />
                      {claim.label_path ? '📷 Photo annotée' : '📷 Photo'}
                    </>
                  ) : (
                    <>
                      <FileText className="w-3 h-3" />
                      📄 {getFileTypeLabel(getFileType(claim.image_path))}
                    </>
                  )}
                </span>
              )}
              {claim.audio_path && (
                <span className="flex items-center gap-1 text-purple-600">
                  <Volume2 className="w-3 h-3" />
                  Audio
                </span>
              )}
            </div>
          </div>
          
          {/* File Thumbnail */}
          {claim.image_path && (
            <div 
              className="w-20 h-20 flex-shrink-0 cursor-pointer"
              onClick={() => onViewDetails(claim)}
            >
              <DocumentPreview
                filePath={claim.image_path}
                uploadType={claim.label_path ? 'visual_proof' : 'document'}
                size="thumbnail"
                showModal={false}
              />
            </div>
          )}
        </div>
      </div>

      {/* Actions Footer */}
      <div className="px-4 py-3 bg-gray-50 flex items-center justify-between gap-3">
        <button
          onClick={() => onViewDetails(claim)}
          className="inline-flex items-center gap-2 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-200 rounded-lg transition-colors"
        >
          <Eye className="w-4 h-4" />
          Détails
        </button>
        
        <div className="flex items-center gap-2">
          {claim.status === 'pending' && (
            <button
              onClick={() => onStartProgress(claim.id)}
              disabled={isProcessing}
              className="inline-flex items-center gap-2 px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium rounded-lg transition-colors disabled:opacity-50"
            >
              {isProcessing ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <PlayCircle className="w-4 h-4" />
              )}
              Prendre en charge
            </button>
          )}
          
          {claim.status === 'in_progress' && (
            <button
              onClick={() => onResolve(claim.id)}
              disabled={isProcessing}
              className="inline-flex items-center gap-2 px-3 py-1.5 bg-green-600 hover:bg-green-700 text-white text-sm font-medium rounded-lg transition-colors disabled:opacity-50"
            >
              {isProcessing ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <CheckCheck className="w-4 h-4" />
              )}
              Résoudre
            </button>
          )}
          
          {claim.status === 'resolved' && (
            <div className="flex items-center gap-2 text-green-600 text-sm">
              <CheckCircle2 className="w-4 h-4" />
              <span className="font-medium">Résolu</span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default function OperatorClaimsPage() {
  const { hasAccess, isLoading: authLoading } = useRequireRole('operator', 'admin');
  const { user, logout } = useAuth();
  
  const [dashboard, setDashboard] = useState<OperatorDashboard | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [processingClaim, setProcessingClaim] = useState<string | null>(null);
  const [selectedClaim, setSelectedClaim] = useState<ExtendedClaim | null>(null);
  const [filterStatus, setFilterStatus] = useState<string>('all');

  const fetchData = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await getOperatorDashboard();
      setDashboard(data);
    } catch (err: any) {
      console.error('Failed to fetch operator dashboard:', err);
      setError(err.response?.data?.detail || 'Erreur lors du chargement');
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    if (hasAccess) {
      fetchData();
    }
  }, [hasAccess, fetchData]);

  const handleStartProgress = async (claimId: string) => {
    setProcessingClaim(claimId);
    try {
      await updateClaimStatus(claimId, 'in_progress');
      toast.success('Réclamation prise en charge');
      fetchData();
      setSelectedClaim(null);
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Erreur lors de la mise à jour');
    } finally {
      setProcessingClaim(null);
    }
  };

  const handleResolve = async (claimId: string) => {
    setProcessingClaim(claimId);
    try {
      await resolveClaim(claimId, 'Problème résolu par l\'opérateur');
      toast.success('Réclamation résolue avec succès');
      setSelectedClaim(null);
      fetchData();
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Erreur lors de la résolution');
    } finally {
      setProcessingClaim(null);
    }
  };

  // Filter claims by status
  const filteredClaims = (dashboard?.claims as ExtendedClaim[] || []).filter(claim => {
    if (filterStatus === 'all') return true;
    return claim.status === filterStatus;
  });

  if (authLoading || !hasAccess) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 py-4 flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Espace Opérateur</h1>
            <p className="text-sm text-gray-500">
              Service: <span className="font-semibold text-blue-600">{user?.service || 'Non assigné'}</span>
            </p>
          </div>
          <div className="flex items-center gap-4">
            <button
              onClick={fetchData}
              disabled={isLoading}
              className="p-2 text-gray-500 hover:text-gray-700 hover:bg-gray-100 rounded-lg transition-colors"
            >
              <RefreshCw className={`w-5 h-5 ${isLoading ? 'animate-spin' : ''}`} />
            </button>
            <div className="text-right">
              <p className="text-sm font-medium text-gray-900">{user?.full_name}</p>
              <p className="text-xs text-gray-500">Opérateur</p>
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

      <main className="max-w-7xl mx-auto px-4 py-8">
        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-xl text-red-700 flex items-center gap-2">
            <AlertTriangle className="w-5 h-5" />
            {error}
          </div>
        )}

        {isLoading ? (
          <div className="flex items-center justify-center py-20">
            <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
          </div>
        ) : dashboard ? (
          <>
            {/* Filter Buttons Bar - Clear 3-button navigation */}
            <div className="mb-6 bg-white rounded-2xl shadow-sm p-4 border border-gray-100">
              <div className="flex items-center justify-between mb-3">
                <h3 className="text-sm font-medium text-gray-600">Filtrer par statut:</h3>
                {filterStatus !== 'all' && (
                  <button
                    onClick={() => setFilterStatus('all')}
                    className="text-sm text-gray-500 hover:text-gray-700 flex items-center gap-1"
                  >
                    <X className="w-4 h-4" />
                    Réinitialiser
                  </button>
                )}
              </div>
              <div className="grid grid-cols-3 gap-3">
                {/* Non résolues (Pending) */}
                <button
                  onClick={() => setFilterStatus(filterStatus === 'pending' ? 'all' : 'pending')}
                  className={`flex items-center justify-center gap-3 p-4 rounded-xl border-2 transition-all ${
                    filterStatus === 'pending' 
                      ? 'border-yellow-500 bg-yellow-50 ring-2 ring-yellow-200' 
                      : 'border-gray-200 hover:border-yellow-300 hover:bg-yellow-50/50'
                  }`}
                >
                  <Clock className={`w-6 h-6 ${filterStatus === 'pending' ? 'text-yellow-600' : 'text-yellow-500'}`} />
                  <div className="text-left">
                    <span className={`text-2xl font-bold ${filterStatus === 'pending' ? 'text-yellow-700' : 'text-yellow-600'}`}>
                      {dashboard.pending}
                    </span>
                    <p className={`text-sm font-medium ${filterStatus === 'pending' ? 'text-yellow-700' : 'text-gray-600'}`}>
                      🆕 Non résolues
                    </p>
                  </div>
                </button>

                {/* En cours (In Progress) */}
                <button
                  onClick={() => setFilterStatus(filterStatus === 'in_progress' ? 'all' : 'in_progress')}
                  className={`flex items-center justify-center gap-3 p-4 rounded-xl border-2 transition-all ${
                    filterStatus === 'in_progress' 
                      ? 'border-blue-500 bg-blue-50 ring-2 ring-blue-200' 
                      : 'border-gray-200 hover:border-blue-300 hover:bg-blue-50/50'
                  }`}
                >
                  <Loader2 className={`w-6 h-6 ${filterStatus === 'in_progress' ? 'text-blue-600' : 'text-blue-500'}`} />
                  <div className="text-left">
                    <span className={`text-2xl font-bold ${filterStatus === 'in_progress' ? 'text-blue-700' : 'text-blue-600'}`}>
                      {dashboard.in_progress}
                    </span>
                    <p className={`text-sm font-medium ${filterStatus === 'in_progress' ? 'text-blue-700' : 'text-gray-600'}`}>
                      🔄 En cours
                    </p>
                  </div>
                </button>

                {/* Résolues (Resolved) */}
                <button
                  onClick={() => setFilterStatus(filterStatus === 'resolved' ? 'all' : 'resolved')}
                  className={`flex items-center justify-center gap-3 p-4 rounded-xl border-2 transition-all ${
                    filterStatus === 'resolved' 
                      ? 'border-green-500 bg-green-50 ring-2 ring-green-200' 
                      : 'border-gray-200 hover:border-green-300 hover:bg-green-50/50'
                  }`}
                >
                  <CheckCircle2 className={`w-6 h-6 ${filterStatus === 'resolved' ? 'text-green-600' : 'text-green-500'}`} />
                  <div className="text-left">
                    <span className={`text-2xl font-bold ${filterStatus === 'resolved' ? 'text-green-700' : 'text-green-600'}`}>
                      {dashboard.resolved}
                    </span>
                    <p className={`text-sm font-medium ${filterStatus === 'resolved' ? 'text-green-700' : 'text-gray-600'}`}>
                      ✅ Résolues
                    </p>
                  </div>
                </button>
              </div>
            </div>

            {/* Stats Cards */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
              <div className="bg-white rounded-2xl shadow-sm p-6 border border-gray-100">
                <div className="flex items-center justify-between mb-2">
                  <FileText className="w-6 h-6 text-gray-400" />
                  <span className="text-3xl font-bold text-gray-900">{dashboard.total_assigned}</span>
                </div>
                <h3 className="text-sm font-medium text-gray-500">Total assignées</h3>
              </div>
              
              {/* Critical Pending - New Card */}
              {dashboard.critical_pending > 0 && (
                <div className="bg-red-50 rounded-2xl shadow-sm p-6 border-2 border-red-400">
                  <div className="flex items-center justify-between mb-2">
                    <AlertOctagon className="w-6 h-6 text-red-500" />
                    <span className="text-3xl font-bold text-red-600">{dashboard.critical_pending}</span>
                  </div>
                  <h3 className="text-sm font-medium text-red-700">🔴 Critiques à traiter</h3>
                </div>
              )}
            </div>

            {/* Filter Indicator */}
            {filterStatus !== 'all' && (
              <div className="mb-4 flex items-center gap-2">
                <span className="text-sm text-gray-600">
                  Filtré par: <strong>{STATUS_CONFIG[filterStatus as keyof typeof STATUS_CONFIG]?.label}</strong>
                </span>
                <button
                  onClick={() => setFilterStatus('all')}
                  className="text-sm text-blue-600 hover:text-blue-700"
                >
                  Afficher tout
                </button>
              </div>
            )}

            {/* Claims Sections - Organized by Status */}
            <div className="space-y-8">
              
              {/* Section 1: New/Pending Claims */}
              {(filterStatus === 'all' || filterStatus === 'pending') && (
                <div className="bg-white rounded-2xl shadow-sm border-2 border-yellow-200 overflow-hidden">
                  <div className="px-6 py-4 border-b border-yellow-100 bg-yellow-50 flex items-center gap-3">
                    <Clock className="w-6 h-6 text-yellow-600" />
                    <h3 className="text-lg font-semibold text-yellow-800">
                      🆕 Nouvelles réclamations (Non résolues)
                      <span className="ml-2 text-sm font-normal text-yellow-600">
                        ({filteredClaims.filter(c => c.status === 'pending').length} en attente)
                      </span>
                    </h3>
                  </div>
                  {filteredClaims.filter(c => c.status === 'pending').length === 0 ? (
                    <div className="p-8 text-center text-gray-400">
                      <Clock className="w-10 h-10 mx-auto mb-2 text-gray-300" />
                      <p className="text-sm">Aucune nouvelle réclamation en attente</p>
                    </div>
                  ) : (
                    <div className="p-4 grid gap-4 md:grid-cols-2">
                      {filteredClaims
                        .filter(c => c.status === 'pending')
                        .map((claim) => (
                          <ClaimCard
                            key={claim.id}
                            claim={claim}
                            onViewDetails={setSelectedClaim}
                            onStartProgress={handleStartProgress}
                            onResolve={handleResolve}
                            isProcessing={processingClaim === claim.id}
                          />
                        ))}
                    </div>
                  )}
                </div>
              )}

              {/* Section 2: In Progress Claims */}
              {(filterStatus === 'all' || filterStatus === 'in_progress') && (
                <div className="bg-white rounded-2xl shadow-sm border-2 border-blue-200 overflow-hidden">
                  <div className="px-6 py-4 border-b border-blue-100 bg-blue-50 flex items-center gap-3">
                    <Loader2 className="w-6 h-6 text-blue-600" />
                    <h3 className="text-lg font-semibold text-blue-800">
                      🔄 En cours de traitement
                      <span className="ml-2 text-sm font-normal text-blue-600">
                        ({filteredClaims.filter(c => c.status === 'in_progress').length} en cours)
                      </span>
                    </h3>
                  </div>
                  {filteredClaims.filter(c => c.status === 'in_progress').length === 0 ? (
                    <div className="p-8 text-center text-gray-400">
                      <Loader2 className="w-10 h-10 mx-auto mb-2 text-gray-300" />
                      <p className="text-sm">Aucune réclamation en cours de traitement</p>
                    </div>
                  ) : (
                    <div className="p-4 grid gap-4 md:grid-cols-2">
                      {filteredClaims
                        .filter(c => c.status === 'in_progress')
                        .map((claim) => (
                          <ClaimCard
                            key={claim.id}
                            claim={claim}
                            onViewDetails={setSelectedClaim}
                            onStartProgress={handleStartProgress}
                            onResolve={handleResolve}
                            isProcessing={processingClaim === claim.id}
                          />
                        ))}
                    </div>
                  )}
                </div>
              )}

              {/* Section 3: Resolved Claims */}
              {(filterStatus === 'all' || filterStatus === 'resolved') && (
                <div className="bg-white rounded-2xl shadow-sm border-2 border-green-200 overflow-hidden">
                  <div className="px-6 py-4 border-b border-green-100 bg-green-50 flex items-center gap-3">
                    <CheckCircle2 className="w-6 h-6 text-green-600" />
                    <h3 className="text-lg font-semibold text-green-800">
                      ✅ Réclamations résolues
                      <span className="ml-2 text-sm font-normal text-green-600">
                        ({filteredClaims.filter(c => c.status === 'resolved').length} résolues)
                      </span>
                    </h3>
                  </div>
                  {filteredClaims.filter(c => c.status === 'resolved').length === 0 ? (
                    <div className="p-8 text-center text-gray-400">
                      <CheckCircle2 className="w-10 h-10 mx-auto mb-2 text-gray-300" />
                      <p className="text-sm">Aucune réclamation résolue</p>
                    </div>
                  ) : (
                    <div className="p-4 grid gap-4 md:grid-cols-2">
                      {filteredClaims
                        .filter(c => c.status === 'resolved')
                        .map((claim) => (
                          <ClaimCard
                            key={claim.id}
                            claim={claim}
                            onViewDetails={setSelectedClaim}
                            onStartProgress={handleStartProgress}
                            onResolve={handleResolve}
                            isProcessing={processingClaim === claim.id}
                          />
                        ))}
                    </div>
                  )}
                </div>
              )}

            </div>
          </>
        ) : null}
      </main>

      {/* Claim Detail Modal */}
      {selectedClaim && (
        <ClaimDetailModal
          claim={selectedClaim}
          onClose={() => setSelectedClaim(null)}
          onResolve={handleResolve}
          onTakeCharge={handleStartProgress}
          isProcessing={processingClaim === selectedClaim.id}
          operatorId={user?.username || 'operator'}
        />
      )}
    </div>
  );
}
