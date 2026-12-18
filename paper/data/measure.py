#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""本机三层八库 目录结构与规模 实测脚本（只读）。数据截至 2026-12-17。"""
import os, json, datetime
HOME = os.path.expanduser('~')
WB = os.path.join(HOME, '.workbuddy')
PERSONAL = os.path.join(WB, 'user-<UID>-personal')
def stat(p):
    n = b = 0
    for r, ds, fs in os.walk(p):
        for f in fs:
            fp = os.path.join(r, f)
            n += 1
            try: b += os.lstat(fp).st_size
            except OSError: pass
    return {'files': n, 'bytes': b, 'mb': round(b / 1048576, 2)}
def fstat(p):
    return {'files': 1, 'bytes': os.stat(p).st_size, 'mb': round(os.stat(p).st_size / 1048576, 2)}
def merge(*ds):
    out = {'files': 0, 'bytes': 0}
    for d in ds:
        out['files'] += d['files']; out['bytes'] += d['bytes']
    out['mb'] = round(out['bytes'] / 1048576, 2)
    return out

R = {}
# ── 规则层 · 纪律库 ──
ji = {
 'AGENTS.md': fstat(os.path.join(WB, 'AGENTS.md')),
 'ROUTING_INDEX.md': fstat(os.path.join(WB, 'ROUTING_INDEX.md')),
 '变更记录.md': fstat(os.path.join(WB, '变更记录.md')),
 '工具/': stat(os.path.join(WB, '工具')),
 '模板/': stat(os.path.join(WB, '模板')),
}
R['纪律库'] = {'items': ji, 'total': merge(*ji.values())}
# ── 知识库 ──
kb = os.path.join(WB, '知识库')
kb_top_files = [f for f in os.listdir(kb) if os.path.isfile(os.path.join(kb, f))]
kbs = {
 '专题库/': stat(os.path.join(kb, '专题库')),
 '个人/': stat(os.path.join(kb, '个人')),
 '顶层导航与事实卡': {'files': len(kb_top_files), 'bytes': sum(os.lstat(os.path.join(kb, f)).st_size for f in kb_top_files)},
}
kbs['顶层导航与事实卡']['mb'] = round(kbs['顶层导航与事实卡']['bytes'] / 1048576, 2)
R['知识库'] = {'items': kbs, 'total': merge(*kbs.values())}
# 知识库子项
R['知识库']['专题库/工作材料库-trae'] = stat(os.path.join(kb, '专题库', '工作材料库-trae'))
R['知识库']['个人/天涯神贴'] = stat(os.path.join(kb, '个人', '天涯神贴'))
R['知识库']['个人/九域'] = stat(os.path.join(kb, '个人', '九域'))
# ── 经验库 ──
R['经验库'] = {'total': stat(os.path.join(WB, '经验'))}
exp = os.path.join(WB, '经验')
R['经验库']['专项md'] = len([f for f in os.listdir(exp) if f.endswith('.md') and '.bak-' not in f])
R['经验库']['bak'] = len([f for f in os.listdir(exp) if '.bak-' in f])
R['经验库']['外置'] = stat(os.path.join(exp, '外置'))
# ── 记忆库 ──
pers_total = stat(PERSONAL)
pers_files = []
for r, ds, fs in os.walk(PERSONAL):
    for f in fs:
        fp = os.path.join(r, f)
        pers_files.append((os.path.relpath(fp, PERSONAL), os.lstat(fp).st_size))
csv_bak = [x for x in pers_files if '工作全量清单.csv.bak-' in x[0]]
csv_main = [x for x in pers_files if x[0].endswith('工作全量清单.csv')]
proj_mem_files = proj_mem_bytes = proj_mem_projs = 0
wbroot = os.path.join(HOME, 'WorkBuddy')
for d in os.listdir(wbroot):
    mp = os.path.join(wbroot, d, '.workbuddy', 'memory')
    if os.path.isdir(mp):
        proj_mem_projs += 1
        for r, ds, fs in os.walk(mp):
            for f in fs:
                proj_mem_files += 1
                proj_mem_bytes += os.lstat(os.path.join(r, f)).st_size
R['记忆库'] = {
 '常驻目录': pers_total,
 '常驻文件数(去CSV备份)': len(pers_files) - len(csv_bak),
 'CSV备份份数': len(csv_bak),
 'CSV备份MB': round(sum(x[1] for x in csv_bak) / 1048576, 2),
 'CSV现行MB': round(sum(x[1] for x in csv_main) / 1048576, 2),
 '项目日志': {'files': proj_mem_files, 'bytes': proj_mem_bytes, 'mb': round(proj_mem_bytes / 1048576, 2), 'projects': proj_mem_projs},
 'total': {'files': pers_total['files'] + proj_mem_files, 'bytes': pers_total['bytes'] + proj_mem_bytes, 'mb': round((pers_total['bytes'] + proj_mem_bytes) / 1048576, 2)},
}
# ── 项目库 ──
pj = stat(wbroot)
projs = []
for d in os.listdir(wbroot):
    p = os.path.join(wbroot, d)
    if os.path.isdir(p):
        s = stat(p)
        projs.append((s['bytes'], s['files'], d))
projs.sort(reverse=True)
R['项目库'] = {'total': pj, 'proj_dirs': len(projs), 'top5': [{'name': d, 'files': n, 'mb': round(b / 1048576, 1)} for b, n, d in projs[:5]]}
# ── 专家库 ──
mp = os.path.join(WB, 'plugins/marketplaces/my-experts/plugins')
exps = []
for x in sorted(os.listdir(mp)):
    s = stat(os.path.join(mp, x))
    exps.append({'name': x, 'files': s['files'], 'mb': s['mb'], 'agents': os.path.isdir(os.path.join(mp, x, 'agents'))})
R['专家库'] = {'total': stat(mp), 'packages': exps}
# ── 技能库 ──
sk = os.path.join(WB, 'skills')
sd = [d for d in os.listdir(sk) if os.path.isdir(os.path.join(sk, d)) and not os.path.islink(os.path.join(sk, d))]
sl = [d for d in os.listdir(sk) if os.path.islink(os.path.join(sk, d))]
R['技能库'] = {'total': stat(sk), 'dirs': len(sd), 'symlink_dirs': sl,
 'anatomy': stat(os.path.join(sk, 'anatomy')), 'tabbit': stat(os.path.join(sk, 'tabbit'))}
# ── 插件库（plugins/ 去掉 marketplaces/my-experts，专家库另计）──
pl_all = stat(os.path.join(WB, 'plugins'))
pl_ex = stat(os.path.join(WB, 'plugins/marketplaces/my-experts'))
R['插件库'] = {
 'plugins全部': pl_all,
 'cache': stat(os.path.join(WB, 'plugins/cache')),
 'marketplaces': stat(os.path.join(WB, 'plugins/marketplaces')),
 'excluded_my_experts': pl_ex,
 'total': {'files': pl_all['files'] - pl_ex['files'], 'bytes': pl_all['bytes'] - pl_ex['bytes'], 'mb': round((pl_all['bytes'] - pl_ex['bytes']) / 1048576, 2)},
 'installed_count': len(json.load(open(os.path.join(WB, 'plugins/installed_plugins.json')))['plugins']),
 'market_count': len(set(k.split('@')[-1] for k in json.load(open(os.path.join(WB, 'plugins/installed_plugins.json')))['plugins'])),
}
# ── 汇总 ──
libs = ['纪律库','知识库','经验库','记忆库','项目库','专家库','技能库','插件库']
tot = merge(*[R[k]['total'] for k in libs])
R['_total'] = tot
R['_layers'] = {
 '规则层': merge(R['纪律库']['total']),
 '沉淀层': merge(R['知识库']['total'], R['经验库']['total'], R['记忆库']['total'], R['项目库']['total']),
 '能力层': merge(R['专家库']['total'], R['技能库']['total'], R['插件库']['total']),
}
R['_meta'] = {'generated': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), 'root': HOME + '/.workbuddy + ~/WorkBuddy'}
json.dump(R, open(os.path.join(os.path.dirname(__file__), 'measure.json'), 'w'), ensure_ascii=False, indent=1)
print(json.dumps({k: (v['total'] if isinstance(v, dict) and 'total' in v else v) for k, v in R.items() if k in libs + ['_total', '_layers']}, ensure_ascii=False, indent=1))
print('exps:', len(R['专家库']['packages']), 'skills:', R['技能库']['dirs'], 'symlinks:', R['技能库']['symlink_dirs'])
print('skills total:', R['技能库']['total'], 'anatomy', R['技能库']['anatomy'])
print('mem:', R['记忆库']['常驻目录'], 'csvbak', len(csv_bak), R['记忆库']['CSV备份MB'], 'mem total', R['记忆库']['total'])
print('proj:', R['项目库']['total'], R['项目库']['proj_dirs'], R['项目库']['top5'])
print('plugin:', R['插件库']['total'], R['插件库']['installed_count'], R['插件库']['market_count'])
