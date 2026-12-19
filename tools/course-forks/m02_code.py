GIT = """
$ git clone --bare --filter=blob:none https://github.com/operaton/operaton.git
$ git log --since=2026-06-19 --format='%an' | grep -viE 'bot|renovate' | sort -u | wc -l
18                                  # people who committed in the last six months
$ git log --since=2026-06-19 --format='%an' | grep -viE 'bot|renovate' | wc -l
505                                 # their commits
$ git log --since=2026-06-19 --format='%an' | grep -iE 'bot|renovate' | wc -l
477                                 # dependency update bots
$ git log --since=2026-06-19 --format='%an' | grep -viE 'bot|renovate' | sort | uniq -c | sort -rn | head -5
274  82  48  26  15                 # commits of the five most active people

# the same for cibseven/cibseven
18 people, 262 commits, 0 bot commits
47  47  45  25  21                  # five most active people
202 of 262 commits from @cib.de addresses
"""

TAGS = """
$ git for-each-ref --sort=creatordate --format='%(creatordate:short) %(refname:short)' refs/tags
# operaton (selection)
2025-11-07 v1.0.0       2026-03-20 v2.0.0       2026-07-24 v1.1.5
2026-10-23 v2.2.0       2026-11-07 v2.2.1       2026-11-20 v2.2.2
2026-12-18 v2.2.3       2026-12-18 v2.3.0-M1
# cibseven
2024-11-07 v1.0.0       2025-05-09 v2.0.0       2025-11-07 v2.1.0
2026-05-31 v2.2.0       2026-11-20 v3.0.0
"""

SECURITY = """
$ cat SECURITY.md          # operaton/operaton, December 2026
| Version | Maintained                           |
| 2.2.x   | Fully maintained                     |
| 2.1.x   | End of life (final release: 2.1.6)   |
| 1.1.x   | End of life (final release: 1.1.5)   |
| 1.0.x   | End of life (final release: 1.0.3)   |
"""
