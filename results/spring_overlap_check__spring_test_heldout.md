# SPRING held-out: possible speaker overlap (spring_test_heldout)

24 recording groups; 17 share a `<kind>_s<id>` with train_pool (possible same speaker); 3 have no s-id (IN recordings). SPRING gives no speaker labels (utt2spk = utterance).

Groups per part: SHA1P shared 17, SHA1P not shared 3, CRESC not shared 1, IN (no s-id) 3

| System | WER all | SHA1P shared | SHA1P not shared | CRESC not shared | IN (no s-id) |
|---|---|---|---|---|---|
| A_whisper_small | 101.32 | 94.71 | 79.97 | 156.22 | 127.05 |

Compare only within one sub-corpus (SHA1P shared vs SHA1P not shared); the parts differ in difficulty. With few not-shared groups this is a weak check. Paper: recording-disjoint, not proven speaker-disjoint.
