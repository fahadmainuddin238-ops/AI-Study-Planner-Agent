import datetime
import uuid
from typing import List, Dict, Any

class Subject:
    """
    Represents a academic subject with its exam details and progress.
    """
    def __init__(self, name: str, exam_date: str, difficulty: int, id: str = None, study_hours_completed: float = 0.0):
        self.id = id if id else str(uuid.uuid4())[:8]
        self.name = name
        self.exam_date_str = exam_date
        self.difficulty = int(difficulty)  # Scale 1-5
        self.study_hours_completed = float(study_hours_completed)
        
        # Core dynamic calculations (populated during THINK phase)
        self.days_remaining = 0
        self.urgency_score = 0.0
        self.priority_score = 0.0
        self.hours_required_total = self.difficulty * 12.0  # Estimate: 12h study per difficulty point
        
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "exam_date": self.exam_date_str,
            "difficulty": self.difficulty,
            "study_hours_completed": self.study_hours_completed,
            "hours_required_total": self.hours_required_total,
            "days_remaining": self.days_remaining,
            "urgency_score": self.urgency_score,
            "priority_score": self.priority_score,
            "progress_percentage": self.get_progress_percentage()
        }
        
    def get_progress_percentage(self) -> float:
        if self.hours_required_total <= 0:
            return 100.0
        percentage = (self.study_hours_completed / self.hours_required_total) * 100
        return min(100.0, round(percentage, 1))

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Subject':
        return cls(
            name=data["name"],
            exam_date=data["exam_date"],
            difficulty=data["difficulty"],
            id=data.get("id"),
            study_hours_completed=data.get("study_hours_completed", 0.0)
        )


class AgentState:
    """
    Holds the state of the agent, including global configuration and active subjects.
    """
    def __init__(self, available_hours_per_day: float = 2.0, study_goal: str = "Pass all exams", subjects: List[Subject] = None):
        self.available_hours_per_day = float(available_hours_per_day)
        self.study_goal = study_goal
        self.subjects = subjects if subjects else []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "available_hours_per_day": self.available_hours_per_day,
            "study_goal": self.study_goal,
            "subjects": [s.to_dict() for s in self.subjects]
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AgentState':
        subjects = [Subject.from_dict(s) for s in data.get("subjects", [])]
        return cls(
            available_hours_per_day=data.get("available_hours_per_day", 2.0),
            study_goal=data.get("study_goal", "Pass all exams"),
            subjects=subjects
        )


class StudyAgent:
    """
    The main Agentic AI class implementing the OBSERVE -> THINK -> ACT cycle.
    """
    def __init__(self):
        self.logs = {
            "observe": [],
            "think": [],
            "act": []
        }
        self.health_score = 100
        self.recommendations = []
        self.attention_subjects = []

    def clear_logs(self):
        self.logs = {
            "observe": [],
            "think": [],
            "act": []
        }
        self.recommendations = []
        self.attention_subjects = []

    def log(self, stage: str, message: str):
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        self.logs[stage].append(f"[{timestamp}] {message}")

    def run_workflow(self, state: AgentState, scheduler_instance, analytics_instance) -> Dict[str, Any]:
        """
        Executes the three stages of the agentic workflow.
        """
        self.clear_logs()
        
        # 1. OBSERVE
        self.observe(state)
        
        # 2. THINK
        self.think(state)
        
        # 3. ACT
        plan_output = self.act(state, scheduler_instance, analytics_instance)
        
        return {
            "logs": self.logs,
            "health_score": self.health_score,
            "recommendations": self.recommendations,
            "attention_subjects": self.attention_subjects,
            "plans": plan_output
        }

    def observe(self, state: AgentState):
        """
        OBSERVE stage: Gathers facts about subjects, availability, and targets.
        """
        self.log("observe", "Starting observation phase...")
        self.log("observe", f"Detected daily study limit: {state.available_hours_per_day} hours/day.")
        self.log("observe", f"Detected global study target/goal: '{state.study_goal}'.")
        self.log("observe", f"Scanning database: Found {len(state.subjects)} active subject(s).")
        
        for sub in state.subjects:
            self.log("observe", f"Observed subject '{sub.name}' -> Exam Date: {sub.exam_date_str}, Difficulty: {sub.difficulty}/5, Progress: {sub.study_hours_completed}h completed out of {sub.hours_required_total}h required.")

    def think(self, state: AgentState):
        """
        THINK stage: Processes observations, evaluates deadlines, ranks urgency,
        and calculates study priorities & student readiness health score.
        """
        self.log("think", "Starting analysis and priority calculation...")
        
        if not state.subjects:
            self.log("think", "No subjects found. Health Score initialized to 100 (Optimal).")
            self.health_score = 100
            return

        today = datetime.date.today()
        total_remaining_hours_needed = 0.0
        total_available_hours_total = 0.0
        
        critical_deadline_count = 0
        neglected_subject_count = 0
        
        for sub in state.subjects:
            # Parse date
            try:
                exam_date = datetime.datetime.strptime(sub.exam_date_str, "%Y-%m-%d").date()
                days_left = (exam_date - today).days
            except ValueError:
                days_left = 10  # Fallback
                self.log("think", f"WARNING: Invalid exam date format for '{sub.name}'. Defaulting to 10 days.")

            sub.days_remaining = max(0, days_left)
            
            # Calculate Urgency Score (1 to 10 scale)
            # If exam is today or in the past, urgency is 10. If exam is in 1 day, urgency is 10.
            # Otherwise, urgency decays as days_left increases.
            if sub.days_remaining <= 1:
                sub.urgency_score = 10.0
            else:
                sub.urgency_score = min(10.0, round(14.0 / sub.days_remaining, 2))
                
            # Calculate Priority Score (1 to 10 scale)
            # 40% weight to Difficulty, 60% weight to Urgency
            difficulty_normalized = sub.difficulty * 2.0  # Scale 1-5 to 1-10
            sub.priority_score = round((0.4 * difficulty_normalized) + (0.6 * sub.urgency_score), 2)
            
            # Tracking study hours deficit
            deficit = max(0.0, sub.hours_required_total - sub.study_hours_completed)
            total_remaining_hours_needed += deficit
            total_available_hours_total += sub.days_remaining * state.available_hours_per_day
            
            self.log("think", f"Subject '{sub.name}' evaluation: Days Remaining: {sub.days_remaining}, Urgency: {sub.urgency_score}/10, Priority Score: {sub.priority_score}/10.")
            
            # Warnings identification
            if sub.days_remaining <= 3:
                critical_deadline_count += 1
                self.log("think", f"CRITICAL: Exam for '{sub.name}' is in {sub.days_remaining} days!")
                
            progress_ratio = sub.study_hours_completed / sub.hours_required_total if sub.hours_required_total > 0 else 1.0
            if sub.difficulty >= 4 and progress_ratio < 0.2:
                neglected_subject_count += 1
                self.log("think", f"ALERT: High-difficulty subject '{sub.name}' is under-studied (Progress: {round(progress_ratio * 100, 1)}%).")

        # Rank subjects by priority
        state.subjects.sort(key=lambda x: x.priority_score, reverse=True)
        self.log("think", f"Subjects ranked by priority: {', '.join([s.name for s in state.subjects])}.")
        
        # Calculate Health Score (Readiness Score)
        # Baseline = 100
        health = 100
        
        # Deduct for critical deadlines
        health -= (critical_deadline_count * 15)
        # Deduct for neglected subjects
        health -= (neglected_subject_count * 10)
        
        # Deduct for time deficits
        if total_remaining_hours_needed > total_available_hours_total:
            deficit_pct = ((total_remaining_hours_needed - total_available_hours_total) / total_remaining_hours_needed) * 100
            deduction = min(30, int(deficit_pct * 0.5))
            health -= deduction
            self.log("think", f"ALERT: Total hours needed ({round(total_remaining_hours_needed, 1)}h) exceeds total available hours ({round(total_available_hours_total, 1)}h) before all exams. Deducting {deduction} points from Health Score.")
        
        self.health_score = max(0, min(100, health))
        self.log("think", f"Calculated readiness Health Score: {self.health_score}/100.")

    def act(self, state: AgentState, scheduler_instance, analytics_instance) -> Dict[str, Any]:
        """
        ACT stage: Executes planning actions, generates schedule, and lists
        specific recommendations & subjects requiring extra attention.
        """
        self.log("act", "Starting execution phase (scheduler and recommendation engine)...")
        
        if not state.subjects:
            self.log("act", "No actions needed (empty subjects list). Daily and weekly plans are empty.")
            return {"daily": {}, "weekly": {}}

        # Run the scheduler
        self.log("act", "Invoking StudyScheduler to compute daily hours allocation...")
        daily_plan = scheduler_instance.generate_daily_plan(state)
        
        self.log("act", "Invoking StudyScheduler to map weekly timetable blocks...")
        weekly_plan = scheduler_instance.generate_weekly_plan(state, daily_plan)
        
        # Generate dynamic recommendations
        self.log("act", "Compiling agent recommendations...")
        
        # Define attention subjects: any subject with priority score >= 7.0, or days remaining <= 3
        for sub in state.subjects:
            if sub.priority_score >= 7.0 or sub.days_remaining <= 3:
                self.attention_subjects.append(sub.name)
                
        if self.attention_subjects:
            self.log("act", f"Identified subjects requiring attention: {', '.join(self.attention_subjects)}")
            
        # Core recommendations
        if self.health_score < 50:
            self.recommendations.append("Your Readiness Health Score is critical. Consider increasing your available study hours per day or rescheduling non-academic commitments.")
        elif self.health_score < 75:
            self.recommendations.append("Moderate warning. Some exams are approaching quickly. Focus on high-priority subjects first.")
        else:
            self.recommendations.append("Great job! Your study readiness is healthy. Stick to the generated schedule to stay on track.")

        # Specific study recommendations based on difficulty and days remaining
        for sub in state.subjects:
            if sub.days_remaining <= 2:
                self.recommendations.append(f"CRITICAL: Stop learning new concepts for '{sub.name}' and focus solely on mock exams and active recall.")
            elif sub.difficulty >= 4 and sub.get_progress_percentage() < 30:
                self.recommendations.append(f"URGENT: Allocate extra study blocks for high-difficulty subject '{sub.name}' to cover foundational topics.")
            elif sub.get_progress_percentage() > 80:
                self.recommendations.append(f"Review: You are doing well in '{sub.name}' ({sub.get_progress_percentage()}%). Maintain with lightweight weekly reviews.")

        self.log("act", f"Generated {len(self.recommendations)} study recommendations successfully.")
        self.log("act", "Workflow completed.")
        
        return {
            "daily": daily_plan,
            "weekly": weekly_plan
        }
