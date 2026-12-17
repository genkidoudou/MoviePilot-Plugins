MERGE_BASE: 8d16dc8b05d4db6688109331b7eaa5f2148ced3d
HEAD: 936fd5c6a5e32ceefa5e0c128d57e1f3887791d6

## Commits
936fd5c chore(quarkpansearch): bump 1.3.0 for site-shell selectable indexer
c0b85f7 feat(quarkpansearch): filter search by site shell and set TorrentInfo.site
7ce4eec fix(quarkpansearch): restore QR without enable gate and version 1.2.1
dd7d12b fix(quarkpansearch): restore QuarkPanSearch id and pubdate normalize after site-shell wire
c41654b feat(quarkpansearch): register virtual site shell on enable
2a9ef6d feat(quarkpansearch): add host-free site-shell helpers
3333e79 docs: add QuarkPanSearch site-shell implementation plan

## Diffstat
 .../plans/2026-03-16-quarkpansearch-site-shell.md  | 696 +++++++++++++++++++++
 package.v3.json                                    |   3 +-
 plugins.v3/quarkpansearch/README.md                |  13 +-
 plugins.v3/quarkpansearch/__init__.py              | 154 ++++-
 plugins.v3/quarkpansearch/site_shell.py            | 104 +++
 tests/v3/quarkpansearch/test_site_shell.py         | 145 +++++
 6 files changed, 1105 insertions(+), 10 deletions(-)

## Minor findings from task reviews
- normalize_domain uses string replace not URL parse
- package.v3.json history order has v1.2.x at end
- NAS UI matrix not executed in session
- site=None possible if _build_torrent_info called after teardown (no other callers)
