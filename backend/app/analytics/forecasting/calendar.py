from datetime import datetime, timedelta

class ForecastCalendar:
    """
    Handles business days calculation for forecasting, separating calendar concerns from the engine.
    """
    
    @staticmethod
    def get_target_date(start_date: datetime, horizon_days: int, calendar_type: str = "BUSINESS_DAYS") -> datetime:
        """
        Calculates the target date for a forecast given a horizon.
        """
        if calendar_type == "CALENDAR_DAYS":
            return start_date + timedelta(days=horizon_days)
            
        # Default: BUSINESS_DAYS
        # Skip weekends (Saturday=5, Sunday=6)
        current = start_date
        days_added = 0
        
        while days_added < horizon_days:
            current += timedelta(days=1)
            # 0=Monday, 6=Sunday
            if current.weekday() < 5:
                days_added += 1
                
        return current
        
    @staticmethod
    def is_business_day(date: datetime) -> bool:
        return date.weekday() < 5
