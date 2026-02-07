import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { motion, AnimatePresence } from 'framer-motion';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { TrendingUp, TrendingDown, Youtube, Play, Search, RefreshCw, BarChart2, Info, AlertTriangle } from 'lucide-react';

const API_URL = 'http://localhost:8000';

function App() {
  const [predictions, setPredictions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [scanning, setScanning] = useState(false);
  const [pendingCount, setPendingCount] = useState(0);
  const [filter, setFilter] = useState('');
  const [selectedPrediction, setSelectedPrediction] = useState(null);
  const [historyData, setHistoryData] = useState([]);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [activeTab, setActiveTab] = useState('dashboard');
  const [promptValue, setPromptValue] = useState('');
  const [availableVideos, setAvailableVideos] = useState([]);
  const [loadingVideos, setLoadingVideos] = useState(false);
  const [selectedVideos, setSelectedVideos] = useState(new Set());
  const [loadingVideos, setLoadingVideos] = useState(false);
  const [selectedVideos, setSelectedVideos] = useState(new Set());
  // Stock Inspector State
  const [inspectTicker, setInspectTicker] = useState('');
  const [inspectData, setInspectData] = useState([]);
  const [inspectLoading, setInspectLoading] = useState(false);

  const handleInspect = async () => {
    if (!inspectTicker) return;
    setInspectLoading(true);
    setInspectData([]);
    try {
      const res = await axios.get(`${API_URL}/alphavantage/${inspectTicker}`);
      if (res.data.error) {
        alert("Alpha Vantage Error: " + res.data.error);
      } else {
        setInspectData(res.data);
      }
    } catch (e) {
      console.error(e);
      alert("Failed to fetch market data");
    }
    setInspectLoading(false);
  };

  const fetchData = async () => {
    setLoading(true);
    try {
      const res = await axios.get(`${API_URL}/predictions`);
      setPredictions(res.data);

      const statusRes = await axios.get(`${API_URL}/status`);
      setPendingCount(statusRes.data.pending_videos);
    } catch (err) {
      console.error("Failed to fetch data", err);
    }
    setLoading(false);
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleScan = async () => {
    setScanning(true);
    try {
      await axios.post(`${API_URL}/scan`);
      // Start polling status
      const interval = setInterval(async () => {
        const statusRes = await axios.get(`${API_URL}/status`);
        setPendingCount(statusRes.data.pending_videos);
        if (statusRes.data.pending_videos === 0) {
          fetchData();
          setScanning(false);
          clearInterval(interval);
        }
      }, 5000);

      // Fallback timeout
      setTimeout(() => {
        clearInterval(interval);
        setScanning(false);
        fetchData();
      }, 300000); // Poll for 5 mins max
    } catch (err) {
      console.error("Scan failed", err);
      setScanning(false);
    }
  };

  const handleRowClick = async (pred) => {
    if (selectedPrediction?.id === pred.id) {
      setSelectedPrediction(null);
      return;
    }
    setSelectedPrediction(pred);
    setLoadingHistory(true);
    setHistoryData([]);
    try {
      const ticker = pred.ticker || pred.company;
      // Use prediction date. If formatting is consistent YYYY-MM-DD
      const res = await axios.get(`${API_URL}/history/${ticker}?start_date=${pred.prediction_date}`);
      setHistoryData(res.data);
    } catch (err) {
      console.error("Failed history", err);
    }
    setLoadingHistory(false);
  };

  const filteredPredictions = predictions.filter(p =>
    (p.company && p.company.toLowerCase().includes(filter.toLowerCase())) ||
    (p.ticker && p.ticker.toLowerCase().includes(filter.toLowerCase()))
  );

  // Chart data preparation
  const chartData = predictions.length > 0 ? predictions.map(p => ({
    name: p.ticker || p.company.substring(0, 5),
    entry: p.price_entry || 0,
    exit: p.price_exit || 0,
    current: p.current_price || (p.price_entry ? p.price_entry * (1 + (Math.random() * 0.2 - 0.1)) : 0)
  })) : [];

  const renderDashboard = () => {
    return (
      <>
        {/* Stats Grid */}
        <div className="grid-3">
          <StatCard title="Total Predictions" value={predictions.length} icon={<Youtube color="#ef4444" />} />
          <StatCard title="Win Rate (Est.)" value="68%" subtext="+2.4% vs Market" icon={<TrendingUp color="#10b981" />} />
          <StatCard title="Active Calls" value={predictions.filter(p => !p.price_exit).length} icon={<Play color="#3b82f6" />} />
        </div>


        <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 2fr) minmax(0, 1fr)', gap: '1.5rem', marginBottom: '2rem' }}>
          {/* Left Column: Predictions Table */}
          <div style={{ overflow: 'hidden' }}>
            {/* Predictions Table */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <h2 style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>Recent Signals</h2>
                <div className="search-bar">
                  <input
                    type="text"
                    placeholder="Search query..."
                    className="input-search"
                    value={filter}
                    onChange={(e) => setFilter(e.target.value)}
                    style={{ width: '200px' }}
                  />
                </div>
              </div>

              <div className="card" style={{ overflowX: 'auto' }}>
                <table>
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Ticker</th>
                      <th>Action</th>
                      <th>Entry</th>
                      <th>Target</th>
                      <th>Curr</th>
                    </tr>
                  </thead>
                  <tbody>
                    <AnimatePresence>
                      {filteredPredictions.length > 0 ? (
                        filteredPredictions.map((pred) => (
                          <React.Fragment key={pred.id}>
                            <motion.tr
                              initial={{ opacity: 0 }}
                              animate={{ opacity: 1 }}
                              exit={{ opacity: 0 }}
                              onClick={() => {
                                handleRowClick(pred);
                                if (pred.ticker) {
                                  setInspectTicker(pred.ticker);
                                  // handling inspection automatically via effect could be nice, but simple click-to-fill first
                                }
                              }}
                              style={{ cursor: 'pointer', background: selectedPrediction?.id === pred.id ? 'rgba(59, 130, 246, 0.1)' : 'transparent' }}
                            >
                              <td style={{ color: '#94a3b8', fontSize: '0.8rem', whiteSpace: 'nowrap' }}>{pred.prediction_date}</td>
                              <td style={{ fontWeight: 'bold', color: '#60a5fa' }}>{pred.ticker || pred.company}</td>
                              <td>
                                <span className={`badge ${pred.action?.toLowerCase().includes('buy') ? 'buy' : 'sell'}`}>
                                  {pred.action}
                                </span>
                              </td>
                              <td>{pred.price_entry?.toFixed(2) || '-'}</td>
                              <td>{pred.price_exit?.toFixed(2) || '-'}</td>
                              <td style={{ color: pred.current_price > pred.price_entry ? '#10b981' : '#ef4444' }}>
                                {pred.current_price?.toFixed(2) || '-'}
                              </td>
                            </motion.tr>
                            {selectedPrediction?.id === pred.id && (
                              <tr>
                                <td colSpan="6" style={{ padding: '0', borderBottom: '1px solid #334155' }}>
                                  <motion.div
                                    initial={{ height: 0, opacity: 0 }}
                                    animate={{ height: 'auto', opacity: 1 }}
                                    style={{ background: '#0f172a', padding: '1rem' }}
                                  >
                                    <div style={{ display: 'flex', gap: '1rem', fontSize: '0.9rem', color: '#cbd5e1' }}>
                                      <div><strong>Rationale:</strong> {pred.rationale}</div>
                                      <div><strong>Confidence:</strong> {(pred.confidence * 100).toFixed(0)}%</div>
                                    </div>
                                  </motion.div>
                                </td>
                              </tr>
                            )}
                          </React.Fragment>
                        ))
                      ) : (
                        <tr>
                          <td colSpan="6" style={{ textAlign: 'center', padding: '2rem', color: '#64748b' }}>
                            {loading ? 'Loading predictions...' : 'No predictions found.'}
                          </td>
                        </tr>
                      )}
                    </AnimatePresence>
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          {/* Right Column: Stock Inspector */}
          <div className="card" style={{ height: 'fit-content' }}>
            <h2 style={{ fontSize: '1.25rem', fontWeight: 'bold', marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Search size={20} /> Market Inspector
            </h2>
            <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '1rem' }}>
              <input
                type="text"
                value={inspectTicker}
                onChange={(e) => setInspectTicker(e.target.value.toUpperCase())}
                onKeyDown={(e) => e.key === 'Enter' && handleInspect()}
                placeholder="ENTER TICKER (e.g. IBM)"
                className="input-search"
                style={{ flex: 1 }}
              />
              <button className="btn" onClick={handleInspect} disabled={inspectLoading}>
                {inspectLoading ? '...' : 'Go'}
              </button>
            </div>

            {inspectData.length > 0 ? (
              <div style={{ height: '300px', marginTop: '1rem' }}>
                <div style={{ marginBottom: '0.5rem', display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ fontWeight: 'bold', fontSize: '1.2rem' }}>{inspectTicker}</span>
                  <span style={{ color: inspectData[inspectData.length - 1].close > inspectData[0].close ? '#10b981' : '#ef4444' }}>
                    Running: {inspectData[inspectData.length - 1].close.toFixed(2)}
                  </span>
                </div>
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={inspectData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                    <XAxis dataKey="date" tick={{ fontSize: 10 }} stroke="#94a3b8" />
                    <YAxis domain={['auto', 'auto']} tick={{ fontSize: 10 }} stroke="#94a3b8" />
                    <Tooltip contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155', fontSize: '0.8rem' }} />
                    <Line type="monotone" dataKey="close" stroke="#3b82f6" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <div style={{ height: '200px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#64748b', textAlign: 'center' }}>
                {inspectLoading ? 'Fetching Alpha Vantage Data...' : 'Enter a ticker to see daily evolution.'}
              </div>
            )}
          </div>
        </div>



      </>
    );
  }

  const renderMarketScanner = () => {
    return (
      <div className="card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 'bold' }}>Market Scanner: Video Feed</h2>
          <div style={{ gap: '10px', display: 'flex' }}>
            <button onClick={loadVideos} className="btn" disabled={loadingVideos}>
              {loadingVideos ? 'Fetching Feed...' : 'Refresh Feed'}
            </button>
            <button onClick={processSelected} className="btn" style={{ background: '#10b981' }} disabled={selectedVideos.size === 0}>
              Process {selectedVideos.size} Selected
            </button>
          </div>
        </div>

        {availableVideos.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '2rem', color: '#64748b' }}>
            {loadingVideos ? 'Loading channel feeds...' : 'Click "Refresh Feed" to see available videos.'}
          </div>
        ) : (
          <table style={{ width: '100%' }}>
            <thead>
              <tr>
                <th style={{ width: '50px' }}>Select</th>
                <th>Date</th>
                <th>Title</th>
                <th>Channel</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {availableVideos.map(vid => (
                <tr key={vid.id}>
                  <td>
                    <input
                      type="checkbox"
                      checked={selectedVideos.has(vid)}
                      onChange={() => {
                        const newSet = new Set(selectedVideos);
                        if (newSet.has(vid)) newSet.delete(vid);
                        else newSet.add(vid);
                        setSelectedVideos(newSet);
                      }}
                    />
                  </td>
                  <td style={{ fontSize: '0.85rem', color: '#94a3b8' }}>{vid.date}</td>
                  <td style={{ fontWeight: '500' }}>{vid.title}</td>
                  <td style={{ fontSize: '0.85rem', color: '#60a5fa' }}>{vid.channel}</td>
                  <td>
                    <span style={{ fontSize: '0.75rem', padding: '2px 6px', borderRadius: '4px', background: '#334155' }}>
                      Available
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    )
  }

  const renderSettings = () => {
    return (
      <div className="card">
        <h2 style={{ fontSize: '1.25rem', fontWeight: 'bold', marginBottom: '1rem' }}>AI Configuration</h2>
        <div style={{ marginBottom: '1rem' }}>
          <label style={{ display: 'block', marginBottom: '0.5rem', color: '#94a3b8' }}>DeepSeek Extraction Prompt</label>
          <textarea
            value={promptValue}
            onChange={(e) => setPromptValue(e.target.value)}
            style={{
              width: '100%',
              height: '300px',
              background: '#0f172a',
              color: '#f8fafc',
              border: '1px solid #334155',
              borderRadius: '6px',
              padding: '1rem',
              fontFamily: 'monospace'
            }}
          />
        </div>
        <button onClick={savePrompt} className="btn">Save Configuration</button>
      </div>
    )
  }

  const loadVideos = async () => {
    setLoadingVideos(true);
    try {
      const res = await axios.get(`${API_URL}/channels/videos`);
      setAvailableVideos(res.data);
    } catch (e) {
      console.error(e);
    }
    setLoadingVideos(false);
  }

  const processSelected = async () => {
    for (const vid of selectedVideos) {
      try {
        await axios.post(`${API_URL}/video/process`, {
          video_id: vid.id,
          video_url: vid.url,
          title: vid.title
        });
      } catch (e) {
        console.error(e);
      }
    }
    setSelectedVideos(new Set());
    alert("Selected videos queued for processing");
  }

  const loadPrompt = async () => {
    try {
      const res = await axios.get(`${API_URL}/settings/prompt`);
      setPromptValue(res.data.value);
    } catch (e) {
      console.error(e);
    }
  }

  const savePrompt = async () => {
    try {
      await axios.post(`${API_URL}/settings/prompt`, { value: promptValue });
      alert("Prompt updated successfully");
    } catch (e) {
      console.error(e);
      alert("Failed to update prompt");
    }
  }

  useEffect(() => {
    if (activeTab === 'settings') loadPrompt();
  }, [activeTab]);

  return (
    <div className="layout">
      {/* Header */}
      <header>
        <div className="container header-content">
          <div className="brand">
            <BarChart2 className="icon" size={24} color="#3b82f6" />
            <span>Iturralde <span style={{ color: 'var(--accent-primary)' }}>Analytics</span></span>
          </div>

          <nav style={{ display: 'flex', gap: '1rem', marginLeft: '2rem' }}>
            <button onClick={() => setActiveTab('dashboard')} className={activeTab === 'dashboard' ? 'btn' : 'btn-ghost'} style={activeTab === 'dashboard' ? {} : { color: '#94a3b8' }}>Dashboard</button>
            <button onClick={() => setActiveTab('scanner')} className={activeTab === 'scanner' ? 'btn' : 'btn-ghost'} style={activeTab === 'scanner' ? {} : { color: '#94a3b8' }}>Scanner</button>
            <button onClick={() => setActiveTab('settings')} className={activeTab === 'settings' ? 'btn' : 'btn-ghost'} style={activeTab === 'settings' ? {} : { color: '#94a3b8' }}>Config</button>
          </nav>

          <button
            onClick={handleScan}
            disabled={scanning}
            className="btn"
            style={{ marginLeft: 'auto' }}
          >
            <RefreshCw className={scanning || pendingCount > 0 ? 'spin' : ''} size={16} />
            {scanning || pendingCount > 0 ? `Processing ${pendingCount} videos...` : 'Auto Scan'}
          </button>
        </div>
      </header>

      <main className="container main-content">
        {activeTab === 'dashboard' && renderDashboard()}
        {activeTab === 'scanner' && renderMarketScanner()}
        {activeTab === 'settings' && renderSettings()}
      </main>

      {/* Tooltip styles injection */}
      <style>{`.group:hover .tooltip-text { display: block !important; }`}</style>
    </div>
  );
}


function StatCard({ title, value, subtext, icon }) {
  return (
    <motion.div
      whileHover={{ y: -4 }}
      className="card stat-card"
    >
      <div>
        <div style={{ fontSize: '0.875rem', color: '#94a3b8', marginBottom: '0.25rem' }}>{title}</div>
        <div className="stat-value">{value}</div>
        {subtext && <div style={{ fontSize: '0.75rem', color: '#10b981', marginTop: '0.25rem' }}>{subtext}</div>}
      </div>
      <div style={{ padding: '0.75rem', background: 'var(--bg-primary)', borderRadius: '8px' }}>
        {React.cloneElement(icon, { size: 24 })}
      </div>
    </motion.div>
  );
}

export default App;
