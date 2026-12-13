"""Лабораторна робота №3 — варіант 12. Перевірка плану проєкту."""
import csv, random, statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent
DEADLINE_DAYS=30
RATE=400
BUDGET_LIMIT=150_000
RESERVE_PCT=0.20
RUNS=10_000
SEED=2026
with (HERE/'estimates.csv').open(encoding='utf-8-sig',newline='') as f:
    rows=list(csv.DictReader(f))
leaves=[r for r in rows if r['O']]
groups=[r for r in rows if r['code']!='0' and not r['O']]
by={r['code']:r for r in rows}
print('=== R1: WBS / ПРАВИЛО 100% ===')
assert len(leaves)>=12, 'Потрібно щонайменше 12 листових пакетів'
assert len(groups)>=6, 'Потрібно щонайменше 6 груп робіт'
assert len(by)==len(rows), 'Коди WBS мають бути унікальними'
assert by['0']['hours'].isdigit()
assert sum(int(r['hours']) for r in groups)==int(by['0']['hours']), 'Сума груп не дорівнює проєкту'
leaf_codes={r['code'] for r in leaves}
assert all(r['parent'] in {g['code'] for g in groups} for r in leaves)
for g in groups:
    child=[r for r in leaves if r['parent']==g['code']]
    assert child, f"Порожня група {g['code']}"
    child_hours=sum(int(x['hours']) for x in child)
    assert child_hours==int(g['hours']), f"Порушено 100% правило для {g['code']}"
    print(f"{g['code']} {g['name']}: {child_hours} год; 100% покриття")
total_hours=sum(int(r['hours']) for r in leaves)
assert total_hours==int(by['0']['hours'])
print(f"Листових пакетів: {len(leaves)}; груп: {len(groups)}; разом: {total_hours} год")
# PERT
p={}
for r in leaves:
    o,m,hi=map(float,(r['O'],r['M'],r['P']))
    assert o<=m<=hi, f"Некоректні O/M/P у {r['code']}"
    p[r['code']]={'name':r['name'],'o':o,'m':m,'p':hi,'e':(o+4*m+hi)/6,'sd':(hi-o)/6,'hours':int(r['hours']),'role':r['role'],'preds':[x for x in r['predecessors'].split(';') if x]}
order=[r['code'] for r in leaves]
for c in order:
    assert all(x in p and order.index(x)<order.index(c) for x in p[c]['preds']), f"Некоректний попередник у {c}"
print('\n=== R2: PERT ===')
for c in order:
    x=p[c]
    print(f"{c}: O={x['o']:.1f}, M={x['m']:.1f}, P={x['p']:.1f}; E={x['e']:.2f} дн.; σ={x['sd']:.2f}; {x['hours']} год")
# Desharnais comparison: median effort per adjusted function point
with (HERE/'desharnais.csv').open(encoding='utf-8-sig',newline='') as f:
    ds=list(csv.DictReader(f))
ratios=[float(x['Effort'])/float(x['PointsAjust']) for x in ds if float(x['PointsAjust'])>0]
med=statistics.median(ratios)
fp=22
model_hours=med*fp
print(f"\nЗвірка Desharnais: {len(ds)} записів; медіана {med:.2f} год/FP; {fp} FP = {model_hours:.1f} год; WBS = {total_hours} год; різниця = {(total_hours/model_hours-1)*100:+.1f}%")
# CPM forward/backward pass
print('\n=== R3: CPM ===')
es={}; ef={}; succ={c:[] for c in order}
for c in order:
    preds=p[c]['preds']
    es[c]=max((ef[x] for x in preds),default=0.0)
    ef[c]=es[c]+p[c]['e']
    for x in preds: succ[x].append(c)
project=max(ef.values()); ls={}; lf={}
for c in reversed(order):
    lf[c]=min((ls[x] for x in succ[c]),default=project)
    ls[c]=lf[c]-p[c]['e']
critical=[]
for c in order:
    slack=ls[c]-es[c]
    if abs(slack)<1e-7: critical.append(c)
    print(f"{c}: ES={es[c]:.2f} EF={ef[c]:.2f} LS={ls[c]:.2f} LF={lf[c]:.2f} резерв={slack:.2f} дн.")
print(f"Тривалість CPM: {project:.2f} роб. дн.; критичний шлях: {' -> '.join(critical)}")
# Resource check: tasks with the same individual owner must not overlap.
print('\nПеревірка ресурсів:')
conflicts=[]
for i,a in enumerate(order):
    for b in order[i+1:]:
        if p[a]['role']==p[b]['role'] and p[a]['role'] not in ('PM','Reviewer'):
            if max(es[a],es[b]) < min(ef[a],ef[b])-1e-7:
                conflicts.append((p[a]['role'],a,b))
if conflicts:
    print('Виявлено конфлікти:', conflicts)
else:
    print('Конфліктів за ролями у CPM-інтервалах не виявлено.')
# Residual risk values after planned responses; values are documented in risks.md.
risks=[
 ('Технічні журнали або метадані можуть пов’язати відповідь з особою',.05,2.0),
 ('Механізм захисту від повторної участі можна обійти',.08,1.5),
 ('Низька кількість відповідей',.10,1.0),
 ('Зміна вимог кафедри до звітів',.05,1.0),
 ('Затримка незалежного перевіряючого',.08,1.5),
 ('Несанкціонований доступ до агрегованих звітів',.03,2.0),
]
re=sum(prob*impact for _,prob,impact in risks)
print(f"\n=== R4: РИЗИКИ ===\nСумарна експозиція RE={re:.2f} роб. дн.")
rng=random.Random(SEED); durations=[]
for _ in range(RUNS):
    ends={}
    for c in order:
        x=p[c]
        d=rng.triangular(x['o'],x['p'],x['m'])
        ends[c]=max((ends[q] for q in x['preds']),default=0.0)+d
    extra=sum(impact for _,prob,impact in risks if rng.random()<prob)
    durations.append(max(ends.values())+extra)
durations.sort()
def pct(q): return durations[min(int(q*RUNS),RUNS-1)]
on_time=sum(x<=DEADLINE_DAYS for x in durations)/RUNS*100
print(f"Монте-Карло: {RUNS} прогонів, seed={SEED}; P50={pct(.50):.2f}; P80={pct(.80):.2f}; P90={pct(.90):.2f} роб. дн.")
print(f"Ймовірність завершити за {DEADLINE_DAYS} днів: {on_time:.1f}%")
# Budget
base=total_hours*RATE
reserve_hours=round(total_hours*RESERVE_PCT)
reserve=reserve_hours*RATE
total=base+reserve
print('\n=== R5: БЮДЖЕТ ===')
print(f"Базові роботи: {total_hours} * {RATE} = {base:,} грн")
print(f"Резерв {RESERVE_PCT:.0%}: {reserve_hours} год = {reserve:,} грн")
print(f"Разом: {total:,} грн; ліміт {BUDGET_LIMIT:,}; запас {BUDGET_LIMIT-total:,} грн")
assert total<=BUDGET_LIMIT, 'Перевищено бюджетний ліміт'
summary=(f"hours={total_hours}\nbase_cost={base}\nreserve_hours={reserve_hours}\nreserve_cost={reserve}\ntotal_budget={total}\nproject_duration={project:.4f}\ncritical_path={' -> '.join(critical)}\np50={pct(.50):.4f}\np80={pct(.80):.4f}\np90={pct(.90):.4f}\non_time={on_time:.4f}\nrisk_exposure={re:.4f}\ndesh_median={med:.4f}\ndesh_hours={model_hours:.4f}\n")
(HERE/'calculation_summary.txt').write_text(summary,encoding='utf-8')
