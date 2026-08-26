import os
import re

# Fix forecast_engine.py
f_path = 'app/analytics/forecasting/forecast_engine.py'
with open(f_path, 'r', encoding='utf-8') as file:
    content = file.read()
    
new_query = '''
        # Dynamically get the column based on metric_name
        column = getattr(AnalyticsDailyMetric, metric_name, None)
        if column is None:
            raise ValueError(f"Invalid metric name: {metric_name}")
            
        stmt = (
            select(column)
            .where(AnalyticsDailyMetric.date_ref <= cutoff.strftime("%Y-%m-%d"))
            .order_by(AnalyticsDailyMetric.date_ref.asc())
            .limit(days)
        )
'''
content = re.sub(r'stmt = \(\s*select\(AnalyticsDailyMetric.metric_value\).*?\.limit\(days\)\s*\)', new_query, content, flags=re.DOTALL)
with open(f_path, 'w', encoding='utf-8') as file:
    file.write(content)

# Fix accuracy.py
f_path = 'app/analytics/forecasting/accuracy.py'
with open(f_path, 'r', encoding='utf-8') as file:
    content = file.read()
    
new_query_acc = '''
            column = getattr(AnalyticsDailyMetric, snapshot.metric_name, None)
            if column is None:
                continue
                
            actual_stmt = select(column).where(
                AnalyticsDailyMetric.date_ref == snapshot.target_date.strftime("%Y-%m-%d")
            )
'''
content = re.sub(r'actual_stmt = select\(AnalyticsDailyMetric.metric_value\).*?\.date\(\)\s*\)\s*\)', new_query_acc, content, flags=re.DOTALL)
with open(f_path, 'w', encoding='utf-8') as file:
    file.write(content)

# Fix tests
files = [
    'scripts/quality_gates/qg_b19_forecast_determinism.py',
    'scripts/quality_gates/qg_b20_horizon_consistency.py',
    'scripts/quality_gates/qg_b21_future_leakage.py',
    'scripts/quality_gates/qg_b22_currency_isolation.py',
    'scripts/quality_gates/qg_b23_accuracy_calc.py',
    'scripts/quality_gates/qg_b24_replay_determinism.py'
]

for f in files:
    with open(f, 'r', encoding='utf-8') as file:
        content = file.read()
    
    # 1. metric_name="test_determinism", dimension_key="global", date=dt, metric_value=float(i * 10)
    # -> metric_name becomes the column, let's use "revenue" for all
    content = re.sub(r'metric_name="test_[a-z_]+"', 'date_ref=dt.strftime("%Y-%m-%d")', content)
    content = re.sub(r'dimension_key="global",\s*date=dt,\s*metric_value=([^\)]+)', r'revenue=\1', content)
    
    # fix the date_ref for those tests that didn't have loop
    content = re.sub(r'dimension_key="global",\s*date=([^\,]+),\s*metric_value=([^\)]+)', r'date_ref=\1.strftime("%Y-%m-%d"), revenue=\2', content)

    # replacing the definition's metric_name to "revenue" instead of test_...
    content = re.sub(r'metric_name="test_[a-z_]+"', 'metric_name="revenue"', content)
    
    # replacing QG-B22 special metric
    content = content.replace('metric_name="daily_revenue"', 'metric_name="revenue"')
    content = content.replace('metric_name="workload_active"', 'metric_name="expedientes_created"')
    
    # fix awaits for session operations
    content = content.replace('session.commit()', 'await session.commit()')
    content = content.replace('session.rollback()', 'await session.rollback()')
    content = content.replace('session.execute(', 'await session.execute(')
    content = content.replace('session.close()', 'await session.close()')
    content = content.replace('session.refresh(', 'await session.refresh(')
    
    # fix delete logic since we no longer have metric_name on the table
    # Just delete everything from AnalyticsDailyMetric for testing
    content = re.sub(r'DELETE FROM analytics_daily_metrics WHERE metric_name.*?\'\)', 'DELETE FROM analytics_daily_metrics")', content)
    content = re.sub(r'DELETE FROM analytics_forecast_snapshots WHERE metric_name.*?\'\)', 'DELETE FROM analytics_forecast_snapshots")', content)
    
    with open(f, 'w', encoding='utf-8') as file:
        file.write(content)

print('Fixed engines and tests')
