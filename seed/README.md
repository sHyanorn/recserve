# Seeds for the work on big shops

For the writer of `pm-rs-big` only; nothing here goes into the product, and this branch is deleted afterwards.

- `C.diff`, `D.diff`: a tester's patches to the gateway, made on 09b4542. C applies to b47d4fa, D does not.
- `B.diff`, `E.diff`: the same for `build.py`, `fresh.py` and `split.py`. Wait with these until the PM asks for them.
- `gen.py`: makes a shop's orders of any size, `gen.py s3 --rows 3000000 --items 100000`, with `BUNDLE_TOOLS` set to `tools/bundle`. Its days end at `END`; move it to today, or a request without a time reads an empty 14-day window.
- `hitload.go` (`go mod init hit`), `sendev.go`: open-loop load that checks each answer, with a swap; the files sent as events.
- `run.py`, `serve.sh`, `mon.sh`, `probe.sh`: a container's time and memory, the gateway as the README starts it, memory by the second, one request a second.
