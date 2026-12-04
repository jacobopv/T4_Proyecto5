from django.test import SimpleTestCase

from scanner.formatting import format_cop, format_date


class FormatCopTests(SimpleTestCase):
    def test_whole_amount_uses_dot_thousands(self):
        self.assertEqual(format_cop(85400), "$ 85.400")
        self.assertEqual(format_cop(85400.0), "$ 85.400")

    def test_millions(self):
        self.assertEqual(format_cop(1234567), "$ 1.234.567")

    def test_decimals_use_comma(self):
        self.assertEqual(format_cop(85400.5), "$ 85.400,50")

    def test_zero_and_none(self):
        self.assertEqual(format_cop(0), "$ 0")
        self.assertEqual(format_cop(None), "—")


class FormatDateTests(SimpleTestCase):
    def test_iso_to_latam(self):
        self.assertEqual(format_date("2026-11-30"), "30/11/2026")

    def test_invalid_and_empty(self):
        self.assertEqual(format_date("no-es-fecha"), "no-es-fecha")
        self.assertEqual(format_date(None), "—")
        self.assertEqual(format_date(""), "—")
