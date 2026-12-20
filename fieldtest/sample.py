"""Generate a sample using a temporary, in-memory test identity."""

import random
from datetime import UTC, datetime, timedelta
from pathlib import Path

from asn1crypto.keys import PrivateKeyInfo
from asn1crypto.x509 import Certificate
from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives import serialization as ser
from cryptography.hazmat.primitives.asymmetric import rsa
from pyhanko.sign.signers import SimpleSigner
from pyhanko_certvalidator.registry import SimpleCertificateStore

from .questions import BANK, draw
from .report import avatar, banner, signed
from .store import Attempt


def demo_signer():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name(
        [x509.NameAttribute(x509.NameOID.COMMON_NAME, "Elite Predators - SAMPLE ONLY")]
    )
    now = datetime.now(UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=1))
        .not_valid_after(now + timedelta(days=30))
        .add_extension(
            x509.KeyUsage(True, True, False, False, False, False, False, None, None),
            critical=True,
        )
        .sign(key, hashes.SHA256())
    )
    return SimpleSigner(
        Certificate.load(cert.public_bytes(ser.Encoding.DER)),
        PrivateKeyInfo.load(
            key.private_bytes(ser.Encoding.DER, ser.PrivateFormat.PKCS8, ser.NoEncryption())
        ),
        SimpleCertificateStore(),
    )


def specimen():
    form = draw(random.Random(71))
    targets = {"logic": 4, "data": 2, "space": 3, "source": 4}
    a = Attempt("3ca772e890b16f2a", 1, 1782129600, form, [], 1782130402)
    for key, order in form:
        d = BANK[key].domain
        targets[d] -= 1
        a.answers.append(order.index(0 if targets[d] >= 0 else 1))
    return a


if __name__ == "__main__":
    Path("output").mkdir(exist_ok=True)
    Path("output/sample.pdf").write_bytes(signed(specimen(), demo_signer(), True))
    banner("output/cover.pdf")
    avatar("output/avatar.pdf")
