"""ID 검사 — 기능 · 테스트 ID의 형식 · 중복 · 매핑↔주석 (reservations 앱 테스트).

DB 없이 파일만 읽는다. 로직은 catalog/tests/ids.py.
"""

from django.test import SimpleTestCase

from catalog.tests import ids

APP = "reservations"


class IdConsistencyTests(SimpleTestCase):
    def assertNoProblems(self, problems):
        self.assertEqual(problems, [], "\n" + "\n".join(problems))

    # ID 형식이 맞다
    def test_ids_have_valid_format(self):
        self.assertNoProblems(ids.format_problems())

    # ID가 겹치지 않는다
    def test_ids_are_unique(self):
        self.assertNoProblems(ids.duplicate_problems())

    # 매핑과 테스트 주석의 ID가 서로 맞는다
    def test_mapping_matches_test_comments(self):
        self.assertNoProblems(ids.mapping_problems(APP))
