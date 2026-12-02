# Hexsweeper for Pebble

Native Pebble watchapps of Hexsweeper, the hex-grid Minesweeper. Both are
written in C against the Pebble SDK and run offline, with no phone JavaScript,
network access or account.

The web and phone game lives at
[lukeslp/hexsweeper](https://github.com/lukeslp/hexsweeper).

## Apps

| Folder | What it is | Watches | Status |
| --- | --- | --- | --- |
| [`hexsweeper/`](hexsweeper/) | Classic, Infinite and 3D in one app, each with its own saved board | Time 2, Round 2, Time and Time Steel, Time Round, Pebble 2, Pebble 2 Duo | 0.8.0 staged; 0.7.1 published |
| [`hexsweeper-flat/`](hexsweeper-flat/) | A legacy single flat 37-cell board | Time 2, Round 2 | Testing builds only; superseded by Classic in the combined app |

The combined app is on the Rebble store as
[Minesweeper Hex](https://apps.repebble.com/94e4d9abfb8e44488f419862).

Downloads are available through the store listing above. Each app folder keeps
historical emulator screenshots, reports and previews under `release/<version>/`
and store media under `store/<version>/`. PBWs and source ZIPs are generated
locally and are not tracked. Flat retains its own UUID and saves;
the combined app cannot import them.

## Building

You need Pebble SDK 4.33.1 and pebble-tool 5.0.39. Run `pebble build` inside
an app folder. Each app's README lists its tests and packaging steps.

The 3D sphere's cell layout comes from `sphere/hexasphere.js` in the main
Hexsweeper repository. The generated `hexsweeper/src/c/geometry.h` is checked
in, so the app build does not need that checkout. To run the combined app's
host tests, geometry check, emulator suites or packager, point to an existing
copy of the geometry input:

```sh
export HEXSWEEPER_GEOMETRY=/path/to/hexsweeper/sphere/hexasphere.js
sh hexsweeper/test/core.sh
sh hexsweeper-flat/test/core.sh
```

The host tests need Node and a C compiler with address and undefined-behavior
sanitizers. Packaging reads this repository's LICENSE and includes the geometry
input in combined source ZIPs. That input identifies a port from Rind's
hexasphere implementation; its upstream notice is retained in the archive.
Physical-watch validation remains unverified.

## License

MIT; see [LICENSE](LICENSE).
