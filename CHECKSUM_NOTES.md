# Two files that do not match their checksum list

Added 16 December 2026. No existing file was changed.

In `CAIN42_RSI_2026-12-12/SHA256SUMS.txt`, every listed file matches except these two. Both are records about publishing, not result files.

| File | Listed hash | Hash of the file here | What we know |
|---|---|---|---|
| `PUBLICATION_MANIFEST.json` | `da3c5e9f33d268ac8117dd6cf315eaf6d8ef8ffbf703d476f8354155bd172260` | `58e9385914075457111e76b5667aed08fa80f73a9845c39e873417122c2b3ded` | It matched in the first commit (`ad6bbeb`). It was updated minutes later (`a923b9a`, 11 December 2026), and the list was not. |
| `EVIDENCE_COMMIT.json` | `9515ea486b444a0fc945450eb9c2698d958c7f664e063f0501af864afbc58db4` | `4d7d5cb036f16a63dc6de629b8b0ed20d64e326c3e868bebb4b46878dbb8416d` | It has not matched since the first commit (`ad6bbeb`). We do not know why. |

The list itself is left as it was. To check it:

```bash
cd CAIN42_RSI_2026-12-12 && sha256sum -c SHA256SUMS.txt
```

The copy of this folder in [Research HQ](https://github.com/cainstudio/cain42-agi-rsi-superorganism-evidence-2026-12-14/blob/main/vault/CHECKSUM_NOTES.md) has the same two differences.
