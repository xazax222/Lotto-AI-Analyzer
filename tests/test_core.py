import math, unittest
from datetime import date
import numpy as np
import core
from app import synthetic

class TestCore(unittest.TestCase):
    def test_txt(self):
        rows=core.parse_archive('1. 27.01.1957 8,12,31,39,43,45\n2. 03.02.1957 5,10,11,22,25,27')
        self.assertEqual(rows[0],(1,'1957-01-27',[8,12,31,39,43,45]))
        self.assertEqual(core.parse_archive(core.canonical(rows)),rows)
    def test_csv(self):
        raw='numer;data;godzina;liczby;dodatkowe;mnoznik;premia\n1;1957-01-27;;8,12,31,39,43,45;;;\n'
        self.assertEqual(core.parse_archive(raw)[0][0],1)
    def test_invalid(self):
        for raw in ['1. 27.01.1957 1,1,2,3,4,5','1. 27.01.1957 1,2,3,4,5,50','1. 27.01.1957 1,2,3,4,5,6\n1. 28.01.1957 1,2,3,4,5,6']:
            with self.assertRaises(ValueError): core.parse_archive(raw)
    def test_null(self):
        self.assertAlmostEqual(core.PMF.sum(),1)
        self.assertAlmostEqual(core.PMF[6],1/13983816)
        self.assertAlmostEqual(core.PMF@np.arange(7),36/49)
        self.assertAlmostEqual(sum(core.summary([0]*20)['expected_hist']),20)
    def test_prefix_no_leakage(self):
        a=core.matrix(synthetic(800)); f=core.features(a)
        for n in (100,450,799): np.testing.assert_array_equal(f[:n+1],core.features(a[:n]))
    def test_random(self):
        rows=synthetic(1800,123); result=core.backtest(rows,400,400)
        self.assertFalse(result['signal']); self.assertEqual(len(result['models']),7)
        self.assertEqual(result['models'][0]['test']['draws'],400)
        self.assertEqual(result['test_range'][0],rows[-400][1]);self.assertEqual(result['validation_range'][-1],rows[-401][1])
        for m in result['models']:
            self.assertEqual(len(set(m['next'])),6); self.assertTrue(all(1<=n<=49 for n in m['next']))
            self.assertEqual(sum(m['test']['hist']),400)
        self.assertEqual(result['selected'],max(result['models'][1:],key=lambda x:x['validation']['mean'])['name'])
    def test_bias(self):
        result=core.backtest(synthetic(1800,123,True),400,400)
        self.assertTrue(result['signal'])
    def test_stats(self):
        r=synthetic(500);s=core.statistics(r)
        self.assertEqual(sum(v['count'] for v in s['numbers']),3000)
        self.assertEqual(sum(s['overlap_hist']),499)
        self.assertEqual(sum(s['odd_hist']),500)
        self.assertEqual(sum(y['draws'] for y in s['annual']),500)
    def test_tie_breaks(self):
        rng=np.random.default_rng(42); picks=[tuple(core.top6(np.zeros(49),rng)) for _ in range(10)]
        self.assertEqual(len(set(picks)),10)
    def test_limits(self):
        with self.assertRaises(ValueError): core.backtest(synthetic(50),100,100)

if __name__=='__main__': unittest.main()
