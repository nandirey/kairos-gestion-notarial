import React from 'react';
import './ResponsiveTable.css';

export interface Column<T> {
  key: string;
  label: string;
  render?: (item: T) => React.ReactNode;
}

interface ResponsiveTableProps<T> {
  data: T[];
  columns: Column<T>[];
  renderCard?: (item: T) => React.ReactNode;
  onRowClick?: (item: T) => void;
  className?: string;
}

export function ResponsiveTable<T extends Record<string, any>>({
  data,
  columns,
  renderCard,
  onRowClick,
  className = ''
}: ResponsiveTableProps<T>) {
  // Mobile View: Cards
  if (window.innerWidth < 768 && renderCard) {
    return (
      <div className={`responsive-card-list ${className}`}>
        {data.map((item, index) => (
          <div
            key={index}
            className="responsive-card glass-panel"
            onClick={() => onRowClick?.(item)}
            style={{ cursor: onRowClick ? 'pointer' : 'default' }}
          >
            {renderCard(item)}
          </div>
        ))}
      </div>
    );
  }

  // Desktop View: Table
  return (
    <div className={`table-container ${className}`}>
      <table className="data-table">
        <thead>
          <tr>
            {columns.map((col, idx) => (
              <th key={idx}>{col.label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {data.map((item, index) => (
            <tr
              key={index}
              onClick={() => onRowClick?.(item)}
              style={{ cursor: onRowClick ? 'pointer' : 'default' }}
            >
              {columns.map((col, idx) => (
                <td key={idx}>
                  {col.render ? col.render(item) : item[col.key]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
