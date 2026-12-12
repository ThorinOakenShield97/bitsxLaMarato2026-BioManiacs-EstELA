import unittest
import json
import numpy as np
from predict import Model, ROOT, FEATURES

class TestModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = Model()
        cls.visit = json.loads((ROOT/"example.json").read_text())

    def test_reference(self):
        actual = self.model.predict(self.visit,thresholds=True)
        reference = json.loads((ROOT/"expected.json").read_text())
        self.assertEqual(actual["clase_experimental_6m"],reference["clase_experimental_6m"])
        for h in ["3m","6m","12m"]:
            np.testing.assert_allclose(list(actual[h].values()),list(reference[h].values()),atol=1e-6)

    def test_curves(self):
        row = np.array([self.visit[k] for k in FEATURES],dtype=float)
        data = np.tile(row,(8,1))
        for i in range(7):
            data[i+1,i] = np.nan
        p = self.model.risks(data)
        self.assertEqual(p.shape,(8,12,5))
        self.assertTrue(np.all(p>=0))
        np.testing.assert_allclose(p.sum(2),1,atol=1e-6)
        self.assertTrue(np.all(np.diff(p[:,:,1:],axis=1)>=0))
        self.assertTrue(np.all(np.diff(p[:,:,0],axis=1)<=0))

    def test_validation(self):
        self.model.predict(dict(self.visit,vc=None))
        for v in [{},dict.fromkeys(FEATURES),dict(self.visit,vc=400),dict(self.visit,imc=20)]:
            with self.assertRaises(ValueError):
                self.model.predict(v)

if __name__=="__main__":
    unittest.main()

