# -*- coding: utf-8 -*-
"""生成 BOSS 直聘注入脚本：把过滤规则与排重表内联进模板。

用法:
    python -X utf8 src/gen_script.py --config config.json --out dist/greet.js
"""
import argparse
import glob
import io
import json
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_pairs(applied_path, batch_dir, today_tag):
    """读取历史投递 + 当日批次，生成 (公司, 岗位名前6字) 排重表。"""
    pairs = set()
    if os.path.exists(applied_path):
        with open(applied_path, encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except Exception:
                    continue
                co = (row.get('company') or '').strip()
                job = (row.get('job') or '').strip()
                if co and job:
                    pairs.add((co, job[:6]))
    for path in glob.glob(os.path.join(batch_dir, 'wapi_batch_%s_*.json' % today_tag)):
        try:
            for item in json.load(open(path, encoding='utf-8')):
                parts = (item or '').split('|')
                if len(parts) >= 2 and parts[0] and parts[1]:
                    pairs.add((parts[0], parts[1][:6]))
        except Exception:
            pass
    return [[c, j] for c, j in sorted(pairs)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', default=os.path.join(BASE, 'config.json'))
    ap.add_argument('--out', default=os.path.join(BASE, 'dist', 'greet.js'))
    ap.add_argument('--date', default='', help='当日标签 YYYYMMDD，用于读取当日批次')
    args = ap.parse_args()

    cfg = json.load(open(args.config, encoding='utf-8'))
    today_tag = args.date or __import__('datetime').date.today().strftime('%Y%m%d')

    pairs = load_pairs(
        os.path.join(BASE, cfg.get('applied_file', 'data/applied.jsonl')),
        os.path.join(BASE, cfg.get('batch_dir', 'data/batches')),
        today_tag,
    )

    tpl = open(os.path.join(BASE, 'src', 'greet.template.js'), encoding='utf-8').read()
    replacements = {
        '__PAIRS__': json.dumps(pairs, ensure_ascii=False),
        '__BLACK__': json.dumps(cfg.get('company_blacklist', []), ensure_ascii=False),
        '__WHITE__': json.dumps(cfg.get('company_whitelist', []), ensure_ascii=False),
        '__CAP__': str(int(cfg.get('cap_per_batch', 20))),
        '__SALARY_MIN__': str(int(cfg.get('salary_min_k', 0))),
        '__REQUIRE_KW__': json.dumps(cfg.get('require_keyword', []), ensure_ascii=False),
        '__EXCLUDE_KW__': json.dumps(cfg.get('exclude_keywords', []), ensure_ascii=False),
        '__INTERVAL__': json.dumps(cfg.get('interval_ms', [3500, 5500])),
    }
    for key, val in replacements.items():
        tpl = tpl.replace(key, val)

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, 'w', encoding='utf-8') as f:
        f.write(tpl)

    print('generated %s | pairs=%d cap=%s salary_min=%sK whitelist=%d blacklist=%d' % (
        args.out, len(pairs), replacements['__CAP__'], replacements['__SALARY_MIN__'],
        len(cfg.get('company_whitelist', [])), len(cfg.get('company_blacklist', []))))


if __name__ == '__main__':
    main()
