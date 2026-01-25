import React from 'react';
import { ThemeToggle } from '../components/ThemeToggle';
import { Utensils, History } from 'lucide-react';

export function Navbar({ onNavigate, currentView = 'analyze' }) {
    return (
        <nav className="fixed top-0 left-0 right-0 z-50 border-b border-slate-200 dark:border-white/10 bg-white/80 dark:bg-slate-950/80 backdrop-blur-md transition-colors duration-300">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                <div className="flex items-center justify-between h-16">
                    <div className="flex items-center gap-2">
                        <div className="p-2 bg-primary-500/10 rounded-lg">
                            <Utensils className="w-6 h-6 text-primary-600 dark:text-primary-500" />
                        </div>
                        <span className="text-xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-slate-900 to-slate-600 dark:from-white dark:to-slate-400">
                            Safe Plate
                        </span>
                    </div>

                    <div className="flex items-center gap-4">
                        <button
                            onClick={() => onNavigate && onNavigate('analyze')}
                            className={`text-sm transition-colors ${currentView === 'analyze'
                                ? 'text-slate-900 dark:text-white font-medium'
                                : 'text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
                                }`}
                        >
                            Analyze
                        </button>
                        <button
                            onClick={() => onNavigate && onNavigate('history')}
                            className={`flex items-center gap-1 text-sm transition-colors ${currentView === 'history'
                                ? 'text-slate-900 dark:text-white font-medium'
                                : 'text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
                                }`}
                        >
                            <History className="w-4 h-4" />
                            History
                        </button>
                        <div className="w-px h-4 bg-slate-200 dark:bg-slate-800" />
                        <ThemeToggle />
                    </div>
                </div>
            </div>
        </nav>
    );
}
