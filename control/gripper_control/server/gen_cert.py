from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
import datetime
import os

from .config import GRIPPER_SERVER


def main():
    """命令行入口：gripper-gen-cert。证书写到 GRIPPER_SERVER 的 CERT_PATH / KEY_PATH（默认 ./certs/）。"""
    cert_path, key_path = GRIPPER_SERVER["CERT_PATH"], GRIPPER_SERVER["KEY_PATH"]
    os.makedirs(os.path.dirname(cert_path), exist_ok=True)
    _generate(cert_path, key_path)


def _generate(cert_path, key_path):
    # 1. 生成私钥
    key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )

    # 2. 写入私钥到 server_key.pem
    with open(key_path, "wb") as f:
        f.write(key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption(),
        ))

    # 3. 创建证书信息
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, u"CN"),
        x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, u"Shanghai"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, u"MyRobotLab"),
        x509.NameAttribute(NameOID.COMMON_NAME, u"Dynamixel Gripper Server"),
    ])

    cert = x509.CertificateBuilder().subject_name(
        subject
    ).issuer_name(
        issuer
    ).public_key(
        key.public_key()
    ).serial_number(
        x509.random_serial_number()
    ).not_valid_before(
        datetime.datetime.utcnow()
    ).not_valid_after(
        datetime.datetime.utcnow() + datetime.timedelta(days=365)
    ).add_extension(
        x509.SubjectAlternativeName([x509.UniformResourceIdentifier(u"http://mygripper.robotics.local")]),
        critical=False,
    ).sign(key, hashes.SHA256())

    # 4. 写入证书到 server_cert.der (二进制格式)
    with open(cert_path, "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.DER))

    print(f"证书 ({cert_path}) 和 私钥 ({key_path}) 已成功生成！")

if __name__ == "__main__":
    main()
