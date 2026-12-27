
import { useState } from 'react'
import axios from 'axios'
import {
  Send, ShoppingBag, Sparkles, Leaf,
  Clock, Utensils, User, Settings
} from 'lucide-react'
import './App.css'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'
function App() {
  const [message, setMessage] = useState('')
  const [token, setToken] = useState('')
  const [loading, setLoading] = useState(false)
  const [profileLoading, setProfileLoading] = useState(false)
  const [orderLoading, setOrderLoading] = useState(false)

  const [cart, setCart] = useState({
    items: [],
    total: 0,
    budget: 1000,
    within_budget: true
  })

  const [preview, setPreview] = useState(null)
  const [profile, setProfile] = useState({
    city: 'Hyderabad',
    diet: 'veg',
    allergens: '',
    budget: 1000
  })

  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      text: "Hey! I'm Twiggy Genie 🌿 Your AI food ordering assistant. First, set up your food preferences to get started!"
    }
  ])

  const addMessage = (role, text) => {
    setMessages(prev => [...prev, { role, text }])
  }

  const fetchCart = async (authToken) => {
    try {
      const response = await axios.get(`${API_URL}/api/cart`, {
        headers: {
          Authorization: `Bearer ${authToken}`
        }
      })
      setCart(response.data)
    } catch (error) {
      console.error('Cart loading failed:', error)
    }
  }

  const createProfile = async () => {
    if (!profile.budget || Number(profile.budget) <= 0) {
      alert('Please enter a valid budget.')
      return
    }

    setProfileLoading(true)

    try {
      const response = await axios.post(`${API_URL}/api/eval/token`, {
        city: profile.city,
        diet: profile.diet,
        allergens: profile.allergens
          .split(',')
          .map(item => item.trim().toLowerCase())
          .filter(Boolean),
        budget: Number(profile.budget)
      })

      const newToken = response.data.token
      setToken(newToken)

      await fetchCart(newToken)

      addMessage(
        'assistant',
        `Your profile is ready! 🌿 City: ${profile.city}, Diet: ${profile.diet}, Budget: ₹${profile.budget}. What would you like to eat?`
      )
    } catch (error) {
      console.error(error)
      alert(error.response?.data?.detail || 'Could not create profile. Check if backend is running.')
    } finally {
      setProfileLoading(false)
    }
  }

  const sendMessage = async () => {
    if (!message.trim() || loading) return

    if (!token) {
      alert('Please create your food profile first.')
      return
    }

    const userMessage = message
    setMessages(prev => [...prev, { role: 'user', text: userMessage }])
    setMessage('')
    setLoading(true)

    try {
      const response = await axios.post(`${API_URL}/api/chat`, {
        message: userMessage,
        token: token
      })

      addMessage('assistant', response.data.answer)
      await fetchCart(token)
    } catch (error) {
      console.error(error)
      addMessage(
        'assistant',
        error.response?.data?.detail ||
        'Sorry! Something went wrong. Please try again.'
      )
    } finally {
      setLoading(false)
    }
  }

  const handlePreviewOrder = async () => {
    if (!token || cart.items.length === 0 || orderLoading) return

    setOrderLoading(true)

    try {
      const response = await axios.post(
        `${API_URL}/api/orders/preview`,
        {},
        {
          headers: {
            Authorization: `Bearer ${token}`
          }
        }
      )

      setPreview(response.data)

      addMessage(
        'assistant',
        `Order preview ready! Restaurant: ${response.data.restaurant}. Total: ₹${response.data.total}. Please review your cart and confirm before placing the order.`
      )
    } catch (error) {
      alert(error.response?.data?.detail || 'Could not preview order.')
    } finally {
      setOrderLoading(false)
    }
  }

  const handlePlaceOrder = async () => {
    if (!preview || !token || orderLoading) return

    const confirmed = window.confirm(
      `Confirm your order of ₹${preview.total} from ${preview.restaurant}?`
    )

    if (!confirmed) return

    setOrderLoading(true)

    try {
      const response = await axios.post(
        `${API_URL}/api/orders/place`,
        null,
        {
          params: {
            confirmation_id: preview.confirmation_id
          },
          headers: {
            Authorization: `Bearer ${token}`
          }
        }
      )

      addMessage(
        'assistant',
        `🎉 Your order #${response.data.order_id} has been placed successfully! Status: ${response.data.status}. Total: ₹${response.data.total}.`
      )

      setPreview(null)
      await fetchCart(token)
    } catch (error) {
      alert(error.response?.data?.detail || 'Could not place order. Please preview again.')
      setPreview(null)
    } finally {
      setOrderLoading(false)
    }
  }

  const newChat = () => {
    setMessages([
      {
        role: 'assistant',
        text: "Hello! What would you like to order today? 🌿"
      }
    ])
    setPreview(null)
  }

  return (
    <div className="app">

      <aside className="sidebar">
        <div className="brand">
          <span className="brand-icon">🌿</span>
          <h2>Twiggy Genie</h2>
        </div>

        <button className="new-chat" onClick={newChat}>
          + New Chat
        </button>

        <div className="sidebar-section">
          <p className="side-label">YOUR FOOD ASSISTANT</p>

          <div className="side-item active">
            <Sparkles size={18} /> AI Chat
          </div>

          <div className="side-item">
            <ShoppingBag size={18} /> My Orders
          </div>

          <div className="side-item">
            <Utensils size={18} /> Restaurants
          </div>
        </div>

        <div className="profile">
          <div className="avatar">
            <User size={19} />
          </div>
          <div>
            <strong>Food Lover</strong>
            <small>{token ? 'Profile active' : 'Set up your profile'}</small>
          </div>
        </div>
      </aside>

      <main className="main">

        <header className="topbar">
          <div>
            <h3>AI Food Assistant</h3>
            <p>
              <span className="online-dot"></span>
              {token ? 'Ready to take your order' : 'Create your profile to begin'}
            </p>
          </div>

          <button className="cart-button">
            <ShoppingBag size={19} />
            Cart <span>{cart.items.length}</span>
          </button>
        </header>

        <section className="chat-area">

          <div className="welcome">
            <div className="welcome-icon">🌱</div>
            <h1>Craving something delicious?</h1>
            <p>Just tell me what you feel like eating. I'll find it for you!</p>
          </div>

          {!token && (
            <div className="profile-form">

              <h3>
                <Settings size={18} /> Food Preferences
              </h3>

              <label>City</label>
              <select
                value={profile.city}
                onChange={e => setProfile({ ...profile, city: e.target.value })}
              >
                {['Bengaluru', 'Mumbai', 'Delhi', 'Hyderabad', 'Chennai', 'Pune'].map(city => (
                  <option key={city} value={city}>{city}</option>
                ))}
              </select>

              <label>Diet Preference</label>
              <select
                value={profile.diet}
                onChange={e => setProfile({ ...profile, diet: e.target.value })}
              >
                <option value="veg">Vegetarian</option>
                <option value="jain">Jain</option>
                <option value="eggetarian">Eggetarian</option>
                <option value="nonveg">Non-Vegetarian</option>
              </select>

              <label>Allergens (comma separated)</label>
              <input
                value={profile.allergens}
                onChange={e => setProfile({ ...profile, allergens: e.target.value })}
                placeholder="Example: peanuts, milk"
              />

              <label>Budget (₹)</label>
              <input
                type="number"
                min="1"
                value={profile.budget}
                onChange={e => setProfile({ ...profile, budget: e.target.value })}
              />

              <button
                className="create-profile"
                onClick={createProfile}
                disabled={profileLoading}
              >
                {profileLoading ? 'Creating profile...' : 'Start Ordering'}
              </button>

            </div>
          )}

          <div className="messages">
            {messages.map((msg, index) => (
              <div key={index} className={`message ${msg.role}`}>
                {msg.role === 'assistant' && (
                  <span className="bot-avatar">🌿</span>
                )}
                <div className="message-content">{msg.text}</div>
              </div>
            ))}

            {loading && (
              <div className="message assistant">
                <span className="bot-avatar">🌿</span>
                <div className="message-content">
                  Twiggy Genie is thinking...
                </div>
              </div>
            )}
          </div>

          <div className="suggestions">
            <button onClick={() => setMessage('Find vegetarian food in Hyderabad')}>
              <Leaf size={15} /> Vegetarian food
            </button>

            <button onClick={() => setMessage('Find food under ₹300')}>
              Under ₹300
            </button>

            <button onClick={() => setMessage('Find restaurants open now')}>
              <Clock size={15} /> Open restaurants
            </button>
          </div>

          <div className="input-area">
            <input
              value={message}
              onChange={e => setMessage(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && sendMessage()}
              placeholder="Ask Twiggy Genie what you'd like to eat..."
              disabled={!token || loading}
            />

            <button
              onClick={sendMessage}
              disabled={!token || loading || !message.trim()}
            >
              <Send size={19} />
            </button>
          </div>

          <p className="footer-note">
            Twiggy Genie can make mistakes. Review your order before confirming.
          </p>

        </section>
      </main>

      <aside className="cart-panel">

        <h3>
          <ShoppingBag size={19} /> Your Cart
        </h3>

        {cart.items.length === 0 ? (
          <div className="empty-cart">
            <div>🛍️</div>
            <h4>Your cart is empty</h4>
            <p>Delicious food will appear here when you add items.</p>
          </div>
        ) : (
          <div className="cart-items">
            {cart.items.map((item, index) => (
              <div className="cart-item" key={item.dish_id || index}>
                <div>
                  <strong>{item.name}</strong>
                  <p>Quantity: {item.quantity}</p>
                </div>

                <strong>
                  ₹{Number(item.subtotal ?? 0).toFixed(2)}
                </strong>
              </div>
            ))}
          </div>
        )}

        <div className="cart-bottom">
          <div>
            <span>Subtotal</span>
            <strong>₹{Number(cart.total).toFixed(2)}</strong>
          </div>

          <p>Budget: ₹{cart.budget}</p>

          <button
            onClick={handlePreviewOrder}
            disabled={cart.items.length === 0 || orderLoading}
          >
            {orderLoading ? 'Please wait...' : 'Preview Order'}
          </button>

          {preview && (
            <div className="order-preview">
              <h4>Review Your Order</h4>
              <p>Restaurant: {preview.restaurant}</p>
              <p>Total: ₹{Number(preview.total).toFixed(2)}</p>
              <p>Confirmation expires in {preview.expires_in_minutes} minutes.</p>

              <button
                onClick={handlePlaceOrder}
                disabled={orderLoading}
              >
                {orderLoading ? 'Placing order...' : 'Confirm & Place Order'}
              </button>

              <button
                onClick={() => setPreview(null)}
                disabled={orderLoading}
              >
                Cancel Preview
              </button>
            </div>
          )}
        </div>

      </aside>
    </div>
  )
}

export default App
