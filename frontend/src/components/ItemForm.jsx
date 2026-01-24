import React from 'react';
import { Plus } from 'lucide-react';
import { Card } from '../ui/Card';
import { Input } from '../ui/Input';
import { Button } from '../ui/Button';

export function ItemForm({ onSubmit, newItemName, setNewItemName, newItemDescription, setNewItemDescription, isLoading }) {
    return (
        <Card className="p-6">
            <div className="flex items-center gap-2 mb-6">
                <div className="p-2 bg-primary-500/10 rounded-lg">
                    <Plus className="w-5 h-5 text-primary-500" />
                </div>
                <h2 className="text-lg font-semibold text-white">Add New Item</h2>
            </div>

            <form onSubmit={onSubmit} className="space-y-4">
                <div className="space-y-2">
                    <label className="text-sm font-medium text-slate-400">Item Name</label>
                    <Input
                        type="text"
                        placeholder="e.g., Organic Avocados"
                        value={newItemName}
                        onChange={(e) => setNewItemName(e.target.value)}
                    />
                </div>

                <div className="space-y-2">
                    <label className="text-sm font-medium text-slate-400">Description <span className="text-slate-600">(Optional)</span></label>
                    <Input
                        type="text"
                        placeholder="Fresh from the local market"
                        value={newItemDescription}
                        onChange={(e) => setNewItemDescription(e.target.value)}
                    />
                </div>

                <div className="pt-2">
                    <Button
                        type="submit"
                        isLoading={isLoading}
                        className="w-full"
                    >
                        Add Item to Safe Plate
                    </Button>
                </div>
            </form>
        </Card>
    );
}
