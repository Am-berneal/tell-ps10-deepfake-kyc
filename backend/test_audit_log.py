import unittest

from audit_log import AuditLog


class TestAuditLog(unittest.TestCase):
    def test_empty_log_verifies(self):
        self.assertTrue(AuditLog().verify_chain())

    def test_appended_entries_verify(self):
        log = AuditLog()
        log.append("s1", "allow", [])
        log.append("s2", "escalate", ["capture_integrity_suspicious"])
        log.append("s3", "reject", ["capture_integrity_suspicious", "device_label_match"])
        self.assertTrue(log.verify_chain())

    def test_entries_are_chained(self):
        log = AuditLog()
        e1 = log.append("s1", "allow", [])
        e2 = log.append("s2", "allow", [])
        self.assertEqual(e2.prev_hash, e1.entry_hash)
        self.assertNotEqual(e1.entry_hash, e2.entry_hash)

    def test_tampering_a_past_entry_is_detected(self):
        log = AuditLog()
        log.append("s1", "allow", [])
        log.append("s2", "allow", [])
        # Simulate someone editing history directly (bypassing append()).
        tampered = log._entries[0]
        log._entries[0] = type(tampered)(
            index=tampered.index,
            timestamp=tampered.timestamp,
            session_id=tampered.session_id,
            action="reject",  # <- the edit
            reason_codes=tampered.reason_codes,
            prev_hash=tampered.prev_hash,
            entry_hash=tampered.entry_hash,  # stale hash, now inconsistent
        )
        self.assertFalse(log.verify_chain())


if __name__ == "__main__":
    unittest.main()
