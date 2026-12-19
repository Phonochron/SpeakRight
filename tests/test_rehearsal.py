import unittest

from app.rehearsal import Edit, compare, vocabulary, words


class RehearsalTests(unittest.TestCase):
    def test_alignment_keeps_misheard_words_visible(self):
        self.assertEqual(compare("The hedgehog sleeps.", "The head shot sleeps."),
                         [Edit("Match", "the", "the"), Edit("Extra", "", "head"),
                          Edit("Changed", "hedgehog", "shot"), Edit("Match", "sleeps", "sleeps")])

    def test_missing_words_and_unicode(self):
        self.assertEqual(words("I’m ready — café."), ["i'm", "ready", "café"])
        self.assertEqual(compare("one two", ""), [Edit("Missing", "one", ""), Edit("Missing", "two", "")])

    def test_vocabulary_bounds(self):
        self.assertEqual(vocabulary("hedgehog, habitat; hedgehog"), ("hedgehog", "habitat"))
        with self.assertRaises(ValueError):
            vocabulary("a"*221)
        with self.assertRaises(ValueError):
            compare("one "*651, "")
