import { useState, useEffect, useRef } from 'react'
import { MapContainer, TileLayer, Marker, Popup, Polyline, useMap } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'
import L from 'leaflet'
import './App.css'

const originIcon = L.divIcon({
  html: '<div style="font-size: 24px; text-shadow: 0 2px 4px rgba(0,0,0,0.5);">📍</div>',
  className: 'custom-div-icon',
  iconSize: [30, 30],
  iconAnchor: [15, 30],
})

const destIcon = L.divIcon({
  html: '<div style="font-size: 24px; text-shadow: 0 2px 4px rgba(0,0,0,0.5);">🎯</div>',
  className: 'custom-div-icon',
  iconSize: [30, 30],
  iconAnchor: [15, 30],
})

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

// ─── Map Effect ────────────────────────────────────────────
function MapEffect({ originCoords, destCoords, routeCoords }) {
  const map = useMap()
  useEffect(() => {
    if (routeCoords && routeCoords.length > 0) {
      map.fitBounds(routeCoords, { padding: [50, 50] })
    } else if (originCoords && destCoords) {
      map.fitBounds([originCoords, destCoords], { padding: [50, 50] })
    } else if (originCoords) {
      map.flyTo(originCoords, 14)
    } else if (destCoords) {
      map.flyTo(destCoords, 14)
    }
  }, [map, originCoords, destCoords, routeCoords])
  return null
}

// ─── App ───────────────────────────────────────────────────
export default function App() {
  const [origin, setOrigin] = useState('')
  const [destination, setDestination] = useState('')
  const [originCoords, setOriginCoords] = useState(null)
  const [destCoords, setDestCoords] = useState(null)

  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [surge, setSurge] = useState(null)
  const [activeAgent, setActiveAgent] = useState(-1)
  const [hoveredOption, setHoveredOption] = useState(null)
  const [selectedRoute, setSelectedRoute] = useState(null)
  const [bookingResult, setBookingResult] = useState(null)
  const [error, setError] = useState(null)
  const [originSuggestions, setOriginSuggestions] = useState([])
  const [destSuggestions, setDestSuggestions] = useState([])
  const [showOriginDropdown, setShowOriginDropdown] = useState(false)
  const [showDestDropdown, setShowDestDropdown] = useState(false)
  const inputRef = useRef(null)

  // Real-time geocoding suggestions for Origin
  useEffect(() => {
    const timer = setTimeout(async () => {
      if (origin && origin.length > 2 && origin !== 'My Location') {
        try {
          const res = await fetch(`https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(origin)}&format=json&limit=5&viewbox=72.70,19.45,73.20,18.85&bounded=1`)
          const data = await res.json()
          if (data && data.length > 0) {
            setOriginSuggestions(data.map(d => ({ name: d.display_name.split(',').slice(0, 3).join(','), lat: parseFloat(d.lat), lon: parseFloat(d.lon), full: d.display_name })))
            setShowOriginDropdown(true)
            // Auto-set coords to first result
            setOriginCoords([parseFloat(data[0].lat), parseFloat(data[0].lon)])
          } else {
            setOriginSuggestions([])
          }
        } catch (e) { console.error(e) }
      } else {
        setOriginSuggestions([])
      }
    }, 500)
    return () => clearTimeout(timer)
  }, [origin])

  // Real-time geocoding suggestions for Destination
  useEffect(() => {
    const timer = setTimeout(async () => {
      if (destination && destination.length > 2) {
        try {
          const res = await fetch(`https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(destination)}&format=json&limit=5&viewbox=72.70,19.45,73.20,18.85&bounded=1`)
          const data = await res.json()
          if (data && data.length > 0) {
            setDestSuggestions(data.map(d => ({ name: d.display_name.split(',').slice(0, 3).join(','), lat: parseFloat(d.lat), lon: parseFloat(d.lon), full: d.display_name })))
            setShowDestDropdown(true)
            setDestCoords([parseFloat(data[0].lat), parseFloat(data[0].lon)])
          } else {
            setDestSuggestions([])
          }
        } catch (e) { console.error(e) }
      } else {
        setDestSuggestions([])
      }
    }, 500)
    return () => clearTimeout(timer)
  }, [destination])

  function selectOriginSuggestion(s) {
    setOrigin(s.name.split(',')[0].trim())
    setOriginCoords([s.lat, s.lon])
    setShowOriginDropdown(false)
    setOriginSuggestions([])
  }

  function selectDestSuggestion(s) {
    setDestination(s.name.split(',')[0].trim())
    setDestCoords([s.lat, s.lon])
    setShowDestDropdown(false)
    setDestSuggestions([])
  }

  async function getLiveLocation() {
    if (!navigator.geolocation) return setError("Geolocation not supported by browser.")
    setLoading(true)
    navigator.geolocation.getCurrentPosition(async (pos) => {
      const { latitude, longitude } = pos.coords
      try {
        const res = await fetch(`https://nominatim.openstreetmap.org/reverse?lat=${latitude}&lon=${longitude}&format=json`)
        const data = await res.json()
        const placeName = data.address.suburb || data.address.neighbourhood || data.address.road || data.display_name.split(',')[0] || "My Location"
        setOrigin(placeName)
        setOriginCoords([latitude, longitude])
      } catch (err) {
        setOrigin("My Location")
        setOriginCoords([latitude, longitude])
      }
      setLoading(false)
    }, (err) => {
      setError("Failed to get location.")
      setLoading(false)
    })
  }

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
    if (!origin.trim() || !destination.trim()) return
    setLoading(true)
    setResult(null)
    setSurge(null)
    setError(null)
    setBookingResult(null)

    // Construct NLP query for backend
    const nlpQuery = `From ${origin} to ${destination} cheapest`

    try {
      const [tripRes, surgeRes] = await Promise.all([
        fetch(`${API}/plan-trip`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ query: nlpQuery }),
        }),
        fetch(`${API}/surge-forecast?origin=${encodeURIComponent(origin)}&destination=${encodeURIComponent(destination)}`),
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
      setSelectedRoute(null)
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
        {!selectedRoute && (
          <section className="hero fade-in">
            <h1>Plan Your Ride Across Mumbai</h1>
            <p>Real-time maps and AI optimization for the fastest, cheapest, or most balanced travel options.</p>
          </section>
        )}

        {/* ─── Main View ─────── */}
        {!selectedRoute ? (
          <>
            <div className="planner-container slide-up delay-1" style={{ display: 'flex', gap: 'var(--space-lg)', marginBottom: 'var(--space-2xl)', flexWrap: 'wrap' }}>

              <form className="planner-form glass-card" onSubmit={planTrip} style={{ flex: '1 1 350px', display: 'flex', flexDirection: 'column', gap: '16px', margin: 0 }}>
                <div className="planner-input-group">
                  <label>Origin</label>
                  <div className="planner-input-row" style={{ display: 'flex', gap: '8px' }}>
                    <div className="input-icon" style={{ flex: 1, position: 'relative' }}>
                      <span className="icon">📍</span>
                      <input
                        className="input"
                        style={{ paddingLeft: '44px' }}
                        placeholder="Enter starting point..."
                        value={origin}
                        onChange={e => { setOrigin(e.target.value); setShowOriginDropdown(true) }}
                        onFocus={() => originSuggestions.length > 0 && setShowOriginDropdown(true)}
                        onBlur={() => setTimeout(() => setShowOriginDropdown(false), 200)}
                      />
                      {showOriginDropdown && originSuggestions.length > 0 && (
                        <div className="autocomplete-dropdown">
                          {originSuggestions.map((s, i) => (
                            <div key={i} className="autocomplete-item" onMouseDown={() => selectOriginSuggestion(s)}>
                              <span className="autocomplete-icon">📍</span>
                              <span className="autocomplete-text">{s.name}</span>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                    <button type="button" className="btn btn-outline" onClick={getLiveLocation} disabled={loading} style={{ padding: '0 12px', whiteSpace: 'nowrap' }} title="Use GPS Tracker Location">
                      🧭
                    </button>
                  </div>
                </div>

                <div className="planner-input-group">
                  <label>Destination</label>
                  <div className="input-icon" style={{ position: 'relative' }}>
                    <span className="icon">🎯</span>
                    <input
                      ref={inputRef}
                      className="input"
                      style={{ paddingLeft: '44px' }}
                      placeholder="Where to? (e.g. Mumbai Airport)"
                      value={destination}
                      onChange={e => { setDestination(e.target.value); setShowDestDropdown(true) }}
                      onFocus={() => destSuggestions.length > 0 && setShowDestDropdown(true)}
                      onBlur={() => setTimeout(() => setShowDestDropdown(false), 200)}
                    />
                    {showDestDropdown && destSuggestions.length > 0 && (
                      <div className="autocomplete-dropdown">
                        {destSuggestions.map((s, i) => (
                          <div key={i} className="autocomplete-item" onMouseDown={() => selectDestSuggestion(s)}>
                            <span className="autocomplete-icon">🎯</span>
                            <span className="autocomplete-text">{s.name}</span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>

                <button className="btn btn-primary" type="submit" disabled={loading || !origin.trim() || !destination.trim()} style={{ marginTop: '16px' }}>
                  {loading ? '⏳ Analyzing Routes...' : '🚀 Plan My Trip'}
                </button>
              </form>

              {/* Real-time Map Canvas */}
              <div className="map-container glass-card" style={{ flex: '2 1 400px', height: '350px', padding: 0, overflow: 'hidden', borderRadius: 'var(--radius-lg)', position: 'relative' }}>
                <MapContainer center={[19.0760, 72.8777]} zoom={11} zoomControl={false} style={{ height: '100%', width: '100%', background: '#1a1a1a', zIndex: 0 }}>
                  <TileLayer
                    url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
                    attribution='&copy; CARTO'
                  />
                  <MapEffect originCoords={originCoords} destCoords={destCoords} routeCoords={hoveredOption?.route_coordinates?.length > 0 ? hoveredOption.route_coordinates : result?.route_coordinates} />

                  {originCoords && (
                    <Marker position={originCoords} icon={originIcon}>
                      <Popup>{origin || 'Origin'}</Popup>
                    </Marker>
                  )}
                  {destCoords && (
                    <Marker position={destCoords} icon={destIcon}>
                      <Popup>{destination || 'Destination'}</Popup>
                    </Marker>
                  )}
                  {(() => {
                    const coords = hoveredOption?.route_coordinates?.length > 0 ? hoveredOption.route_coordinates : result?.route_coordinates;
                    if (coords?.length > 0) {
                      return <Polyline positions={coords} color={hoveredOption ? "var(--cyan)" : "#06b6d4"} weight={hoveredOption ? 6 : 4} opacity={hoveredOption ? 1 : 0.8} />;
                    }
                    if (originCoords && destCoords) {
                      return <Polyline positions={[originCoords, destCoords]} color="#06b6d4" weight={3} dashArray="8, 8" opacity={0.6} />;
                    }
                    return null;
                  })()}
                </MapContainer>
              </div>
            </div>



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

                {/* ─── Top Picks ────────────────────────────────────────────── */}
                <div className="top-picks slide-up delay-2">
                  {result.cheapest && (
                    <PickCard type="cheapest" label="💰 Cheapest" option={result.cheapest} onBook={() => setSelectedRoute(result.cheapest)} setHoveredOption={setHoveredOption} />
                  )}
                  {result.fastest && (
                    <PickCard type="fastest" label="⚡ Fastest" option={result.fastest} onBook={() => setSelectedRoute(result.fastest)} setHoveredOption={setHoveredOption} />
                  )}
                  {result.best_balanced && (
                    <PickCard type="balanced" label="⭐ Best Balanced" option={result.best_balanced} onBook={() => setSelectedRoute(result.best_balanced)} setHoveredOption={setHoveredOption} />
                  )}
                </div>

                {/* Agent Summary Banner */}
                {result.agent_summary && (
                  <div className="glass-card slide-up delay-2" style={{ marginBottom: 'var(--space-2xl)', borderBottom: '3px solid var(--accent-light)', display: 'flex', gap: '16px', alignItems: 'flex-start' }}>
                    <div style={{ fontSize: '2rem' }}>🧠</div>
                    <div>
                      <h3 style={{ marginBottom: '8px', color: 'var(--accent-light)', fontSize: '1.05rem', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Agent Reasoning</h3>
                      <p style={{ color: 'var(--text-secondary)', lineHeight: '1.6', fontSize: '0.95rem' }}>{result.agent_summary}</p>
                    </div>
                  </div>
                )}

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
                      onBook={() => setSelectedRoute(opt)}
                      setHoveredOption={setHoveredOption}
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
                    <button className="btn btn-outline" style={{ marginTop: '12px' }} onClick={() => setSelectedRoute(result.backup)}>View & Book Details</button>
                  </div>
                )}
              </div>
            )}
          </>
        ) : (
          /* ─── Selected Route View ──────────── */
          <div className="selected-route-view slide-up fade-in" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-lg)', height: 'calc(100vh - 120px)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <button className="btn btn-outline" onClick={() => setSelectedRoute(null)}>
                ← Back to Results
              </button>
              <h2>Route Details: {selectedRoute.provider} {selectedRoute.sub_type}</h2>
            </div>

            <div style={{ display: 'flex', flex: 1, gap: 'var(--space-lg)', minHeight: 0 }}>
              {/* Sidebar Details */}
              <div className="glass-card" style={{ flex: '0 0 350px', overflowY: 'auto', display: 'flex', flexDirection: 'column', padding: 'var(--space-xl)' }}>
                <div style={{ flex: 1 }}>
                  <div style={{ fontSize: '3rem', marginBottom: '1rem', textAlign: 'center' }}>
                    {MODE_ICONS[selectedRoute.mode] || '🚗'}
                  </div>
                  <h3 style={{ textAlign: 'center', marginBottom: '1.5rem', fontSize: '1.5rem' }}>
                    {selectedRoute.provider} {selectedRoute.sub_type}
                  </h3>

                  <div className="route-stat" style={{ background: 'rgba(255,255,255,0.05)', padding: '16px', borderRadius: '12px', marginBottom: '16px', display: 'flex', justifyContent: 'space-between' }}>
                    <div>
                      <div className="route-stat-label">Total Fare</div>
                      <div className="route-stat-value" style={{ color: 'var(--green)', fontSize: '1.4rem' }}>₹{selectedRoute.estimated_cost}</div>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                      <div className="route-stat-label">Duration</div>
                      <div className="route-stat-value" style={{ fontSize: '1.4rem' }}>{Math.round(selectedRoute.estimated_time_minutes)} min</div>
                    </div>
                  </div>

                  {selectedRoute.agent_reasoning && (
                    <div style={{ background: 'rgba(99, 102, 241, 0.08)', padding: '12px', borderRadius: '8px', borderLeft: '3px solid var(--accent)', marginBottom: '16px', fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                      <strong>🧠 AI Reason:</strong> {selectedRoute.agent_reasoning}
                    </div>
                  )}

                  <div className="modal-details" style={{ marginBottom: '24px' }}>
                    <div className="modal-detail">
                      <span className="modal-detail-label">Distance</span>
                      <span className="modal-detail-value">{selectedRoute.distance_km} km</span>
                    </div>
                    {selectedRoute.surge_multiplier > 1.2 && (
                      <div className="modal-detail">
                        <span className="modal-detail-label">⚡ Surge</span>
                        <span className="modal-detail-value" style={{ color: surgeColor(selectedRoute.surge_multiplier) }}>
                          {selectedRoute.surge_multiplier}x
                        </span>
                      </div>
                    )}
                    <div className="modal-detail">
                      <span className="modal-detail-label">Risk Score</span>
                      <span className={`badge ${riskBadge(selectedRoute.risk_score).class}`}>{riskBadge(selectedRoute.risk_score).label}</span>
                    </div>
                  </div>

                  {selectedRoute.segments && selectedRoute.segments.length > 0 && (
                    <div className="segments-list" style={{ marginTop: '16px' }}>
                      <h4 style={{ marginBottom: '8px', color: 'var(--text-secondary)' }}>Journey Segments</h4>
                      {selectedRoute.segments.map((seg, i) => (
                        <div className="segment" key={i}>
                          <span className="segment-icon">{SEGMENT_ICONS[seg.mode] || '▸'}</span>
                          <span className="segment-text">{seg.instruction}</span>
                          <span className="segment-time">{Math.round(seg.duration_minutes)}m</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                <div style={{ marginTop: 'auto', paddingTop: '24px' }}>
                  <button className="btn btn-success" style={{ width: '100%', padding: '16px', fontSize: '1.1rem', fontWeight: 600 }} onClick={() => bookRide(selectedRoute)}>
                    Confirm & Book Journey 🚀
                  </button>
                </div>
              </div>

              {/* Map Focus View */}
              <div className="map-container glass-card" style={{ flex: 1, padding: 0, overflow: 'hidden', borderRadius: 'var(--radius-lg)' }}>
                <MapContainer center={[19.0760, 72.8777]} zoom={11} zoomControl={false} style={{ height: '100%', width: '100%', background: '#1a1a1a', zIndex: 0 }}>
                  <TileLayer
                    url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
                    attribution='&copy; CARTO'
                  />
                  <MapEffect originCoords={originCoords} destCoords={destCoords} routeCoords={selectedRoute.route_coordinates?.length > 0 ? selectedRoute.route_coordinates : result?.route_coordinates} />

                  {originCoords && (
                    <Marker position={originCoords} icon={originIcon}>
                      <Popup>{origin || 'Origin'}</Popup>
                    </Marker>
                  )}
                  {destCoords && (
                    <Marker position={destCoords} icon={destIcon}>
                      <Popup>{destination || 'Destination'}</Popup>
                    </Marker>
                  )}
                  {(() => {
                    const coords = selectedRoute?.route_coordinates?.length > 0 ? selectedRoute.route_coordinates : result?.route_coordinates;
                    if (coords?.length > 0) {
                      return <Polyline positions={coords} color="#06b6d4" weight={6} opacity={0.9} />;
                    }
                    if (originCoords && destCoords) {
                      return <Polyline positions={[originCoords, destCoords]} color="#06b6d4" weight={3} dashArray="8, 8" opacity={0.6} />;
                    }
                    return null;
                  })()}
                </MapContainer>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  )
}

// ─── Pick Card ─────────────────────────────────────────────
function PickCard({ type, label, option, onBook, setHoveredOption }) {
  const rb = riskBadge(option.risk_score)
  return (
    <div
      className={`pick-card glass-card ${type}`}
      onMouseEnter={() => setHoveredOption?.(option)}
      onMouseLeave={() => setHoveredOption?.(null)}
    >
      <div className="pick-label">{label}</div>
      <div className="pick-mode">
        {MODE_ICONS[option.mode] || '🚗'} {option.provider} {option.sub_type}
      </div>
      <span className={`badge ${rb.class}`}>{rb.label}</span>

      {option.agent_reasoning && (
        <div style={{ marginTop: '12px', fontSize: '0.78rem', color: 'var(--text-secondary)', fontStyle: 'italic', display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical', overflow: 'hidden' }}>
          "{option.agent_reasoning}"
        </div>
      )}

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
function RouteCard({ option, index, onBook, setHoveredOption }) {
  const rb = riskBadge(option.risk_score)
  return (
    <div
      className={`route-card glass-card slide-up delay-${Math.min(index + 1, 5)}`}
      onMouseEnter={() => setHoveredOption?.(option)}
      onMouseLeave={() => setHoveredOption?.(null)}
    >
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

      {option.agent_reasoning && (
        <div className="route-agent-reasoning" style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', background: 'rgba(255,255,255,0.03)', padding: '10px', borderRadius: '8px', fontStyle: 'italic' }}>
          🧠 {option.agent_reasoning}
        </div>
      )}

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
        <span className="route-card-notes">{option.notes || (option.agent_reasoning ? '' : '-')}</span>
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
