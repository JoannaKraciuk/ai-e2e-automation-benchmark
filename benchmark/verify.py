"""Recalculate the published tables offline using only the reviewed CSV files."""
import csv
from pathlib import Path
from statistics import mean, median, stdev


def load(name):
    with (Path(__file__).parent / 'evidence' / f'{name}.csv').open(encoding='utf-8') as file:
        return list(csv.DictReader(file))


def total(rows, key):
    return sum(int(row[key]) for row in rows)


def verify():
    performance, ui, defects = map(load, ('performance', 'ui', 'defects'))
    assert (len(performance), len(ui), len(defects)) == (33, 20, 12)
    medians = {}
    for variant in 'ABC':
        rows = [r for r in performance if r['variant'] == variant and r['phase'] == 'measure']
        assert sorted(int(r['round']) for r in rows) == list(range(1, 11))
        for r in rows:
            assert int(r['calls']) == int(r['actCalls']) + int(r['assertCalls'])
            assert int(r['totalTokens']) == int(r['inputTokens']) + int(r['outputTokens'])
        times = [int(r['cliMs']) for r in rows]
        medians[variant] = median(times)
        print(variant, sum(r['status'] == 'PASS' for r in rows), 'passes, CLI seconds',
              'mean/median/min/max/sample SD',
              [round(f(times) / 1000, 3) for f in (mean, median, min, max, stdev)])
        print({k: total(rows, k) for k in ('actCalls', 'assertCalls', 'totalTokens',
                                         'providerCached', 'negativeSteps')})
        cases = [r for r in ui if r['variant'] == variant and r['case'] != 'base']
        assert sorted(r['case'] for r in cases) == [f'UI-{i:02}' for i in range(1, 6)]
        for r in cases:
            assert (r['result'] == 'PASS') == (r['verdict'] == 'PASS' and r['state'] == 'OK')
        print('UI passes', sum(r['result'] == 'PASS' for r in cases))
    print('Median reduction B to C (%)', round(100 * (1 - medians['C'] / medians['B']), 1))
    for variant in 'AC':
        cases = [r for r in defects if r['variant'] == variant and r['case'] != 'base']
        assert sorted(r['case'] for r in cases) == [f'BUG-{i:02}' for i in range(1, 6)]
        print(variant, 'detections', sum(r['verdict'] == 'Detected' for r in cases))
    print('All runs including controls, warm-ups and repairs',
          total(performance + ui + defects, 'calls'), 'calls,',
          total(performance, 'totalTokens') + total(ui + defects, 'tokens'), 'tokens')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O to enable evidence checks.')
    verify()
