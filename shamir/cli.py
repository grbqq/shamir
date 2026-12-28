"""shamir komut satırı."""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .core import (
    ShamirError,
    format_share,
    parse_share,
    reconstruct,
    split,
)


def cmd_split(args: argparse.Namespace) -> int:
    if args.file:
        try:
            with open(args.file, "rb") as handle:
                secret = handle.read()
        except OSError as exc:
            print(f"shamir: dosya okunamadı: {exc}", file=sys.stderr)
            return 2
    elif args.secret is not None:
        secret = args.secret.encode("utf-8")
    else:
        print("shamir: --secret veya --file verilmeli", file=sys.stderr)
        return 2

    try:
        shares = split(secret, threshold=args.threshold, shares=args.shares)
    except ShamirError as exc:
        print(f"shamir: {exc}", file=sys.stderr)
        return 2

    for share in shares:
        print(format_share(share))
    print(
        f"{len(shares)} pay üretildi; herhangi {args.threshold} tanesi sırrı geri verir.",
        file=sys.stderr,
    )
    return 0


def cmd_combine(args: argparse.Namespace) -> int:
    try:
        shares = [parse_share(text) for text in args.shares]
        secret = reconstruct(shares)
    except ShamirError as exc:
        print(f"shamir: {exc}", file=sys.stderr)
        return 2

    if args.hex:
        print(secret.hex())
        return 0
    try:
        print(secret.decode("utf-8"))
    except UnicodeDecodeError:
        print(secret.hex())
        print("(ikili sır: hex olarak yazıldı)", file=sys.stderr)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="shamir",
        description="Shamir gizli paylaşımı: sırrı paylaş, eşik kadar payla geri al.",
    )
    parser.add_argument("--version", action="version", version=f"shamir {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_split = sub.add_parser("split", help="sırrı paylara böl")
    p_split.add_argument("--secret", help="metin sır")
    p_split.add_argument("--file", help="ikili dosyadan sır oku")
    p_split.add_argument("--threshold", type=int, default=3, help="gereken en az pay sayısı")
    p_split.add_argument("--shares", type=int, default=5, help="üretilecek pay sayısı")
    p_split.set_defaults(func=cmd_split)

    p_combine = sub.add_parser("combine", help="paylardan sırrı geri oluştur")
    p_combine.add_argument("shares", nargs="+", help="x:HEX biçiminde paylar")
    p_combine.add_argument("--hex", action="store_true", help="sırrı hex olarak yazdır")
    p_combine.set_defaults(func=cmd_combine)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
