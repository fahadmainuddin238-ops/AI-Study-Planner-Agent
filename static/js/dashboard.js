// Global references to Chart.js objects
let chartPriorities = null;
let chartHours = null;
let chartUrgency = null;

// Global flag to track if agent is currently thinking/animating
let isAgentWorking = false;

document.addEventListener('DOMContentLoaded', () => {
    // 1. Initial State Loading
    loadDashboardState(true);

    // 2. Setup Settings Forms
    const formSettings = document.getElementById('form-settings');
    const rangeHours = document.getElementById('input-available-hours');
    const rangeBubble = document.getElementById('range-val-hours');

    rangeHours.addEventListener('input', (e) => {
        rangeBubble.textContent = `${e.target.value} hrs`;
    });

    formSettings.addEventListener('submit', async (e) => {
        e.preventDefault();
        const studyGoal = document.getElementById('input-study-goal').value;
        const availableHours = parseFloat(rangeHours.value);

        try {
            const res = await fetch('/api/settings', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    available_hours_per_day: availableHours,
                    study_goal: studyGoal
                })
            });
            const data = await res.json();
            if (data.success) {
                showToast('Settings saved successfully!', 'success');
                // Re-run planning algorithm automatically on change
                triggerAgentWorkflow();
            } else {
                showToast(data.error || 'Failed to save settings', 'error');
            }
        } catch (err) {
            showToast('Network error saving settings', 'error');
        }
    });

    // 3. Setup Add Subject Form
    const formAddSubject = document.getElementById('form-add-subject');
    formAddSubject.addEventListener('submit', async (e) => {
        e.preventDefault();
        const name = document.getElementById('subject-name').value;
        const examDate = document.getElementById('subject-exam-date').value;
        const difficulty = parseInt(document.getElementById('subject-difficulty').value);

        try {
            const res = await fetch('/api/subject', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name, exam_date: examDate, difficulty })
            });
            const data = await res.json();
            if (data.success) {
                showToast(`Added subject ${name}!`, 'success');
                formAddSubject.reset();
                document.getElementById('subject-difficulty').value = "3"; // reset difficulty to default 3
                // Automatically trigger agent workflow to recalculate priorities and re-plan schedule
                triggerAgentWorkflow();
            } else {
                showToast(data.error || 'Failed to add subject', 'error');
            }
        } catch (err) {
            showToast('Network error adding subject', 'error');
        }
    });

    // 4. Setup Agent Trigger Button
    const btnTrigger = document.getElementById('btn-trigger-agent');
    btnTrigger.addEventListener('click', () => {
        if (isAgentWorking) return;
        triggerAgentWorkflow();
    });

    // 5. Terminal Tab Swapping
    const tabButtons = document.querySelectorAll('.tab-btn');
    tabButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            if (isAgentWorking) return; // Block manual swapping during animation
            
            // Remove active classes
            tabButtons.forEach(b => b.classList.remove('active'));
            document.querySelectorAll('.terminal-tab-content').forEach(c => c.classList.remove('active'));

            // Add active
            btn.classList.add('active');
            const tabId = btn.getAttribute('data-tab');
            document.getElementById(tabId).classList.add('active');
        });
    });
});

// Toast system helper
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    
    let iconClass = 'fa-circle-info';
    if (type === 'success') iconClass = 'fa-circle-check';
    if (type === 'error') iconClass = 'fa-triangle-exclamation';
    if (type === 'warning') iconClass = 'fa-circle-exclamation';
    
    toast.innerHTML = `<i class="fa-solid ${iconClass}"></i><span>${message}</span>`;
    container.appendChild(toast);
    
    // Remove after 4s
    setTimeout(() => {
        toast.style.animation = 'slideIn 0.3s cubic-bezier(0.1, 0.8, 0.3, 1) reverse';
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

// Fetch current state and refresh elements
async function loadDashboardState(isInitialLoad = false) {
    try {
        const res = await fetch('/api/state');
        const data = await res.json();
        if (data.error) {
            showToast(data.error, 'error');
            return;
        }

        // Populate controls
        document.getElementById('input-study-goal').value = data.study_goal || '';
        document.getElementById('input-available-hours').value = data.available_hours_per_day || 3.0;
        document.getElementById('range-val-hours').textContent = `${data.available_hours_per_day} hrs`;

        // Render static or animated details
        updateDashboardGUI(data);

        // Populate terminal logs directly on first render
        if (isInitialLoad) {
            populateTerminalLogsImmediately(data.logs);
        }
    } catch (err) {
        showToast('Error loading dashboard state from backend.', 'error');
    }
}

// Submits POST /api/plan/generate to execute agent stages and animates terminal output
async function triggerAgentWorkflow() {
    isAgentWorking = true;
    const btn = document.getElementById('btn-trigger-agent');
    btn.disabled = true;
    btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Agent Thinking...`;
    
    const statusDot = document.querySelector('.agent-meta p');
    statusDot.className = 'status-online';
    statusDot.innerHTML = `<span class="status-dot" style="background-color: var(--accent-purple); box-shadow: 0 0 8px var(--accent-purple);"></span> Agent Planning...`;

    showToast('AI Agent triggered: Analyzing study conditions...', 'info');

    try {
        const res = await fetch('/api/plan/generate', { method: 'POST' });
        const data = await res.json();

        if (data.success) {
            // Start the Observe -> Think -> Act screen logs animation
            animateTerminalLogs(data.logs, () => {
                // Done animating! Update dashboard items
                updateDashboardGUI(data);
                showToast('Study Plan successfully generated by AI Agent!', 'success');
                
                // Reset buttons
                btn.disabled = false;
                btn.innerHTML = `<i class="fa-solid fa-wand-magic-sparkles"></i> Trigger Agent Action`;
                
                statusDot.innerHTML = `<span class="status-dot"></span> Active (Observe State)`;
                isAgentWorking = false;
            });
        } else {
            showToast(data.error || 'Failed to generate plan', 'error');
            btn.disabled = false;
            btn.innerHTML = `<i class="fa-solid fa-wand-magic-sparkles"></i> Trigger Agent Action`;
            isAgentWorking = false;
        }
    } catch (err) {
        showToast('Network error during Agent calculations', 'error');
        btn.disabled = false;
        btn.innerHTML = `<i class="fa-solid fa-wand-magic-sparkles"></i> Trigger Agent Action`;
        isAgentWorking = false;
    }
}

// Populates terminal blocks immediately (useful on initial load)
function populateTerminalLogsImmediately(logs) {
    if (!logs) return;
    
    const observeDiv = document.getElementById('tab-observe');
    const thinkDiv = document.getElementById('tab-think');
    const actDiv = document.getElementById('tab-act');
    
    observeDiv.innerHTML = logs.observe.map(line => formatTerminalLine(line)).join('') || '<p class="text-mute">// Empty</p>';
    thinkDiv.innerHTML = logs.think.map(line => formatTerminalLine(line)).join('') || '<p class="text-mute">// Empty</p>';
    actDiv.innerHTML = logs.act.map(line => formatTerminalLine(line)).join('') || '<p class="text-mute">// Empty</p>';
}

// Formats terminal logging keywords with custom span styles
function formatTerminalLine(line) {
    let formatted = line;
    
    // Color brackets
    formatted = formatted.replace(/^(\[\d{2}:\d{2}:\d{2}\])/, '<span class="text-mute">$1</span>');
    
    // Highlight stages
    if (formatted.includes('Starting')) {
        formatted = formatted.replace(/(Starting\s\w+\s\w+)/, '<span class="green">$1</span>');
    }
    
    // Highlight status level notifications
    formatted = formatted.replace(/(CRITICAL:)/g, '<span class="red">$1</span>');
    formatted = formatted.replace(/(ALERT:)/g, '<span class="yellow">$1</span>');
    formatted = formatted.replace(/(WARNING:)/g, '<span class="yellow">$1</span>');
    
    // Highlight other key terms
    formatted = formatted.replace(/(Health Score: \d+\/100)/g, '<span class="cyan">$1</span>');
    formatted = formatted.replace(/(Observe State|Active|Thinking|Observe Stage|Think Stage|Act Stage)/g, '<span class="cyan">$1</span>');

    return `<p>${formatted}</p>`;
}

// Animates terminal logs sequentially
function animateTerminalLogs(logs, onComplete) {
    const observeDiv = document.getElementById('tab-observe');
    const thinkDiv = document.getElementById('tab-think');
    const actDiv = document.getElementById('tab-act');
    
    observeDiv.innerHTML = '';
    thinkDiv.innerHTML = '';
    actDiv.innerHTML = '';

    const tabButtons = document.querySelectorAll('.tab-btn');
    const tabContents = document.querySelectorAll('.terminal-tab-content');

    const switchTab = (tabName) => {
        tabButtons.forEach(btn => {
            if (btn.getAttribute('data-tab') === tabName) {
                btn.classList.add('active');
            } else {
                btn.classList.remove('active');
            }
        });
        tabContents.forEach(c => {
            if (c.id === tabName) {
                c.classList.add('active');
            } else {
                c.classList.remove('active');
            }
        });
    };

    // Stage 1: OBSERVE
    switchTab('tab-observe');
    let observeIdx = 0;
    
    function printObserve() {
        if (observeIdx < logs.observe.length) {
            observeDiv.innerHTML += formatTerminalLine(logs.observe[observeIdx]);
            observeDiv.scrollTop = observeDiv.scrollHeight;
            observeIdx++;
            setTimeout(printObserve, 150);
        } else {
            // Pause, then switch to THINK
            setTimeout(() => {
                switchTab('tab-think');
                printThink();
            }, 600);
        }
    }

    // Stage 2: THINK
    let thinkIdx = 0;
    function printThink() {
        if (thinkIdx < logs.think.length) {
            thinkDiv.innerHTML += formatTerminalLine(logs.think[thinkIdx]);
            thinkDiv.scrollTop = thinkDiv.scrollHeight;
            thinkIdx++;
            setTimeout(printThink, 150);
        } else {
            // Pause, then switch to ACT
            setTimeout(() => {
                switchTab('tab-act');
                printAct();
            }, 600);
        }
    }

    // Stage 3: ACT
    let actIdx = 0;
    function printAct() {
        if (actIdx < logs.act.length) {
            actDiv.innerHTML += formatTerminalLine(logs.act[actIdx]);
            actDiv.scrollTop = actDiv.scrollHeight;
            actIdx++;
            setTimeout(printAct, 150);
        } else {
            // Completed!
            setTimeout(onComplete, 500);
        }
    }

    // Start execution sequence
    printObserve();
}

// Updates all dashboard sections using loaded JSON data
function updateDashboardGUI(data) {
    const stats = data.stats;
    const subjects = data.subjects;
    const dailyPlan = data.stats.total_subjects > 0 ? (data.daily_plan || data.plans?.daily || {}) : {};
    const weeklyPlan = data.stats.total_subjects > 0 ? (data.weekly_plan || data.plans?.weekly || []) : [];
    const recommendations = data.recommendations || [];

    // --- 1. Update Stats Bar ---
    const healthVal = stats.health_score;
    const healthText = document.getElementById('stat-health-score');
    const healthBadge = document.getElementById('stat-health-status');
    const healthBar = document.getElementById('stat-health-bar');

    healthText.textContent = healthVal;
    healthBadge.textContent = stats.health_status;
    healthBar.style.width = `${healthVal}%`;

    // Colors for health badges/bars
    healthBadge.className = 'badge';
    if (stats.health_status === 'Optimal') {
        healthBadge.classList.add('bg-green');
        healthBar.style.background = 'linear-gradient(90deg, var(--accent-blue), var(--accent-green))';
    } else if (stats.health_status === 'Good') {
        healthBadge.classList.add('bg-green');
        healthBar.style.background = 'linear-gradient(90deg, var(--accent-blue), var(--accent-green))';
    } else if (stats.health_status === 'Moderate') {
        healthBadge.classList.add('bg-yellow');
        healthBar.style.background = 'linear-gradient(90deg, var(--accent-blue), var(--accent-yellow))';
    } else {
        healthBadge.classList.add('bg-red');
        healthBar.style.background = 'linear-gradient(90deg, var(--accent-orange), var(--accent-red))';
    }

    document.getElementById('stat-total-subjects').textContent = stats.total_subjects;
    document.getElementById('stat-avg-difficulty').textContent = `Avg Difficulty: ${stats.average_difficulty}/5`;
    document.getElementById('stat-total-hours').textContent = `${stats.total_hours_required}h`;
    document.getElementById('stat-completed-hours').textContent = `Completed: ${stats.total_hours_completed}h (${stats.overall_progress_percentage}%)`;
    
    const countdown = document.getElementById('stat-next-exam-days');
    if (stats.next_exam_days >= 0) {
        countdown.textContent = `${stats.next_exam_days} Days`;
        document.getElementById('stat-next-exam-name').textContent = `Next up: ${stats.next_exam_name}`;
    } else {
        countdown.textContent = 'None';
        document.getElementById('stat-next-exam-name').textContent = 'No exams scheduled';
    }

    // --- 2. Daily Study Plan Card ---
    const dailyContainer = document.getElementById('daily-plan-container');
    dailyContainer.innerHTML = '';
    
    if (Object.keys(dailyPlan).length === 0) {
        dailyContainer.innerHTML = `<p class="text-mute" style="text-align: center; padding: 2rem 0;">No active subjects scheduled for today. Add subjects or adjust study time.</p>`;
    } else {
        Object.entries(dailyPlan).forEach(([subName, hours]) => {
            if (hours > 0) {
                const item = document.createElement('div');
                item.className = 'daily-plan-item';
                item.innerHTML = `
                    <span class="plan-subj-name">${subName}</span>
                    <span class="plan-subj-hours">${hours} hours</span>
                `;
                dailyContainer.appendChild(item);
            }
        });
        if (dailyContainer.innerHTML === '') {
            dailyContainer.innerHTML = `<p class="text-mute" style="text-align: center; padding: 2rem 0;">No study hours allocated for today (all upcoming exams are covered!).</p>`;
        }
    }

    // --- 3. Weekly Study Timetable ---
    const tableHeader = document.getElementById('weekly-table-header');
    const tableBody = document.getElementById('weekly-table-body');
    
    // Clear dynamic columns (keep first and last header)
    tableHeader.innerHTML = `<th>Day</th><th>Total Study Hours</th>`;
    tableBody.innerHTML = '';

    if (weeklyPlan.length === 0 || subjects.length === 0) {
        tableBody.innerHTML = `<tr><td colspan="2" style="text-align: center; padding: 3rem 0; color: var(--text-muted);">No study schedule available. Use "Trigger Agent Action" to generate.</td></tr>`;
    } else {
        // Collect active subject names representing columns
        const subjectNames = subjects.map(s => s.name);
        
        // Insert headers for subjects in middle
        subjectNames.forEach((name, idx) => {
            const th = document.createElement('th');
            th.textContent = name;
            // Insert before the last header (Total Study Hours)
            tableHeader.insertBefore(th, tableHeader.lastElementChild);
        });

        // Insert day rows
        weeklyPlan.forEach(day => {
            const tr = document.createElement('tr');
            
            // Cell 1: Day Name
            const tdDay = document.createElement('td');
            tdDay.className = 'weekly-day-cell';
            tdDay.textContent = day.day_name;
            tr.appendChild(tdDay);

            // Cells for each subject allocation
            subjectNames.forEach(name => {
                const tdAlloc = document.createElement('td');
                const allocHrs = day.allocations[name] || 0.0;
                
                if (allocHrs > 0) {
                    tdAlloc.innerHTML = `<span class="weekly-allocation-badge">${allocHrs}h</span>`;
                } else {
                    tdAlloc.innerHTML = `<span class="text-mute" style="opacity: 0.35;">-</span>`;
                }
                tr.appendChild(tdAlloc);
            });

            // Final Cell: Day Total Hours
            const tdTotal = document.createElement('td');
            tdTotal.className = 'weekly-total-hours';
            tdTotal.textContent = `${day.total_hours}h`;
            tr.appendChild(tdTotal);

            tableBody.appendChild(tr);
        });
    }

    // --- 4. Progress Tracker List ---
    const progressContainer = document.getElementById('progress-tracker-container');
    progressContainer.innerHTML = '';

    if (subjects.length === 0) {
        progressContainer.innerHTML = `<p class="text-mute" style="text-align: center; padding: 2rem 0;">No subjects tracked. Add a subject above to get started.</p>`;
    } else {
        subjects.forEach(sub => {
            const item = document.createElement('div');
            item.className = 'progress-item';
            
            // Priority category color
            let priorityBadgeClass = 'bg-green';
            if (sub.priority_score >= 7.5) priorityBadgeClass = 'bg-red';
            else if (sub.priority_score >= 5.0) priorityBadgeClass = 'bg-yellow';

            item.innerHTML = `
                <div class="progress-item-header">
                    <div class="subj-title-group">
                        <h4>${sub.name}</h4>
                        <div class="subj-meta-row">
                            <span><i class="fa-solid fa-calendar"></i> Exam: ${sub.exam_date} (${sub.days_remaining}d remaining)</span>
                            <span><i class="fa-solid fa-layer-group"></i> Difficulty: ${sub.difficulty}/5</span>
                        </div>
                    </div>
                    <span class="badge ${priorityBadgeClass}">Priority: ${sub.priority_score}</span>
                </div>
                
                <div class="progress-bar-wrapper">
                    <div class="progress-bar-bg">
                        <div class="progress-bar-fill" style="width: ${sub.progress_percentage}%"></div>
                    </div>
                    <span class="progress-pct-label">${sub.progress_percentage}%</span>
                </div>
                
                <div class="progress-actions-row">
                    <div class="hours-tracker-group">
                        <span>Study Log:</span>
                        <button class="btn-icon-tracker" onclick="adjustStudyHours('${sub.id}', -1.0)"><i class="fa-solid fa-minus"></i></button>
                        <span style="font-family: var(--font-mono); font-weight: 600; padding: 0 0.25rem;">${sub.study_hours_completed}h</span>
                        <button class="btn-icon-tracker" onclick="adjustStudyHours('${sub.id}', 1.0)"><i class="fa-solid fa-plus"></i></button>
                        <span class="text-mute"> / target: ${sub.hours_required_total}h</span>
                    </div>
                    <button class="btn btn-danger-outline" onclick="deleteSubject('${sub.id}', '${sub.name}')">
                        <i class="fa-solid fa-trash-can"></i> Delete
                    </button>
                </div>
            `;
            progressContainer.appendChild(item);
        });
    }

    // --- 5. Recommendations List ---
    const recList = document.getElementById('recommendation-list');
    recList.innerHTML = '';
    
    if (recommendations.length === 0) {
        recList.innerHTML = `<li><span class="success"></span>Your schedule looks optimal! No study warnings generated.</li>`;
    } else {
        recommendations.forEach(rec => {
            const li = document.createElement('li');
            
            // Add custom class indicators for bullet decoration
            if (rec.includes('CRITICAL') || rec.includes('deficit')) {
                li.innerHTML = `<span class="critical"></span>${rec}`;
            } else if (rec.includes('Great job') || rec.includes('Optimal') || rec.includes('healthy')) {
                li.innerHTML = `<span class="success"></span>${rec}`;
            } else {
                li.innerHTML = `<span></span>${rec}`;
            }
            recList.appendChild(li);
        });
    }

    // --- 6. Render Chart.js Displays ---
    renderCharts(data.charts);
}

// Interacts with Flask API to increment/decrement study hours completed
async function adjustStudyHours(subjectId, delta) {
    try {
        const res = await fetch('/api/progress', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ subject_id: subjectId, hours: delta })
        });
        const data = await res.json();
        if (data.success) {
            // Instantly reload dashboard state to reflect progress bars and hours values
            loadDashboardState(false);
            showToast('Progress updated!', 'success');
        } else {
            showToast(data.error || 'Failed to update progress', 'error');
        }
    } catch (err) {
        showToast('Network error updating study hours', 'error');
    }
}

// Interacts with Flask API to delete a subject
async function deleteSubject(subjectId, subjectName) {
    if (!confirm(`Are you sure you want to delete '${subjectName}'? This will remove it from all schedules.`)) {
        return;
    }

    try {
        const res = await fetch(`/api/subject/${subjectId}`, {
            method: 'DELETE'
        });
        const data = await res.json();
        if (data.success) {
            showToast(`Deleted subject '${subjectName}'`, 'warning');
            // Auto re-plan after deletion
            triggerAgentWorkflow();
        } else {
            showToast(data.error || 'Failed to delete subject', 'error');
        }
    } catch (err) {
        showToast('Network error deleting subject', 'error');
    }
}

// Render/Update Chart.js graphs
function renderCharts(chartsData) {
    // Shared dark mode styling parameters
    const chartDefaults = {
        color: '#9ca3af', // Labels font color
        gridColor: 'rgba(255, 255, 255, 0.05)',
        fontFamily: "'Inter', sans-serif"
    };

    // Chart.js global options configurations
    Chart.defaults.color = chartDefaults.color;
    Chart.defaults.font.family = chartDefaults.fontFamily;
    Chart.defaults.font.size = 11;

    // --- Chart 1: Subject Priorities (Bar Chart) ---
    const ctxPriorities = document.getElementById('chart-priorities').getContext('2d');
    if (chartPriorities) chartPriorities.destroy();

    const priorityColors = chartsData.priorities.data.map(val => {
        if (val >= 7.5) return 'rgba(239, 68, 68, 0.7)'; // Red
        if (val >= 5.0) return 'rgba(245, 158, 11, 0.7)'; // Yellow
        return 'rgba(56, 189, 248, 0.7)'; // Blue
    });
    
    const priorityBorders = chartsData.priorities.data.map(val => {
        if (val >= 7.5) return '#ef4444';
        if (val >= 5.0) return '#f59e0b';
        return '#38bdf8';
    });

    chartPriorities = new Chart(ctxPriorities, {
        type: 'bar',
        data: {
            labels: chartsData.priorities.labels,
            datasets: [{
                label: 'Priority Score',
                data: chartsData.priorities.data,
                backgroundColor: priorityColors,
                borderColor: priorityBorders,
                borderWidth: 1.5,
                borderRadius: 6,
                barPercentage: 0.65
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: '#0d121f',
                    borderColor: 'rgba(255,255,255,0.1)',
                    borderWidth: 1,
                    titleColor: '#fff',
                    bodyColor: '#38bdf8',
                    padding: 10
                }
            },
            scales: {
                x: {
                    grid: { color: chartDefaults.gridColor },
                    ticks: { color: chartDefaults.color }
                },
                y: {
                    min: 0,
                    max: 10,
                    grid: { color: chartDefaults.gridColor },
                    ticks: { color: chartDefaults.color, stepSize: 2 }
                }
            }
        }
    });

    // --- Chart 2: Hours Distribution (Doughnut Chart) ---
    const ctxHours = document.getElementById('chart-hours-distribution').getContext('2d');
    if (chartHours) chartHours.destroy();

    const colorPalette = [
        '#38bdf8', // Blue
        '#a855f7', // Purple
        '#10b981', // Green
        '#f97316', // Orange
        '#ec4899', // Pink
        '#f59e0b', // Yellow
        '#64748b'  // Gray
    ];

    // Check if there are hours allocated, otherwise draw an empty doughnut
    const totalHoursAllocated = chartsData.allocations.data.reduce((a,b) => a+b, 0);
    const datasetData = totalHoursAllocated > 0 ? chartsData.allocations.data : [1];
    const datasetLabels = totalHoursAllocated > 0 ? chartsData.allocations.labels : ['No study scheduled'];
    const datasetColors = totalHoursAllocated > 0 
        ? colorPalette.slice(0, chartsData.allocations.data.length)
        : ['rgba(255, 255, 255, 0.05)'];
    const datasetBorders = totalHoursAllocated > 0
        ? datasetColors
        : ['rgba(255, 255, 255, 0.08)'];

    chartHours = new Chart(ctxHours, {
        type: 'doughnut',
        data: {
            labels: datasetLabels,
            datasets: [{
                data: datasetData,
                backgroundColor: datasetColors,
                borderColor: '#090d16',
                borderWidth: 2,
                hoverOffset: 6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'right',
                    labels: {
                        color: chartDefaults.color,
                        boxWidth: 12,
                        padding: 12,
                        font: { size: 10 }
                    }
                },
                tooltip: {
                    enabled: totalHoursAllocated > 0,
                    backgroundColor: '#0d121f',
                    borderColor: 'rgba(255,255,255,0.1)',
                    borderWidth: 1,
                    titleColor: '#fff',
                    bodyColor: '#a855f7',
                    padding: 10,
                    callbacks: {
                        label: function(context) {
                            return ` ${context.label}: ${context.raw} hrs/day`;
                        }
                    }
                }
            },
            cutout: '70%'
        }
    });

    // --- Chart 3: Deadline Urgency (Bubble Chart) ---
    const ctxUrgency = document.getElementById('chart-urgency').getContext('2d');
    if (chartUrgency) chartUrgency.destroy();

    // Map datasets
    const bubbleDataset = {
        label: 'Subject Deadlines',
        data: chartsData.urgency, // [{x: days, y: difficulty, r: priority}]
        backgroundColor: chartsData.urgency.map(point => {
            const priority = point.r / 3; // revert mapping
            if (priority >= 7.5) return 'rgba(239, 68, 68, 0.65)';
            if (priority >= 5.0) return 'rgba(245, 158, 11, 0.65)';
            return 'rgba(16, 185, 129, 0.65)';
        }),
        borderColor: chartsData.urgency.map(point => {
            const priority = point.r / 3;
            if (priority >= 7.5) return '#ef4444';
            if (priority >= 5.0) return '#f59e0b';
            return '#10b981';
        }),
        borderWidth: 1.5
    };

    chartUrgency = new Chart(ctxUrgency, {
        type: 'bubble',
        data: {
            datasets: [bubbleDataset]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: '#0d121f',
                    borderColor: 'rgba(255,255,255,0.1)',
                    borderWidth: 1,
                    titleColor: '#fff',
                    bodyColor: '#10b981',
                    padding: 10,
                    callbacks: {
                        title: function(context) {
                            return context[0].raw.label;
                        },
                        label: function(context) {
                            const raw = context.raw;
                            return [
                                ` Days Remaining: ${raw.x}`,
                                ` Exam Difficulty: ${raw.y}/5`,
                                ` Priority Score: ${(raw.r / 3).toFixed(1)}/10`
                            ];
                        }
                    }
                }
            },
            scales: {
                x: {
                    title: {
                        display: true,
                        text: 'Days Remaining Until Exam',
                        color: chartDefaults.color,
                        font: { size: 10, weight: 600 }
                    },
                    grid: { color: chartDefaults.gridColor },
                    ticks: { color: chartDefaults.color, stepSize: 1 },
                    min: 0,
                    // Dynamic max padding
                    max: chartsData.urgency.length > 0 ? Math.max(...chartsData.urgency.map(p => p.x)) + 2 : 12
                },
                y: {
                    title: {
                        display: true,
                        text: 'Exam Difficulty Level',
                        color: chartDefaults.color,
                        font: { size: 10, weight: 600 }
                    },
                    grid: { color: chartDefaults.gridColor },
                    ticks: { color: chartDefaults.color, stepSize: 1 },
                    min: 0,
                    max: 6
                }
            }
        }
    });
}
