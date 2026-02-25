import { useState, useEffect, useRef } from 'react'
import './App.css'

const API = 'http://localhost:8000'

// ─── Mode Icons ────────────────────────────────────────────
const MODE_ICONS = {
  'Uber Go': '🚕', 'Uber Premier': '🚕', 'Uber Auto': '🛺', 'Uber Moto': '🏍️',
  'Ola Mini': '🚕', 'Ola Prime': '🚕', 'Ola Auto': '🛺',
  'Metro': '🚇', 'Bus': '🚌', 'Train': '🚂', 'Multi-Modal': '🔀',
}

const SEGMENT_ICONS = {
  'Walk': '🚶', 'Metro': '🚇', 'Bus': '🚌', 'Train': '🚂', 'Auto': '🛺',
}

const AGENTS = [
  { name: 'Planner', icon: '🧠' },
  { name: 'Ride Pricing', icon: '🚕' },
  { name: 'Public Transport', icon: '🚇' },
  { name: 'Traffic', icon: '🚦' },
  { name: 'Surge', icon: '⚡' },
  { name: 'Optimizer', icon: '📊' },
]

const EXAMPLE_QUERIES = [
  'Reach Mumbai Airport tomorrow 7 AM cheapest',
  'Go to CSMT fastest from Andheri',
  'BKC to Churchgate budget friendly',
  'Powai to Dadar Station comfort',
]

// ─── Surge Color ───────────────────────────────────────────
function surgeColor(mult) {
  if (mult < 1.2) return 'var(--green)'
  if (mult < 1.5) return 'var(--yellow)'
  if (mult < 1.8) return 'var(--orange)'
  return 'var(--red)'
}

function riskBadge(score) {
  if (score < 0.15) return { class: 'badge-green', label: 'Very Low Risk' }
  if (score < 0.3) return { class: 'badge-cyan', label: 'Low Risk' }
  if (score < 0.45) return { class: 'badge-yellow', label: 'Moderate Risk' }
  if (score < 0.6) return { class: 'badge-orange', label: 'High Risk' }
  return { class: 'badge-red', label: 'Very High Risk' }
}

// ─── App ───────────────────────────────────────────────────
export default function App() {
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [surge, setSurge] = useState(null)
  const [activeAgent, setActiveAgent] = useState(-1)
  const [bookingModal, setBookingModal] = useState(null)
  const [bookingResult, setBookingResult] = useState(null)
  const [error, setError] = useState(null)
  const inputRef = useRef(null)

  // Agent animation during loading
  useEffect(() => {
    if (!loading) { setActiveAgent(-1); return }
    let idx = 0
    const interval = setInterval(() => {
      setActiveAgent(idx)
      idx++
      if (idx >= AGENTS.length) { idx = 0 }
    }, 800)
    return () => clearInterval(interval)
  }, [loading])

  async function planTrip(e) {
    e?.preventDefault()
    if (!query.trim()) return
    setLoading(true)
    setResult(null)
    setSurge(null)
    setError(null)
    setBookingResult(null)
    try {
      const [tripRes, surgeRes] = await Promise.all([
        fetch(`${API}/plan-trip`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ query }),
        }),
        fetch(`${API}/surge-forecast?origin=Andheri&destination=Airport`),
      ])
      if (!tripRes.ok) throw new Error('Failed to plan trip')
      const tripData = await tripRes.json()
      const surgeData = await surgeRes.json()
      setResult(tripData)
      setSurge(surgeData)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  async function bookRide(option) {
    try {
      const res = await fetch(`${API}/book`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          trip_id: result.trip_id,
          option_id: option.id,
        }),
      })
      if (!res.ok) throw new Error('Booking failed')
      const booking = await res.json()
      setBookingResult(booking)
      setBookingModal(null)
    } catch (err) {
      setError(err.message)
    }
  }

  function formatTime(iso) {
    if (!iso) return '—'
    const d = new Date(iso)
    return d.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', hour12: true })
  }

  return (
    <div className="app">
      {/* ─── Navbar ─────────────────────────────── */}
      <nav className="navbar">
        <div className="navbar-brand">
          <div className="navbar-logo">🗺️</div>
          <div>
            <div className="navbar-title">RouteGenie</div>
            <div className="navbar-subtitle">Autonomous Mobility Agent</div>
          </div>
        </div>
        <div className="navbar-status">
          <span className="dot"></span>
          All Systems Online
        </div>
      </nav>

      <main className="main-content">
        {/* ─── Hero ───────────────────────────── */}
        <section className="hero fade-in">
          <h1>Where do you need to go?</h1>
          <p>AI-powered multi-agent system comparing ride-hailing, metro, bus, and train to find your best route across Mumbai.</p>
        </section>

        {/* ─── Planner Form ──────────────────── */}
        <form className="planner-form glass-card slide-up delay-1" onSubmit={planTrip}>
          <div className="planner-input-row">
            <div className="input-icon" style={{ flex: 1 }}>
              <span className="icon">🗣️</span>
              <input
                ref={inputRef}
                className="input"
                style={{ paddingLeft: '44px' }}
                placeholder='Try: "Reach Mumbai Airport tomorrow 7 AM cheapest"'
                value={query}
                onChange={e => setQuery(e.target.value)}
              />
            </div>
          </div>
          <div className="planner-actions">
            <div className="planner-hints">
              {EXAMPLE_QUERIES.map((q, i) => (
                <span key={i} className="hint-chip" onClick={() => { setQuery(q); inputRef.current?.focus() }}>{q.length > 30 ? q.slice(0, 30) + '…' : q}</span>
              ))}
            </div>
            <button className="btn btn-primary" type="submit" disabled={loading || !query.trim()}>
              {loading ? '⏳ Analyzing...' : '🚀 Plan My Trip'}
            </button>
          </div>
        </form>

        {/* ─── Loading Animation ─────────────── */}
        {loading && (
          <div className="loading-container fade-in">
            <div className="spinner"></div>
            <div className="loading-text">Multi-agent orchestration in progress...</div>
            <div className="loading-agents">
              {AGENTS.map((agent, i) => (
                <span
                  key={i}
                  className={`agent-pill ${i < activeAgent ? 'done' : i === activeAgent ? 'active' : ''}`}
                >
                  {agent.icon} {agent.name} {i < activeAgent ? '✓' : ''}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* ─── Error ─────────────────────────── */}
        {error && !loading && (
          <div className="glass-card fade-in" style={{ padding: 'var(--space-lg)', textAlign: 'center', color: 'var(--red)', marginBottom: 'var(--space-xl)' }}>
            ⚠️ {error}
          </div>
        )}

        {/* ─── Booking Confirmation ──────────── */}
        {bookingResult && (
          <div className="glass-card booking-success slide-up" style={{ marginBottom: 'var(--space-xl)' }}>
            <div className="check-icon">✓</div>
            <h3>Booking Confirmed! 🎉</h3>
            <p style={{ color: 'var(--text-secondary)', margin: '8px 0' }}>
              Your {bookingResult.option?.provider} {bookingResult.option?.sub_type} has been booked
            </p>
            <div className="booking-id">{bookingResult.booking_id}</div>
            <div style={{ marginTop: '16px', display: 'flex', justifyContent: 'center', gap: '16px', fontSize: '0.88rem', color: 'var(--text-secondary)' }}>
              <span>💰 ₹{bookingResult.option?.estimated_cost}</span>
              <span>⏱ {Math.round(bookingResult.option?.estimated_time_minutes)} min</span>
              <span>📅 {bookingResult.departure_time ? formatTime(bookingResult.departure_time) : 'ASAP'}</span>
            </div>
          </div>
        )}

        {/* ─── Results ───────────────────────── */}
        {result && !loading && (
          <div className="fade-in">
            {/* Environment Strip */}
            <div className="env-strip slide-up delay-1">
              <div className="env-card glass-card">
                <div className="env-icon">🌡️</div>
                <div className="env-label">Weather</div>
                <div className="env-value">{result.weather.temperature}°C</div>
                <div className="env-detail">{result.weather.condition}</div>
              </div>
              <div className="env-card glass-card">
                <div className="env-icon">🚦</div>
                <div className="env-label">Traffic</div>
                <div className="env-value" style={{ textTransform: 'capitalize' }}>{result.traffic.congestion_level}</div>
                <div className="env-detail">+{result.traffic.estimated_extra_minutes} min delay</div>
              </div>
              <div className="env-card glass-card">
                <div className="env-icon">⚡</div>
                <div className="env-label">Surge</div>
                <div className="env-value" style={{ color: surgeColor(result.surge.current_multiplier) }}>
                  {result.surge.current_multiplier}x
                </div>
                <div className="env-detail">{result.surge.surge_level} ({result.surge.surge_risk_pct}%)</div>
              </div>
              <div className="env-card glass-card">
                <div className="env-icon">🌧️</div>
                <div className="env-label">Rain Chance</div>
                <div className="env-value">{Math.round(result.weather.rain_probability * 100)}%</div>
                <div className="env-detail">Humidity {result.weather.humidity}%</div>
              </div>
            </div>

            {/* Suggested Departure */}
            {result.suggested_departure && (
              <div className="departure-banner slide-up delay-2">
                <div className="departure-info">
                  <h3>✈️ Suggested Departure</h3>
                  <div className="departure-time">{formatTime(result.suggested_departure)}</div>
                  <div className="departure-buffer">
                    {result.arrival_buffer_minutes} min arrival buffer
                    &nbsp;•&nbsp; {result.request.origin} → {result.request.destination}
                  </div>
                </div>
                <div>
                  <span className="badge badge-purple">
                    🎯 {result.request.preference.charAt(0).toUpperCase() + result.request.preference.slice(1)} Mode
                  </span>
                </div>
              </div>
            )}

            {/* Top Picks */}
            <div className="top-picks slide-up delay-2">
              {result.cheapest && (
                <PickCard type="cheapest" label="💰 Cheapest" option={result.cheapest} onBook={() => setBookingModal(result.cheapest)} />
              )}
              {result.fastest && (
                <PickCard type="fastest" label="⚡ Fastest" option={result.fastest} onBook={() => setBookingModal(result.fastest)} />
              )}
              {result.best_balanced && (
                <PickCard type="balanced" label="⭐ Best Balanced" option={result.best_balanced} onBook={() => setBookingModal(result.best_balanced)} />
              )}
            </div>

            {/* Surge Chart */}
            {surge && <SurgeChart data={surge} />}

            {/* All Options */}
            <div className="results-header slide-up delay-3">
              <h2>All Route Options ({result.options.length})</h2>
              <div className="results-meta">
                <span className="badge badge-cyan">📍 {result.request.origin}</span>
                <span className="badge badge-purple">🎯 {result.request.destination}</span>
              </div>
            </div>

            <div className="results-grid">
              {result.options.map((opt, i) => (
                <RouteCard
                  key={opt.id}
                  option={opt}
                  index={i}
                  onBook={() => setBookingModal(opt)}
                />
              ))}
            </div>

            {/* Backup */}
            {result.backup && (
              <div className="glass-card slide-up" style={{ padding: 'var(--space-lg)', marginBottom: 'var(--space-2xl)' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '12px' }}>
                  <span className="badge badge-yellow">🔄 Backup Option</span>
                  <span style={{ fontWeight: 700 }}>{result.backup.provider} {result.backup.sub_type}</span>
                </div>
                <p style={{ fontSize: '0.88rem', color: 'var(--text-secondary)' }}>
                  ₹{result.backup.estimated_cost} • {Math.round(result.backup.estimated_time_minutes)} min
                  {result.backup.notes && ` • ${result.backup.notes}`}
                </p>
              </div>
            )}
          </div>
        )}
      </main>

      {/* ─── Booking Modal ──────────────────── */}
      {bookingModal && (
        <div className="modal-overlay" onClick={() => setBookingModal(null)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <h3>{MODE_ICONS[bookingModal.mode] || '🚗'} Confirm Booking</h3>
            <div className="modal-details">
              <div className="modal-detail">
                <span className="modal-detail-label">Mode</span>
                <span className="modal-detail-value">{bookingModal.provider} {bookingModal.sub_type}</span>
              </div>
              <div className="modal-detail">
                <span className="modal-detail-label">Estimated Cost</span>
                <span className="modal-detail-value" style={{ color: 'var(--green)' }}>₹{bookingModal.estimated_cost}</span>
              </div>
              <div className="modal-detail">
                <span className="modal-detail-label">Travel Time</span>
                <span className="modal-detail-value">{Math.round(bookingModal.estimated_time_minutes)} min</span>
              </div>
              <div className="modal-detail">
                <span className="modal-detail-label">Distance</span>
                <span className="modal-detail-value">{bookingModal.distance_km} km</span>
              </div>
              {bookingModal.surge_multiplier > 1.2 && (
                <div className="modal-detail">
                  <span className="modal-detail-label">⚡ Surge</span>
                  <span className="modal-detail-value" style={{ color: surgeColor(bookingModal.surge_multiplier) }}>
                    {bookingModal.surge_multiplier}x
                  </span>
                </div>
              )}
            </div>
            <div className="modal-actions">
              <button className="btn btn-outline" onClick={() => setBookingModal(null)}>Cancel</button>
              <button className="btn btn-success" onClick={() => bookRide(bookingModal)}>✓ Book Now</button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

// ─── Pick Card ─────────────────────────────────────────────
function PickCard({ type, label, option, onBook }) {
  const rb = riskBadge(option.risk_score)
  return (
    <div className={`pick-card glass-card ${type}`}>
      <div className="pick-label">{label}</div>
      <div className="pick-mode">
        {MODE_ICONS[option.mode] || '🚗'} {option.provider} {option.sub_type}
      </div>
      <span className={`badge ${rb.class}`}>{rb.label}</span>
      <div className="pick-stats">
        <div className="pick-stat">
          <span className="pick-stat-value" style={{ color: 'var(--green)' }}>₹{option.estimated_cost}</span>
          <span className="pick-stat-label">Cost</span>
        </div>
        <div className="pick-stat">
          <span className="pick-stat-value">{Math.round(option.estimated_time_minutes)} min</span>
          <span className="pick-stat-label">Time</span>
        </div>
        <div className="pick-stat">
          <span className="pick-stat-value">{option.distance_km} km</span>
          <span className="pick-stat-label">Distance</span>
        </div>
      </div>
      <div className="pick-action">
        <button className="btn btn-primary" style={{ width: '100%', padding: '10px' }} onClick={onBook}>
          Book This Route
        </button>
      </div>
    </div>
  )
}

// ─── Route Card ────────────────────────────────────────────
function RouteCard({ option, index, onBook }) {
  const rb = riskBadge(option.risk_score)
  return (
    <div className={`route-card glass-card slide-up delay-${Math.min(index + 1, 5)}`}>
      <div className="route-card-header">
        <div className="route-card-mode">
          <div className="mode-icon">{MODE_ICONS[option.mode] || '🚗'}</div>
          <div>
            <div className="mode-name">{option.provider} {option.sub_type}</div>
            <div className="mode-sub">{option.carbon_footprint} Carbon • ⭐ {option.comfort_rating}/5</div>
          </div>
        </div>
        <span className={`badge ${rb.class}`}>{rb.label}</span>
      </div>

      <div className="route-card-stats">
        <div className="route-stat">
          <div className="route-stat-value" style={{ color: 'var(--green)' }}>₹{option.estimated_cost}</div>
          <div className="route-stat-label">Cost</div>
        </div>
        <div className="route-stat">
          <div className="route-stat-value">{Math.round(option.estimated_time_minutes)} min</div>
          <div className="route-stat-label">Time</div>
        </div>
        <div className="route-stat">
          <div className="route-stat-value" style={{ color: surgeColor(option.surge_multiplier) }}>
            {option.surge_multiplier > 1.0 ? `${option.surge_multiplier}x` : '—'}
          </div>
          <div className="route-stat-label">Surge</div>
        </div>
      </div>

      {/* Segments */}
      {option.segments && option.segments.length > 0 && (
        <div className="segments-list">
          {option.segments.map((seg, i) => (
            <div className="segment" key={i}>
              <span className="segment-icon">{SEGMENT_ICONS[seg.mode] || '▸'}</span>
              <span className="segment-text">{seg.instruction}</span>
              <span className="segment-time">{Math.round(seg.duration_minutes)}m</span>
              {seg.cost > 0 && <span className="segment-cost">₹{seg.cost}</span>}
            </div>
          ))}
        </div>
      )}

      <div className="route-card-footer">
        <span className="route-card-notes">{option.notes}</span>
        <button className="btn btn-outline" style={{ padding: '8px 16px', fontSize: '0.8rem' }} onClick={onBook}>
          Book
        </button>
      </div>
    </div>
  )
}

// ─── Surge Chart ───────────────────────────────────────────
function SurgeChart({ data }) {
  const maxMult = Math.max(...data.forecast.map(f => f.multiplier), 2.0)

  return (
    <div className="surge-section slide-up delay-3">
      <h3>⚡ Surge Forecast — Next 2 Hours</h3>
      <div className="surge-chart glass-card">
        <div className="surge-bars">
          {data.forecast.map((item, i) => {
            const height = Math.max(10, (item.multiplier / maxMult) * 100)
            const color = surgeColor(item.multiplier)
            return (
              <div className="surge-bar-wrapper" key={i} title={`${item.hour} — ${item.multiplier}x (${item.risk_pct}% risk)`}>
                <div className="surge-bar-value">{item.multiplier}x</div>
                <div
                  className="surge-bar"
                  style={{
                    height: `${height}%`,
                    background: `linear-gradient(to top, ${color}, ${color}88)`,
                  }}
                ></div>
                <div className="surge-bar-label">{item.hour}</div>
              </div>
            )
          })}
        </div>
        <div className="surge-recommendation">{data.recommendation}</div>
      </div>
    </div>
  )
}
