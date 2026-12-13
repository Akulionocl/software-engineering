"""Аналіз репозиторію BurntSushi/ripgrep для лабораторної №2 (варіант 12).
Запуск: python analysis.py [шлях_до_клону]; CSV мають лежати поруч зі скриптом.
"""
import os, re, sys, subprocess
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

REPO = sys.argv[1] if len(sys.argv) > 1 else 'repo'
SEED = 2026
PERIODS = [2016, 2019, 2022, 2027]
os.makedirs('charts', exist_ok=True)
commits = pd.read_csv('commits.csv', parse_dates=['date'])
tags = pd.read_csv('tags.csv', parse_dates=['date']).sort_values('date').reset_index(drop=True)
ownership = pd.read_csv('ownership.csv')
evidence = pd.read_csv('evidence.csv')

print('=== R1. EVIDENCE ===')
print(evidence.to_string(index=False))

print('\n=== R2. TAGS / RELEASES ===')
semver = re.compile(r'^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-([0-9A-Za-z.-]+))?(?:\+([0-9A-Za-z.-]+))?$')
strict = tags.tag.astype(str).map(lambda x: bool(semver.fullmatch(x)))
print(f'Tags total (including component crates): {len(tags)}; strict SemVer tags: {strict.sum()} ({strict.mean()*100:.1f}%)')
print('Examples first:', tags.tag.head(5).tolist())
print('Examples last:', tags.tag.tail(5).tolist())
# stable semantic tags only; component crate tags are excluded from X.Y.Z version analysis only by label convention
stable = tags[tags.tag.astype(str).str.fullmatch(r'\d+\.\d+\.\d+')].copy().sort_values(['date','tag']).reset_index(drop=True)
print(f'Main-product X.Y.Z tags: {len(stable)}')
if len(stable) > 1:
    gaps = stable.date.diff().dt.days.dropna()
    ix = gaps.idxmax()
    print(f'Main-product tag interval median={gaps.median():.1f} days (same-day tags included); max={gaps.max():.0f} days ({stable.loc[ix-1,"tag"]} -> {stable.loc[ix,"tag"]})')

print('\n=== R3. EVOLUTION ===')
print(f'Commit range: {commits.date.min().date()} — {commits.date.max().date()}')
print(f'Commits={len(commits)}, bots={int(commits.bot.sum())}, non-bot={int((commits.bot==0).sum())}')
print(f'First main-product tag: {stable.iloc[0].tag} ({stable.iloc[0].date.date()}), files={stable.iloc[0].files}, code_files={stable.iloc[0].code_files}')
print(f'Last main-product tag: {stable.iloc[-1].tag} ({stable.iloc[-1].date.date()}), files={stable.iloc[-1].files}, code_files={stable.iloc[-1].code_files}')
commits['year'] = commits.date.dt.year
human = commits[commits.bot == 0]
by_year = human.groupby('year').size()
bots_year = commits[commits.bot == 1].groupby('year').size()
print('Human commits by year:\n'+by_year.to_string())

print('\n=== R4. PEOPLE ===')
counts = human.author.value_counts()
total = len(human)
print(f'Unique non-bot author IDs={len(counts)}; top-3 share={counts.head(3).sum()/total*100:.1f}%')
cum = counts.cumsum()/total
for threshold in (.3,.5,.7):
    n = int((cum < threshold).sum()+1)
    print(f'Bus factor {int(threshold*100)}%={n}')
if len(ownership):
    oc = ownership.owner.value_counts().cumsum()/len(ownership)
    print(f'Files with ownership data={len(ownership)}; owners for 50% files={int((oc<.5).sum()+1)}')

print('\n=== R5. PROCESS / CATEGORIES ===')
commits['merge_share'] = commits.merge
merge_year = commits.groupby('year')['merge'].mean()*100
print(f'Merge commits={int(commits["merge"].sum())}; share={commits["merge"].mean()*100:.2f}%')
print('Categories by period (%):')
nonmerge = human[human["merge"] == 0].copy()
nonmerge['period'] = pd.cut(nonmerge.date.dt.year, bins=[2015.5,2018.5,2021.5,2026.5], labels=['2016-2018','2019-2021','2022-2026'])
cat = pd.crosstab(nonmerge.period, nonmerge.category, normalize='index')*100
print(cat.round(1).to_string())

# Four required charts
plt.figure(figsize=(9,4.8)); plt.plot(stable.date,stable.files,label='Усі файли'); plt.plot(stable.date,stable.code_files,label='Файли коду'); plt.title('Розмір дерева ripgrep за тегами'); plt.xlabel('Дата тегу'); plt.ylabel('Кількість файлів'); plt.legend(); plt.grid(alpha=.25); plt.tight_layout(); plt.savefig('charts/01_release_size.png',dpi=160); plt.close()
years=sorted(commits.year.unique()); plt.figure(figsize=(9,4.8)); plt.bar(years,[int((human.year==y).sum()) for y in years],label='Люди'); plt.bar(years,[int((commits[(commits.year==y)&(commits.bot==1)].shape[0])) for y in years],bottom=[int((human.year==y).sum()) for y in years],label='Боти'); plt.title('Коміти ripgrep за роками'); plt.xlabel('Рік'); plt.ylabel('Кількість комітів'); plt.xticks(years,rotation=45); plt.legend(); plt.tight_layout(); plt.savefig('charts/02_commits_per_year.png',dpi=160); plt.close()
plt.figure(figsize=(9,4.8)); plt.plot(merge_year.index,merge_year.values,marker='o'); plt.title('Частка merge-комітів за роками'); plt.xlabel('Рік'); plt.ylabel('Частка, %'); plt.xticks(years,rotation=45); plt.grid(alpha=.25); plt.tight_layout(); plt.savefig('charts/03_merge_share_per_year.png',dpi=160); plt.close()
ax=cat.plot(kind='bar',stacked=True,figsize=(9,5)); ax.set_title('Категорії змін за періодами'); ax.set_xlabel('Період'); ax.set_ylabel('Частка, %'); plt.xticks(rotation=0); plt.tight_layout(); plt.savefig('charts/04_categories_by_period.png',dpi=160); plt.close()

# Reproducible random sample; own manual classification is intentionally left for student verification.
sample = nonmerge.sample(n=min(30,len(nonmerge)), random_state=SEED)
with open('sample30.md','w',encoding='utf-8') as f:
    f.write('# Ручна перевірка 30 комітів\n\n')
    f.write(f'Вибірка: не-merge коміти, `random_state={SEED}`. Категорія інструмента взята з `commits.csv`. Поле власної категорії залишено для ручної перевірки за повідомленням коміту.\n\n')
    f.write('| № | Hash | Дата | Категорія інструмента | Власна категорія |\n|---:|---|---|---|---|\n')
    for i,r in enumerate(sample.itertuples(),1):
        f.write(f'| {i} | `{r.hash}` | {r.date.date()} | {r.category} | **потрібна ручна перевірка** |\n')
print(f'\nSample30 generated: {len(sample)} rows (manual labels pending).')
print('Charts saved in charts/.')
