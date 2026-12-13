import unittest
from title_arm_check import count

TERMS = ['Invalid input is rejected', 'Workflow and state transitions']
B_NAMES = {'Invalid input is rejected'}


def unit(title):
    return ({}, {'title': title})


class TitleArmCheckTest(unittest.TestCase):
    def test_counts_per_arm(self):
        first = {
            'dolibarr|A|1|GET /x|0': unit('Get x returns 200'),
            'dolibarr|B|1|GET /x|0': unit('Invalid input is rejected'),
            'dolibarr|B|2|GET /x|0': unit('Invalid input is rejected: bad id'),
            'dolibarr|C|1|GET /x|0': unit('workflow and state transitions - close then reopen'),
            'dolibarr|C|2|GET /x|0': unit('Invalid input is rejected'),
        }
        r = count(first, TERMS, B_NAMES)
        self.assertEqual(r['A'], {'n': 1, 'named': 0, 'bare': 0, 'cross': 0, 'base_after': 0})
        self.assertEqual(r['B'], {'n': 2, 'named': 2, 'bare': 1, 'cross': 0, 'base_after': 0})
        self.assertEqual(r['C'], {'n': 2, 'named': 2, 'bare': 1, 'cross': 1, 'base_after': 0})

    def test_base_pattern_after_mask(self):
        r = count({'dolibarr|A|1|GET /x|0': unit('Order #12 exists')}, TERMS, B_NAMES)
        self.assertEqual(r['A']['base_after'], 1)

    def test_refuses_heldout_keys(self):
        with self.assertRaises(SystemExit):
            count({'podman|A|1|GET /x|0': unit('t')}, TERMS, B_NAMES)


if __name__ == '__main__':
    unittest.main()
