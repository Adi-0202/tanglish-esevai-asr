# SPRING held-out: possible speaker overlap (spring_dev_heldout)

15 recording groups; 10 share a `<kind>_s<id>` with train_pool (possible same speaker); 3 have no s-id (IN recordings). SPRING gives no speaker labels (utt2spk = utterance).

Groups per part: SHA1P shared 10, SHA1P not shared 1, CRESC not shared 1, IN (no s-id) 3

| System | WER all | SHA1P shared | SHA1P not shared | CRESC not shared | IN (no s-id) |
|---|---|---|---|---|---|
| A_whisper_small | 111.92 | 103.89 | 70.25 | 138.72 | 138.16 |
| B_s1_train_10h_single_3ep | 51.07 | 45.91 | 50.88 | 76.52 | 63.23 |
| B_s1_train_full_single | 35.79 | 30.55 | 32.29 | 66.85 | 47.03 |
| S1_s1_train_full_single_turbo | 33.65 | 28.63 | 30.53 | 64.67 | 44.1 |

Compare only within one sub-corpus (SHA1P shared vs SHA1P not shared); the parts differ in difficulty. With few not-shared groups this is a weak check. Paper: recording-disjoint, not proven speaker-disjoint.
