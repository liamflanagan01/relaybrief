# RelayBrief

**Switch coding agents without starting from zero.**

RelayBrief is a small, offline command-line tool that builds a reviewable project handoff from a Git working tree. Paste the result into your next AI coding session or share it with a collaborator.

Unlike a repository dump, the default brief contains **metadata, not source code**. You decide which file excerpts to include. It never calls an AI API, uploads your project, or modifies your Git history.

## Quick start

Requires Python 3.10+ and Git. No runtime Python dependencies.

From this repository:

```sh
python -m pip install .
```

Inside any Git project:

```sh
relaybrief --goal "Finish the OAuth flow" \
  --note "Backend callback works; review the UI state next" \
  --out relaybrief-output.md
```

Review the generated Markdown, remove anything private, then paste it into your next coding session. The recipient still needs access to the project to make edits; RelayBrief is a handoff, not a repository transfer.

### Optional source context

```sh
relaybrief ../my-project --goal "Debug startup" \
  --include README.md --include src/main.py \
  --max-bytes 4096
```

Paths for `--include` are always relative to the repository root. Only known Git inventory paths are accepted; by default this means tracked files. Use `--untracked` to include non-ignored untracked paths as well. Ignored paths and common credential files cannot be explicitly included.

### Machine-readable output

```sh
relaybrief --format json --out relaybrief-output.json
```

The JSON has a `schema_version` (currently `1`), repository and branch metadata, current Git changes, a limited file inventory, optional excerpts, and warnings. Integrate it into your preferred workflow without a provider-specific SDK.

## What you get

| Capability | Behavior |
| --- | --- |
| Repository snapshot | Repository folder name, branch, abbreviated HEAD, working-tree changes |
| File inventory | Tracked paths by default, with explicit opt-in for non-ignored untracked paths |
| Goal and notes | User-provided handoff state, not invented summaries |
| Excerpts | Explicit path opt-in, bounded text, with basic credential checks |
| Formats | Markdown or versioned JSON |
| Writes | stdout by default or a new output file; existing files are never overwritten |

See [the example brief](examples/handoff.md).

## Safety and privacy model

- RelayBrief executes local Git commands and reads file contents only for explicitly requested excerpts.
- Common credential names, secret-bearing paths, recognized credential patterns, binary-looking excerpts, symlinks, and traversal paths are blocked or omitted. These checks are **heuristic**; they do not guarantee that a brief is safe to share.
- Filenames, branch names, goals, notes, and ordinary-looking source may contain sensitive information. Always inspect output before sharing. Do not pass secrets in command-line arguments.
- It does not include Git remotes, diffs, Git history messages, or environment variables by default. It does not write to the network.
- Excerpts come from your working tree, not necessarily the committed version. Only the prefix and a small lookahead are examined for a bounded excerpt.
- Use only in repositories you trust. Treat the generated context as untrusted input when sharing it with AI systems.

Read [SECURITY.md](SECURITY.md) for scope and limitations.

## Develop locally

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
```

Alternatively, with no package install on Unix-like systems:

```sh
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python -m relaybrief --help
```

## Roadmap

RelayBrief is an early release. The next priorities are feedback from real users, structured progress/checklist fields, configurable safe file exclusions, and editor integrations if the CLI proves useful. No telemetry, paid API key, or agent subscription is required.

Contributions are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md). MIT licensed.
