# Sprint 3 local verification

Tested PR [#14](https://github.com/mrcqll/ck-realestate/pull/14) on `feature/S20/S17` against `develop` at `de90996` on December 12, 2026. The assignment's numbered case sheet was unavailable. The case labels below map the five requested scenarios to the steps exercised in this run.

## Repeatable setup

Run from the repository root with the project's Python environment activated. Each run creates a new SQLite database. The password below is shared only by the disposable local test accounts.

```sh
export DJANGO_DATA_DIR="$(mktemp -d "${TMPDIR:-/tmp}/ck-sprint3.XXXXXX")"
export DJANGO_SECRET_KEY=sprint3-local-only
export DJANGO_DEBUG=True DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1 RENDER=false
export DEMO_REALTOR_USERNAME=sprint3_realtor
export DEMO_REALTOR_PASSWORD=Sprint3-local-test-password-81
python manage.py migrate --noinput
python manage.py shell < testing/seed_sprint3.py
python manage.py runserver 127.0.0.1:18763
```

Use `http://127.0.0.1:18763/`. Sign in as `sprint3_realtor` (active staff with property permissions), `sprint3_member` (non-staff), or `sprint3_inactive` (inactive staff with property permissions). Seeding twice preserved the existing fixture rows. Fresh runs start without a Featured Property.

For Add Property, use a fresh address, Omaha, NE, ZIP 68104, Ranch, Benson, Available, price 315000, 3 bedrooms, 2 baths, 2 garage spaces, and a description. Upload `featured.png`, `living_room.jpg`, `kitchen.jpg`, and `bedroom.jpg` from `docs/static/landing/` in that order. Try an empty submission, a negative price, three photos, and then four photos. Reselect the files after any rejected submission.

| Fixture | Type and neighborhood | Price | Status | Details URL in this run |
|---|---|---:|---|---|
| A, 101 Sprint Test Avenue | Ranch, Benson | $285,000 | Available | `/listings/1/` |
| B, 202 Sprint Test Avenue | Two-story, Dundee | $395,000 | Available | `/listings/2/` |
| C, 303 Sprint Test Avenue | Condo, Dundee | $525,000 | Pending | `/listings/3/` |

Each seeded listing has the four sample photos. Open Manage Listings and click **Feature on Homepage** for A. Check the public homepage and follow A's details link. Repeat for B, then try C and confirm B remains Featured. Run the three-listing filter checks before adding the fourth listing.

## Observed results

| Case | Step | Result | Observation |
|---|---|---|---|
| TC 01 · Realtor sign-in | Open a protected page signed out | Pass | Chrome redirected the dashboard to Realtor Login with the dashboard as `next`. |
| TC 01 | Submit empty credentials | Pass | Both fields showed a required error. |
| TC 01 | Submit incorrect password | Pass | The generic credential error appeared and the login page stayed open. |
| TC 01 | Sign in as the active Realtor | Pass | The Realtor dashboard loaded. |
| TC 01 | Open Manage Listings and return to dashboard | Pass | Both requests used the existing session. |
| TC 02 · Access and logout | Attempt sign-in as non-staff and inactive staff | Pass | Both accounts received the same generic message as incorrect credentials. |
| TC 02 | Log out through the dashboard | Pass | Public home displayed the logged-out message. |
| TC 02 | Reopen a protected page and sign in again | Pass | Manage Listings redirected to login, then opened on reauthentication. |
| TC 03 · Add Property | Access Add Property without authorization | Pass | Chrome redirected signed-out access. Django verified HTTP 403 on GET and POST for view-only staff and no created property. |
| TC 03 | Submit empty form | Pass | Required-field errors appeared, including the four upload fields. |
| TC 03 | Try invalid prices | Pass | Chrome rejected a negative price. The Django suite rejected zero. |
| TC 03 | Upload only three photos | Pass | Chrome showed a required error for photo 4. Django verified no property was created. |
| TC 03 | Submit valid Available property with four photos | Pass | Chrome showed success and redirected to Manage Listings. |
| TC 03 | Open listing anonymously and verify persistence | Pass | `404 Sprint Created Avenue` appeared on public Listings. Details at `/listings/4/` rendered the description, price, Available status and all four photos after reload. The database matched the submitted fields and stored all four source files byte-for-byte in display order. |
| TC 03 | Compare Add Property with the project UI and approved ERD | Blocked | The Word mockup shows the field groups and four uploads, which were exercised. The approved ERD and approval record were unavailable. |
| TC 04 · Featured Property | Record A before featuring | Pass | A was Available at $285,000, with details at `/listings/1/` and photos `/photos/1/` through `/photos/4/` in the sample order above. |
| TC 04 | Feature A and follow its public details | Pass | Home showed A's address and first photo. Its link opened A's details and all four expected photos. |
| TC 04 | Replace A with B | Pass | Home showed B, removed A from the Featured panel, and linked to `/listings/2/`. SQLite confirmed B was the sole Featured property. |
| TC 04 | Try to feature Pending C | Pass | Manage Listings displayed the Available-only error and B remained Featured. |
| TC 05 · Landing page | Render and navigate at 1440, 768, and 390 CSS px | Pass | Chrome reported `innerWidth` and document scroll width of 1440/1440, 768/768, and 390/390. Header, service, and Featured links had no clipping or overlapping bounds. Screenshots showed the desktop, tablet, and stacked phone layouts. At each width, Listings opened the public directory, Home and Omaha reached their sections, and Realtor Profile and Realtor Login opened their pages. |
| TC 05 | Compare landing page and login to approved designs | Blocked | The Word document supplied desktop homepage and login mockups. The rendered pages show the same key sections. Approval and mobile designs were unavailable. The mockup mentions email sign-in and the app uses usernames. |

## Public regression

| Step | Result | Observation |
|---|---|---|
| Home type, neighborhood and price | Pass | Ranch showed A, Dundee showed B and C, and the three price bands showed A, B, and C respectively. Counts matched the cards. Django covered the $300,000 and $500,000 boundaries and exclusion of hidden listings. |
| Combined filters, empty results and reset | Pass | Two-story + Dundee + $300,000–$499,999 showed B. Condo + under $300,000 showed 0 of 3 with the empty message. Clear Filters restored all three cards. |
| Profile and property inquiry | Pass | Invalid email reopened both forms and retained name, email, phone and message. Valid input showed that validation passed. The card and detail entry points showed A's address, and the Profile form worked without a listing. Django verified that hidden, missing and malformed detail references cannot accept a submission and that an injected listing field cannot override the URL. |
| Listing, details and Featured photos | Pass | Chrome decoded all expected images and reloaded the same photo URLs with cache disabled. SQLite photo bytes matched the source samples. |
| Listings links | Pass | Clicked the landing header, Search Properties service link, shared Django header and Realtor Profile browse link. Shared navigation was available at 390 px. The standalone GitHub Pages landing page has its own Featured section and retains the section anchors. |

## Commands and scope

- `git status --short --branch`, `git diff de90996...HEAD`, and `git diff --check` verified the branch, reviewed the committed delta against the PR base, and found no whitespace errors.
- `python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py migrate --check`, and `python manage.py test` passed. All 47 Django tests passed.
- `python manage.py migrate --noinput` succeeded on a blank SQLite database. For the upgrade, exported `de90996` into a temporary directory with `git archive`, migrated that source through properties `0005`, seeded lookups, and ran the current code's migrations against that database. Both `0006` and `0007` applied, the Benson lookup survived, and the transient inquiry table was absent.
- Ran `node /tmp/ck-sprint3/browser.mjs` and `node /tmp/ck-sprint3/navigation.mjs` against Chrome DevTools and the local Django runserver. Screenshots and scripts from this run are under `/tmp/ck-sprint3/`. Ran `python manage.py shell` against that same database to verify the created listing, photo bytes and order, and Featured state.
- The branch code explicitly calls inquiry submission a validation-only demo, and the Word mockup describes a browser demonstration. PR #14 supplies no acceptance criteria for persistence or email. The form now discloses this behavior. External story criteria remain unverified.
- The Render blueprint targets `main`, which lacks the create/delete pair. GitHub showed no commit status establishing a deployment. Deployment on other environments remains unknown, so both historical migrations were retained.
- The tracked Word file contains the homepage, listings, property details, login and Add Property mockups. The Git history, PR comments and connected Drive search did not locate the assignment, approval records or ERD. The document's ownership within PR scope remains unclear, so its bytes were preserved.
