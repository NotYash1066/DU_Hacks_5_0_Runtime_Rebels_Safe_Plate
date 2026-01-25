import React, { useState, useRef } from 'react';
import { Search, Camera, Upload, X, Eye, AlertCircle, CheckCircle } from 'lucide-react';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { Input } from '../ui/Input';
import { clsx } from 'clsx';
import ocrService from '../services/ocrService';
import { PreferenceManager } from './PreferenceManager';

import { CameraCapture } from './CameraCapture';

export function AnalysisForm({ onSubmit, isLoading }) {
    const [text, setText] = useState('');
    const [userPreferences, setUserPreferences] = useState({ allergies: [], dietary_restrictions: [] });
    const [image, setImage] = useState(null);
    const [previewUrl, setPreviewUrl] = useState(null);
    const [ocrResult, setOcrResult] = useState(null);
    const [ocrProgress, setOcrProgress] = useState(0);
    const [isProcessingOCR, setIsProcessingOCR] = useState(false);
    const [ocrError, setOcrError] = useState(null);
    const [showManualInput, setShowManualInput] = useState(false);
    const [showCamera, setShowCamera] = useState(false);
    const fileInputRef = useRef(null);

    const handleImageUpload = async (e) => {
        const file = e.target.files[0];
        if (file) {
            const reader = new FileReader();
            reader.onloadend = async () => {
                setImage(reader.result.split(',')[1]); // Store base64 without prefix
                setPreviewUrl(reader.result);

                // Start OCR processing
                await processOCR(file);
            };
            reader.readAsDataURL(file);
        }
    };

    const handleCameraCapture = (base64Data, imageSrc) => {
        setImage(base64Data);
        setPreviewUrl(imageSrc);
        setShowCamera(false);

        // Convert base64 to file-like object for OCR processing
        fetch(imageSrc)
            .then(res => res.blob())
            .then(blob => {
                const file = new File([blob], "camera-capture.jpg", { type: "image/jpeg" });
                processOCR(file);
            });
    };

    const processOCR = async (imageFile) => {
        setIsProcessingOCR(true);
        setOcrError(null);
        setOcrResult(null);
        setOcrProgress(0);

        try {
            const result = await ocrService.extractText(imageFile, setOcrProgress);
            const ingredients = ocrService.parseIngredients(result.text);

            const ocrData = {
                ...result,
                ingredients,
                rawText: result.text
            };

            setOcrResult(ocrData);

            // Auto-populate text field if OCR confidence is reasonable
            if (result.confidence > 60 && ingredients.length > 0) {
                setText(ingredients.join(', '));
            } else {
                // Low confidence - suggest manual input
                setShowManualInput(true);
            }
        } catch (error) {
            console.error('OCR processing failed:', error);
            setOcrError(error.message);
            setShowManualInput(true);
        } finally {
            setIsProcessingOCR(false);
            setOcrProgress(0);
        }
    };

    const clearImage = () => {
        setImage(null);
        setPreviewUrl(null);
        setOcrResult(null);
        setOcrError(null);
        setShowManualInput(false);
        if (fileInputRef.current) fileInputRef.current.value = '';
    };

    const useOCRText = () => {
        if (ocrResult && ocrResult.ingredients) {
            setText(ocrResult.ingredients.join(', '));
            setShowManualInput(false);
        }
    };

    const useManualInput = () => {
        setShowManualInput(true);
    };

    const handleSubmit = (e) => {
        e.preventDefault();
        if (!text && !image) return;

        const submissionData = {
            text: text || null,
            image_base64: image || null,
            // Backend expects user_preferences object with allergies/restrictions lists
            user_preferences: userPreferences
        };

        // Add OCR metadata if available
        if (ocrResult) {
            submissionData.ocr_confidence = ocrResult.confidence;
            submissionData.ocr_source = ocrResult.source;
        }

        onSubmit(submissionData);
    };

    return (
        <Card className="p-6 max-w-2xl mx-auto">
            <div className="text-center mb-8">
                <h2 className="text-2xl font-bold text-white mb-2">Analyze Your Food</h2>
                <p className="text-slate-400">Enter ingredients manually or upload a label photo</p>
            </div>

            <form onSubmit={handleSubmit} className="space-y-6">
                {/* Input Methods Tabs/Toggle could go here, but we'll stack them for now */}

                {/* Image Upload Area */}
                <div className="relative group">
                    <input
                        ref={fileInputRef}
                        type="file"
                        accept="image/*"
                        onChange={handleImageUpload}
                        className="hidden"
                        id="image-upload"
                    />

                    {previewUrl ? (
                        <div className="space-y-4">
                            <div className="relative rounded-xl overflow-hidden bg-slate-900 border border-slate-700 h-48 flex items-center justify-center">
                                <img src={previewUrl} alt="Preview" className="h-full object-contain" />
                                <button
                                    type="button"
                                    onClick={clearImage}
                                    className="absolute top-2 right-2 p-1 bg-slate-900/80 rounded-full text-slate-400 hover:text-white"
                                >
                                    <X className="w-5 h-5" />
                                </button>
                            </div>

                            {/* OCR Processing Status */}
                            {isProcessingOCR && (
                                <div className="bg-slate-800 rounded-lg p-4">
                                    <div className="flex items-center justify-between mb-2">
                                        <span className="text-sm font-medium text-slate-300">Processing image...</span>
                                        <span className="text-sm text-slate-400">{ocrProgress}%</span>
                                    </div>
                                    <div className="w-full bg-slate-700 rounded-full h-2">
                                        <div
                                            className="bg-primary-500 h-2 rounded-full transition-all duration-300"
                                            style={{ width: `${ocrProgress}%` }}
                                        ></div>
                                    </div>
                                </div>
                            )}

                            {/* OCR Results */}
                            {ocrResult && !isProcessingOCR && (
                                <div className="bg-slate-800 rounded-lg p-4">
                                    <div className="flex items-center justify-between mb-3">
                                        <div className="flex items-center space-x-2">
                                            {ocrResult.confidence > 80 ? (
                                                <CheckCircle className="w-5 h-5 text-green-500" />
                                            ) : ocrResult.confidence > 60 ? (
                                                <Eye className="w-5 h-5 text-yellow-500" />
                                            ) : (
                                                <AlertCircle className="w-5 h-5 text-red-500" />
                                            )}
                                            <span className="text-sm font-medium text-slate-300">
                                                Text Recognition
                                            </span>
                                        </div>
                                        <span className={clsx(
                                            "text-xs px-2 py-1 rounded-full",
                                            ocrResult.confidence > 80 ? "bg-green-500/20 text-green-400" :
                                                ocrResult.confidence > 60 ? "bg-yellow-500/20 text-yellow-400" :
                                                    "bg-red-500/20 text-red-400"
                                        )}>
                                            {Math.round(ocrResult.confidence)}% confidence
                                        </span>
                                    </div>

                                    {ocrResult.ingredients.length > 0 ? (
                                        <div className="space-y-3">
                                            <div className="text-sm text-slate-400">
                                                Found {ocrResult.ingredients.length} ingredients:
                                            </div>
                                            <div className="text-sm text-slate-300 bg-slate-900 rounded p-2 max-h-20 overflow-y-auto">
                                                {ocrResult.ingredients.join(', ')}
                                            </div>
                                            <div className="flex space-x-2">
                                                <Button
                                                    type="button"
                                                    onClick={useOCRText}
                                                    size="sm"
                                                    variant="outline"
                                                    className="flex-1"
                                                >
                                                    Use This Text
                                                </Button>
                                                <Button
                                                    type="button"
                                                    onClick={useManualInput}
                                                    size="sm"
                                                    variant="ghost"
                                                    className="flex-1"
                                                >
                                                    Edit Manually
                                                </Button>
                                            </div>
                                        </div>
                                    ) : (
                                        <div className="space-y-3">
                                            <div className="text-sm text-slate-400">
                                                No ingredients detected. Please enter them manually.
                                            </div>
                                            <Button
                                                type="button"
                                                onClick={useManualInput}
                                                size="sm"
                                                variant="outline"
                                                className="w-full"
                                            >
                                                Enter Manually
                                            </Button>
                                        </div>
                                    )}
                                </div>
                            )}

                            {/* OCR Error */}
                            {ocrError && !isProcessingOCR && (
                                <div className="bg-red-500/10 border border-red-500/20 rounded-lg p-4">
                                    <div className="flex items-center space-x-2 mb-2">
                                        <AlertCircle className="w-5 h-5 text-red-400" />
                                        <span className="text-sm font-medium text-red-400">OCR Failed</span>
                                    </div>
                                    <p className="text-sm text-red-300 mb-3">{ocrError}</p>
                                    <Button
                                        type="button"
                                        onClick={useManualInput}
                                        size="sm"
                                        variant="outline"
                                        className="w-full"
                                    >
                                        Enter Ingredients Manually
                                    </Button>
                                </div>
                            )}
                        </div>
                    ) : (
                        <>
                            <label
                                htmlFor="image-upload"
                                className="flex flex-col items-center justify-center h-32 border-2 border-dashed border-slate-700 rounded-xl hover:border-primary-500 hover:bg-slate-800/50 transition-colors cursor-pointer group"
                            >
                                <div className="p-3 bg-slate-800 rounded-full mb-2 group-hover:bg-primary-500/20 group-hover:text-primary-400 transition-colors">
                                    <Upload className="w-6 h-6 text-slate-400 group-hover:text-primary-400" />
                                </div>
                                <span className="text-sm font-medium text-slate-400">Click to upload photo</span>
                            </label>

                            <div className="relative flex py-2 items-center">
                                <div className="flex-grow border-t border-slate-800"></div>
                                <span className="flex-shrink-0 mx-4 text-slate-500 text-xs uppercase">Or</span>
                                <div className="flex-grow border-t border-slate-800"></div>
                            </div>

                            <Button
                                type="button"
                                variant="outline"
                                onClick={() => setShowCamera(true)}
                                className="w-full flex items-center justify-center gap-2"
                            >
                                <Camera className="w-5 h-5" />
                                <span>Open Camera</span>
                            </Button>
                        </>
                    )}
                </div>
                {/* The closing div for the form is below, this was an orphaned div */}
                {/* The closing div for the Card is below, this was an orphaned div */}

                {/* Manual Input Section */}
                {(showManualInput || !previewUrl) && (
                    <>
                        <div className="relative">
                            <div className="absolute inset-0 flex items-center">
                                <div className="w-full border-t border-slate-800"></div>
                            </div>
                            <div className="relative flex justify-center text-xs uppercase">
                                <span className="bg-slate-900 px-2 text-slate-500">
                                    {previewUrl ? 'Edit ingredients' : 'Or type ingredients'}
                                </span>
                            </div>
                        </div>

                        <div className="space-y-2">
                            <textarea
                                placeholder="e.g. Sugar, Water, High Fructose Corn Syrup..."
                                value={text}
                                onChange={(e) => setText(e.target.value)}
                                className="w-full bg-slate-950/50 border border-slate-800 rounded-xl px-4 py-3 text-slate-200 placeholder:text-slate-600 focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 transition-colors min-h-[100px] resize-y"
                            />
                            {previewUrl && ocrResult && (
                                <div className="text-xs text-slate-500">
                                    Tip: You can edit the OCR results above or start fresh here
                                </div>
                            )}
                        </div>
                    </>
                )}

                <div className="space-y-4">
                    <PreferenceManager
                        onPreferencesChange={setUserPreferences}
                        className="mb-4"
                    />
                </div>

                <Button
                    type="submit"
                    isLoading={isLoading}
                    className="w-full py-4 text-lg"
                    disabled={!text && !image}
                >
                    <Search className="w-5 h-5 mr-2" />
                    Analyze Ingredients
                </Button>
            </form>


            {showCamera && (
                <CameraCapture
                    onCapture={handleCameraCapture}
                    onClose={() => setShowCamera(false)}
                />
            )
            }
        </Card >
    );
}
