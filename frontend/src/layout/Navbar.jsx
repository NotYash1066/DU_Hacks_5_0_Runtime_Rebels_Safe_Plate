import React from 'react';
import { Utensils, History } from 'lucide-react';

export function Navbar({ onNavigate, currentView = 'analyze' }) {
    return (
        <nav className="fixed top-0 left-0 right-0 z-50 border-b border-white/10 bg-slate-950/80 backdrop-blur-md">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                <div className="flex items-center justify-between h-16">
                    <div className="flex items-center gap-2">
                        <div className="p-2 bg-primary-500/10 rounded-lg">
                            <Utensils className="w-6 h-6 text-primary-500" />
                        </div>
                        <span className="text-xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-white to-slate-400">
                            Safe Plate
                        </span>
                    </div>

                    <div className="flex items-center gap-4">
                        <button
                            onClick={() => onNavigate && onNavigate('analyze')}
                            className={`text-sm transition-colors ${
                                currentView === 'analyze' 
                                    ? 'text-white font-medium' 
                                    : 'text-slate-400 hover:text-white'
                            }`}
                        >
                            Analyze
                        </button>
                        <button
                            onClick={() => onNavigate && onNavigate('history')}
                            className={`flex items-center gap-1 text-sm transition-colors ${
                                currentView === 'history' 
                                    ? 'text-white font-medium' 
                                    : 'text-slate-400 hover:text-white'
                            }`}
                        >
                            <History className="w-4 h-4" />
                            History
                        </button>
                        <div className="w-px h-4 bg-slate-800" />
                        <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-primary-500 to-indigo-500" />
                    </div>
                </div>
            </div>
        </nav>
    );
}
