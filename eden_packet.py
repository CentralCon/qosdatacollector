"""Versioned, engine-independent Eden resident state packet codec.

The wire format is deliberately fixed-width and uses network byte order so
independent clients can encode/decode the same packet without sharing code.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import hmac
import math
import struct
import uuid


MAGIC = b"EDEN"
PACKET_VERSION = 1
FLAGS_V1 = 0
CHECKSUM_SIZE = hashlib.sha256().digest_size
_PREFIX = struct.Struct(">4sHHIQ16s16sfffHBB16s16sQ")
PACKET_SIZE = _PREFIX.size + CHECKSUM_SIZE


class EdenPacketError(ValueError):
    """Raised when a packet cannot be safely encoded or decoded."""


@dataclass(frozen=True, slots=True)
class EdenStatePacket:
    sequence: int
    model_id: uuid.UUID
    zone_id: uuid.UUID
    x: float
    y: float
    z: float
    activity_code: int
    energy_percent: int
    milestone_id: uuid.UUID
    rule_set_id: uuid.UUID
    timestamp_ms: int

    def __post_init__(self) -> None:
        for name, value in (("model_id", self.model_id), ("zone_id", self.zone_id),
                            ("milestone_id", self.milestone_id), ("rule_set_id", self.rule_set_id)):
            if not isinstance(value, uuid.UUID):
                raise EdenPacketError(f"{name} must be a UUID")
        for name, value, maximum in (
            ("sequence", self.sequence, 0xFFFFFFFFFFFFFFFF),
            ("timestamp_ms", self.timestamp_ms, 0xFFFFFFFFFFFFFFFF),
            ("activity_code", self.activity_code, 0xFFFF),
            ("energy_percent", self.energy_percent, 100),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= maximum:
                raise EdenPacketError(f"{name} must be an integer between 0 and {maximum}")
        for name in ("x", "y", "z"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise EdenPacketError(f"{name} must be numeric")
            try:
                if not math.isfinite(float(value)):
                    raise EdenPacketError(f"{name} must be finite")
                struct.pack(">f", value)
            except (OverflowError, TypeError, struct.error) as exc:
                raise EdenPacketError(f"{name} must fit IEEE-754 binary32") from exc

    def to_bytes(self) -> bytes:
        prefix = _PREFIX.pack(
            MAGIC,
            PACKET_VERSION,
            FLAGS_V1,
            PACKET_SIZE,
            self.sequence,
            self.model_id.bytes,
            self.zone_id.bytes,
            self.x,
            self.y,
            self.z,
            self.activity_code,
            self.energy_percent,
            0,  # Reserved byte; must remain zero in v1.
            self.milestone_id.bytes,
            self.rule_set_id.bytes,
            self.timestamp_ms,
        )
        return prefix + hashlib.sha256(prefix).digest()

    @classmethod
    def from_bytes(cls, packet: bytes) -> "EdenStatePacket":
        if not isinstance(packet, (bytes, bytearray, memoryview)):
            raise EdenPacketError("packet must be bytes-like")
        packet = bytes(packet)
        if len(packet) != PACKET_SIZE:
            raise EdenPacketError(f"packet length must be exactly {PACKET_SIZE} bytes")
        prefix, supplied_digest = packet[:-CHECKSUM_SIZE], packet[-CHECKSUM_SIZE:]
        expected_digest = hashlib.sha256(prefix).digest()
        if not hmac.compare_digest(supplied_digest, expected_digest):
            raise EdenPacketError("checksum mismatch")

        fields = _PREFIX.unpack(prefix)
        (magic, version, flags, declared_length, sequence, model_raw, zone_raw,
         x, y, z, activity_code, energy_percent, reserved, milestone_raw,
         rule_set_raw, timestamp_ms) = fields
        if magic != MAGIC:
            raise EdenPacketError("invalid packet magic")
        if version != PACKET_VERSION:
            raise EdenPacketError(f"unsupported packet version: {version}")
        if flags != FLAGS_V1 or reserved != 0:
            raise EdenPacketError("unsupported flags or non-zero reserved byte")
        if declared_length != PACKET_SIZE:
            raise EdenPacketError("declared packet length does not match v1 size")

        return cls(
            sequence=sequence,
            model_id=uuid.UUID(bytes=model_raw),
            zone_id=uuid.UUID(bytes=zone_raw),
            x=x,
            y=y,
            z=z,
            activity_code=activity_code,
            energy_percent=energy_percent,
            milestone_id=uuid.UUID(bytes=milestone_raw),
            rule_set_id=uuid.UUID(bytes=rule_set_raw),
            timestamp_ms=timestamp_ms,
        )


__all__ = [
    "EdenPacketError",
    "EdenStatePacket",
    "MAGIC",
    "PACKET_SIZE",
    "PACKET_VERSION",
]
