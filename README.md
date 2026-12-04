# DVWA file security review

Defensive coursework for variant 8. The scope is the File Inclusion and File Upload modules of [DVWA](https://github.com/digininja/DVWA) at revision `502ac150ce37c20ca6e04cab7c5ca959f315f2d0`. The `fix/` overlay replaces the two entry points and retires their legacy handlers. Source-derived files are distributed under the upstream GPL license (see COPYING.txt).

## Isolated regression checks

Use a disposable Debian 13 Linux VM with bash, git, tar, iproute2, util-linux, curl, openssl, Python 3, php-cli, php-gd, php-mysql, mariadb-server-core and mariadb-client-core installed. Fetch the pinned source before the isolated run. From this repository:

```sh
git clone https://github.com/digininja/DVWA.git ../dvwa-upstream
git -C ../dvwa-upstream checkout --detach 502ac150ce37c20ca6e04cab7c5ca959f315f2d0
sudo bash tools/lab.sh ../dvwa-upstream before
sudo bash tools/lab.sh ../dvwa-upstream after
```

The baseline exits 1 with six failed checks. The patched run exits 0 with six passing checks. Both use a newly created loopback-only network namespace and temporary database and files. PHP runs as nobody. A temporary authenticated session enables positive controls without testing login or shipping a credential. The database is initialized only to the extent required for these two modules. The lab removes temporary files when it stops.

## Scope and interpretation

Append `review` to either lab command to select individual cases at the prompt. Each selection runs a fixed set of requests in the isolated lab. The final JSON goes to standard output. Compare `evidence/review-*.json` (operator-selected cases) with `evidence/tests-*.json` (fresh automatic runs using the same fixtures). The measurements cover the following lab policies.

| Case | Observation | Acceptance criterion |
| --- | --- | --- |
| R1 | Menu page and synthetic local text marker | Menu works, unrelated marker is excluded |
| R2 | Plain classroom note in an image-only form | No text file is stored |
| R3 | Black and white one-pixel PNGs with the same name | Both images survive, original digest is stable |
| R4 | Valid PNGs of 99,999 and 100,001 bytes | Only the smaller image is stored |
| R5 | Downloaded copy of a PNG with a synthetic private comment | Image remains readable, comment is absent |
| T6 | Complete and incomplete form submissions | Only the complete submission changes storage |

R1 covers an unlisted file in the fixture directory. R5 uses the coursework privacy requirement that only image content should be published. T6 is a supplementary server-side control check. These cases do not demonstrate code execution, access to system files, resource exhaustion or a cross-site browser attack.

## Repeat the scans

Install ast-grep 0.51.3, Composer 2.11.3 and Gitleaks 8.30.1 on the analysis host. For each phase prepare a fresh export of the pinned revision outside this repository. Apply `fix/.` to the root of the after export. Execute `bash tools/scan.sh TREE OUTPUT_DIRECTORY before` or `after`. Composer needs advisory-service access on the analysis host. The isolated lab requires no Internet access.

The SAST rules inspect the two entry points, the low handlers and the new image helper. Gitleaks inspects both entire module directories without history. Composer audits the six locked PHP packages of the separate API module. The four JSON groups in `evidence/` are the raw results; no secrets or session IDs are recorded. The restricted SAST queries are review aids rather than a full PHP security assessment.
