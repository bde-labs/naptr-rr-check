Check one saved NAPTR line for presentation errors without a network connection.

[![Checks](https://github.com/bde-labs/naptr-rr-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/naptr-rr-check/actions/workflows/checks.yml)

## Quickstart

Run directly with uvx:

```sh
uvx --from git+https://github.com/bde-labs/naptr-rr-check naptr-rr-check samples/clean.txt
```

Or install with `pipx install git+https://github.com/bde-labs/naptr-rr-check` and run `naptr-rr-check samples/clean.txt`. From a checkout, use `python3 -B -m naptr_rr_check samples/clean.txt`.

For a failing sample:

```text
$ python3 -B -m naptr_rr_check samples/failing.txt
error both-set
```

A clean line prints nothing and exits 0. A finding exits 1. Usage or read errors exit 2 and print to stderr.

## What it checks

The tool checks one line's shape, order, preference, quoted fields, flags, replacement name, and whether regexp and replacement are both set.

## Scope

It does not select records, interpret flags or services, execute regular expressions, decode DNS escapes, parse zone files, or enforce the wire-name length limit.

## Contributing

Run `bash check` before submitting changes.
