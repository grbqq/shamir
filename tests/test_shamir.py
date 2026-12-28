"""shamir testleri."""

import io
import itertools
import unittest
from contextlib import redirect_stderr, redirect_stdout

from shamir import cli
from shamir.core import (
    ShamirError,
    format_share,
    gf_inv,
    gf_mul,
    parse_share,
    reconstruct,
    split,
)


class GaloisTests(unittest.TestCase):
    def test_known_multiplication(self):
        # AES test vektörü
        self.assertEqual(gf_mul(0x57, 0x83), 0xC1)

    def test_every_nonzero_has_inverse(self):
        for value in range(1, 256):
            self.assertEqual(gf_mul(value, gf_inv(value)), 1, value)

    def test_inverse_of_zero(self):
        with self.assertRaises(ZeroDivisionError):
            gf_inv(0)


class SplitTests(unittest.TestCase):
    def test_threshold_of_five(self):
        secret = b"cok-gizli-sir"
        shares = split(secret, threshold=3, shares=5)
        self.assertEqual(len(shares), 5)
        self.assertEqual([x for x, _ in shares], [1, 2, 3, 4, 5])
        for combo in itertools.combinations(shares, 3):
            self.assertEqual(reconstruct(list(combo)), secret)

    def test_threshold_two_of_three(self):
        secret = b"merhaba"
        shares = split(secret, threshold=2, shares=3)
        for combo in itertools.combinations(shares, 2):
            self.assertEqual(reconstruct(list(combo)), secret)

    def test_fewer_than_threshold_does_not_reveal(self):
        secret = b"bu-sir-uzun-bir-sir-dizisidir"
        shares = split(secret, threshold=3, shares=5)
        self.assertNotEqual(reconstruct(shares[:2]), secret)

    def test_binary_secret(self):
        secret = bytes(range(256))
        shares = split(secret, threshold=2, shares=3)
        self.assertEqual(reconstruct(shares[:2]), secret)

    def test_different_shares_differ(self):
        shares = split(b"abc", threshold=2, shares=3)
        payloads = {y for _, y in shares}
        self.assertEqual(len(payloads), 3)

    def test_invalid_parameters(self):
        with self.assertRaises(ShamirError):
            split(b"", 2, 3)
        with self.assertRaises(ShamirError):
            split(b"x", 1, 3)
        with self.assertRaises(ShamirError):
            split(b"x", 4, 3)
        with self.assertRaises(ShamirError):
            split(b"x", 2, 256)


class ReconstructTests(unittest.TestCase):
    def test_single_share_rejected(self):
        with self.assertRaises(ShamirError):
            reconstruct([(1, b"abc")])

    def test_duplicate_x_rejected(self):
        with self.assertRaises(ShamirError):
            reconstruct([(1, b"ab"), (1, b"cd")])

    def test_length_mismatch_rejected(self):
        with self.assertRaises(ShamirError):
            reconstruct([(1, b"ab"), (2, b"abc")])


class ShareFormatTests(unittest.TestCase):
    def test_roundtrip(self):
        share = (7, b"\x00\xff\x10")
        parsed = parse_share(format_share(share))
        self.assertEqual(parsed, share)

    def test_invalid_share(self):
        for text in ("bozuk", "0:AA", "x:AA", "1:ZZ", "256:AA"):
            with self.assertRaises(ShamirError, msg=text):
                parse_share(text)


class CliTests(unittest.TestCase):
    def run_cli(self, argv):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = cli.main(argv)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_split_and_combine(self):
        code, out, err = self.run_cli(["split", "--secret", "merhaba", "--threshold", "2", "--shares", "3"])
        self.assertEqual(code, 0)
        lines = [line for line in out.strip().split("\n") if line]
        self.assertEqual(len(lines), 3)

        code, combined, _ = self.run_cli(["combine", lines[0], lines[2]])
        self.assertEqual(code, 0)
        self.assertEqual(combined.strip(), "merhaba")

    def test_combine_hex(self):
        code, out, _ = self.run_cli(["split", "--secret", "abc", "--threshold", "2", "--shares", "2"])
        shares = out.strip().split("\n")
        code, combined, _ = self.run_cli(["combine", *shares, "--hex"])
        self.assertEqual(code, 0)
        self.assertEqual(combined.strip(), "abc".encode().hex())

    def test_missing_secret(self):
        code, _, err = self.run_cli(["split"])
        self.assertEqual(code, 2)
        self.assertIn("--secret", err)

    def test_bad_share(self):
        code, _, err = self.run_cli(["combine", "bozuk"])
        self.assertEqual(code, 2)
        self.assertIn("geçersiz", err)


if __name__ == "__main__":
    unittest.main()
