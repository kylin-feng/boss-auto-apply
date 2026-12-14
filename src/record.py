# -*- coding: utf-8 -*-
"""汇总当日批次结果，去重后写入投递记录。

用法:
    python -X utf8 src/record.py --date 2026-01-01
"""
import argparse
import datetime
import glob
import io
import json
import os
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def parse_salary(text):
    m = re.match(r'(\d+)-(\d+)K', text or '')
    if not m:
        return 0, 0
    return int(m.group(1)), int(m.group(2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--date', default=datetime.date.today().isoformat())
    ap.add_argument('--batch-dir', default=os.path.join(BASE, 'data', 'batches'))
    ap.add_argument('--out', default=os.path.join(BASE, 'data', 'applied.jsonl'))
    args = ap.parse_args()

    tag = args.date.replace('-', '')
    files = sorted(glob.glob(os.path.join(args.batch_dir, 'wapi_batch_%s_*.json' % tag)))
    if not files:
        print('no batch files for %s' % args.date)
        return

    seen = set()
    entries = []
    for path in files:
        try:
            items = json.load(open(path, encoding='utf-8'))
        except Exception:
            continue
        for item in items:
            parts = (item or '').split('|')
            if len(parts) < 2 or not parts[0] or not parts[1]:
                continue
            company, job = parts[0], parts[1]
            salary = parts[2] if len(parts) > 2 else ''
            key = company + '|' + job
            if key in seen:
                continue
            seen.add(key)
            sal_min, sal_max = parse_salary(salary)
            entries.append({
                'date': args.date,
                'company': company,
                'job': job,
                'salary': salary,
                'sal_min_k': sal_min,
                'sal_max_k': sal_max,
                'source': 'wapi',
            })

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, 'a', encoding='utf-8') as f:
        for entry in entries:
            f.write(json.dumps(entry, ensure_ascii=False) + '\n')

    print('recorded %s: %d new (batch files: %d)' % (args.date, len(entries), len(files)))


if __name__ == '__main__':
    main()
