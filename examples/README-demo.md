# Examples

No network needed — measure the built-in local demo server (it streams
chunks with known delays, including one deliberate 1.2s stall):

```bash
streamcheck --demo
streamcheck --demo --repeat 3 --json
```

Measure an OpenAI-compatible streaming endpoint. The API key is read from
an environment variable by name, so it never appears in your shell history
as a command argument or in the report:

```bash
export MY_API_KEY="..."   # your key; do not commit it anywhere
streamcheck https://YOUR-ENDPOINT.example/v1/chat/completions \
  --method POST \
  --data @examples/openai-compatible-payload.json \
  --header-env "Authorization=MY_API_KEY" \
  --repeat 5
```

Note: `--header-env` sends the environment variable's value as-is. If your
endpoint expects `Bearer <key>`, store the full `Bearer ...` string in the
environment variable.
