import os
import json
import datetime
from flask import Flask, render_template, jsonify, request, send_file, Response
from planner.agent import Subject, AgentState, StudyAgent
from planner.scheduler import StudyScheduler
from planner.analytics import StudyAnalytics

app = Flask(__name__)

# File paths
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
REPORTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reports")
STATE_FILE = os.path.join(DATA_DIR, "schedules.json")

# Ensure directories exist
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)

# Helper function to get relative date strings for initial mock data
def get_relative_date_str(days_ahead: int) -> str:
    target_date = datetime.date.today() + datetime.timedelta(days=days_ahead)
    return target_date.strftime("%Y-%m-%d")

# Initialize state file with sample data if it doesn't exist
def initialize_default_data():
    if not os.path.exists(STATE_FILE):
        default_state = {
            "available_hours_per_day": 3.0,
            "study_goal": "Pass all finals and maintain a 3.8 GPA",
            "subjects": [
                {
                    "id": "ds-101",
                    "name": "Data Structures & Algorithms",
                    "exam_date": get_relative_date_str(5),
                    "difficulty": 4,
                    "study_hours_completed": 12.5
                },
                {
                    "id": "arch-202",
                    "name": "Computer Architecture",
                    "exam_date": get_relative_date_str(10),
                    "difficulty": 5,
                    "study_hours_completed": 8.0
                },
                {
                    "id": "disc-303",
                    "name": "Discrete Mathematics",
                    "exam_date": get_relative_date_str(2),
                    "difficulty": 3,
                    "study_hours_completed": 20.0
                }
            ]
        }
        with open(STATE_FILE, 'w') as f:
            json.dump(default_state, f, indent=4)

initialize_default_data()

def load_state() -> AgentState:
    with open(STATE_FILE, 'r') as f:
        data = json.load(f)
    return AgentState.from_dict(data)

def save_state(state: AgentState):
    with open(STATE_FILE, 'w') as f:
        json.dump(state.to_dict(), f, indent=4)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/state', methods=['GET'])
def get_state():
    try:
        state = load_state()
        
        # Instantiate services to perform calculation
        agent = StudyAgent()
        scheduler = StudyScheduler()
        analytics = StudyAnalytics()
        
        # Run thinking & planning process to attach live scores & plans
        agent.run_workflow(state, scheduler, analytics)
        stats = analytics.calculate_statistics(state, agent.health_score)
        charts_data = analytics.prepare_charts_data(state, scheduler.generate_daily_plan(state))
        
        # Structure the payload
        payload = {
            "available_hours_per_day": state.available_hours_per_day,
            "study_goal": state.study_goal,
            "subjects": [s.to_dict() for s in state.subjects],
            "stats": stats,
            "charts": charts_data,
            "logs": agent.logs,
            "recommendations": agent.recommendations,
            "attention_subjects": agent.attention_subjects
        }
        return jsonify(payload)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/subject', methods=['POST'])
def add_subject():
    try:
        data = request.json
        name = data.get("name")
        exam_date = data.get("exam_date")
        difficulty = data.get("difficulty")
        
        if not name or not exam_date or not difficulty:
            return jsonify({"error": "Missing required fields (name, exam_date, difficulty)"}), 400
            
        state = load_state()
        new_subject = Subject(name=name, exam_date=exam_date, difficulty=difficulty)
        state.subjects.append(new_subject)
        save_state(state)
        
        return jsonify({"success": True, "subject": new_subject.to_dict()})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/subject/<subject_id>', methods=['DELETE'])
def delete_subject(subject_id):
    try:
        state = load_state()
        original_len = len(state.subjects)
        state.subjects = [s for s in state.subjects if s.id != subject_id]
        
        if len(state.subjects) == original_len:
            return jsonify({"error": f"Subject with ID {subject_id} not found"}), 404
            
        save_state(state)
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/settings', methods=['POST'])
def update_settings():
    try:
        data = request.json
        available_hours = data.get("available_hours_per_day")
        study_goal = data.get("study_goal")
        
        state = load_state()
        if available_hours is not None:
            state.available_hours_per_day = float(available_hours)
        if study_goal is not None:
            state.study_goal = study_goal
            
        save_state(state)
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/progress', methods=['POST'])
def log_progress():
    try:
        data = request.json
        subject_id = data.get("subject_id")
        hours = data.get("hours")
        
        if not subject_id or hours is None:
            return jsonify({"error": "Missing required fields (subject_id, hours)"}), 400
            
        state = load_state()
        found = False
        for s in state.subjects:
            if s.id == subject_id:
                s.study_hours_completed = max(0.0, s.study_hours_completed + float(hours))
                found = True
                break
                
        if not found:
            return jsonify({"error": f"Subject with ID {subject_id} not found"}), 404
            
        save_state(state)
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/plan/generate', methods=['POST'])
def generate_plan():
    try:
        state = load_state()
        agent = StudyAgent()
        scheduler = StudyScheduler()
        analytics = StudyAnalytics()
        
        workflow_output = agent.run_workflow(state, scheduler, analytics)
        stats = analytics.calculate_statistics(state, agent.health_score)
        charts_data = analytics.prepare_charts_data(state, workflow_output["plans"]["daily"])
        
        response_data = {
            "success": True,
            "logs": workflow_output["logs"],
            "health_score": workflow_output["health_score"],
            "recommendations": workflow_output["recommendations"],
            "attention_subjects": workflow_output["attention_subjects"],
            "daily_plan": workflow_output["plans"]["daily"],
            "weekly_plan": workflow_output["plans"]["weekly"],
            "stats": stats,
            "charts": charts_data
        }
        return jsonify(response_data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/export/json', methods=['GET'])
def export_json():
    try:
        state = load_state()
        agent = StudyAgent()
        scheduler = StudyScheduler()
        analytics = StudyAnalytics()
        
        workflow = agent.run_workflow(state, scheduler, analytics)
        stats = analytics.calculate_statistics(state, agent.health_score)
        
        export_data = {
            "exported_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "study_goal": state.study_goal,
            "available_hours_per_day": state.available_hours_per_day,
            "statistics": stats,
            "readiness_health_score": agent.health_score,
            "recommendations": agent.recommendations,
            "subjects": [s.to_dict() for s in state.subjects],
            "daily_plan": workflow["plans"]["daily"],
            "weekly_plan": workflow["plans"]["weekly"]
        }
        
        filename = "study_plan_export.json"
        filepath = os.path.join(REPORTS_DIR, filename)
        with open(filepath, 'w') as f:
            json.dump(export_data, f, indent=4)
            
        return send_file(filepath, as_attachment=True, download_name=filename)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/export/txt', methods=['GET'])
def export_txt():
    try:
        state = load_state()
        agent = StudyAgent()
        scheduler = StudyScheduler()
        analytics = StudyAnalytics()
        
        workflow = agent.run_workflow(state, scheduler, analytics)
        stats = analytics.calculate_statistics(state, agent.health_score)
        
        lines = []
        lines.append("=" * 60)
        lines.append("              AI STUDY PLANNER AGENT REPORT")
        lines.append("=" * 60)
        lines.append(f"Generated at: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"Study Goal:   {state.study_goal}")
        lines.append(f"Study Time:   {state.available_hours_per_day} hours/day")
        lines.append("-" * 60)
        lines.append("OVERALL STATISTICS:")
        lines.append(f"  - Total Subjects:        {stats['total_subjects']}")
        lines.append(f"  - Average Difficulty:    {stats['average_difficulty']}/5")
        lines.append(f"  - Next Upcoming Exam:    {stats['next_exam_name']} (in {stats['next_exam_days']} days)")
        lines.append(f"  - Completion Progress:   {stats['overall_progress_percentage']}%")
        lines.append(f"  - Readiness Health Score: {stats['health_score']}/100 ({stats['health_status']})")
        lines.append("-" * 60)
        
        lines.append("SUBJECT LIST DETAILS:")
        for s in state.subjects:
            lines.append(f"  * {s.name}")
            lines.append(f"    - Exam Date: {s.exam_date_str} (in {s.days_remaining} days)")
            lines.append(f"    - Difficulty: {s.difficulty}/5")
            lines.append(f"    - Priority score: {s.priority_score}/10")
            lines.append(f"    - Study completed: {s.study_hours_completed} hours of {s.hours_required_total} hours required ({s.get_progress_percentage()}%)")
            lines.append("")
        lines.append("-" * 60)
        
        lines.append("DAILY STUDY HOURS ALLOCATION:")
        daily = workflow["plans"]["daily"]
        if daily:
            for sub, hrs in daily.items():
                lines.append(f"  - {sub}: {hrs} hours/day")
        else:
            lines.append("  (No active subjects scheduled)")
        lines.append("-" * 60)
        
        lines.append("WEEKLY STUDY TIMETABLE SCHEDULE:")
        weekly = workflow["plans"]["weekly"]
        for day in weekly:
            lines.append(f"  {day['day_name']} (Total: {day['total_hours']} hours)")
            if day["allocations"]:
                for sub, hrs in day["allocations"].items():
                    lines.append(f"    * {sub}: {hrs} hours")
            else:
                lines.append("    * No studies scheduled")
            lines.append("")
        lines.append("-" * 60)
        
        lines.append("AI AGENT RECOMMENDATIONS & ADVISORIES:")
        if agent.recommendations:
            for idx, rec in enumerate(agent.recommendations, 1):
                lines.append(f"  {idx}. {rec}")
        else:
            lines.append("  - No advisories generated.")
        lines.append("=" * 60)
        
        content = "\n".join(lines)
        
        filename = "study_plan_report.txt"
        filepath = os.path.join(REPORTS_DIR, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
            
        return send_file(filepath, as_attachment=True, download_name=filename)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)
