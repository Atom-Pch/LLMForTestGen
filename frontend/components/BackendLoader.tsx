'use client';

import { useState, useEffect } from 'react';
import { Loader2 } from 'lucide-react';

interface SetupStatus {
  is_ready: boolean;
  phase: string;
  progress: number;
  detail: string;
}

export default function BackendBootloader({ children }: { children: React.ReactNode }) {
  const [status, setStatus] = useState<SetupStatus>({
    is_ready: false,
    phase: "Waiting for backend to start...",
    progress: 0,
    detail: ""
  });

  useEffect(() => {
    let timeoutId: NodeJS.Timeout;

    const checkStatus = async () => {
      try {
        const response = await fetch('http://127.0.0.1:8000/api/setup-status', {
          method: 'GET',
          signal: AbortSignal.timeout(2000), 
        });

        if (response.ok) {
          const data: SetupStatus = await response.json();
          setStatus(data);
          
          // If ready, we can stop polling.
          if (data.is_ready) return;
        }
      } catch (error) {
        // Backend hasn't started the Uvicorn server yet (usually takes 1-3 seconds)
        setStatus(prev => ({ ...prev, phase: "Starting local server...", detail: "Please wait..." }));
      }
      
      // Poll again in 500ms for smooth progress bar updates
      timeoutId = setTimeout(checkStatus, 500);
    };

    checkStatus();

    return () => clearTimeout(timeoutId);
  }, []);

  if (status.is_ready) {
    return <>{children}</>;
  }

  return (
    <div className="flex flex-col items-center justify-center min-h-screen bg-gray-50 text-gray-800 p-6">
      <div className="bg-white p-8 rounded-xl shadow-lg max-w-lg w-full text-center border border-gray-100">
        
        {/* Spinner & Title */}
        <div className="flex justify-center mb-6">
          <Loader2 className="w-12 h-12 text-blue-600 animate-spin" />
        </div>
        <h1 className="text-2xl font-bold mb-2">Starting EZ TEST</h1>
        <p className="text-gray-500 mb-8 text-sm">
          Setting up your local AI environment.
          <br />
          <b>DO NOT CLOSE THIS WINDOW.</b>
        </p>

        {/* Progress Bar Container */}
        <div className="w-full bg-gray-200 rounded-full h-3 mb-2 overflow-hidden">
          <div 
            className="bg-blue-600 h-3 rounded-full transition-all duration-300 ease-out" 
            style={{ width: `${status.progress}%` }}
          ></div>
        </div>

        {/* Status Text */}
        <div className="flex justify-between text-sm font-medium text-gray-700 mt-2">
          <span>{status.phase}</span>
          <span>{status.progress > 0 ? `${status.progress}%` : ''}</span>
        </div>
        
        {/* MB downloaded detail */}
        <div className="text-xs text-gray-400 mt-2 text-left h-4">
          {status.detail}
        </div>

        {/* Error State Handling */}
        {status.phase.includes("Error") && (
          <div className="mt-6 p-4 bg-red-50 text-red-600 rounded-md text-sm text-left border border-red-200">
            <strong>Initialization failed:</strong>
            <p className="mt-1 font-mono text-xs">{status.detail}</p>
          </div>
        )}
      </div>
    </div>
  );
}