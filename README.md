# BuildGrowth

See which directories grew during a build, even when the build fails. Wrap the command you already run. BuildGrowth reports the largest changes under the selected directory and returns the command's exit code.

[Download buildgrowth.py](https://github.com/genomics-dot/buildgrowth/releases/download/v0.1.0/buildgrowth.py) and run it with Python 3.8 or later. If you save it outside your project, use its full path in the examples below.

```sh
python3 buildgrowth.py -- npm run build
python3 buildgrowth.py --root target -- cargo test
```

Use an existing directory for `--root`. It sets the measurement boundary. The command still runs in your current working directory.

An experiment that wrote an 8 KiB artifact under `dist/`, removed a 3-byte file, and exited with code 7 produces these path changes:

```text
       +8 KiB  'dist'
         -3 B  'old'
```

Use `--json` for all changed paths and exact byte counts. The report is the last line on stderr. Your command inherits its usual stdout and stderr. The text report shows the ten largest changes by absolute size.

## What the measurements cover

BuildGrowth scans the selected tree twice, keeping totals in memory. It counts regular-file lengths per top-level entry, skips symbolic links and other filesystems, and reports entries it could not inspect. The separate free-space figure covers the whole volume and can include other processes. Hard-linked files count once per directory entry. Sparse files, shared blocks and compression can change the relationship between file length and physical storage.

A file created and removed between scans has zero net growth. Choose a narrow root for large trees. BuildGrowth reads directory metadata and does not create snapshots or delete files. Your wrapped command runs normally.

Python 3.8+ on Linux and macOS. No additional Python packages. The [CI workflow](https://github.com/genomics-dot/buildgrowth/actions/workflows/check.yml) runs a real wheel build and checks additions, deletions, a failed command, and a symlink on both systems.
