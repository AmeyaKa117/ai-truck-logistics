// SAVE THIS AS: U:\Ricardo Project\frontend\src\App.js
// DELETE everything in the default App.js and paste this

import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './App.css';

const API_URL = 'http://localhost:8000';

function App() {
  const [currentView, setCurrentView] = useState('dashboard');
  const [inspections, setInspections] = useState([]);
  const [stats, setStats] = useState({});
  const [selectedInspection, setSelectedInspection] = useState(null);

  useEffect(() => {
    fetchInspections();
    fetchStats();
  }, []);

  const fetchInspections = async () => {
    try {
      const response = await axios.get(`${API_URL}/api/inspections`);
      setInspections(response.data.inspections);
    } catch (error) {
      console.error('Error fetching inspections:', error);
    }
  };

  const fetchStats = async () => {
    try {
      const response = await axios.get(`${API_URL}/api/stats`);
      setStats(response.data);
    } catch (error) {
      console.error('Error fetching stats:', error);
    }
  };

  return (
    <div className="App">
      <Header currentView={currentView} setCurrentView={setCurrentView} />
      
      <div className="main-content">
        {currentView === 'dashboard' && (
          <Dashboard 
            stats={stats} 
            inspections={inspections}
            onSelectInspection={setSelectedInspection}
            setCurrentView={setCurrentView}
          />
        )}
        {currentView === 'inspect' && (
          <InspectionView 
            onInspectionComplete={() => {
              fetchInspections();
              fetchStats();
              setCurrentView('dashboard');
            }}
          />
        )}
        {currentView === 'details' && selectedInspection && (
          <InspectionDetails 
            inspectionId={selectedInspection}
            onBack={() => setCurrentView('dashboard')}
          />
        )}
      </div>
    </div>
  );
}

function Header({ currentView, setCurrentView }) {
  return (
    <header className="header">
      <div className="header-content">
        <h1>🚚 Truck Damage Detection System</h1>
        <nav>
          <button 
            className={currentView === 'dashboard' ? 'active' : ''}
            onClick={() => setCurrentView('dashboard')}
          >
            Dashboard
          </button>
          <button 
            className={currentView === 'inspect' ? 'active' : ''}
            onClick={() => setCurrentView('inspect')}
          >
            New Inspection
          </button>
        </nav>
      </div>
    </header>
  );
}

function Dashboard({ stats, inspections, onSelectInspection, setCurrentView }) {
  const recentInspections = inspections.slice(0, 5);
  
  return (
    <div className="dashboard">
      <div className="stats-grid">
        <StatCard 
          title="Total Inspections" 
          value={stats.total_inspections || 0}
          icon="📊"
        />
        <StatCard 
          title="Completed" 
          value={stats.completed_inspections || 0}
          icon="✅"
        />
        <StatCard 
          title="Damage Found" 
          value={stats.inspections_with_damage || 0}
          icon="⚠️"
        />
        <StatCard 
          title="Damage Rate" 
          value={`${(stats.damage_rate || 0).toFixed(1)}%`}
          icon="📈"
        />
      </div>

      <div className="recent-inspections">
        <h2>Recent Inspections</h2>
        {recentInspections.length > 0 ? (
          <table>
            <thead>
              <tr>
                <th>Truck ID</th>
                <th>License Plate</th>
                <th>Timestamp</th>
                <th>Status</th>
                <th>Damages</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {recentInspections.map((inspection) => (
                <tr key={inspection.id}>
                  <td>{inspection.truck_id}</td>
                  <td>{inspection.license_plate}</td>
                  <td>{new Date(inspection.timestamp).toLocaleString()}</td>
                  <td>
                    <span className={`status ${inspection.status}`}>
                      {inspection.status}
                    </span>
                  </td>
                  <td>
                    {inspection.damages?.new_damages > 0 ? (
                      <span className="damage-alert">
                        {inspection.damages.new_damages} new
                      </span>
                    ) : (
                      <span className="no-damage">None</span>
                    )}
                  </td>
                  <td>
                    <button 
                      onClick={() => {
                        onSelectInspection(inspection.truck_id);
                        setCurrentView('details');
                      }}
                    >
                      View
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p>No inspections yet. Click "New Inspection" to start!</p>
        )}
      </div>
    </div>
  );
}

function StatCard({ title, value, icon }) {
  return (
    <div className="stat-card">
      <div className="stat-icon">{icon}</div>
      <div className="stat-content">
        <h3>{title}</h3>
        <p className="stat-value">{value}</p>
      </div>
    </div>
  );
}

function InspectionView({ onInspectionComplete }) {
  const [step, setStep] = useState('before');
  const [inspectionId, setInspectionId] = useState(null);
  const [beforeImage, setBeforeImage] = useState(null);
  const [afterImage, setAfterImage] = useState(null);
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleBeforeUpload = async (file) => {
    setLoading(true);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await axios.post(`${API_URL}/api/upload/before`, formData);
      setInspectionId(response.data.inspection_id);
      setBeforeImage(URL.createObjectURL(file));
      setStep('after');
      alert(`Truck ${response.data.license_plate} checked in. Initial damages: ${response.data.initial_damages}`);
    } catch (error) {
      console.error('Error uploading before image:', error);
      alert('Error uploading image. Make sure backend is running!');
    } finally {
      setLoading(false);
    }
  };

  const handleAfterUpload = async (file) => {
    setLoading(true);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await axios.post(
        `${API_URL}/api/upload/after/${inspectionId}`, 
        formData
      );
      setAfterImage(URL.createObjectURL(file));
      setResults(response.data);
      setStep('results');
    } catch (error) {
      console.error('Error uploading after image:', error);
      alert('Error uploading image');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="inspection-view">
      <div className="inspection-steps">
        <div className={`step ${step === 'before' ? 'active' : ''}`}>
          1. Before Image
        </div>
        <div className={`step ${step === 'after' ? 'active' : ''}`}>
          2. After Image
        </div>
        <div className={`step ${step === 'results' ? 'active' : ''}`}>
          3. Results
        </div>
      </div>

      {step === 'before' && (
        <ImageUpload 
          title="Upload BEFORE Image"
          description="Take or upload a photo of the truck before departure"
          onUpload={handleBeforeUpload}
          loading={loading}
        />
      )}

      {step === 'after' && (
        <ImageUpload 
          title="Upload AFTER Image"
          description="Take or upload a photo of the truck after return"
          onUpload={handleAfterUpload}
          loading={loading}
        />
      )}

      {step === 'results' && results && (
        <InspectionResults 
          results={results}
          beforeImage={beforeImage}
          afterImage={afterImage}
          onComplete={onInspectionComplete}
        />
      )}
    </div>
  );
}

function ImageUpload({ title, description, onUpload, loading }) {
  const [dragActive, setDragActive] = useState(false);
  const [preview, setPreview] = useState(null);

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFile(e.dataTransfer.files[0]);
    }
  };

  const handleChange = (e) => {
    e.preventDefault();
    if (e.target.files && e.target.files[0]) {
      handleFile(e.target.files[0]);
    }
  };

  const handleFile = (file) => {
    setPreview(URL.createObjectURL(file));
    onUpload(file);
  };

  return (
    <div className="image-upload">
      <h2>{title}</h2>
      <p>{description}</p>
      
      <div 
        className={`upload-area ${dragActive ? 'drag-active' : ''}`}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
      >
        {preview ? (
          <img src={preview} alt="Preview" className="preview-image" />
        ) : (
          <div className="upload-prompt">
            <p>📷</p>
            <p>Drag and drop an image here or</p>
            <label className="upload-button">
              Choose File
              <input 
                type="file" 
                accept="image/*" 
                onChange={handleChange}
                disabled={loading}
              />
            </label>
          </div>
        )}
        
        {loading && <div className="loading">Processing...</div>}
      </div>
    </div>
  );
}

function InspectionResults({ results, beforeImage, afterImage, onComplete }) {
  const hasNewDamage = results.new_damages > 0;
  
  return (
    <div className="inspection-results">
      <div className={`alert ${hasNewDamage ? 'alert-danger' : 'alert-success'}`}>
        {hasNewDamage ? (
          <>
            <h2>⚠️ New Damage Detected!</h2>
            <p>{results.new_damages} new damage(s) found on the truck</p>
          </>
        ) : (
          <>
            <h2>✅ No New Damage</h2>
            <p>Truck returned in same condition</p>
          </>
        )}
      </div>

      <div className="comparison-view">
        <div className="image-compare">
          <div className="compare-image">
            <h3>Before</h3>
            <img src={beforeImage} alt="Before" />
            <p>Damages: {results.before_damages}</p>
          </div>
          <div className="compare-image">
            <h3>After</h3>
            <img src={afterImage} alt="After" />
            <p>Damages: {results.after_damages}</p>
          </div>
        </div>
      </div>

      {hasNewDamage && results.damage_details && (
        <div className="damage-details">
          <h3>Damage Details</h3>
          <ul>
            {results.damage_details.map((damage, idx) => (
              <li key={idx}>
                Type: {damage.type} | Severity: {damage.severity} | 
                Confidence: {(damage.confidence * 100).toFixed(0)}%
              </li>
            ))}
          </ul>
        </div>
      )}

      <button className="complete-button" onClick={onComplete}>
        Complete Inspection
      </button>
    </div>
  );
}

function InspectionDetails({ inspectionId, onBack }) {
  const [details, setDetails] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchDetails = async () => {
      try {
        const response = await axios.get(`${API_URL}/api/inspection/${inspectionId}`);
        setDetails(response.data);
      } catch (error) {
        console.error('Error fetching details:', error);
      } finally {
        setLoading(false);
      }
    };
    
    fetchDetails();
  }, [inspectionId]);

  if (loading) return <div>Loading...</div>;
  if (!details) return <div>No details found</div>;

  return (
    <div className="inspection-details">
      <button onClick={onBack}>← Back to Dashboard</button>
      
      <h2>Inspection Details</h2>
      
      <div className="details-grid">
        <div className="detail-item">
          <strong>Truck ID:</strong> {details.truck_id}
        </div>
        <div className="detail-item">
          <strong>License Plate:</strong> {details.license_plate}
        </div>
        <div className="detail-item">
          <strong>Timestamp:</strong> {new Date(details.timestamp).toLocaleString()}
        </div>
        <div className="detail-item">
          <strong>Status:</strong> {details.status}
        </div>
      </div>

      {details.image_before && details.image_after && (
        <div className="detail-images">
          <div className="detail-image">
            <h3>Before</h3>
            <img src={`data:image/png;base64,${details.image_before}`} alt="Before" />
          </div>
          <div className="detail-image">
            <h3>After</h3>
            <img src={`data:image/png;base64,${details.image_after}`} alt="After" />
          </div>
        </div>
      )}
    </div>
  );
}

export default App;