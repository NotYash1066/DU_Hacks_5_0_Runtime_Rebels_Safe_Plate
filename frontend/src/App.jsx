import { useState, useEffect } from 'react'
import { checkHealth, getItems, createItem, deleteItem } from './api'
import './App.css'

function App() {
  const [items, setItems] = useState([])
  const [newItemName, setNewItemName] = useState('')
  const [newItemDescription, setNewItemDescription] = useState('')
  const [backendStatus, setBackendStatus] = useState('checking...')
  const [error, setError] = useState(null)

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
    <div className="app">
      <h1>🍽️ Safe Plate</h1>
      
      <div className="status">
        <strong>Backend Status:</strong> {backendStatus}
      </div>

      {error && <div className="error">{error}</div>}

      <div className="card">
        <h2>Add New Item</h2>
        <form onSubmit={handleCreateItem}>
          <input
            type="text"
            placeholder="Item name"
            value={newItemName}
            onChange={(e) => setNewItemName(e.target.value)}
          />
          <input
            type="text"
            placeholder="Description (optional)"
            value={newItemDescription}
            onChange={(e) => setNewItemDescription(e.target.value)}
          />
          <button type="submit">Add Item</button>
        </form>
      </div>

      <div className="card">
        <h2>Items ({items.length})</h2>
        {items.length === 0 ? (
          <p>No items yet. Add one above!</p>
        ) : (
          <ul className="items-list">
            {items.map((item) => (
              <li key={item.id}>
                <span>
                  <strong>{item.name}</strong>
                  {item.description && ` - ${item.description}`}
                </span>
                <button onClick={() => handleDeleteItem(item.id)}>Delete</button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}

export default App
