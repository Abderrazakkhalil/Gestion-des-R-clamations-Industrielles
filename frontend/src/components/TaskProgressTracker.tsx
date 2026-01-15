'use client';

import React, { useState, useCallback, useEffect } from 'react';
import {
  CheckCircle2,
  Circle,
  Loader2,
  Clock,
  AlertTriangle,
  ArrowRight,
  CheckCheck,
  Lock,
  MessageSquare,
  Timer,
  Target,
  ChevronDown,
  ChevronUp,
  RotateCcw
} from 'lucide-react';
import { toast } from 'sonner';
import {
  TaskProgressItem,
  TaskProgressSummary,
  getClaimTasks,
  updateTaskStatus
} from '@/lib/auth-api';

interface TaskProgressTrackerProps {
  claimId: string;
  onProgressUpdate?: (progress: TaskProgressSummary) => void;
  readonly?: boolean;
}

const STATUS_ICONS = {
  pending: Circle,
  in_progress: Loader2,
  completed: CheckCircle2,
  blocked: AlertTriangle
};

const STATUS_COLORS = {
  pending: 'text-gray-400 bg-gray-100 border-gray-300',
  in_progress: 'text-blue-600 bg-blue-100 border-blue-400',
  completed: 'text-green-600 bg-green-100 border-green-400',
  blocked: 'text-red-600 bg-red-100 border-red-400'
};

const STATUS_LABELS = {
  pending: 'En attente',
  in_progress: 'En cours',
  completed: 'Terminé',
  blocked: 'Bloqué'
};

export function TaskProgressTracker({ claimId, onProgressUpdate, readonly = false }: TaskProgressTrackerProps) {
  const [tasks, setTasks] = useState<TaskProgressItem[]>([]);
  const [progress, setProgress] = useState<TaskProgressSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [updating, setUpdating] = useState<number | null>(null);
  const [expandedTask, setExpandedTask] = useState<number | null>(null);
  const [noteInput, setNoteInput] = useState<string>('');

  // Fetch tasks
  const fetchTasks = useCallback(async () => {
    try {
      setLoading(true);
      const data = await getClaimTasks(claimId);
      setTasks(data.tasks);
      setProgress(data.progress);
      if (onProgressUpdate) {
        onProgressUpdate(data.progress);
      }
    } catch (error) {
      console.error('Error fetching tasks:', error);
      toast.error('Erreur lors du chargement des tâches');
    } finally {
      setLoading(false);
    }
  }, [claimId, onProgressUpdate]);

  useEffect(() => {
    fetchTasks();
  }, [fetchTasks]);

  // Check if a task can be started (dependencies met)
  const canStartTask = (task: TaskProgressItem): boolean => {
    if (task.status !== 'pending') return false;
    if (task.dependencies.length === 0) return true;
    return task.dependencies.every(depStep => {
      const depTask = tasks.find(t => t.step_number === depStep);
      return depTask?.status === 'completed';
    });
  };

  // Update task status
  const handleStatusChange = async (
    stepNumber: number,
    newStatus: 'pending' | 'in_progress' | 'completed' | 'blocked',
    notes?: string
  ) => {
    try {
      setUpdating(stepNumber);
      const response = await updateTaskStatus(claimId, stepNumber, newStatus, notes);
      
      if (response.success) {
        toast.success(response.message);
        setProgress(response.progress);
        if (onProgressUpdate) {
          onProgressUpdate(response.progress);
        }
        // Refresh tasks to get updated state
        await fetchTasks();
        setExpandedTask(null);
        setNoteInput('');
      }
    } catch (error) {
      console.error('Error updating task:', error);
      toast.error('Erreur lors de la mise à jour de la tâche');
    } finally {
      setUpdating(null);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-8">
        <Loader2 className="w-6 h-6 animate-spin text-blue-500" />
        <span className="ml-2 text-gray-500">Chargement des tâches...</span>
      </div>
    );
  }

  if (!tasks.length) {
    return (
      <div className="text-center py-6 text-gray-500">
        <Target className="w-8 h-8 mx-auto mb-2 opacity-50" />
        <p>Aucune tâche définie pour cette réclamation</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Progress Summary */}
      {progress && (
        <div className="bg-gradient-to-r from-blue-50 to-indigo-50 rounded-xl p-4 border border-blue-200">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <CheckCheck className="w-5 h-5 text-blue-600" />
              <span className="font-semibold text-blue-800">Progression</span>
            </div>
            <span className="text-2xl font-bold text-blue-700">{progress.progress_percentage}%</span>
          </div>
          
          {/* Progress Bar */}
          <div className="h-3 bg-white rounded-full overflow-hidden shadow-inner">
            <div
              className="h-full bg-gradient-to-r from-blue-500 to-green-500 transition-all duration-500 ease-out"
              style={{ width: `${progress.progress_percentage}%` }}
            />
          </div>
          
          {/* Stats */}
          <div className="flex items-center justify-between mt-3 text-sm">
            <div className="flex items-center gap-4">
              <span className="flex items-center gap-1 text-green-600">
                <CheckCircle2 className="w-4 h-4" />
                {progress.completed_tasks} terminées
              </span>
              <span className="flex items-center gap-1 text-blue-600">
                <Loader2 className="w-4 h-4" />
                {progress.in_progress_tasks} en cours
              </span>
              <span className="flex items-center gap-1 text-gray-500">
                <Circle className="w-4 h-4" />
                {progress.pending_tasks} en attente
              </span>
              {progress.blocked_tasks > 0 && (
                <span className="flex items-center gap-1 text-red-600">
                  <AlertTriangle className="w-4 h-4" />
                  {progress.blocked_tasks} bloquées
                </span>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Task List */}
      <div className="space-y-2">
        {tasks.map((task, index) => {
          const StatusIcon = STATUS_ICONS[task.status];
          const canStart = canStartTask(task);
          const isExpanded = expandedTask === task.step_number;
          const isUpdating = updating === task.step_number;

          return (
            <div
              key={task.step_number}
              className={`border rounded-lg overflow-hidden transition-all duration-200 ${
                task.status === 'completed'
                  ? 'bg-green-50 border-green-200'
                  : task.status === 'in_progress'
                  ? 'bg-blue-50 border-blue-200'
                  : task.status === 'blocked'
                  ? 'bg-red-50 border-red-200'
                  : 'bg-white border-gray-200'
              }`}
            >
              {/* Task Header */}
              <div className="p-4">
                <div className="flex items-start gap-3">
                  {/* Step Number & Status */}
                  <div className="flex flex-col items-center">
                    <div
                      className={`w-10 h-10 rounded-full flex items-center justify-center border-2 ${STATUS_COLORS[task.status]}`}
                    >
                      {isUpdating ? (
                        <Loader2 className="w-5 h-5 animate-spin" />
                      ) : (
                        <StatusIcon className={`w-5 h-5 ${task.status === 'in_progress' ? 'animate-spin' : ''}`} />
                      )}
                    </div>
                    {/* Connection line */}
                    {index < tasks.length - 1 && (
                      <div className="w-0.5 h-6 bg-gray-200 mt-1" />
                    )}
                  </div>

                  {/* Task Content */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <div className="flex items-center gap-2 mb-1">
                          <span className="text-xs font-medium text-gray-500">
                            Étape {task.step_number}
                          </span>
                          <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${STATUS_COLORS[task.status]}`}>
                            {STATUS_LABELS[task.status]}
                          </span>
                        </div>
                        <p className={`text-sm font-medium ${task.status === 'completed' ? 'line-through text-gray-500' : 'text-gray-800'}`}>
                          {task.task}
                        </p>
                      </div>

                      {/* Time estimate */}
                      <div className="flex items-center gap-1 text-xs text-gray-500 whitespace-nowrap">
                        <Timer className="w-3 h-3" />
                        {task.deadline_minutes} min
                      </div>
                    </div>

                    {/* Dependencies warning */}
                    {task.dependencies.length > 0 && task.status === 'pending' && !canStart && (
                      <div className="mt-2 flex items-center gap-1 text-xs text-amber-600">
                        <Lock className="w-3 h-3" />
                        Requiert: étape(s) {task.dependencies.join(', ')}
                      </div>
                    )}

                    {/* Verification criteria */}
                    {task.verification && (
                      <div className="mt-2 p-2 bg-white/50 rounded text-xs text-gray-600">
                        <span className="font-medium">✓ Vérification:</span> {task.verification}
                      </div>
                    )}

                    {/* Completion info */}
                    {task.completed_at && (
                      <div className="mt-2 text-xs text-green-600">
                        ✓ Terminé le {new Date(task.completed_at).toLocaleString('fr-FR')}
                        {task.completed_by_name && ` par ${task.completed_by_name}`}
                      </div>
                    )}

                    {/* Notes */}
                    {task.notes && (
                      <div className="mt-2 p-2 bg-gray-100 rounded text-xs text-gray-700">
                        <MessageSquare className="w-3 h-3 inline mr-1" />
                        {task.notes}
                      </div>
                    )}

                    {/* Action Buttons */}
                    {!readonly && task.status !== 'completed' && (
                      <div className="mt-3 flex items-center gap-2">
                        {task.status === 'pending' && canStart && (
                          <button
                            onClick={() => handleStatusChange(task.step_number, 'in_progress')}
                            disabled={isUpdating}
                            className="inline-flex items-center gap-1 px-3 py-1.5 bg-blue-600 text-white text-xs font-medium rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50"
                          >
                            <ArrowRight className="w-3 h-3" />
                            Démarrer
                          </button>
                        )}
                        
                        {task.status === 'in_progress' && (
                          <>
                            <button
                              onClick={() => handleStatusChange(task.step_number, 'completed')}
                              disabled={isUpdating}
                              className="inline-flex items-center gap-1 px-3 py-1.5 bg-green-600 text-white text-xs font-medium rounded-lg hover:bg-green-700 transition-colors disabled:opacity-50"
                            >
                              <CheckCircle2 className="w-3 h-3" />
                              Terminé
                            </button>
                            <button
                              onClick={() => setExpandedTask(isExpanded ? null : task.step_number)}
                              className="inline-flex items-center gap-1 px-3 py-1.5 bg-red-100 text-red-700 text-xs font-medium rounded-lg hover:bg-red-200 transition-colors"
                            >
                              <AlertTriangle className="w-3 h-3" />
                              Bloqué
                              {isExpanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
                            </button>
                          </>
                        )}

                        {task.status === 'blocked' && (
                          <button
                            onClick={() => handleStatusChange(task.step_number, 'in_progress')}
                            disabled={isUpdating}
                            className="inline-flex items-center gap-1 px-3 py-1.5 bg-blue-600 text-white text-xs font-medium rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50"
                          >
                            <RotateCcw className="w-3 h-3" />
                            Reprendre
                          </button>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              </div>

              {/* Expanded Section for Blocking */}
              {isExpanded && task.status === 'in_progress' && (
                <div className="px-4 pb-4 border-t border-gray-100">
                  <div className="pt-3 space-y-3">
                    <label className="block text-xs font-medium text-gray-600">
                      Raison du blocage:
                    </label>
                    <textarea
                      value={noteInput}
                      onChange={(e) => setNoteInput(e.target.value)}
                      placeholder="Décrivez pourquoi cette tâche est bloquée..."
                      className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 focus:border-red-500"
                      rows={2}
                    />
                    <div className="flex justify-end gap-2">
                      <button
                        onClick={() => {
                          setExpandedTask(null);
                          setNoteInput('');
                        }}
                        className="px-3 py-1.5 text-xs text-gray-600 hover:bg-gray-100 rounded-lg"
                      >
                        Annuler
                      </button>
                      <button
                        onClick={() => handleStatusChange(task.step_number, 'blocked', noteInput)}
                        disabled={!noteInput.trim()}
                        className="px-3 py-1.5 text-xs bg-red-600 text-white rounded-lg hover:bg-red-700 disabled:opacity-50"
                      >
                        Marquer comme bloqué
                      </button>
                    </div>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default TaskProgressTracker;
