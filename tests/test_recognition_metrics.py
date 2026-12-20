import unittest

from evaluation.benchmark_recognition import errors


class WordErrors(unittest.TestCase):
    def test_known_counts(self):
        for expected, reference, prediction in (
            ((1, 0, 0), "a cat", "a dog"),
            ((0, 1, 0), "a cat", "cat"),
            ((0, 0, 1), "a cat", "a big cat"),
            ((0, 2, 0), "A cat!", ""),
            ((0, 0, 0), "A CAT!", "a cat"),
        ):
            result = errors(reference, prediction)
            self.assertEqual(tuple(result[k] for k in ("substitutions", "deletions", "insertions")), expected)
