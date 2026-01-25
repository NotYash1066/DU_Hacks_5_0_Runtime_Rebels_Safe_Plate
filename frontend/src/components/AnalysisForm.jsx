import React, { useState, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Search, Camera, Upload, X, Eye, AlertCircle, CheckCircle } from 'lucide-react';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { PreferenceManager } from './PreferenceManager';
import { clsx } from 'clsx';
import ocrService from '../services/ocrService';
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
                <h2 className="text-2xl font-bold text-slate-900 dark:text-white mb-2">Analyze Your Food</h2>
                <p className="text-slate-500 dark:text-slate-400">Choose how you want to check your ingredients</p>
            </div>

            <form onSubmit={handleSubmit} className="space-y-6">

                <AnimatePresence mode="wait">
                    {!previewUrl ? (
                        <motion.div
                            key="upload-options"
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            exit={{ opacity: 0, y: -10 }}
                            className="grid grid-cols-1 md:grid-cols-2 gap-4"
                        >
                            <label
                                htmlFor="image-upload"
                                className="flex flex-col items-center justify-center h-40 bg-slate-50 dark:bg-slate-900/50 border-2 border-dashed border-slate-200 dark:border-slate-700 rounded-2xl hover:border-primary-500 dark:hover:border-primary-500 hover:bg-slate-100 dark:hover:bg-slate-800/80 transition-all cursor-pointer group relative overflow-hidden"
                            >
                                <div className="absolute inset-0 bg-gradient-to-br from-primary-500/5 to-transparent opacity-0 group-hover:opacity-100 transition-opacity" />
                                <div className="p-4 bg-white dark:bg-slate-800 rounded-full mb-3 group-hover:scale-110 transition-transform duration-300 shadow-xl shadow-black/5 dark:shadow-black/20">
                                    <Upload className="w-6 h-6 text-primary-500 dark:text-primary-400" />
                                </div>
                                <span className="text-sm font-semibold text-slate-700 dark:text-slate-300 group-hover:text-slate-900 dark:group-hover:text-white transition-colors">Upload Photo</span>
                                <span className="text-xs text-slate-500 dark:text-slate-500 mt-1">Select from gallery</span>
                            </label>

                            <button
                                type="button"
                                onClick={() => setShowCamera(true)}
                                className="flex flex-col items-center justify-center h-40 bg-slate-50 dark:bg-slate-900/50 border-2 border-dashed border-slate-200 dark:border-slate-700 rounded-2xl hover:border-blue-500 dark:hover:border-blue-500 hover:bg-slate-100 dark:hover:bg-slate-800/80 transition-all cursor-pointer group relative overflow-hidden"
                            >
                                <div className="absolute inset-0 bg-gradient-to-br from-blue-500/5 to-transparent opacity-0 group-hover:opacity-100 transition-opacity" />
                                <div className="p-4 bg-white dark:bg-slate-800 rounded-full mb-3 group-hover:scale-110 transition-transform duration-300 shadow-xl shadow-black/5 dark:shadow-black/20">
                                    <Camera className="w-6 h-6 text-blue-500 dark:text-blue-400" />
                                </div>
                                <span className="text-sm font-semibold text-slate-700 dark:text-slate-300 group-hover:text-slate-900 dark:group-hover:text-white transition-colors">Take Photo</span>
                                <span className="text-xs text-slate-500 dark:text-slate-500 mt-1">Use camera</span>
                            </button>
                        </motion.div>
                    ) : (
                        <motion.div
                            key="preview-section"
                            initial={{ opacity: 0, scale: 0.95 }}
                            animate={{ opacity: 1, scale: 1 }}
                            layout
                        >
                            <div className="relative rounded-2xl overflow-hidden bg-slate-950 border border-slate-800 shadow-2xl">
                                <div className="aspect-video relative flex items-center justify-center bg-slate-900/50 backdrop-blur-sm">
                                    <img src={previewUrl} alt="Preview" className="max-h-64 w-auto object-contain shadow-lg" />
                                    <button
                                        type="button"
                                        onClick={clearImage}
                                        className="absolute top-3 right-3 p-2 bg-black/60 backdrop-blur-md rounded-full text-white hover:bg-black/80 transition-colors border border-white/10"
                                    >
                                        <X className="w-5 h-5" />
                                    </button>
                                </div>

                                {/* Processing State Overlay */}
                                {isProcessingOCR && (
                                    <div className="absolute inset-0 z-10 bg-slate-950/80 backdrop-blur-sm flex flex-col items-center justify-center p-8">
                                        <div className="w-full max-w-xs space-y-4 text-center">
                                            <div className="inline-block p-4 rounded-full bg-primary-500/10 mb-2 relative">
                                                <div className="absolute inset-0 animate-ping rounded-full bg-primary-500/20"></div>
                                                <Search className="w-8 h-8 text-primary-400 animate-pulse" />
                                            </div>
                                            <div>
                                                <h3 className="text-lg font-semibold text-white">Scanning Label...</h3>
                                                <p className="text-sm text-slate-400 mt-1">Extracting ingredients from image</p>
                                            </div>
                                            <div className="w-full bg-slate-800 rounded-full h-1.5 overflow-hidden">
                                                <div
                                                    className="bg-primary-500 h-full rounded-full transition-all duration-300 ease-out"
                                                    style={{ width: `${Math.max(5, ocrProgress)}%` }}
                                                />
                                            </div>
                                        </div>
                                    </div>
                                )}
                            </div>

                            {/* OCR Results */}
                            {!isProcessingOCR && (ocrResult || ocrError) && (
                                <motion.div
                                    initial={{ opacity: 0, scale: 0.95 }}
                                    animate={{ opacity: 1, scale: 1 }}
                                    className="mt-4"
                                >
                                    {ocrResult && (
                                        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg">
                                            <div className="flex items-center justify-between mb-4">
                                                <div className="flex items-center gap-2">
                                                    {ocrResult.confidence > 80 ? (
                                                        <CheckCircle className="w-5 h-5 text-green-500" />
                                                    ) : ocrResult.confidence > 60 ? (
                                                        <Eye className="w-5 h-5 text-yellow-500" />
                                                    ) : (
                                                        <AlertCircle className="w-5 h-5 text-red-500" />
                                                    )}
                                                    <span className="font-medium text-slate-200">
                                                        Ingredients Found
                                                    </span>
                                                </div>
                                                <span className={clsx(
                                                    "text-xs px-2.5 py-1 rounded-full font-medium border",
                                                    ocrResult.confidence > 80 ? "bg-green-500/10 text-green-400 border-green-500/20" :
                                                        ocrResult.confidence > 60 ? "bg-yellow-500/10 text-yellow-400 border-yellow-500/20" :
                                                            "bg-red-500/10 text-red-400 border-red-500/20"
                                                )}>
                                                    {Math.round(ocrResult.confidence)}% Confidence
                                                </span>
                                            </div>

                                            {ocrResult.ingredients.length > 0 ? (
                                                <div className="space-y-4">
                                                    <div className="bg-slate-950/50 rounded-lg p-3 border border-slate-800 max-h-32 overflow-y-auto">
                                                        <div className="flex flex-wrap gap-2">
                                                            {ocrResult.ingredients.map((ing, i) => (
                                                                <span key={i} className="text-sm bg-slate-800 text-slate-300 px-2 py-1 rounded">
                                                                    {ing}
                                                                </span>
                                                            ))}
                                                        </div>
                                                    </div>
                                                    <div className="flex gap-3">
                                                        <Button
                                                            type="button"
                                                            onClick={useOCRText}
                                                            size="sm"
                                                            className="flex-1"
                                                        >
                                                            Use These Ingredients
                                                        </Button>
                                                        <Button
                                                            type="button"
                                                            onClick={useManualInput}
                                                            size="sm"
                                                            variant="ghost"
                                                            className="flex-1"
                                                        >
                                                            Edit Text
                                                        </Button>
                                                    </div>
                                                </div>
                                            ) : (
                                                <div className="text-center py-4">
                                                    <p className="text-slate-400 mb-3 text-sm">No ingredients clearly visible.</p>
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
                                    {ocrError && (
                                        <div className="bg-red-500/10 border border-red-500/20 rounded-xl p-4 flex flex-col gap-3">
                                            <div className="flex items-center gap-3">
                                                <AlertCircle className="w-5 h-5 text-red-400 shrink-0" />
                                                <span className="text-sm text-red-300">{ocrError}</span>
                                            </div>
                                            <Button
                                                type="button"
                                                onClick={useManualInput}
                                                size="sm"
                                                variant="outline"
                                                className="w-full border-red-500/30 text-red-400 hover:bg-red-500/10 hover:text-red-300"
                                            >
                                                Enter Ingredients Manually
                                            </Button>
                                        </div>
                                    )}
                                </motion.div>
                            )}
                        </motion.div>
                    )}
                </AnimatePresence>

                {/* Hidden File Input */}
                <input
                    ref={fileInputRef}
                    type="file"
                    accept="image/*"
                    onChange={handleImageUpload}
                    className="hidden"
                    id="image-upload"
                />

                {/* Manual Input Section */}
                {(showManualInput || !previewUrl) && (
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        className="space-y-4"
                    >
                        <div className="relative py-2">
                            <div className="absolute inset-0 flex items-center">
                                <div className="w-full border-t border-slate-200 dark:border-slate-800"></div>
                            </div>
                            <div className="relative flex justify-center text-xs uppercase">
                                <span className="bg-white dark:bg-slate-900 px-2 text-slate-500">
                                    {previewUrl ? 'Edit ingredients' : 'Or type ingredients'}
                                </span>
                            </div>
                        </div>

                        <div className="space-y-2">
                            <textarea
                                placeholder="e.g. Sugar, Water, High Fructose Corn Syrup..."
                                value={text}
                                onChange={(e) => setText(e.target.value)}
                                className="w-full bg-slate-50 dark:bg-slate-950/50 border border-slate-200 dark:border-slate-800 rounded-xl px-4 py-3 text-slate-900 dark:text-slate-200 placeholder:text-slate-400 dark:placeholder:text-slate-600 focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 transition-colors min-h-[100px] resize-y"
                            />
                        </div>
                    </motion.div>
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
            )}
        </Card>
    );
}
