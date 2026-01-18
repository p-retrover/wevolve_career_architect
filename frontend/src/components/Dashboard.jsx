import React, { useState } from 'react';
import { Briefcase, CheckCircle, XCircle, ChevronRight, Star, Send, MapPin, DollarSign, BookOpen } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { careerService } from '../services/api';

export default function Dashboard({ parsedData, jobMatches, candidateId }) {
  const [activeTab, setActiveTab] = useState('jobs');
  const [applying, setApplying] = useState(null); // Tracks which job ID is being applied to
  const [appliedJobs, setAppliedJobs] = useState(new Set()); // Tracks applied jobs locally

  const handleApply = async (jobId, company) => {
    if (!candidateId) {
      alert("Error: Candidate ID missing. Please re-upload resume.");
      return;
    }
    
    setApplying(jobId);
    
    try {
        // Call the API we just made
        await careerService.applyToJob(candidateId, jobId);
        
        // Update UI state
        setAppliedJobs(prev => new Set(prev).add(jobId));
        alert(`Success! Application sent to ${company}.`);
    } catch (err) {
        alert("Application failed. Please try again.");
    } finally {
        setApplying(null);
    }
  };

  return (
    <div className="max-w-7xl mx-auto space-y-8">
      
      {/* --- USER WELCOME HEADER --- */}
      <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm flex justify-between items-center">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">
            Welcome, {parsedData?.name || "Candidate"}
          </h2>
          <p className="text-slate-500">
            We found <span className="font-bold text-blue-600">{jobMatches?.matches?.length || 0} jobs</span> matching your profile.
          </p>
        </div>
        <div className="text-right hidden sm:block">
          <div className="text-sm text-slate-400">Profile Confidence</div>
          <div className="text-2xl font-bold text-green-600">
            {parsedData?.confidence_scores?.overall || 0}%
          </div>
        </div>
      </div>

      {/* --- TABS --- */}
      <div className="flex gap-4 border-b border-slate-200">
        <button
          onClick={() => setActiveTab('jobs')}
          className={`pb-4 px-2 font-medium transition-colors ${
            activeTab === 'jobs' ? 'text-blue-600 border-b-2 border-blue-600' : 'text-slate-500 hover:text-slate-700'
          }`}
        >
          Job Matches
        </button>
        <button
          onClick={() => setActiveTab('roadmap')}
          className={`pb-4 px-2 font-medium transition-colors ${
            activeTab === 'roadmap' ? 'text-blue-600 border-b-2 border-blue-600' : 'text-slate-500 hover:text-slate-700'
          }`}
        >
          Gap Analysis & Roadmap
        </button>
      </div>

      {/* --- CONTENT AREA --- */}
      <div className="min-h-[500px]">
        {activeTab === 'jobs' ? (
          <div className="grid grid-cols-1 gap-6">
            {jobMatches?.matches?.map((match, index) => (
              <JobCard 
                key={index} 
                match={match} 
                onApply={handleApply}
                isApplying={applying === match.job_id}
                isApplied={appliedJobs.has(match.job_id)}
              />
            ))}
          </div>
        ) : (
          <GapAnalysisView parsedData={parsedData} />
        )}
      </div>
    </div>
  );
}

// --- SUB-COMPONENT: JOB CARD ---
function JobCard({ match, onApply, isApplying, isApplied }) {
  return (
    <motion.div 
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm hover:shadow-md transition-shadow"
    >
      <div className="flex justify-between items-start">
        <div>
          <h3 className="text-xl font-bold text-slate-900">{match.title}</h3>
          <p className="text-lg text-slate-600 font-medium">{match.company}</p>
          
          <div className="flex flex-wrap gap-4 mt-3 text-sm text-slate-500">
            <span className="flex items-center gap-1">
              <MapPin className="w-4 h-4" /> {match.location}
            </span>
            <span className="flex items-center gap-1">
              <DollarSign className="w-4 h-4" /> ₹{match.salary_range?.[0].toLocaleString()} - ₹{match.salary_range?.[1].toLocaleString()}
            </span>
            <span className="flex items-center gap-1">
              <Briefcase className="w-4 h-4" /> {match.experience_required || "N/A"}
            </span>
          </div>
        </div>

        {/* Match Score Badge */}
        <div className="text-center bg-blue-50 px-4 py-2 rounded-lg">
          <div className="text-sm text-blue-600 font-bold uppercase">Match</div>
          <div className="text-2xl font-extrabold text-blue-700">{Math.round(match.match_score)}%</div>
        </div>
      </div>

      <div className="mt-6 flex items-center justify-between">
        {/* Missing Skills Warning */}
        <div className="flex-1">
           {match.missing_skills?.length > 0 ? (
             <div className="text-sm">
               <span className="text-red-500 font-medium flex items-center gap-1 mb-1">
                 <XCircle className="w-4 h-4" /> Missing Skills:
               </span>
               <div className="flex flex-wrap gap-2">
                 {match.missing_skills.slice(0, 4).map(skill => (
                   <span key={skill} className="bg-red-50 text-red-600 px-2 py-1 rounded text-xs border border-red-100">
                     {skill}
                   </span>
                 ))}
                 {match.missing_skills.length > 4 && <span className="text-xs text-slate-400">+{match.missing_skills.length - 4} more</span>}
               </div>
             </div>
           ) : (
             <div className="text-green-600 text-sm font-medium flex items-center gap-1">
               <CheckCircle className="w-4 h-4" /> You have all required skills!
             </div>
           )}
        </div>

        {/* APPLY BUTTON */}
        <button
          onClick={() => onApply(match.job_id, match.company)}
          disabled={isApplied || isApplying}
          className={`ml-4 px-6 py-2.5 rounded-lg font-bold flex items-center gap-2 transition-all ${
            isApplied 
              ? "bg-green-100 text-green-700 cursor-default"
              : "bg-blue-600 text-white hover:bg-blue-700 shadow-sm hover:shadow active:scale-95"
          }`}
        >
          {isApplied ? (
            <>
              <CheckCircle className="w-5 h-5" /> Applied
            </>
          ) : isApplying ? (
            "Sending..."
          ) : (
            <>
              Apply Now <Send className="w-4 h-4" />
            </>
          )}
        </button>
      </div>
    </motion.div>
  );
}

// --- SUB-COMPONENT: GAP ANALYSIS PLACEHOLDER (Building this next) ---
function GapAnalysisView({ parsedData }) {
  return (
    <div className="text-center py-20 bg-slate-50 rounded-xl border border-dashed border-slate-300">
      <BookOpen className="w-12 h-12 text-slate-300 mx-auto mb-4" />
      <h3 className="text-xl font-bold text-slate-400">Gap Analysis Visualization</h3>
      <p className="text-slate-400">Click "Analyze Gap" to generate a learning roadmap.</p>
    </div>
  );
}
