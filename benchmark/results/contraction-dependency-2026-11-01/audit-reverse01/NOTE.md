# Independent reverse dependency-replay audit

PASS: all 167,076 exported CSV cells reproduce byte-for-byte from the complete raw campaign, plus 18 exact metadata records. All 720 calls (144 warmups / 576 measured), 144 aggregates, 180 comparisons and 900 round comparisons are retained. The unchanged independent auditor imports no analyzer or experiment module.

Every raw clock/counter/fixture identity check passed. Added 144 growth rows retain both adjacent intervals and 16K→1M for every family, seed, arm and placement. [Separate-campaign comparison and limitations](../audit-comparison01/NOTE.md) retains all effects and controls without pooling; [AUDIT.json](AUDIT.json) binds the complete reconstruction.
