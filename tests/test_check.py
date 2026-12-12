import os
import subprocess
import unittest

from naptr_rr_check.cli import check_bytes


class CheckTests(unittest.TestCase):
    def verdict(self, text, expected=None):
        data = text.encode('utf-8') if isinstance(text, str) else text
        self.assertEqual(check_bytes(data), (0, []) if expected is None else (1, ['error ' + expected]))

    def command(self, module, *args):
        return subprocess.run(['python3', '-B', '-m', module, *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def test_clean_with_prefix(self):
        self.verdict('NAPTR 100 10 "ab" "" "" printer.example.\n')
        self.verdict('naptr 100 10 "ab" "" "" printer.example.\n')

    def test_clean_without_prefix(self):
        self.verdict('10 20 "" "" "" .')

    def test_clean_both_empty_regexp_only_and_name_only(self):
        for line in ('10 20 "" "" "" .', '10 20 "" "" "zz" .', '10 20 "" "" "" printer.example.'):
            self.verdict(line)

    def test_clean_leading_zeros_and_max(self):
        for prefix in ('00010 00020', '65535 65535'):
            self.verdict(prefix + ' "" "" "" .')

    def test_clean_tabs_crlf_and_no_newline(self):
        self.verdict('NAPTR\t100\t10\t"ab"\t""\t""\tprinter.example.\r\n')
        self.verdict('100 10 "ab" "" "" printer.example.')

    def test_clean_parens_and_text_inside_quotes(self):
        self.verdict('10 20 "" "" "!(a)!" .')
        self.verdict('10 20 "(" "" "" .', 'bad-flags')

    def test_clean_label_63_and_wire_limit_not_applied(self):
        self.verdict('10 20 "" "" "" ' + '.'.join(['a' * 63] * 20) + '.')

    def test_usage_missing_and_extra(self):
        for args in ((), ('a', 'b')):
            p = self.command('naptr_rr_check', *args)
            self.assertEqual((p.returncode, p.stdout, p.stderr), (2, b'', b'usage\n'))

    def test_usage_newline_in_extra_argument(self):
        p = self.command('naptr_rr_check', 'a', 'x\ny')
        self.assertEqual((p.returncode, p.stdout, p.stderr), (2, b'', b'usage\n'))

    def test_unreadable_missing_and_directory(self):
        for path in ('nonexistent-file', '.'):
            p = self.command('naptr_rr_check', path)
            self.assertEqual((p.returncode, p.stdout, p.stderr), (2, b'', b'unreadable\n'))

    def test_too_long_4097_beats_nul(self):
        for data in (b'x' * 4097, b'\0' * 4097):
            self.verdict(data, 'too-long')

    def test_exact_4096_is_not_too_long(self):
        self.verdict(b'x' * 4096, 'bad-shape')

    def test_bad_encoding_nul_and_non_utf8(self):
        for data in (b'\0', bytes([255])):
            self.verdict(data, 'bad-encoding')

    def test_bad_shape_bom_cr_and_second_line(self):
        for data in ('\ufeff10 20 "" "" "" .', '10 20 "" "" "" .\r', '10 20 "" "" "" .\n\n', '10\r 20 "" "" "" .'):
            self.verdict(data, 'bad-shape')

    def test_bad_shape_empty_missing_and_extra(self):
        for data in ('', '65536', '10 20 "" "" ""', 'no 1 "" "" "" . extra'):
            self.verdict(data, 'bad-shape')

    def test_bad_shape_paren_outside_and_semicolon(self):
        for data in ('(10 20 "" "" "" .', '10 20 a(b "" "" .', '10 20 "" "" "" . ; note'):
            self.verdict(data, 'bad-shape')

    def test_bad_string_quotes_and_glued_closer(self):
        for data in ('10 20 "a"b "" "" .', '10 20 "abc\\', '10 20 abc "" "" .'):
            self.verdict(data, 'bad-string')

    def test_bad_string_length_and_octets(self):
        for char in ('a', 'é', '\\"', '\\\\'):
            units = 255 if char in ('a', '\\"') else 127
            self.verdict('10 20 "" "' + char * units + '" "" .')
            self.verdict('10 20 "" "' + char * (units + 1) + '" "" .', 'bad-string')
        self.verdict('10 20 "' + '!' * 256 + '" "" "" .', 'bad-string')

    def test_escape_quote_backslash_and_no_fold(self):
        for flags in ('\\065', 'a\\"b', '\\\\'):
            self.verdict('10 20 "' + flags + '" "" "" .', 'bad-flags')

    def test_bad_order_and_bad_preference(self):
        for token in ('65536', '065535', '+1', '1_0', '١'):
            self.verdict(token + ' 1 "" "" "" .', 'bad-order')
            self.verdict('1 ' + token + ' "" "" "" .', 'bad-preference')

    def test_integer_beats_long_flags(self):
        rest = ' "' + 'a' * 256 + '" "" "" .'
        self.verdict('65536 1' + rest, 'bad-order')
        self.verdict('10 65536' + rest, 'bad-preference')

    def test_split_beats_bad_integer(self):
        self.verdict('65536 1 "abc', 'bad-string')
        self.verdict('no 1 "" "" "" . extra', 'bad-shape')

    def test_bad_flags_and_later_quote_wins(self):
        self.verdict('10 20 "!" "unterminated', 'bad-string')
        self.verdict('10 20 "!" "' + 'a' * 256 + '" "" .', 'bad-flags')

    def test_bad_replacement_shapes(self):
        for name in ('printer.example', '1name.example.', 'a..b.', '-a.example.', 'a-.example.', 'a' * 64 + '.', 'under_score.example.'):
            self.verdict('10 20 "" "" "" ' + name, 'bad-replacement')

    def test_bad_replacement_before_both_set(self):
        self.verdict('10 20 "" "" "zz" printer.example', 'bad-replacement')

    def test_both_set_and_decoded_quote(self):
        self.verdict('10 20 "" "" "zz" printer.example.', 'both-set')
        self.verdict('10 20 "" "" "\\"" .')
        self.verdict('10 20 "" "" "\\"" printer.example.', 'both-set')

    def test_module_and_cli_on_samples(self):
        for module in ('naptr_rr_check', 'naptr_rr_check.cli'):
            for path, code, output in (('samples/clean.txt', 0, b''), ('samples/failing.txt', 1, b'error both-set\n')):
                p = self.command(module, path)
                self.assertEqual((p.returncode, p.stdout, p.stderr), (code, output, b''))


if __name__ == '__main__':
    unittest.main()
