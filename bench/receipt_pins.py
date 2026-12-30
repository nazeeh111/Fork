"""Archived replay identities. A fresh run has its own evidence record."""

from fork.io import require, sha

PINS = {
    "pilots": "f698180d69848c5bea2f31e0a349267a2dd66263a958921d48009cda0151f825",
    "workloads": "8e7b6d6c7295345e2be1dbb80708516a86fb1a6c1c96c75d59bdcf663d659882",
    "burst": "71d2e8f41042a2586451c985673bbe90ec3f9c709e56fd2dfcab4470e38fb9bd",
    "solver": "94d2a9e2a25a25bdf64ef41047d9cf544493937993794153f49b976bb9cd0b22",
    "signed_solver": "c9a5d2840257e0da405e863f41f3545bb0249a97520b662b45d42b9df3962aba",
    "work": "e167967dfa27c88969b7b0d64142d0c4c9b2a900329756c7bfe47d1ecac2f0a8",
    "modal": "68c9d9377691e1715669c88902f0af3d315cc239684ab628eeec31381ca08651",
    "issued": "527c09a86d73297fb1a66ad66cb35f7040c80b01c80a44254ec1d89885673266",
    "score": "74a85fe856ddb48420da5c71292aec6cabe550cf6fec1ba13f52fe8d37f28075",
    "loads": "6b5b6fe87c25308e39f17f3053e6d99b676ad43e46331a9e7d47e7802e71e6f0",
    "signed": "adc51895915426ff6c712b38403b0072312801035f9c0b30bb571033c3bac918",
}


def pinned(key, receipt):
    require(
        sha(receipt) == PINS[key], "Stored receipt changed. Preserve fresh measurements separately."
    )
    return receipt
