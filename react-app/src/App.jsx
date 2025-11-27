import { useState, useEffect } from 'react'
import './App.css'

function App() {
  const [price, setPrice] = useState(0)
  const [lastUpdate, setLastUpdate] = useState(new Date())

  // Calculate price based on formula: ((x // 5) + 1) * 5 where x is minute
  const calculatePrice = () => {
    const now = new Date()
    const minutes = now.getMinutes()
    // const calculatedPrice = ((Math.floor(minutes / 5)) + 1) * 5
    const calculatedPrice = ((Math.floor(minutes)) + 1) * 5
    return calculatedPrice
  }

  useEffect(() => {
    // Set initial price
    setPrice(calculatePrice())
    setLastUpdate(new Date())

    // Update price every minute (to catch the 5-minute intervals)
    const interval = setInterval(() => {
      const newPrice = calculatePrice()
      setPrice(newPrice)
      setLastUpdate(new Date())
    }, 60000) // Update every minute

    return () => clearInterval(interval)
  }, [])

  // Format time for display
  const formatTime = (date) => {
    return date.toLocaleTimeString('en-US', {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
      hour12: true
    })
  }

  // Get current minute for formula display
  const getCurrentMinute = () => {
    return new Date().getMinutes()
  }

  return (
    <div className="app">
      <div className="container">
        <h1>Price Tracker</h1>
        <div className="item-card">
          <h2>Dummy Item</h2>
          <div className="price-display">
            <span className="price-label">Price:</span>
            <span className="price-value">${price}</span>
          </div>
          <div className="info">
            <p className="last-update">Last updated: {formatTime(lastUpdate)}</p>
            <p className="formula">
              Formula: ((x // 5) + 1) × 5 where x is minute
              <br />
              Current minute: {getCurrentMinute()}
              <br />
              {/* Calculation: (({getCurrentMinute()} // 5) + 1) × 5 = {price} */}
              Calculation: (({getCurrentMinute()}) + 1) × 5 = {price}
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}

export default App

