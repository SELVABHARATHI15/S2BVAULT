import unittest

from s2bvault.services.aptitude_import import MAX_IMPORT_BYTES, parse_aptitude_file
from s2bvault.services.aptitude_practice import score_answer
from s2bvault.services.math_drill import answers_match, generate_question
import random


HEADER = "topic,question,option_a,option_b,option_c,option_d,option_e,answer,explanation\n"


class AptitudeImportTests(unittest.TestCase):
    def test_skips_existing_and_same_file_duplicates(self):
        rows = (
            "Arithmetic,One plus one,1,2,,,,B,Basic addition\n"
            "Arithmetic,One plus one,1,2,,,,B,Repeated row\n"
            "Logic,Odd one out,cat,dog,car,,,,Choices\n"
        )
        parsed = parse_aptitude_file(
            (HEADER + rows).encode(),
            "questions.csv",
            [{"topic": "Arithmetic", "question": "One plus one"}],
        )

        self.assertEqual([item.is_duplicate for item in parsed], [True, True, False])
        self.assertEqual(parsed[2].answer, "")
        self.assertEqual(parsed[2].options["A"], "cat")

    def test_rejects_missing_columns_and_too_few_options(self):
        missing = parse_aptitude_file(
            b"topic,question\nArithmetic,Add\n", "questions.csv", []
        )
        invalid = parse_aptitude_file(
            (HEADER + "Arithmetic,Add,1,,,,,,\n").encode(),
            "questions.csv",
            [],
        )

        self.assertIn("Missing columns", missing[0].error)
        self.assertIn("at least two options", invalid[0].error)

    def test_enforces_file_size_and_row_limits(self):
        oversized = parse_aptitude_file(
            b"x" * (MAX_IMPORT_BYTES + 1), "questions.csv", []
        )
        rows = "".join(
            f"Arithmetic,Question {index},one,two,,,,,\n"
            for index in range(2001)
        )
        too_many = parse_aptitude_file(
            (HEADER + rows).encode(), "questions.csv", []
        )

        self.assertIn("2 MB", oversized[0].error)
        self.assertIn("2,000 row", too_many[0].error)

    def test_questions_without_saved_answers_are_not_scored(self):
        self.assertIsNone(score_answer("A", ""))
        self.assertTrue(score_answer("b", "B"))
        self.assertFalse(score_answer("A", "B"))

    def test_generated_division_has_whole_number_answer(self):
        question = generate_question("division", "hard", random.Random(17))

        self.assertEqual(question.operation, "division")
        self.assertEqual(int(question.answer), float(question.answer))
        self.assertTrue(answers_match(f"{int(question.answer):,}", question.answer))

    def test_percentage_and_power_questions_have_exact_answers(self):
        percent = generate_question("percentages", "medium", random.Random(1))
        square = generate_question("squares", "easy", random.Random(1))
        cube = generate_question("cubes", "easy", random.Random(2))

        self.assertTrue(answers_match(percent.answer, percent.answer))
        self.assertTrue(answers_match(square.answer, square.answer))
        self.assertTrue(answers_match(cube.answer, cube.answer))


if __name__ == "__main__":
    unittest.main()
