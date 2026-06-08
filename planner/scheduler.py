import datetime
from typing import List, Dict, Any
from planner.agent import AgentState, Subject

class StudyScheduler:
    """
    Handles scheduling algorithms and timetables for daily and weekly study hours.
    """
    def __init__(self):
        pass

    def generate_daily_plan(self, state: AgentState) -> Dict[str, float]:
        """
        Distributes state.available_hours_per_day among active subjects
        proportionately based on their priority scores.
        """
        # Filter subjects that still have upcoming exams (days_remaining > 0)
        active_subjects = [s for s in state.subjects if s.days_remaining > 0]
        
        if not active_subjects:
            return {}

        total_priority = sum(s.priority_score for s in active_subjects)
        if total_priority == 0:
            # Equal distribution if all priorities are 0
            allocation = {}
            share = round(state.available_hours_per_day / len(active_subjects), 1)
            for s in active_subjects:
                allocation[s.name] = share
            return allocation

        allocation = {}
        allocated_sum = 0.0
        
        # Allocate proportionally
        for i, s in enumerate(active_subjects):
            # If it's the last subject, allocate the remainder to avoid rounding loss
            if i == len(active_subjects) - 1:
                hours = round(state.available_hours_per_day - allocated_sum, 1)
                allocation[s.name] = max(0.0, hours)
            else:
                hours = round((s.priority_score / total_priority) * state.available_hours_per_day, 1)
                allocation[s.name] = hours
                allocated_sum += hours

        # Safety check: if rounding caused total to exceed available, adjust the largest allocation
        total_allocated = sum(allocation.values())
        if total_allocated != state.available_hours_per_day and len(allocation) > 0:
            diff = round(state.available_hours_per_day - total_allocated, 1)
            max_key = max(allocation, key=allocation.get)
            allocation[max_key] = max(0.0, round(allocation[max_key] + diff, 1))

        return allocation

    def generate_weekly_plan(self, state: AgentState, daily_plan: Dict[str, float]) -> List[Dict[str, Any]]:
        """
        Generates a dynamic 7-day weekly schedule.
        Adjusts each day's study hours allocations as exams pass (meaning if an exam is 
        scheduled on Day 3, that subject is excluded from Day 4 onwards, and its study hours 
        are redistributed to other subjects).
        """
        weekly_schedule = []
        today = datetime.date.today()
        
        # Generate plan for the next 7 days (including today as Day 0)
        for offset in range(7):
            current_date = today + datetime.timedelta(days=offset)
            day_name = current_date.strftime("%A")
            date_str = current_date.strftime("%b %d")
            
            # Find active subjects for this specific day
            # A subject is active if its exam date is strictly in the future relative to current_date
            active_subjects = []
            for s in state.subjects:
                try:
                    exam_date = datetime.datetime.strptime(s.exam_date_str, "%Y-%m-%d").date()
                    # Student studies up until the day before the exam, or maybe on the day if exam is late
                    # Let's say: active if current_date < exam_date
                    if current_date < exam_date:
                        active_subjects.append(s)
                except ValueError:
                    # Fallback if parsing fails
                    if offset < s.days_remaining:
                        active_subjects.append(s)

            day_allocations = {}
            if not active_subjects:
                # No active exams remaining
                day_allocations = {}
            else:
                # Calculate priority scores for active subjects on this day
                # Weight priorities to distribute the available study hours
                total_priority = sum(s.priority_score for s in active_subjects)
                
                if total_priority == 0:
                    share = round(state.available_hours_per_day / len(active_subjects), 1)
                    for s in active_subjects:
                        day_allocations[s.name] = share
                else:
                    allocated_sum = 0.0
                    for i, s in enumerate(active_subjects):
                        if i == len(active_subjects) - 1:
                            hours = round(state.available_hours_per_day - allocated_sum, 1)
                            day_allocations[s.name] = max(0.0, hours)
                        else:
                            hours = round((s.priority_score / total_priority) * state.available_hours_per_day, 1)
                            day_allocations[s.name] = hours
                            allocated_sum += hours
                            
                    # Rounding correction
                    total_allocated = sum(day_allocations.values())
                    if total_allocated != state.available_hours_per_day and len(day_allocations) > 0:
                        diff = round(state.available_hours_per_day - total_allocated, 1)
                        max_key = max(day_allocations, key=day_allocations.get)
                        day_allocations[max_key] = max(0.0, round(day_allocations[max_key] + diff, 1))

            # Format the output dict
            weekly_schedule.append({
                "day_name": f"{day_name} ({date_str})",
                "allocations": day_allocations,
                "total_hours": sum(day_allocations.values()) if day_allocations else 0.0
            })

        return weekly_schedule
