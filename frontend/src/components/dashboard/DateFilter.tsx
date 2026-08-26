import React from 'react';
import './DateFilter.css';

interface DateFilterProps {
  currentFilter: string;
  onFilterChange: (filter: string) => void;
}

export const DateFilter: React.FC<DateFilterProps> = ({ currentFilter, onFilterChange }) => {
  const filters = [
    { value: 'today', label: 'Hoy' },
    { value: '7d', label: 'Últimos 7 días' },
    { value: '30d', label: 'Últimos 30 días' },
    { value: 'this_month', label: 'Este mes' },
    { value: '90d', label: 'Últimos 90 días' },
    { value: 'this_year', label: 'Este año' },
  ];

  return (
    <div className="date-filter-container">
      <select 
        className="date-filter-select"
        value={currentFilter}
        onChange={(e) => onFilterChange(e.target.value)}
      >
        {filters.map(filter => (
          <option key={filter.value} value={filter.value}>
            {filter.label}
          </option>
        ))}
      </select>
    </div>
  );
};
