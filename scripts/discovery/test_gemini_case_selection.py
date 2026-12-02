import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import profile_cantemist_cases_gemini as p


class SelectionTest(unittest.TestCase):
    def test_only_selected_case_is_requested_and_unknown_fails_before_api(self):
        with tempfile.TemporaryDirectory() as folder:
            archive = Path(folder) / 'cases.zip'
            with zipfile.ZipFile(archive, 'w') as z:
                z.writestr('train-set/cantemist-norm/cc_onco1.txt', 'synthetic fixture one')
                z.writestr('train-set/cantemist-norm/cc_onco2.txt', 'synthetic fixture two')
            output = Path(folder) / 'out.jsonl'
            with patch.object(p, 'request_profile', side_effect=ValueError('fixture')) as request:
                result = p.run_batch(archive, output, 'fake', 'fake', 10, 0, case_ids=['cc_onco2'])
                self.assertEqual(result, (1, 1, 0, 1))
                self.assertEqual(request.call_args.args[2], 'cc_onco2')
                request.reset_mock()
                with self.assertRaises(ValueError):
                    p.run_batch(archive, output, 'fake', 'fake', 10, 0, case_ids=['missing'])
                request.assert_not_called()


if __name__ == '__main__':
    unittest.main()
