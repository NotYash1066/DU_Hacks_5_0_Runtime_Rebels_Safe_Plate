import React from 'react';
import { Trash2, Package } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';

export function ItemList({ items, onDelete }) {
    if (items.length === 0) {
        return (
            <Card className="p-12 text-center border-dashed border-slate-800 bg-transparent">
                <div className="inline-flex p-4 rounded-full bg-slate-900 mb-4">
                    <Package className="w-8 h-8 text-slate-600" />
                </div>
                <h3 className="text-lg font-medium text-slate-300">No items yet</h3>
                <p className="text-slate-500 mt-2">Start adding items to your inventory to see them here.</p>
            </Card>
        );
    }

    return (
        <div className="grid grid-cols-1 gap-4">
            <AnimatePresence mode="popLayout">
                {items.map((item) => (
                    <motion.div
                        key={item.id}
                        layout
                        initial={{ opacity: 0, scale: 0.95 }}
                        animate={{ opacity: 1, scale: 1 }}
                        exit={{ opacity: 0, scale: 0.95 }}
                        transition={{ duration: 0.2 }}
                    >
                        <Card className="p-4 flex items-center justify-between group hover:border-slate-700 transition-colors">
                            <div className="flex items-center gap-4">
                                <div className="w-10 h-10 rounded-lg bg-slate-800 flex items-center justify-center text-slate-400 group-hover:text-primary-400 group-hover:bg-primary-500/10 transition-colors">
                                    <Package className="w-5 h-5" />
                                </div>
                                <div>
                                    <h4 className="font-medium text-slate-200">{item.name}</h4>
                                    {item.description && (
                                        <p className="text-sm text-slate-500">{item.description}</p>
                                    )}
                                </div>
                            </div>

                            <Button
                                variant="ghost"
                                size="sm"
                                onClick={() => onDelete(item.id)}
                                className="text-slate-500 hover:text-red-400 hover:bg-red-500/10"
                            >
                                <Trash2 className="w-4 h-4" />
                            </Button>
                        </Card>
                    </motion.div>
                ))}
            </AnimatePresence>
        </div>
    );
}
