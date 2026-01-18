import axios from 'axios';

const API_URL = 'http://localhost:8000/api/v1';

const api = axios.create({
  baseURL: API_URL,
});

export const careerService = {
    // 1. PARSE & SAVE RESUME
    uploadResume: async (file) => {
        const formData = new FormData();
        formData.append('file', file);
        const response = await api.post('/resumes/parse-and-save', formData, {
            headers: {
                'Content-Type': 'multipart/form-data',
            },
        });
        return response.data;
    },

    // 2. MATCH JOBS
    matchJobs: async (parsedData) => {
        // 1. Fetch all available jobs from the backend
        const jobsResponse = await api.get('/jobs/');
        const jobs = jobsResponse.data;

        // 2. Construct the payload with candidate data and the list of jobs
        const payload = {
            candidate: parsedData,
            jobs: jobs
        };
        
        // 3. Post the correct payload to the matching endpoint
        const response = await api.post('/jobs/match', payload);
        return response.data;
    },

    // 3. GAP ANALYSIS (Placeholder for now, but good to have)
    getGapAnalysis: async (candidateSkills, targetRole) => {
        const payload = {
            candidate_skills: candidateSkills,
            target_role: targetRole,
        };
        const response = await api.post('/analysis/gap', payload);
        return response.data;
    },

    // 4. APPLY TO JOB (New Feature)
    applyToJob: async (candidateId, jobId) => {
        const payload = {
            candidate_id: candidateId,
            job_id: jobId
        };
        const response = await api.post('/jobs/apply', payload);
        return response.data;
    }
};
