import { useState, useEffect } from 'react'
import { checkHealth, getItems, createItem, deleteItem } from './api'
import { Navbar } from './layout/Navbar'
import { StatusBadge } from './components/StatusBadge'
import { ItemForm } from './components/ItemForm'
import { ItemList } from './components/ItemList'
import './App.css'

function App() {
  const [items, setItems] = useState([])
  const [newItemName, setNewItemName] = useState('')
  const [newItemDescription, setNewItemDescription] = useState('')
  const [backendStatus, setBackendStatus] = useState('checking...')
  const [error, setError] = useState(null)
  const [isLoading, setIsLoading] = useState(false)

  // Check backend health on mount
  useEffect(() => {
    checkHealth()
      .then((data) => setBackendStatus(data.message))
      .catch(() => setBackendStatus('Backend not connected'))
  }, [])

  // Load items on mount
  useEffect(() => {
    loadItems()
  }, [])

  const loadItems = async () => {
    try {
      const data = await getItems()
      setItems(data)
      setError(null)
    } catch (err) {
      setError('Failed to load items. Is the backend running?')
    }
  }

  const handleCreateItem = async (e) => {
    e.preventDefault()
    if (!newItemName.trim()) return

    setIsLoading(true)
    try {
      await createItem({
        name: newItemName,
        description: newItemDescription || null,
      })
      setNewItemName('')
      setNewItemDescription('')
      loadItems()
    } catch (err) {
      setError('Failed to create item')
    } finally {
      setIsLoading(false)
    }
  }

  const handleDeleteItem = async (id) => {
    try {
      await deleteItem(id)
      loadItems()
    } catch (err) {
      setError('Failed to delete item')
    }
  }

  return (
    <div className="min-h-screen bg-slate-950 pb-20">
      <Navbar />

      <main className="pt-24 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-3xl font-bold text-white tracking-tight">Dashboard</h1>
            <p className="text-slate-400 mt-1">Manage your inventory and track safe plates.</p>
          </div>
          <StatusBadge status={backendStatus} />
        </div>

        {error && (
          <div className="mb-8 p-4 bg-red-500/10 border border-red-500/20 rounded-xl text-red-400">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          <div className="lg:col-span-1">
            <div className="sticky top-24">
              <ItemForm
                onSubmit={handleCreateItem}
                newItemName={newItemName}
                setNewItemName={setNewItemName}
                newItemDescription={newItemDescription}
                setNewItemDescription={setNewItemDescription}
                isLoading={isLoading}
              />
            </div>
          </div>

          <div className="lg:col-span-2">
            <ItemList
              items={items}
              onDelete={handleDeleteItem}
            />
          </div>
        </div>
      </main>
    </div>
  )
}

export default App
