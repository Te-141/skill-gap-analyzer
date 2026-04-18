const API_BASE = 'http://localhost:5000/api';
let currentSessionId = null;
let overallChart = null;

// Screen Navigation
function showScreen(id) {
  document.querySelectorAll('.screen').forEach(s => s.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  window.scrollTo(0, 0);
}

// File Upload Handler
function handleFileUpload(input) {
  const file = input.files[0];
  if (file) {
    document.getElementById('upload-text').textContent = `✓ ${file.name}`;
    document.getElementById('upload-area').classList.add('uploaded');
  }
}

// Analyze Resume
async function analyzeResume() {
  const resumeInput = document.getElementById('resume-input');
  const jdInput = document.getElementById('jd-input').value.trim();
  const role = document.getElementById('role-select').value;

  if (!resumeInput.files[0]) {
    alert('Please upload your resume PDF');
    return;
  }

  if (!jdInput) {
    alert('Please paste the job description');
    return;
  }

  // Show loading screen
  showScreen('loading-screen');
  animateLoadingSteps();

  try {
    const formData = new FormData();
    formData.append('resume', resumeInput.files[0]);
    formData.append('jd_text', jdInput);
    formData.append('role', role);

    const response = await fetch(`${API_BASE}/analyze`, {
      method: 'POST',
      body: formData
    });

    const data = await response.json();

    if (data.error) {
      alert('Error: ' + data.error);
      showScreen('upload-screen');
      return;
    }

    currentSessionId = data.session_id;
    displayResults(data);
    showScreen('results-screen');

  } catch (error) {
    alert('Could not connect to server. Make sure backend is running.');
    showScreen('upload-screen');
    console.error(error);
  }
}

// Animate Loading Steps
function animateLoadingSteps() {
  const steps = ['step-1', 'step-2', 'step-3', 'step-4'];
  steps.forEach((step, i) => {
    document.getElementById(step).classList.remove('active');
    document.getElementById(step).textContent = document.getElementById(step)
      .textContent.replace('✓', '○');
  });

  steps.forEach((stepId, index) => {
    setTimeout(() => {
      const el = document.getElementById(stepId);
      el.classList.add('active');
      el.textContent = '✓ ' + el.textContent.replace('○ ', '');
    }, index * 800);
  });
}

// Display Results
function displayResults(data) {
  const match = data;
  const roadmap = data.roadmap;
  const resume = data.resume_data;

  // Overall score
  document.getElementById('overall-score-text').textContent =
    match.match_percentage + '%';
  drawOverallChart(match.match_percentage);

  // Category scores
  setScore('tech-score', 'tech-bar', match.technical_score);
  setScore('soft-score', 'soft-bar', match.soft_score);
  setScore('domain-score', 'domain-bar', match.domain_score);
  setScore('tools-score', 'tools-bar', match.tools_score);

  // Matched skills
  displayMatchedSkills(match.matched_skills);

  // Missing skills
  displayMissingSkills(match.critical_gaps, match.major_gaps, match.minor_gaps);

  // Roadmap
  displayRoadmap(roadmap);

  // Profile summary
  displayProfileSummary(match, resume);

  // Tips
  displayTips(match);
}

// Draw Overall Chart
function drawOverallChart(score) {
  const ctx = document.getElementById('overall-chart').getContext('2d');
  if (overallChart) overallChart.destroy();

  overallChart = new Chart(ctx, {
    type: 'doughnut',
    data: {
      datasets: [{
        data: [score, 100 - score],
        backgroundColor: ['#6c63ff', '#1a1a2e'],
        borderWidth: 0
      }]
    },
    options: {
      cutout: '75%',
      plugins: { legend: { display: false } },
      animation: { duration: 1000 }
    }
  });
}

// Set Score and Progress Bar
function setScore(scoreId, barId, value) {
  document.getElementById(scoreId).textContent = value + '%';
  setTimeout(() => {
    document.getElementById(barId).style.width = value + '%';
  }, 300);
}

// Display Matched Skills
function displayMatchedSkills(matched) {
  const container = document.getElementById('matched-skills');
  let html = '';
  let total = 0;

  for (const category in matched) {
    matched[category].forEach(skill => {
      html += `<span class="skill-tag matched">${skill}</span>`;
      total++;
    });
  }

  if (total === 0) {
    html = '<p style="color:var(--text-muted)">No matching skills found</p>';
  }

  container.innerHTML = html;
}

// Display Missing Skills
function displayMissingSkills(critical, major, minor) {
  const container = document.getElementById('missing-skills');
  let html = '';

  if (critical.length === 0 && major.length === 0 && minor.length === 0) {
    html = '<p style="color:var(--success)">No skill gaps found!</p>';
  } else {
    critical.forEach(skill => {
      html += `<span class="skill-tag critical">🔴 ${skill}</span>`;
    });
    major.forEach(skill => {
      html += `<span class="skill-tag major">🟠 ${skill}</span>`;
    });
    minor.forEach(skill => {
      html += `<span class="skill-tag minor">🟣 ${skill}</span>`;
    });
  }

  container.innerHTML = html;
}

// Display Roadmap
function displayRoadmap(roadmap) {
  const container = document.getElementById('roadmap-list');

  if (roadmap.length === 0) {
    container.innerHTML = '<p style="color:var(--success)">Your profile matches perfectly!</p>';
    return;
  }

  let html = '';
  roadmap.forEach((item, index) => {
    html += `
      <div class="roadmap-item ${item.severity}">
        <div class="roadmap-left">
          <div class="roadmap-skill">${index + 1}. ${item.skill}</div>
          <div class="roadmap-reason">${item.reason}</div>
          <div class="roadmap-meta">
            <span>📚 ${item.platform}</span>
            <span>⏱ ${item.estimated_time}</span>
            <span>📊 Priority: ${(item.priority_score * 100).toFixed(0)}%</span>
          </div>
        </div>
        <div class="roadmap-right">
          <span class="severity-badge ${item.severity}">${item.severity}</span>
          <a href="${item.resource}" target="_blank" class="learn-btn">Learn →</a>
        </div>
      </div>
    `;
  });

  container.innerHTML = html;
}

// Display Profile Summary
function displayProfileSummary(match, resume) {
  const container = document.getElementById('profile-summary');

  const expMatch = {
    'exceeds': '✅ Exceeds requirement',
    'meets': '✅ Meets requirement',
    'below': '⚠️ Below requirement'
  };

  container.innerHTML = `
    <div class="summary-item">
      <span>Experience</span>
      <span class="summary-value">${resume.experience_years} years</span>
    </div>
    <div class="summary-item">
      <span>Education</span>
      <span class="summary-value">${resume.education}</span>
    </div>
    <div class="summary-item">
      <span>Skills Found</span>
      <span class="summary-value">${resume.total_skills_found} skills</span>
    </div>
    <div class="summary-item">
      <span>Experience Match</span>
      <span class="summary-value">${expMatch[match.experience_match]}</span>
    </div>
    <div class="summary-item">
      <span>Critical Gaps</span>
      <span class="summary-value" style="color:var(--critical)">${match.critical_gaps.length}</span>
    </div>
    <div class="summary-item">
      <span>Major Gaps</span>
      <span class="summary-value" style="color:var(--major)">${match.major_gaps.length}</span>
    </div>
  `;
}

// Display Tips
function displayTips(match) {
  const container = document.getElementById('quick-tips');
  const tips = [];

  if (match.critical_gaps.length > 0) {
    tips.push({
      icon: '🚨',
      text: `Focus on ${match.critical_gaps[0]} first — it is a dealbreaker skill for this role`
    });
  }

  if (match.technical_score < 50) {
    tips.push({
      icon: '💻',
      text: 'Your technical score is low. Prioritize technical skills over soft skills'
    });
  }

  if (match.soft_score < 50) {
    tips.push({
      icon: '🗣',
      text: 'Add soft skills to your resume — communication and leadership matter'
    });
  }

  if (match.match_percentage > 70) {
    tips.push({
      icon: '🎯',
      text: 'Strong match! Apply for this role and focus on filling minor gaps'
    });
  }

  if (match.experience_match === 'below') {
    tips.push({
      icon: '📅',
      text: 'You are below the experience requirement. Highlight projects and internships'
    });
  }

  tips.push({
    icon: '🔄',
    text: 'Come back after learning new skills to track your improvement score'
  });

  container.innerHTML = tips.map(t => `
    <div class="tip-item">
      <span class="tip-icon">${t.icon}</span>
      <span>${t.text}</span>
    </div>
  `).join('');
}

// Load Dashboard
async function loadDashboard() {
  try {
    const response = await fetch(`${API_BASE}/sessions`);
    const data = await response.json();
    const sessions = data.sessions;

    if (sessions.length === 0) {
      document.getElementById('dashboard-content').innerHTML =
        '<p style="color:var(--text-muted)">No sessions yet. Analyze your resume to see data here.</p>';
      return;
    }

    const avgScore = (sessions.reduce((a, b) => a + b.match_percentage, 0) / sessions.length).toFixed(1);
    const bestScore = Math.max(...sessions.map(s => s.match_percentage));
    const totalSessions = sessions.length;

    let html = `
      <div class="dashboard-grid">
        <div class="dashboard-stat">
          <div class="dashboard-stat-number">${totalSessions}</div>
          <div class="dashboard-stat-label">Total Sessions</div>
        </div>
        <div class="dashboard-stat">
          <div class="dashboard-stat-number">${avgScore}%</div>
          <div class="dashboard-stat-label">Average Match</div>
        </div>
        <div class="dashboard-stat">
          <div class="dashboard-stat-number">${bestScore}%</div>
          <div class="dashboard-stat-label">Best Score</div>
        </div>
      </div>
      <div class="card">
        <h3>Session History</h3>
        ${sessions.map(s => `
          <div class="session-row">
            <span class="session-role">${s.target_role.replace(/_/g, ' ')}</span>
            <span class="session-score">${s.match_percentage}%</span>
            <span class="session-date">${new Date(s.timestamp).toLocaleDateString()}</span>
          </div>
        `).join('')}
      </div>
    `;

    document.getElementById('dashboard-content').innerHTML = html;

  } catch (error) {
    document.getElementById('dashboard-content').innerHTML =
      '<p style="color:var(--critical)">Could not load dashboard. Make sure backend is running.</p>';
  }
}
// --- PREDICTOR LOGIC (Applicant Mode) ---

function handlePredictUpload(input) {
  const file = input.files[0];
  if (file) {
    document.getElementById('predict-upload-text').textContent = `✓ ${file.name}`;
    document.getElementById('predict-upload-area').classList.add('uploaded');
  }
}

async function findBestRole() {
  const resumeInput = document.getElementById('predict-resume-input');
  if (!resumeInput.files[0]) {
      alert('Please upload your resume PDF');
      return;
  }

  showScreen('loading-screen'); 

  try {
      const formData = new FormData();
      formData.append('resume', resumeInput.files[0]);

      const response = await fetch(`${API_BASE}/predict_fit`, {
          method: 'POST',
          body: formData
      });
      
      const data = await response.json();
      displayRoleFitResults(data); 
  } catch (error) {
      alert('Error connecting to the predictor engine.');
      showScreen('predictor-screen');
  }
}

function displayRoleFitResults(data) {
  const bestFit = data.best_fit;
  document.getElementById('best-fit-title').textContent = `Best Fit: ${bestFit.title} (${bestFit.match_percentage}%)`;
  
  document.getElementById('best-fit-details').innerHTML = `
    <p><strong>Technical Score:</strong> ${bestFit.technical_score}%</p>
    <p style="color: var(--critical);"><strong>Critical Skills Missing:</strong> ${bestFit.critical_gaps.join(', ') || 'None!'}</p>
  `;

  let runnerUpHtml = '';
  data.runner_ups.forEach(role => {
      runnerUpHtml += `
      <div style="margin-bottom: 15px; padding-bottom: 15px; border-bottom: 1px solid var(--border);">
        <span style="font-weight: 600;">${role.title}</span> 
        <span style="float: right; color: var(--primary);">${role.match_percentage}% Match</span>
      </div>`;
  });
  document.getElementById('runner-up-list').innerHTML = runnerUpHtml;
  
  showScreen('fit-results-screen');
}

// --- BULK SCREENING LOGIC (HR Mode) ---

async function analyzeBulkResumes() {
  const bulkInput = document.getElementById('bulk-resume-input');
  const jdInput = document.getElementById('hr-jd-input').value;
  const role = document.getElementById('hr-role-select').value;
  const formData = new FormData();
      for (let i = 0; i < bulkInput.files.length; i++) {
        formData.append('resumes', bulkInput.files[i]);
      }
      formData.append('jd_text', jdInput);
      formData.append('role', role);
      
      // ADD THESE THREE LINES: Send the dynamic weights to Python
      formData.append('weight_skills', document.getElementById('weight-skills').value);
      formData.append('weight_exp', document.getElementById('weight-exp').value);
      formData.append('weight_extras', document.getElementById('weight-extras').value);

  if (bulkInput.files.length === 0) {
      alert('Please select at least one resume PDF.');
      return;
  }

  showScreen('loading-screen');

  try {
      const formData = new FormData();
      for (let i = 0; i < bulkInput.files.length; i++) {
        formData.append('resumes', bulkInput.files[i]);
      }
      formData.append('jd_text', jdInput);
      formData.append('role', role);

      const response = await fetch(`${API_BASE}/analyze_bulk`, {
        method: 'POST',
        body: formData
      });

      const data = await response.json();
      displayHRLeaderboard(data);
  } catch (error) {
      alert('Error processing batch resumes.');
      showScreen('hr-screen');
  }
}

function displayHRLeaderboard(data) {
    showScreen('hr-screen'); // Stay on HR screen, just reveal leaderboard below
    document.getElementById('hr-leaderboard-section').style.display = 'block';

    let tableHtml = `
      <table style="width: 100%; border-collapse: collapse; text-align: left;">
        <tr style="border-bottom: 2px solid var(--border); color: var(--text-muted);">
          <th style="padding: 12px;">Rank</th>
          <th style="padding: 12px;">Candidate</th>
          <th style="padding: 12px;">Match Score</th>
          <th style="padding: 12px;">Missing Core Skills</th>
        </tr>
    `;
    
    data.leaderboard.forEach((candidate, index) => {
        // Highlight top 3 candidates
        const rankColor = index < 3 ? 'var(--success)' : 'var(--text)';
        
        tableHtml += `
        <tr style="border-bottom: 1px solid var(--border);">
            <td style="padding: 16px; font-weight: bold; color: ${rankColor};">#${index + 1}</td>
            <td style="padding: 16px;">${candidate.candidate_name}</td>
            <td style="padding: 16px; font-weight: bold; color: var(--primary);">${candidate.match_percentage}%</td>
            <td style="padding: 16px; color: var(--critical); font-size: 0.9em;">${candidate.top_missing.join(', ') || 'Fully Qualified'}</td>
        </tr>`;
    });
    
    tableHtml += `</table>`;
    document.getElementById('leaderboard-results').innerHTML = tableHtml;
}
// --- CLEAR HISTORY LOGIC ---

async function clearHistory() {
  // 1. Show a warning popup to prevent accidental clicks
  if (!confirm("Are you sure you want to delete all your analysis history? This cannot be undone.")) {
      return; // If they click 'Cancel', stop here.
  }

  try {
      // 2. Tell the Python backend to run the DELETE route
      const response = await fetch(`${API_BASE}/sessions`, {
          method: 'DELETE'
      });

      // 3. Check if the backend successfully deleted it
      if (response.ok) {
          // 4. Visually clear the dashboard on the screen
          document.getElementById('dashboard-content').innerHTML = 
            '<p style="color:var(--text-muted)">History cleared. Analyze your resume to see new data here.</p>';
      } else {
          alert('Failed to clear history.');
      }
  } catch (error) {
      console.error('Error clearing history:', error);
      alert('Could not connect to server.');
  }
}
// --- AUTO-BALANCING SLIDERS FOR HR DASHBOARD ---

// --- DYNAMIC WEIGHT LOGIC ---

function updateFromSlider() {
    let techSlider = document.getElementById('weight-skills');
    let expInput = document.getElementById('weight-exp');
    let extraInput = document.getElementById('weight-extras');
    let warningText = document.getElementById('weight-warning');
    
    let techVal = parseInt(techSlider.value) || 0;
    let remainder = 100 - techVal;
    
    let currentExp = parseInt(expInput.value) || 0;
    let currentExtra = parseInt(extraInput.value) || 0;
    let currentSum = currentExp + currentExtra;
    
    // Distribute the remaining percentage to the text boxes proportionally
    if (currentSum === 0) {
        expInput.value = Math.floor(remainder / 2);
        extraInput.value = remainder - Math.floor(remainder / 2);
    } else {
        let ratio = currentExp / currentSum;
        expInput.value = Math.round(remainder * ratio);
        extraInput.value = remainder - parseInt(expInput.value);
    }
    
    // Update labels and hide warning
    document.getElementById('skill-val').innerText = techVal;
    warningText.style.display = 'none';
}

function updateFromInputs() {
    let techSlider = document.getElementById('weight-skills');
    let expVal = parseInt(document.getElementById('weight-exp').value) || 0;
    let extraVal = parseInt(document.getElementById('weight-extras').value) || 0;
    let warningText = document.getElementById('weight-warning');
    
    let sumTextInputs = expVal + extraVal;
    
    if (sumTextInputs <= 100) {
        // Automatically lower/raise the technical slider to make it perfectly 100%
        let techVal = 100 - sumTextInputs;
        techSlider.value = techVal;
        document.getElementById('skill-val').innerText = techVal;
        warningText.style.display = 'none';
    } else {
        // If the user types a number that exceeds 100% total, drop slider to 0 and warn them
        techSlider.value = 0;
        document.getElementById('skill-val').innerText = 0;
        warningText.style.display = 'block';
        warningText.innerText = `⚠️ Total is ${sumTextInputs}%. Maximum allowed is 100%.`;
    }
}