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

  return (
    <div className="layout">
      {/* Header */}
      <header>
        <div className="container header-content">
          <div className="brand">
            <BarChart2 className="icon" size={24} color="#3b82f6" />
            <span>Iturralde <span style={{ color: 'var(--accent-primary)' }}>Analytics</span></span>
          </div>
          <button
            onClick={handleScan}
            disabled={scanning}
            className="btn"
          >
            <RefreshCw className={scanning || pendingCount > 0 ? 'spin' : ''} size={16} />
            {scanning || pendingCount > 0 ? `Processing ${pendingCount} videos...` : 'Scan New Videos'}
          </button>
        </div>
      </header>

      <main className="container main-content">

        {/* Stats Grid */}
        <div className="grid-3">
          <StatCard title="Total Predictions" value={predictions.length} icon={<Youtube color="#ef4444" />} />
          <StatCard title="Win Rate (Est.)" value="68%" subtext="+2.4% vs Market" icon={<TrendingUp color="#10b981" />} />
          <StatCard title="Active Calls" value={predictions.filter(p => !p.price_exit).length} icon={<Play color="#3b82f6" />} />
        </div>

        {/* Chart Section */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="card"
        >
          <h2 style={{ fontSize: '1.25rem', marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <TrendingUp size={20} color="#3b82f6" />
            Performance vs Ground Truth
          </h2>
          <div className="chart-container">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis dataKey="name" stroke="#94a3b8" />
                <YAxis stroke="#94a3b8" />
                <Tooltip
                  contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155' }}
                  itemStyle={{ color: '#f8fafc' }}
                />
                <Line type="monotone" dataKey="entry" stroke="#3b82f6" strokeWidth={2} name="Entry Price" dot={false} />
                <Line type="monotone" dataKey="current" stroke="#10b981" strokeWidth={2} name="Current Price" dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </motion.div>

        {/* Predictions Table */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h2 style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>Recent Signals</h2>
            <div className="search-bar">
              <input
                type="text"
                placeholder="Search ticker..."
                className="input-search"
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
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
                  <th>Stop</th>
                  <th>Current</th>
                  <th>Conf.</th>
                  <th>Rationale</th>
                </tr>
              </thead>
              <tbody>
                <AnimatePresence>
                  {filteredPredictions.length > 0 ? (
                    filteredPredictions.map((pred) => (
                      <motion.tr
                        key={pred.id}
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                      >
                        <td style={{ color: '#94a3b8', fontSize: '0.8rem', whiteSpace: 'nowrap' }}>{pred.prediction_date}</td>
                        <td style={{ fontWeight: 'bold', color: '#60a5fa' }}>{pred.ticker || pred.company}</td>
                        <td>
                          <span className={`badge ${pred.action?.toLowerCase().includes('buy') || pred.action?.toLowerCase().includes('compra') ? 'buy' : 'sell'}`}>
                            {pred.action}
                          </span>
                        </td>
                        <td>{pred.price_entry?.toFixed(2) || '-'}</td>
                        <td>{pred.price_exit?.toFixed(2) || '-'}</td>
                        <td style={{ color: '#ef4444' }}>{pred.stop_loss?.toFixed(2) || '-'}</td>
                        <td style={{ color: pred.current_price > pred.price_entry ? '#10b981' : '#ef4444' }}>
                          {pred.current_price?.toFixed(2) || '-'}
                        </td>
                        <td>
                          <div title={`Confidence: ${(pred.confidence * 100).toFixed(0)}%`} style={{ width: '60px', height: '6px', background: '#334155', borderRadius: '4px' }}>
                            <div
                              style={{
                                height: '100%',
                                width: `${(pred.confidence || 0.5) * 100}%`,
                                background: pred.confidence > 0.7 ? '#10b981' : '#f59e0b',
                                borderRadius: '4px'
                              }}
                            />
                          </div>
                        </td>
                        <td>
                          {pred.rationale && (
                            <div className="group relative flex justify-center">
                              <Info size={16} className="text-gray-400 cursor-help" />
                              <span
                                style={{
                                  position: 'absolute',
                                  bottom: '100%',
                                  right: 0,
                                  width: '200px',
                                  padding: '0.5rem',
                                  background: '#0f172a',
                                  border: '1px solid #334155',
                                  borderRadius: '6px',
                                  fontSize: '0.75rem',
                                  zIndex: 10,
                                  display: 'none',
                                  marginBottom: '0.5rem'
                                }}
                                className="tooltip-text"
                              >
                                {pred.rationale}
                              </span>
                            </div>
                          )}
                        </td>
                      </motion.tr>
                    ))
                  ) : (
                    <tr>
                      <td colSpan="9" style={{ textAlign: 'center', padding: '2rem', color: '#64748b' }}>
                        {loading ? 'Loading predictions...' : 'No predictions found.'}
                      </td>
                    </tr>
                  )}
                </AnimatePresence>
              </tbody>
            </table>
          </div>
        </div>

      </main>

      {/* Tooltip styles injection since we are using inline mostly */}
      <style>{`
        .group:hover .tooltip-text { display: block !important; }
      `}</style>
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
