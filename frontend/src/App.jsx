import React, { useState, useMemo } from 'react';
import { useDropzone } from 'react-dropzone';
import axios from 'axios';
import { MapPin, CheckCircle, Search, Filter, Briefcase, IndianRupee } from 'lucide-react'; 

function App() {
  const [activeFeature, setActiveFeature] = useState(null);
  const [parsedData, setParsedData] = useState(null);
  const [editableData, setEditableData] = useState(null);
  const [jobMatches, setJobMatches] = useState(null);
  const [gapAnalysis, setGapAnalysis] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [candidateId, setCandidateId] = useState(null);
  
  const [saving, setSaving] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState(false);
  const [saveError, setSaveError] = useState(null);
  const [validationErrors, setValidationErrors] = useState({});

  // --- FILTER STATES ---
  const [applying, setApplying] = useState(null); 
  const [appliedJobs, setAppliedJobs] = useState(new Set()); 
  const [visibleCount, setVisibleCount] = useState(5); 
  const [searchQuery, setSearchQuery] = useState('');
  const [showFilters, setShowFilters] = useState(false);
  const [salaryFilter, setSalaryFilter] = useState(0);
  const [selectedLocations, setSelectedLocations] = useState([]);
  const [experienceFilter, setExperienceFilter] = useState([]);
  const [selectedCompanies, setSelectedCompanies] = useState([]);

  // --- ENHANCED FILTER LOGIC ---
  const filteredJobs = useMemo(() => {
    if (!jobMatches?.matches) return [];

    return jobMatches.matches.filter(job => {
      const title = (job.title || "").toLowerCase();
      const company = (job.company || "").toLowerCase();
      const location = (job.location || "").toLowerCase();
      const expLevel = (job.experience_required || "").toLowerCase();
      const query = searchQuery.toLowerCase();

      const matchesSearch = !searchQuery || title.includes(query) || company.includes(query);
      const jobMax = (job.salary_range && job.salary_range.length > 1) ? job.salary_range[1] : (job.salary_range?.[0] || 0);
      const matchesSalary = jobMax >= salaryFilter;
      
      const matchesLocation = selectedLocations.length === 0 || 
        selectedLocations.some(loc => location.includes(loc.toLowerCase()));

      const matchesExp = experienceFilter.length === 0 || 
        experienceFilter.some(exp => expLevel.includes(exp.toLowerCase()));

      const matchesCompany = selectedCompanies.length === 0 || 
        selectedCompanies.some(comp => company.toLowerCase().includes(comp.toLowerCase()));

      return matchesSearch && matchesSalary && matchesLocation && matchesExp && matchesCompany;
    });
  }, [jobMatches, searchQuery, salaryFilter, selectedLocations, experienceFilter]);

  const onDrop = async (acceptedFiles) => {
    const file = acceptedFiles[0];
    if (!file) return;

    setLoading(true);
    setError(null);
    setParsedData(null);
    setJobMatches(null);
    setGapAnalysis(null);
    setUploadProgress(0);
    setActiveFeature(null);
    setSaveSuccess(false);
    setVisibleCount(5); 

    const formData = new FormData();
    formData.append('file', file);

    try {
      const progressInterval = setInterval(() => {
        setUploadProgress(prev => Math.min(prev + 10, 90));
      }, 100);

      const response = await axios.post('http://localhost:8000/api/v1/resumes/parse', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });

      clearInterval(progressInterval);
      setUploadProgress(100);

      setParsedData(response.data);
      setEditableData({
        name: response.data.name || '',
        email: response.data.email || '',
        phone: response.data.phone || '',
        skills: response.data.skills || [],
        experience_years: response.data.experience_years || 1.0,
        target_role: response.data.title || 'Software Engineer',
        target_location: response.data.location || 'Remote',
        expected_salary: 800000
      });

      await fetchAdditionalData(response.data);

    } catch (err) {
      setError(err.response ? err.response.data.detail : 'An error occurred');
      setUploadProgress(0);
    } finally {
      setLoading(false);
    }
  };

  const toggleFilter = (item, currentArray, setFunction) => {
  if (currentArray.includes(item)) {
    setFunction(currentArray.filter(i => i !== item));
  } else {
    setFunction([...currentArray, item]);
  }
  };

  const fetchAdditionalData = async (parsedData) => {
    try {
      const candidateProfile = {
        skills: parsedData.skills,
        experience_years: parsedData.experience_years,
        education: parsedData.education,
        preferred_locations: ['Bangalore', 'Mumbai', 'Pune'],
        preferred_roles: ['Software Engineer', 'Backend Developer'],
        expected_salary: 800000,
      };

      // 1. Fetch the raw job inventory from the DB
      const jobsResponse = await axios.get('http://localhost:8000/api/v1/jobs/');
      const jobs = jobsResponse.data;

      // 2. Post to Matching Engine to get ranked scores for this specific user
      const matchResponse = await axios.post('http://localhost:8000/api/v1/jobs/match', {
        candidate: candidateProfile,
        jobs: jobs,
        candidate_id: candidateId 
      });

      // 3. Update the Job Matches state (The Matcher View uses this)
      setJobMatches(matchResponse.data);

      // --- GAP ANALYSIS REMOVED FROM HERE ---
      // We no longer analyze a "Senior Software Engineer" by default.
      // Analysis now happens inside the Matcher View via the "Analyze Skill Gap" button.

    } catch (err) {
      console.error('Error fetching initial matches:', err);
    }
  };

  const handleApply = async (jobId, company) => {
    if (!candidateId) {
        alert("⚠️ Please Go to 'Resume Analysis' and click 'Confirm & Save Profile' first.");
        return;
    }

    setApplying(jobId);
    try {
        await axios.post('http://localhost:8000/api/v1/jobs/apply', {
            candidate_id: candidateId,
            job_id: jobId
        });

        setAppliedJobs(prev => new Set(prev).add(jobId));
        
        setJobMatches(prev => ({
            ...prev,
            matches: prev.matches.map(job => 
                job.job_id === jobId ? { ...job, already_applied: true } : job
            )
        }));
    } catch (err) {
        alert("Failed to apply. Check console for details.");
        console.error(err);
    } finally {
        setApplying(null);
    }
  };

  const handleShowMore = () => {
    setVisibleCount(prev => prev + 5);
  };

  const validateForm = () => {
    const errors = {};
    if (!editableData.name || editableData.name.trim().length < 2) errors.name = "Name must be at least 2 characters";
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!editableData.email || !emailRegex.test(editableData.email)) errors.email = "Please enter a valid email address";
    const phoneDigits = editableData.phone?.replace(/\D/g, '');
    if (!phoneDigits || phoneDigits.length < 10) errors.phone = "Phone number must be at least 10 digits";
    const validSkills = editableData.skills.filter(s => s.trim().length > 0);
    if (validSkills.length === 0) errors.skills = "At least one skill is required";
    if (editableData.experience_years < 0 || editableData.experience_years > 50) errors.experience_years = "Experience must be between 0 and 50 years";
    
    setValidationErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSave = async () => {
    setSaveError(null);
    setSaveSuccess(false);
    if (!validateForm()) {
      setSaveError("Please fix the validation errors before saving");
      return;
    }
    setSaving(true);
    try {
      const cleanedSkills = editableData.skills.filter(s => s.trim().length > 0);
      const payload = {
        name: editableData.name.trim(),
        email: editableData.email.trim(),
        phone: editableData.phone.trim(),
        skills: cleanedSkills,
        experience_years: parseFloat(editableData.experience_years)
      };
      
      const response = await axios.post('http://localhost:8000/api/v1/resumes/save', payload);
      
      setCandidateId(response.data.candidate_id);
      setSaveSuccess(true);
      setSaveError(null);
      setParsedData(prev => ({
        ...prev,
        name: payload.name,
        email: payload.email,
        phone: payload.phone,
        skills: payload.skills,
        experience_years: payload.experience_years,
        confidence_scores: prev.confidence_scores,
        raw_text: prev.raw_text
      }));
      setTimeout(() => setSaveSuccess(false), 5000);
      
    } catch (err) {
      console.error('Save error:', err);
      if (err.response?.data?.detail) {
        setSaveError(err.response.data.detail.errors ? err.response.data.detail.errors.join(', ') : err.response.data.detail);
      } else {
        setSaveError('Failed to save profile. Please try again.');
      }
    } finally {
      setSaving(false);
    }
  };

  const { getRootProps, getInputProps, isDragActive } = useDropzone({ 
      onDrop,
      accept: {
          'application/pdf': ['.pdf'],
          'image/jpeg': ['.jpeg', '.jpg'],
          'image/png': ['.png'],
          'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'] 
      }
  });
  
  const handleFieldChange = (field, value) => {
    setEditableData(prev => ({ ...prev, [field]: value }));
    if (validationErrors[field]) {
      setValidationErrors(prev => { const newErrors = { ...prev }; delete newErrors[field]; return newErrors; });
    }
  };
  const handleSkillChange = (index, value) => {
    const newSkills = [...editableData.skills]; newSkills[index] = value; setEditableData(prev => ({ ...prev, skills: newSkills }));
  };
  const addSkill = () => { setEditableData(prev => ({ ...prev, skills: [...prev.skills, ''] })); };
  const removeSkill = (index) => {
    const newSkills = editableData.skills.filter((_, i) => i !== index); setEditableData(prev => ({ ...prev, skills: newSkills }));
  };
  const getConfidenceClass = (score) => {
    if (score < 70) return 'low-confidence'; if (score < 90) return 'medium-confidence'; return 'high-confidence';
  };

  const features = [
    { id: 'parser', title: 'Resume Analysis', description: 'View and edit your parsed resume data with confidence scores', enabled: !!parsedData },
    { id: 'matcher', title: 'Job Matches', description: 'Discover jobs that match your skills and experience', enabled: !!jobMatches, count: jobMatches?.matches?.length || 0 },
    
  ];

  if (!activeFeature) {
    return (
      <div className="App landing-page">
        <header className="App-header">
          <h1>Wevolve Career Architect</h1>
          <p>AI-Powered Career Planning & Job Matching Platform</p>
        </header>

        <main className="upload-first-container">
          <div className="upload-section">
            <h2>Upload Your Resume to Get Started</h2>
            <p className="upload-subtitle">Our AI will analyze your resume and unlock all features below</p>
            <div {...getRootProps()} className={`dropzone-main ${isDragActive ? 'active' : ''}`}>
              <input {...getInputProps()} />
              {loading ? (
                <div className="loading-container">
                  <div className="spinner"></div>
                  <p>Analyzing your resume...</p>
                  <div className="progress-bar"><div className="progress-fill" style={{ width: `${uploadProgress}%` }}></div></div>
                  <p className="progress-text">{uploadProgress}%</p>
                </div>
              ) : parsedData ? (
                <div className="upload-success">
                  <div className="success-icon">✓</div>
                  <p className="success-title">Resume Uploaded Successfully!</p>
                  <p className="success-name">{parsedData.name}</p>
                  <p className="success-details">{parsedData.skills?.length} skills • {parsedData.experience_years} years experience</p>
                  <button className="reupload-btn" onClick={(e) => { e.stopPropagation(); setParsedData(null); setJobMatches(null); setGapAnalysis(null); setSaveSuccess(false); }}>Upload Different Resume</button>
                </div>
              ) : (
                <div className="upload-prompt">
                  <p className="upload-main-text">{isDragActive ? 'Drop your resume here...' : 'Drag & drop your resume'}</p>
                  <p className="upload-sub-text">or click to browse</p>
                  <p className="upload-hint">PDF, DOCX, JPG, PNG • Max 10MB</p>
                </div>
              )}
            </div>
            {error && <div className="error">{error}</div>}
          </div>

          <div className="features-section">
            <h2 className="features-title">{parsedData ? 'Available Features' : 'Features (Upload resume to unlock)'}</h2>
            <div className="features-grid">
              {features.map((feature) => (
                <div key={feature.id} className={`feature-card ${feature.enabled ? 'enabled' : 'disabled'}`} onClick={() => feature.enabled && setActiveFeature(feature.id)}>
                  <div className="feature-header">
                    {!feature.enabled && <span className="lock-icon">🔒</span>}
                  </div>
                  <h3>{feature.title}</h3>
                  <p>{feature.description}</p>
                  {feature.enabled && (
                    <div className="feature-stats">
                      {feature.id === 'matcher' && feature.count > 0 && <span className="stat-badge">{feature.count} jobs found</span>}
                      {feature.id === 'gap-analysis' && feature.score !== undefined && <span className="stat-badge">{Math.round(feature.score)}% ready</span>}
                      {feature.id === 'parser' && parsedData && <span className="stat-badge">{Math.round(parsedData.confidence_scores.overall)}% confidence</span>}
                    </div>
                  )}
                  <button className={`feature-btn ${feature.enabled ? '' : 'disabled'}`}>{feature.enabled ? 'View Details →' : 'Upload to Unlock'}</button>
                </div>
              ))}
            </div>
          </div>
        </main>
      </div>
    );
  }

  return (
    <div className="App">
      <header className="App-header">
        <div className="header-content">
          <button className="back-btn" onClick={() => setActiveFeature(null)}>← Back to Dashboard</button>
          <div>
            <h1>
              {activeFeature === 'parser' && 'Resume Analysis'}
              {activeFeature === 'matcher' && 'Job Matches'}
              {activeFeature === 'gap-analysis' && 'Career Gap Analysis'}
            </h1>
            <p className="header-subtitle">{parsedData?.name}</p>
          </div>
        </div>
      </header>

      <main>
        {/* RESUME PARSER VIEW */}
        {activeFeature === 'parser' && parsedData && editableData && (
          <div className="results-container">
            <div className="parsed-data">
              <h2>Extracted Profile (Editable)</h2>
              {saveSuccess && <div className="success-message">✅ Profile saved successfully! Candidate ID: {candidateId}</div>}
              {saveError && <div className="error">❌ {saveError}</div>}
              
              <div className="confidence-overview">
                <h3>Parsing Confidence</h3>
                <div className="confidence-grid">
                  {Object.entries(parsedData.confidence_scores).map(([field, score]) => (
                    <div key={field} className={`confidence-badge ${getConfidenceClass(score)}`}>
                      <span className="confidence-label">{field}</span><span className="confidence-value">{Math.round(score)}%</span>
                    </div>
                  ))}
                </div>
              </div>

              <form className="edit-form" onSubmit={(e) => e.preventDefault()}>
                <div className="form-group">
                  <label>Name * {parsedData.confidence_scores.name < 70 && <span className="warning-badge">⚠ Low confidence</span>}</label>
                  <input type="text" value={editableData.name} onChange={(e) => handleFieldChange('name', e.target.value)} required />
                  {validationErrors.name && <span className="validation-error">{validationErrors.name}</span>}
                </div>
                <div className="form-group">
                  <label>Email *</label>
                  <input type="email" value={editableData.email} onChange={(e) => handleFieldChange('email', e.target.value)} required />
                  {validationErrors.email && <span className="validation-error">{validationErrors.email}</span>}
                </div>
                <div className="form-group">
                  <label>Phone *</label>
                  <input type="tel" value={editableData.phone} onChange={(e) => handleFieldChange('phone', e.target.value)} required />
                  {validationErrors.phone && <span className="validation-error">{validationErrors.phone}</span>}
                </div>
                <div className="form-group">
                  <label>Experience (Years) *</label>
                  <input type="number" step="0.5" value={editableData.experience_years} onChange={(e) => handleFieldChange('experience_years', parseFloat(e.target.value))} required />
                </div>
                <div className="form-group">
                  <label>Skills *</label>
                  <div className="skills-list">
                    {editableData.skills.map((skill, index) => (
                      <div key={index} className="skill-input-group">
                        <input type="text" value={skill} onChange={(e) => handleSkillChange(index, e.target.value)} placeholder="Enter skill" />
                        <button type="button" onClick={() => removeSkill(index)} className="btn-remove">✕</button>
                      </div>
                    ))}
                    <button type="button" onClick={addSkill} className="btn-add-skill">+ Add Skill</button>
                  </div>
                </div>
                <button type="button" onClick={handleSave} className="btn-save" disabled={saving}>{saving ? '💾 Saving...' : '✓ Confirm & Save Profile'}</button>
              </form>
            </div>
            <div className="resume-preview">
              <h2>Original Resume Text</h2>
              <div className="preview-box"><pre>{parsedData.raw_text}</pre></div>
            </div>
          </div>
        )}

        {/* --- ENHANCED JOB MATCHER VIEW --- */}
        {activeFeature === 'matcher' && jobMatches && (
          <div className="results-container single-column">
            <div className="job-matches full-width">
              
              {/* --- ADVANCED FILTERS --- */}
              <div style={{ marginBottom: '30px', padding: '20px', backgroundColor: 'white', borderRadius: '12px', boxShadow: '0 2px 10px rgba(0,0,0,0.05)' }}>
                <div style={{ display: 'flex', gap: '10px', marginBottom: '15px' }}>
                  <div style={{ position: 'relative', flex: 1 }}>
                    <Search size={18} style={{ position: 'absolute', left: '12px', top: '12px', color: '#666' }}/>
                    <input 
                      type="text" 
                      placeholder="Search roles or companies..." 
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      style={{ width: '100%', padding: '12px 12px 12px 40px', borderRadius: '8px', border: '1px solid #eee', fontSize: '1rem' }}
                    />
                  </div>
                  <button 
                    onClick={() => setShowFilters(!showFilters)}
                    style={{ padding: '0 20px', borderRadius: '8px', border: '1px solid #ddd', background: showFilters ? '#f0f7ff' : 'white', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '8px', fontWeight: '500' }}
                  >
                    <Filter size={18} /> {showFilters ? 'Hide Filters' : 'More Filters'}
                  </button>
                </div>

                {showFilters && (
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '20px', paddingTop: '15px', borderTop: '1px solid #f0f0f0' }}>
                    {/* Salary Filter (Keep existing) */}
                    <div>
                      <label style={{ fontWeight: '600', display: 'flex', alignItems: 'center', gap: '5px', marginBottom: '10px', fontSize: '0.85rem' }}>
                        <IndianRupee size={14}/> Min Salary: ₹{(salaryFilter / 100000).toFixed(1)} LPA
                      </label>
                      <input type="range" min="0" max="5000000" step="100000" value={salaryFilter} onChange={(e) => setSalaryFilter(Number(e.target.value))} style={{ width: '100%' }} />
                    </div>

                    {/* NEW: Experience Multi-Select Pills */}
                    <div>
                      <label style={{ fontWeight: '600', display: 'flex', alignItems: 'center', gap: '5px', marginBottom: '10px', fontSize: '0.85rem' }}>
                        <Briefcase size={14}/> Experience Levels
                      </label>
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                        {['Entry', 'Mid', 'Senior', 'Director'].map(level => {
                          const isSelected = experienceFilter.includes(level);
                          return (
                            <button key={level} onClick={() => toggleFilter(level, experienceFilter, setExperienceFilter)}
                              style={{ padding: '4px 10px', borderRadius: '15px', fontSize: '0.75rem', cursor: 'pointer', border: '1px solid', borderColor: isSelected ? '#007bff' : '#ddd', background: isSelected ? '#eef6ff' : 'white', color: isSelected ? '#007bff' : '#666' }}
                            >{level}</button>
                          );
                        })}
                      </div>
                    </div>

                    {/* NEW: Company Multi-Select Pills */}
                    <div>
                      <label style={{ fontWeight: '600', display: 'flex', alignItems: 'center', gap: '5px', marginBottom: '10px', fontSize: '0.85rem' }}>
                        <Filter size={14}/> Top Companies
                      </label>
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                        {[...new Set(jobMatches?.matches?.map(j => j.company))].slice(0, 5).map(comp => {
                          const isSelected = selectedCompanies.includes(comp);
                          return (
                            <button key={comp} onClick={() => toggleFilter(comp, selectedCompanies, setSelectedCompanies)}
                              style={{ padding: '4px 10px', borderRadius: '15px', fontSize: '0.75rem', cursor: 'pointer', border: '1px solid', borderColor: isSelected ? '#007bff' : '#ddd', background: isSelected ? '#eef6ff' : 'white', color: isSelected ? '#007bff' : '#666' }}
                            >{comp}</button>
                          );
                        })}
                      </div>
                    </div>

                    {/* Location Pills (Update the onClick to use toggleFilter) */}
                    <div style={{ gridColumn: '1 / -1' }}>
                      <label style={{ fontWeight: '600', display: 'block', marginBottom: '10px', fontSize: '0.85rem' }}>Popular Locations</label>
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                        {['San Francisco', 'California', 'Warsaw', 'New York'].map(loc => {
                          const isSelected = selectedLocations.includes(loc);
                          return (
                            <button key={loc}
                              onClick={() => toggleFilter(loc, selectedLocations, setSelectedLocations)}
                              style={{ padding: '6px 14px', borderRadius: '20px', fontSize: '0.8rem', cursor: 'pointer', border: '1px solid', borderColor: isSelected ? '#007bff' : '#ddd', background: isSelected ? '#eef6ff' : 'white', color: isSelected ? '#007bff' : '#666', transition: 'all 0.2s' }}
                            >
                              {loc} {isSelected && '✕'}
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  </div>
                )}
              </div>

              <h2>{filteredJobs.length} Matched Opportunities</h2>
              <p className="section-subtitle">Ranked by how well they fit your background</p>
              
              {filteredJobs.slice(0, visibleCount).map((match, index) => {
                  const isApplied = match.already_applied || appliedJobs.has(match.job_id);
                  
                  return (
                    <div key={index} className="grid-item match-card">
                        <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '15px'}}>
                            <div>
                                <h3 style={{margin: 0, color: '#2c3e50', fontSize: '1.4rem'}}>{match.title || match.job_id}</h3>
                                <div style={{display: 'flex', alignItems: 'center', gap: '8px', marginTop: '5px', color: '#555'}}>
                                    <span style={{fontWeight: 'bold'}}>{match.company}</span>
                                    <span>•</span>
                                    <span style={{display: 'flex', alignItems: 'center', gap: '4px'}}>
                                        <MapPin size={14}/> {match.location}
                                    </span>
                                </div>
                                <p style={{
                                    fontSize: '0.9rem', 
                                    color: '#666', 
                                    marginTop: '12px', 
                                    lineHeight: '1.5',
                                    display: '-webkit-box',
                                    WebkitLineClamp: '3',
                                    WebkitBoxOrient: 'vertical',
                                    overflow: 'hidden'
                                }}>
                                    {match.description || "No description available."}
                                </p>
                            </div>
                            
                            <div className={`match-score ${
                                match.match_score >= 80 ? 'match-score-high' : 
                                match.match_score >= 60 ? 'match-score-medium' : 
                                'match-score-low'
                            }`}>
                                {Math.round(match.match_score)}% Match
                            </div>
                        </div>

                        <div className="nested-grid">
                            {Object.entries(match.breakdown).map(([key, value]) => (
                            <div key={key} className="nested-item">
                                <strong>{key.replace(/_/g, ' ')}:</strong>
                                <span>{value}%</span>
                            </div>
                            ))}
                        </div>

                        <div style={{
                            textAlign: 'right', 
                            marginTop: '20px', 
                            borderTop: '1px solid #eee', 
                            paddingTop: '15px',
                            display: 'flex',
                            justifyContent: 'flex-end',
                            gap: '12px'
                        }}>
                            {/* PS5 TRIGGER: Skill Gap Analysis */}
                            <button 
                                onClick={async () => {
                                    const targetRole = {
                                        title: match.title,
                                        required_skills: match.required_skills || [], 
                                        typical_experience: match.experience_required || "Not Specified"
                                    };

                                    try {
                                        const response = await axios.post('http://localhost:8000/api/v1/analysis/gap', {
                                            candidate: {
                                                skills: editableData.skills,
                                                experience_years: editableData.experience_years,
                                                education: parsedData.education,
                                                preferred_locations: [match.location],
                                                preferred_roles: [match.title],
                                                expected_salary: 800000 
                                            },
                                            target_role: targetRole
                                        });
                                        
                                        setGapAnalysis(response.data);
                                        setActiveFeature('gap-analysis');
                                        window.scrollTo(0, 0);
                                    } catch (err) {
                                        alert("Gap analysis failed for this job.");
                                    }
                                }}
                                style={{
                                    padding: '10px 20px',
                                    borderRadius: '8px',
                                    border: '1px solid #007bff',
                                    background: 'white',
                                    color: '#007bff',
                                    fontWeight: 'bold',
                                    cursor: 'pointer'
                                }}
                            >
                                Analyze Skill Gap
                            </button>

                            <button 
                                onClick={() => handleApply(match.job_id, match.company)}
                                disabled={isApplied || applying === match.job_id}
                                style={{
                                    padding: '10px 24px', borderRadius: '8px', fontWeight: 'bold', cursor: isApplied ? 'default' : 'pointer',
                                    backgroundColor: isApplied ? '#e8f5e9' : '#007bff', color: isApplied ? '#2e7d32' : 'white',
                                    border: isApplied ? '1px solid #c8e6c9' : 'none', display: 'inline-flex', alignItems: 'center', gap: '8px'
                                }}
                            >
                                {isApplied ? <>Applied <CheckCircle size={16}/></> : applying === match.job_id ? "Sending..." : "Apply Now"}
                            </button>
                        </div>
                    </div>
                  );
              })}

              {visibleCount < filteredJobs.length && (
                  <div style={{textAlign: 'center', marginTop: '30px', marginBottom: '40px'}}>
                      <button 
                        onClick={handleShowMore}
                        style={{ backgroundColor: 'white', border: '1px solid #ddd', padding: '12px 30px', borderRadius: '25px', cursor: 'pointer', fontSize: '1rem', color: '#555' }}
                      >
                          Show More ({filteredJobs.length - visibleCount} remaining) ▼
                      </button>
                  </div>
              )}
            </div>
          </div>
        )}

        {/* GAP ANALYSIS VIEW */}
        {activeFeature === 'gap-analysis' && gapAnalysis && (
          <div className="results-container single-column">
            <div className="gap-analysis full-width">
              <h2>Your Career Development Plan</h2>
              <p className="section-subtitle">Path to {gapAnalysis.target_role?.title || 'Selected Role'}</p>
              
              <div className="readiness-score">
                <h3>Current Readiness</h3>
                <div className="score-circle"><span className="score-value">{Math.round(gapAnalysis.readiness_score)}%</span></div>
                <p className="readiness-label">{gapAnalysis.readiness_score >= 70 ? 'Almost there!' : gapAnalysis.readiness_score >= 40 ? 'On the right track' : 'Great starting point'}</p>
              </div>

              {gapAnalysis.missing_skills?.length > 0 && (
                <div className="missing-skills">
                  <h4>Skills to Learn ({gapAnalysis.missing_skills.length}):</h4>
                  <div className="skills-tags">{gapAnalysis.missing_skills.map((skill, idx) => (<span key={idx} className="skill-tag missing">{skill}</span>))}</div>
                </div>
              )}

              <div className="roadmap">
                <h4>Learning Roadmap:</h4>
                {gapAnalysis.learning_roadmap?.map((phase, index) => (
                  <div key={index} className="roadmap-phase">
                    <div className="phase-header"><span className="phase-number">Phase {phase.phase}</span></div>
                    <p className="phase-reason">{phase.focus}</p>
                    <div className="phase-skills">{phase.skills_to_learn?.map((skill, idx) => (<span key={idx} className="skill-tag">{skill}</span>))}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;