# Historical INR experiment records

These files preserve the earlier Indian-rupee teaching experiment **byte-for-byte**. They are historical provenance and are not the current US edition's model results. Their currencies, company references, wording, timestamps and generated responses are intentionally unchanged.

- `small_model_results.json`: the earlier five-prompt INR batch.
- `small_model_initial_probe.json`: the preceding setup probe with a different amount and transfer direction.
- `run_small_model_source.py.txt`: the original runner as an archival source snapshot, not an executable entry point for the current package.
- `MODEL_CARD.md`: the original experiment card, retained as a historical document. Its relative paths describe the original release layout.
- `preservation_manifest.json`: SHA-256 hashes established before localization.

The current US batch is `../small_model_results.json`, generated independently from new USD prompts with the same pinned model and runtime. No response text, token IDs or original execution timestamp in these historical JSON records was rewritten. Neither the historical nor the current batch is a benchmark or a deployment assurance claim.
