import React, { useRef, useCallback, useState } from 'react';
import Webcam from 'react-webcam';
import { Camera, X, RefreshCw } from 'lucide-react';
import { Button } from '../ui/Button';
import { Card } from '../ui/Card';

const videoConstraints = {
    width: 720,
    height: 720,
    facingMode: "environment"
};

export function CameraCapture({ onCapture, onClose }) {
    const webcamRef = useRef(null);
    const [error, setError] = useState(null);

    const capture = useCallback(() => {
        const imageSrc = webcamRef.current.getScreenshot();
        if (imageSrc) {
            // Remove data:image/jpeg;base64, prefix
            const base64Data = imageSrc.split(',')[1];
            onCapture(base64Data, imageSrc);
        }
    }, [webcamRef, onCapture]);

    const handleUserMediaError = useCallback((err) => {
        console.error("Camera error:", err);
        setError("Could not access camera. Please check permissions.");
    }, []);

    return (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/90 backdrop-blur-sm p-4">
            <Card className="w-full max-w-lg relative bg-slate-900 border-slate-800 p-0 overflow-hidden">
                <div className="absolute top-4 right-4 z-10">
                    <button
                        onClick={onClose}
                        className="p-2 bg-black/50 rounded-full text-white hover:bg-black/70 transition-colors"
                    >
                        <X className="w-6 h-6" />
                    </button>
                </div>

                <div className="relative aspect-square bg-black flex items-center justify-center">
                    {error ? (
                        <div className="text-center p-6">
                            <div className="p-4 bg-red-500/10 rounded-full inline-flex mb-4">
                                <Camera className="w-8 h-8 text-red-500" />
                            </div>
                            <p className="text-red-400">{error}</p>
                            <Button
                                variant="outline"
                                className="mt-4"
                                onClick={onClose}
                            >
                                Close
                            </Button>
                        </div>
                    ) : (
                        <Webcam
                            audio={false}
                            ref={webcamRef}
                            screenshotFormat="image/jpeg"
                            videoConstraints={videoConstraints}
                            onUserMediaError={handleUserMediaError}
                            className="w-full h-full object-cover"
                        />
                    )}
                </div>

                <div className="p-6 bg-slate-900 border-t border-slate-800 flex justify-center">
                    <Button
                        onClick={capture}
                        className="rounded-full w-16 h-16 p-0 border-4 border-slate-700 bg-white hover:bg-slate-200 hover:border-slate-600 shadow-xl transition-all active:scale-95"
                        disabled={!!error}
                    >
                        <span className="sr-only">Take Photo</span>
                    </Button>
                </div>
            </Card>
        </div>
    );
}
