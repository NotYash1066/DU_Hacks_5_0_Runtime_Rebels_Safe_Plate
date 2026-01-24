import React, { useState, useRef } from 'react';
import { Search, Camera, Upload, X } from 'lucide-react';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';
import { Input } from '../ui/Input';
import { clsx } from 'clsx';

export function AnalysisForm({ onSubmit, isLoading }) {
    const [text, setText] = useState('');
    const [restrictions, setRestrictions] = useState('');
    const [image, setImage] = useState(null);
    const [previewUrl, setPreviewUrl] = useState(null);
    const fileInputRef = useRef(null);

    const handleImageUpload = (e) => {
        const file = e.target.files[0];
        if (file) {
            const reader = new FileReader();
            reader.onloadend = () => {
                setImage(reader.result.split(',')[1]); // Store base64 without prefix
                setPreviewUrl(reader.result);
            };
            reader.readAsDataURL(file);
        }
    };

    const clearImage = () => {
        setImage(null);
        setPreviewUrl(null);
        if (fileInputRef.current) fileInputRef.current.value = '';
    };

    const handleSubmit = (e) => {
        e.preventDefault();
        if (!text && !image) return;

        onSubmit({
            text: text || null,
            image_base64: image || null,
            user_restrictions: restrictions ? restrictions.split(',').map(r => r.trim()).filter(Boolean) : []
        });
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
                    ) : (
                        <label
                            htmlFor="image-upload"
                            className="flex flex-col items-center justify-center h-32 border-2 border-dashed border-slate-700 rounded-xl hover:border-primary-500 hover:bg-slate-800/50 transition-colors cursor-pointer group"
                        >
                            <div className="p-3 bg-slate-800 rounded-full mb-2 group-hover:bg-primary-500/20 group-hover:text-primary-400 transition-colors">
                                <Camera className="w-6 h-6 text-slate-400 group-hover:text-primary-400" />
                            </div>
                            <span className="text-sm font-medium text-slate-400">Click to upload photo or label</span>
                        </label>
                    )}
                </div>

                <div className="relative">
                    <div className="absolute inset-0 flex items-center">
                        <div className="w-full border-t border-slate-800"></div>
                    </div>
                    <div className="relative flex justify-center text-xs uppercase">
                        <span className="bg-slate-900 px-2 text-slate-500">Or type ingredients</span>
                    </div>
                </div>

                <div className="space-y-2">
                    <textarea
                        placeholder="e.g. Sugar, Water, High Fructose Corn Syrup..."
                        value={text}
                        onChange={(e) => setText(e.target.value)}
                        className="w-full bg-slate-950/50 border border-slate-800 rounded-xl px-4 py-3 text-slate-200 placeholder:text-slate-600 focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 transition-colors min-h-[100px] resize-y"
                    />
                </div>

                <div className="space-y-2">
                    <label className="text-sm font-medium text-slate-400">Dietary Restrictions (comma separated)</label>
                    <Input
                        type="text"
                        placeholder="e.g. Vegan, Gluten-Free, Peanut Allergy"
                        value={restrictions}
                        onChange={(e) => setRestrictions(e.target.value)}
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
        </Card>
    );
}
