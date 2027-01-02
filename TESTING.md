# Testing Guide

## What we tested

We used **Python, Playwright, pytest and Allure** for automation testing.

| File | What it checks | Tests |
|---|---|---|
| `events/tests.py` | Main features: login, signup, search, registration, events, profile, admin | 26 |
| `events/browser_rules.py` | Rules: things that should be blocked | 19 |

**Total: 45 tests are passed(latest update)**

## The 3 high severity failures bugs are found and fixed

1. A student can cancel a registration after the event has started.
2. Signup accepts an email that is already used.
3. A finished event says "has not started yet" when the ticket is scanned.

## How to run

You need Python 3.12 or newer. For the report, also install Node.js and Java.

Open a terminal in the folder that has `manage.py`.

### 1. Install (first time only)

```
python -m pip install -r requirements.txt
python -m pip install -r requirements-test.txt
python -m playwright install chromium
```

### 2. Watch the tests in the browser

```
python -m pytest events/tests.py events/browser_rules.py -v --headed --slowmo 500
```

### 3. Make the Allure report(visual report of testcases)

Run the tests:

```
python -m pytest events/tests.py events/browser_rules.py --alluredir=allure-results --clean-alluredir
```

Open the report:

```
npx.cmd allure-commandline@2 serve allure-results
```

Press `Ctrl + C` to close it. On Mac or Linux, use `npx` instead of `npx.cmd`.

## How a test works

1. **Prepare:** create a test user and event.
2. **Act:** the browser clicks and types like a real user.
3. **Check:** compare what appears with what we expect.

The tests use a temporary database, so real data is not changed.

## Use this for super-fast execution in browser.
python -m pytest events/tests.py events/browser_rules.py -v --headed