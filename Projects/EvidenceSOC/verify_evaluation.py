"""Recheck the archived evaluation without calling a model or opening a network connection."""
from collections import Counter
from functools import cache
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from experiment_suite import audit, detector_results, sample_cases, Casebook, SNAPSHOT
from generate_dataset import generate, write_dataset
from case_review import statements
from blind_review import score


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    with ZipFile('stage7-measurements.zip') as z:
        key, paired, detectors = [json.loads(z.read(n+'.json')) for n in ('key','briefings','detectors')]
    folder = Path('submission/review')
    scores = score(key, [folder / (r+'-ratings.csv') for r in ('R1','R2')])
    require(scores == json.loads((folder/'scores.json').read_bytes()), 'Published ratings differ')
    require([d['dataset_seed'] for d in detectors] == [42,43,44], 'Missing seed')
    with TemporaryDirectory() as tmp:
        for d in detectors:
            seed = d['dataset_seed']
            root = Path(tmp)/str(seed)
            write_dataset(root, generate(seed))
            actual = detector_results(root)
            for field in ('manifest_sha256','metrics','families','test_events','test_scenarios',
                          'train_events','calibration_events','calibration_budget','calibration_model_alerts'):
                require(actual[field] == d[field], (seed,field))
            require(abs(actual['threshold']-d['threshold']) < 1e-10, 'Threshold mismatch')
            print('PASS seed',seed,'test scenarios',actual['test_scenarios'],'threshold',round(actual['threshold'],10))
        book = Casebook(Path(tmp)/'42', SNAPSHOT)
        replay = cache(book.replay)
        keys = [p['case_id'] for p in paired['cases']]
        require(keys == sample_cases(book) and len(set(keys)) == 20, 'Case selection mismatch')
        for assignment in key['reviewers'].values():
            require({v['case'] for v in assignment.values()} == set(keys), 'Reviewer alignment')
        for mode in ('baseline','llama'):
            totals = Counter()
            for p in paired['cases']:
                case = book.detail(p['case_id'])
                review = p[mode]['review']
                require(review['case_id'] == p['case_id'], 'Case mismatch')
                expected = {f['trigger_id']: statements(f) for f in case['findings']}
                for fact in review['facts']:
                    ref = expected[fact['trigger_id']][fact['signal']]
                    require(fact['text'] == ref['text'], (p['case_id'],'Text differs'))
                checked = audit(case,review,replay)
                require(checked == p[mode]['audit'], (p['case_id'],'audit mismatch'))
                require(checked['facts']==checked['supported'], 'Failed support check')
                totals.update({k:checked[k] for k in ('facts','supported','covered','available')})
                totals['incomplete_cases'] += int(checked['covered'] < checked['available'])
            print('PASS',mode,dict(totals))
        print('PASS reviewer scoring',json.dumps(scores,sort_keys=True))
        print('PASS follow-up differences',sum(p['baseline']['audit']['check'] != p['llama']['audit']['check'] for p in paired['cases']))
        print('No live inference. Replay tests structured facts, not the correctness of recommendations.')


if __name__ == '__main__':
    main()
