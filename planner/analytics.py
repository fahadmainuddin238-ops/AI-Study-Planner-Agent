from typing import Dict, Any, List
from planner.agent import AgentState, Subject

class StudyAnalytics:
    """
    Computes study stats, overall progress metrics, and structures data
    specifically for consumption by frontend charts (Chart.js).
    """
    def __init__(self):
        pass

    def calculate_statistics(self, state: AgentState, health_score: int) -> Dict[str, Any]:
        """
        Calculates high-level statistics for the dashboard dashboard.
        """
        if not state.subjects:
            return {
                "total_subjects": 0,
                "average_difficulty": 0.0,
                "next_exam_name": "None",
                "next_exam_days": -1,
                "total_hours_required": 0.0,
                "total_hours_completed": 0.0,
                "overall_progress_percentage": 0.0,
                "health_score": 100,
                "health_status": "Optimal"
            }

        total_subjects = len(state.subjects)
        avg_difficulty = round(sum(s.difficulty for s in state.subjects) / total_subjects, 1)
        
        # Find next exam
        active_upcoming = [s for s in state.subjects if s.days_remaining >= 0]
        if active_upcoming:
            # Sort by days remaining ascending
            next_subject = min(active_upcoming, key=lambda x: x.days_remaining)
            next_exam_name = next_subject.name
            next_exam_days = next_subject.days_remaining
        else:
            next_exam_name = "All exams completed!"
            next_exam_days = 0

        total_hours_req = sum(s.hours_required_total for s in state.subjects)
        total_hours_comp = sum(s.study_hours_completed for s in state.subjects)
        
        overall_progress = 0.0
        if total_hours_req > 0:
            overall_progress = round((total_hours_comp / total_hours_req) * 100, 1)

        # Health status label
        if health_score >= 85:
            health_status = "Optimal"
        elif health_score >= 70:
            health_status = "Good"
        elif health_score >= 50:
            health_status = "Moderate"
        else:
            health_status = "Critical"

        return {
            "total_subjects": total_subjects,
            "average_difficulty": avg_difficulty,
            "next_exam_name": next_exam_name,
            "next_exam_days": next_exam_days,
            "total_hours_required": total_hours_req,
            "total_hours_completed": total_hours_comp,
            "overall_progress_percentage": overall_progress,
            "health_score": health_score,
            "health_status": health_status
        }

    def prepare_charts_data(self, state: AgentState, daily_plan: Dict[str, float]) -> Dict[str, Any]:
        """
        Structures subject priorities, daily allocations, and urgency bubble metrics.
        """
        if not state.subjects:
            return {
                "priorities": {"labels": [], "data": []},
                "allocations": {"labels": [], "data": []},
                "urgency": []
            }

        # 1. Subject Priorities
        priority_labels = [s.name for s in state.subjects]
        priority_data = [s.priority_score for s in state.subjects]

        # 2. Daily Allocations (Study Hours Distribution)
        # Include all subjects, even those with 0 hours, to make the chart complete
        allocation_labels = []
        allocation_data = []
        for s in state.subjects:
            allocation_labels.append(s.name)
            allocation_data.append(daily_plan.get(s.name, 0.0))

        # 3. Urgency Bubble Data
        # X: Days Remaining, Y: Difficulty, R: Priority Score (bubble radius)
        # Bubble chart configuration requires datasets in the form: {x, y, r}
        urgency_bubbles = []
        for s in state.subjects:
            urgency_bubbles.append({
                "x": s.days_remaining,
                "y": s.difficulty,
                "r": max(5, int(s.priority_score * 3)), # Minimum bubble radius of 5px for display
                "label": s.name
            })

        return {
            "priorities": {
                "labels": priority_labels,
                "data": priority_data
            },
            "allocations": {
                "labels": allocation_labels,
                "data": allocation_data
            },
            "urgency": urgency_bubbles
        }
