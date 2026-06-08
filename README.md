# AI Study Planner Agent

An agentic AI-driven academic scheduler designed to solve real-world student workload, deadline, and study management challenges. This project follows the core Agentic AI workflow (**OBSERVE → THINK → ACT**) and is built using Object-Oriented Programming (OOP) in Python, with a modern, glassmorphic dark-themed Flask web dashboard.

---

## 📌 Project Overview
As university courses increase in complexity, students often struggle to allocate study time efficiently across multiple subjects with varying difficulty levels and overlapping exam deadlines. 

The **AI Study Planner Agent** operates autonomously to gather student constraints, evaluate upcoming deadlines and subject difficulties, calculate real-time priorities, and formulate structured daily and weekly study schedules.

---

## ⚡ Agentic AI Workflow (OBSERVE → THINK → ACT)

```
       +---------------------------------------------+
       |                  OBSERVE                    |
       |  Gathers subject info, exam dates,          |
       |  difficulties, completion progress, and     |
       |  daily study hours availability limit.       |
       +----------------------+----------------------+
                              |
                              v
       +---------------------------------------------+
       |                   THINK                     |
       |  Computes days remaining, ranks subjects    |
       |  by priority, evaluates risk factors, and   |
       |  generates a student readiness Health Score.|
       +----------------------+----------------------+
                              |
                              v
       +---------------------------------------------+
       |                    ACT                      |
       |  Runs StudyScheduler, maps out daily/weekly |
       |  timetables, generates recommendations,     |
       |  and flags attention-seeking subjects.      |
       +---------------------------------------------+
```

### 1. OBSERVE
- Gathers data from the persistence layer (`data/schedules.json`) including the user's daily study limit (hours/day), academic targets, and subject configurations.
- Scans each subject's details (Exam Date, Difficulty level on a 1–5 scale, current study hours logged vs. total hours required).

### 2. THINK
- **Deadline Analysis:** Computes $D$ (days remaining) from the current date.
- **Urgency Calculation:** If an exam is in $\le 1$ day, Urgency = 10. Otherwise, Urgency = $\min(10.0, 14.0 / D)$.
- **Priority Scoring:** Computes a composite Priority Score (1–10 scale) using:
  $$\text{Priority Score} = 0.4 \times (\text{Difficulty} \times 2) + 0.6 \times \text{Urgency}$$
- **Readiness Health Score:** Evaluates overall schedule stability on a 0–100 scale:
  - Deducts points for exams occurring within $\le 3$ days (-15 pts/subject).
  - Deducts points for high-difficulty subjects ($\ge 4$) with low study progress (-10 pts/subject).
  - Deducts points if total remaining study hours required exceed the total available study hours before all exams.

### 3. ACT
- Invokes the `StudyScheduler` to allocate study hours daily based on calculated priority weights.
- Generates a **Dynamic Weekly Timetable** (7-day grid) that shifts study hours dynamically when exams pass (e.g. once a subject's exam is over, its hours are redistributed to other subjects for the rest of the week).
- Provides actionable recommendations (e.g., active recall vs. concept-building warnings) and identifies subjects needing urgent focus.

---

## 🛠️ Architecture & Project Structure

The project separates concerns using Object-Oriented Design patterns, ensuring scalability and ease of testing:

```
study-planner-agent/
│
├── app.py                   # Main Flask Application & API Routes
│
├── planner/                 # Core Agentic Planning Package
│   ├── __init__.py          # Package Initialization
│   ├── agent.py             # Subject, AgentState, and StudyAgent classes
│   ├── scheduler.py         # StudyScheduler classes (Daily & Weekly)
│   └── analytics.py         # StudyAnalytics metrics & Chart.js data formatters
│
├── templates/
│   └── index.html           # Glassmorphism Dashboard UI Template
│
├── static/
│   ├── css/
│   │   └── style.css        # Dashboard Theme Stylesheet (Neon Dark theme)
│   └── js/
│       └── dashboard.js     # Frontend Controller, AJAX Handler & Chart.js Renderer
│
├── data/
│   └── schedules.json       # JSON Persistence Storage
│
├── reports/                 # Holds generated TXT & JSON export downloads
│
├── requirements.txt         # Minimalist Python dependencies list
└── README.md                # System Documentation (This file)
```

---

## 🎨 System Diagram

```mermaid
graph TD
    User([Student/User]) -->|Manages subjects / settings| HTML[index.html - Web Dashboard]
    HTML -->|AJAX API Calls| App[app.py - Flask Backend]
    
    subgraph Backend Core (Object-Oriented Planner)
        App -->|Load/Save State| AgentState[planner/agent.py - AgentState & Subject]
        App -->|Execute Workflow| StudyAgent[planner/agent.py - StudyAgent Loop]
        
        StudyAgent -->|Observe State| ObserveStage[OBSERVE: Scan subjects & availability]
        StudyAgent -->|Think Analysis| ThinkStage[THINK: Calculate Priority & Health Scores]
        StudyAgent -->|Actuate Planning| ActStage[ACT: Build Schedule & Alerts]
        
        ActStage -->|Query Schedules| Scheduler[planner/scheduler.py - StudyScheduler]
        ActStage -->|Analyze Metrics| Analytics[planner/analytics.py - StudyAnalytics]
    end
    
    App -->|JSON database| DB[(data/schedules.json)]
    Scheduler -->|Return allocations| ActStage
    Analytics -->|Chart.js data structures| App
    
    App -->|File export triggers| Reports[reports/ - Export TXT/JSON Plan]
    App -->|API response data| JS[dashboard.js - Controller]
    JS -->|Render elements & animate charts| HTML
```

---

## 🚀 Installation & Setup

### Prerequisites
- Python 3.8 or higher
- pip (Python package installer)

### Setup Instructions

1. **Clone the Repository** (or navigate to the project directory):
   ```bash
   cd "c:\Users\User\AI PLANNER AGENT"
   ```

2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the Application**:
   ```bash
   python app.py
   ```

4. **Access the Dashboard**:
   Open your browser and navigate to:
   [http://127.0.0.1:5000](http://127.0.0.1:5000)

---

## 💻 Usage Guide
- **Add Subjects**: Enter the subject name, choose the exam date, rate difficulty from 1 (Very Easy) to 5 (Complex), and submit.
- **Update Settings**: Set your academic goal and adjust your daily available study hours using the slider.
- **Trigger Agent Action**: Force the agent to re-run its Observe → Think → Act loop to generate updated schedules, calculate new priorities, and log agent steps in the terminal panel.
- **Study Progress Logging**: Use the `+` and `-` buttons on each subject's progress card to log hours of study completed. The progress bar and statistics will update automatically.
- **Exporting Plans**: Use the "Export Schedule" dropdown to download your study plan as a raw JSON file or a formatted TXT report.

---

## 🔮 Future Improvements
- **Google Calendar Integration:** Sync generated weekly study timetables directly with Google Calendar or Microsoft Outlook.
- **Smarter Time Slots:** Distribute study blocks across specific times of day (e.g. morning, afternoon, evening) based on peak focus levels.
- **Multi-user Support:** Allow multiple students to register, authenticate, and manage their own study schedules separately.
- **Adaptive Scheduling:** Automatically adjust the study difficulty parameter if the user consistently logs more/less progress than expected.
