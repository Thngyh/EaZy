"""Network restrictions shared by the dedicated pilot listener and its route."""

from ipaddress import IPv4Address, IPv4Network

PRIVATE_LAN = tuple(
    IPv4Network(network) for network in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
)
LOOPBACK = IPv4Address("127.0.0.1")


def pilot_address(value: str) -> IPv4Address:
    address = IPv4Address(value)
    if address != LOOPBACK and not any(address in network for network in PRIVATE_LAN):
        raise ValueError("Use 127.0.0.1 or a specific RFC1918 IPv4 address")
    return address
