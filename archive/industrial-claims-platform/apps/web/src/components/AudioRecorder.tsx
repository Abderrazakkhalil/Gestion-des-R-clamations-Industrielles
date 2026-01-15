'use client';

import React, { useState, useRef, useCallback } from 'react';
import { Mic, Square, Loader2 } from 'lucide-react';
import { transcribeAudio } from '@/lib/api-client';
import { toast } from 'sonner';

interface AudioRecorderProps {
  onTranscription: (text: string) => void;
  disabled?: boolean;
}

type RecordingState = 'idle' | 'recording' | 'processing';

export default function AudioRecorder({ onTranscription, disabled = false }: AudioRecorderProps) {
  const [recordingState, setRecordingState] = useState<RecordingState>('idle');
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);

  const startRecording = useCallback(async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ 
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          sampleRate: 16000,
        }
      });
      
      // Determine best supported format
      const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
        ? 'audio/webm;codecs=opus'
        : MediaRecorder.isTypeSupported('audio/webm')
          ? 'audio/webm'
          : 'audio/mp4';
      
      const mediaRecorder = new MediaRecorder(stream, { mimeType });
      mediaRecorderRef.current = mediaRecorder;
      chunksRef.current = [];
      
      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };
      
      mediaRecorder.onstop = async () => {
        // Stop all tracks
        stream.getTracks().forEach(track => track.stop());
        
        if (chunksRef.current.length === 0) {
          toast.error('Aucun audio enregistré');
          setRecordingState('idle');
          return;
        }
        
        const audioBlob = new Blob(chunksRef.current, { type: mimeType });
        
        // Send to ASR
        setRecordingState('processing');
        
        try {
          const result = await transcribeAudio(audioBlob);
          
          if (!result.text || result.text.trim().length === 0) {
            toast.warning('Aucun discours détecté. Assurez-vous de parler clairement dans le microphone.');
            setRecordingState('idle');
            return;
          }
          
          onTranscription(result.text.trim());
          toast.success('Transcription réussie !');
        } catch (error: unknown) {
          const apiError = error as { detail?: string; status?: number; message?: string };
          const errorMsg = apiError.detail || apiError.message || String(error);
          console.error('Transcription error:', errorMsg);
          
          if (apiError.status === 503) {
            toast.error('Service ASR non disponible. Installez faster-whisper.');
          } else if (errorMsg.includes('timeout')) {
            toast.error('Transcription trop longue. Vérifiez votre connexion et réessayez.');
          } else {
            toast.error('Erreur de transcription. Vérifiez que le serveur API est actif.');
          }
        } finally {
          setRecordingState('idle');
        }
      };
      
      mediaRecorder.start(100); // Collect data every 100ms
      setRecordingState('recording');
      toast.info('Enregistrement en cours... Parlez maintenant.');
      
    } catch (error) {
      console.error('Microphone access error:', error);
      toast.error('Impossible d\'accéder au microphone. Vérifiez les permissions.');
      setRecordingState('idle');
    }
  }, [onTranscription]);

  const stopRecording = useCallback(() => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop();
    }
  }, []);

  const handleClick = () => {
    if (recordingState === 'idle') {
      startRecording();
    } else if (recordingState === 'recording') {
      stopRecording();
    }
  };

  const getButtonStyles = () => {
    if (disabled) {
      return 'text-gray-300 cursor-not-allowed';
    }
    if (recordingState === 'recording') {
      return 'text-red-500 bg-red-50 animate-pulse';
    }
    if (recordingState === 'processing') {
      return 'text-blue-500 bg-blue-50 cursor-wait';
    }
    return 'text-gray-400 hover:text-blue-500 hover:bg-blue-50';
  };

  return (
    <button
      type="button"
      onClick={handleClick}
      disabled={disabled || recordingState === 'processing'}
      className={`p-2 rounded-lg transition-all ${getButtonStyles()}`}
      title={
        recordingState === 'idle' 
          ? 'Cliquez pour dicter' 
          : recordingState === 'recording'
            ? 'Cliquez pour arrêter'
            : 'Transcription en cours...'
      }
    >
      {recordingState === 'idle' && <Mic className="w-5 h-5" />}
      {recordingState === 'recording' && <Square className="w-5 h-5" />}
      {recordingState === 'processing' && <Loader2 className="w-5 h-5 animate-spin" />}
    </button>
  );
}
