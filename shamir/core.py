"""Shamir gizli paylaşımı (eşikli bölme) — GF(256) üzerinde, sıfır bağımlılık.

Bir sırrı N paya böler; bu paylardan herhangi K tanesi ile sır geri
oluşturulabilir, K-1 tanesi hiçbir bilgi vermez.
"""

from __future__ import annotations

import secrets

# AES'in kullandığı indirgenemez polinom: x^8 + x^4 + x^3 + x + 1
_GF_POLY = 0x11B


class ShamirError(ValueError):
    """Geçersiz paylaşım parametresi veya pay."""


def gf_mul(a: int, b: int) -> int:
    """GF(2^8) çarpımı (Rus köylü yöntemi + mod 0x11B)."""
    result = 0
    while b:
        if b & 1:
            result ^= a
        a <<= 1
        if a & 0x100:
            a ^= _GF_POLY
        b >>= 1
    return result


def gf_pow(a: int, exponent: int) -> int:
    result = 1
    while exponent:
        if exponent & 1:
            result = gf_mul(result, a)
        a = gf_mul(a, a)
        exponent >>= 1
    return result


def gf_inv(a: int) -> int:
    """a^(-1) = a^254 (GF(256)'da Fermat)."""
    if a == 0:
        raise ZeroDivisionError("0'ın tersi yok")
    return gf_pow(a, 254)


def _eval_poly(coefficients: list[int], x: int) -> int:
    """Horner yöntemiyle polinom değeri."""
    result = 0
    for coefficient in reversed(coefficients):
        result = gf_mul(result, x) ^ coefficient
    return result


def split(secret: bytes, threshold: int, shares: int, rng=None) -> list[tuple[int, bytes]]:
    """Sırrı `shares` paya böl; herhangi `threshold` pay sırrı geri verir."""
    if not secret:
        raise ShamirError("sır boş olamaz")
    if threshold < 2:
        raise ShamirError("eşik en az 2 olmalı")
    if shares > 255:
        raise ShamirError("pay sayısı en fazla 255 olabilir")
    if threshold > shares:
        raise ShamirError("eşik, pay sayısından büyük olamaz")

    chooser = rng or secrets
    result: list[tuple[int, bytes]] = []

    # Her bayt konumu için ayrı bir polinom: sabit terim = sır baytı
    polynomials: list[list[int]] = []
    for value in secret:
        coefficients = [value] + [chooser.randbelow(256) for _ in range(threshold - 1)]
        polynomials.append(coefficients)

    for x in range(1, shares + 1):
        y = bytes(_eval_poly(polynomials[index], x) for index in range(len(secret)))
        result.append((x, y))
    return result


def reconstruct(shares: list[tuple[int, bytes]]) -> bytes:
    """Paylardan sırrı geri oluştur (Lagrange, x=0'da)."""
    if len(shares) < 2:
        raise ShamirError("en az 2 pay gerekli")

    x_values = [x for x, _ in shares]
    if len(set(x_values)) != len(x_values):
        raise ShamirError("aynı x değeri birden fazla payda olamaz")
    lengths = {len(y) for _, y in shares}
    if len(lengths) != 1:
        raise ShamirError("payların uzunlukları aynı olmalı")

    secret = bytearray()
    for byte_index in range(lengths.pop()):
        secret.append(_interpolate_at_zero([(x, y[byte_index]) for x, y in shares]))
    return bytes(secret)


def _interpolate_at_zero(points: list[tuple[int, int]]) -> int:
    result = 0
    for index, (x_i, y_i) in enumerate(points):
        numerator = 1
        denominator = 1
        for other_index, (x_j, _) in enumerate(points):
            if other_index == index:
                continue
            numerator = gf_mul(numerator, x_j)        # 0 - x_j
            denominator = gf_mul(denominator, x_i ^ x_j)  # x_i - x_j
        term = gf_mul(y_i, gf_mul(numerator, gf_inv(denominator)))
        result ^= term
    return result


# -- pay biçimi: "1:A3F2..." (x:hex) ---------------------------------------
def format_share(share: tuple[int, bytes]) -> str:
    x, y = share
    return f"{x}:{y.hex().upper()}"


def parse_share(text: str) -> tuple[int, bytes]:
    text = text.strip()
    if ":" not in text:
        raise ShamirError(f"geçersiz pay (x:hex bekleniyor): {text!r}")
    x_text, hex_text = text.split(":", 1)
    try:
        x = int(x_text)
    except ValueError:
        raise ShamirError(f"geçersiz pay numarası: {x_text!r}") from None
    if not 1 <= x <= 255:
        raise ShamirError(f"pay numarası 1-255 arasında olmalı: {x}")
    try:
        data = bytes.fromhex(hex_text)
    except ValueError:
        raise ShamirError("pay verisi geçersiz hex") from None
    return x, data
