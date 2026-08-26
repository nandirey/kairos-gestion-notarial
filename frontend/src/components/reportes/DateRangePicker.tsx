import React from 'react';
import './DateRangePicker.css';

interface DateRangePickerProps {
    startDate: string;
    endDate: string;
    onChange: (start: string, end: string) => void;
}

export const DateRangePicker: React.FC<DateRangePickerProps> = ({ startDate, endDate, onChange }) => {
    return (
        <div className="date-range-picker">
            <input 
                type="date" 
                value={startDate} 
                onChange={(e) => onChange(e.target.value, endDate)}
                className="date-input"
            />
            <span className="date-separator">hasta</span>
            <input 
                type="date" 
                value={endDate} 
                onChange={(e) => onChange(startDate, e.target.value)}
                className="date-input"
            />
        </div>
    );
};
