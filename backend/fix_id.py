import os

files = [
    'scripts/quality_gates/qg_b19_forecast_determinism.py',
    'scripts/quality_gates/qg_b20_horizon_consistency.py',
    'scripts/quality_gates/qg_b21_future_leakage.py',
    'scripts/quality_gates/qg_b22_currency_isolation.py',
    'scripts/quality_gates/qg_b24_replay_determinism.py'
]

for f in files:
    with open(f, 'r', encoding='utf-8') as file:
        content = file.read()
    
    content = content.replace('definition = ForecastDefinition(', 'definition = ForecastDefinition(id="def-1", ')
    content = content.replace('def_biz = ForecastDefinition(', 'def_biz = ForecastDefinition(id="def-biz", ')
    content = content.replace('def_rev = ForecastDefinition(', 'def_rev = ForecastDefinition(id="def-rev", ')
    content = content.replace('def_work = ForecastDefinition(', 'def_work = ForecastDefinition(id="def-work", ')
    content = content.replace('def_a = ForecastDefinition(', 'def_a = ForecastDefinition(id="def-a", ')
    content = content.replace('def_b = ForecastDefinition(', 'def_b = ForecastDefinition(id="def-b", ')
    
    with open(f, 'w', encoding='utf-8') as file:
        file.write(content)
print('Fixed definition_id in tests')
