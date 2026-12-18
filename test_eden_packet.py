import hashlib
import struct
import unittest
import uuid

from eden_packet import (
    EdenPacketError,
    EdenStatePacket,
    PACKET_SIZE,
    PACKET_VERSION,
)


class EdenStatePacketTests(unittest.TestCase):
    def setUp(self):
        self.packet = EdenStatePacket(
            sequence=42,
            model_id=uuid.UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"),
            zone_id=uuid.UUID("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"),
            x=1.25,
            y=0.0,
            z=-9.5,
            activity_code=7,
            energy_percent=83,
            milestone_id=uuid.UUID("cccccccc-cccc-4ccc-8ccc-cccccccccccc"),
            rule_set_id=uuid.UUID("dddddddd-dddd-4ddd-8ddd-dddddddddddd"),
            timestamp_ms=1_797_600_000_000,
        )

    def test_round_trip_and_fixed_size(self):
        encoded = self.packet.to_bytes()
        self.assertEqual(len(encoded), PACKET_SIZE)
        self.assertEqual(PACKET_SIZE, 140)
        decoded = EdenStatePacket.from_bytes(encoded)
        self.assertEqual(decoded, self.packet)

    def test_checksum_rejects_corruption(self):
        encoded = bytearray(self.packet.to_bytes())
        encoded[52] ^= 0x01
        with self.assertRaisesRegex(EdenPacketError, "checksum mismatch"):
            EdenStatePacket.from_bytes(encoded)

    def test_rejects_wrong_length(self):
        with self.assertRaisesRegex(EdenPacketError, "exactly 140"):
            EdenStatePacket.from_bytes(self.packet.to_bytes()[:-1])

    def test_rejects_unknown_version_even_with_valid_checksum(self):
        encoded = bytearray(self.packet.to_bytes())
        struct.pack_into(">H", encoded, 4, PACKET_VERSION + 1)
        encoded[-32:] = hashlib.sha256(encoded[:-32]).digest()
        with self.assertRaisesRegex(EdenPacketError, "unsupported packet version"):
            EdenStatePacket.from_bytes(encoded)

    def test_rejects_nonzero_reserved_byte_even_with_valid_checksum(self):
        encoded = bytearray(self.packet.to_bytes())
        encoded[67] = 1
        encoded[-32:] = hashlib.sha256(encoded[:-32]).digest()
        with self.assertRaisesRegex(EdenPacketError, "reserved byte"):
            EdenStatePacket.from_bytes(encoded)

    def test_rejects_invalid_energy(self):
        values = {
            field: getattr(self.packet, field)
            for field in self.packet.__dataclass_fields__
        }
        values["energy_percent"] = 101
        with self.assertRaisesRegex(EdenPacketError, "between 0 and 100"):
            EdenStatePacket(**values)

    def test_rejects_non_finite_coordinates(self):
        values = {
            field: getattr(self.packet, field)
            for field in self.packet.__dataclass_fields__
        }
        values["x"] = float("nan")
        with self.assertRaisesRegex(EdenPacketError, "must be finite"):
            EdenStatePacket(**values)

    def test_rejects_invalid_magic_even_with_valid_checksum(self):
        encoded = bytearray(self.packet.to_bytes())
        encoded[0:4] = b"NOPE"
        encoded[-32:] = hashlib.sha256(encoded[:-32]).digest()
        with self.assertRaisesRegex(EdenPacketError, "invalid packet magic"):
            EdenStatePacket.from_bytes(encoded)

    def test_rejects_boolean_sequence(self):
        values = {
            field: getattr(self.packet, field)
            for field in self.packet.__dataclass_fields__
        }
        values["sequence"] = True
        with self.assertRaisesRegex(EdenPacketError, "sequence must be an integer"):
            EdenStatePacket(**values)


if __name__ == "__main__":
    unittest.main()
