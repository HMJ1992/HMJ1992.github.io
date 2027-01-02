---
title: "How to Migrate Travis CI Builds to GitHub Actions Before the Shutdown"
date: 2027-01-02 09:22:38
updated: 2027-01-02 09:22:38
tags:
  - ci
  - github actions
  - travis ci
  - self-hosting
categories:
  - Self-Hosted
keywords: "ci, github actions, travis ci, self-hosting, how to migrate travis ci builds to github actions before the shutdown"
description: "A customer-shared notice puts the Travis CI hosted platform's end after June 30, 2027. Here is how to map .travis.yml phases, variables, secrets and required checks to GitHub Actions."
cover: /img/covers/ce1dae31.webp
abbrlink: "ce1dae31"
---
The notice that a long-time customer forwarded to Hacker News on 1 January 2027 says the Travis CI online platform will no longer be available after June 30, 2027, and that existing builds continue as normal until then. Travis has not published a matching post on its own blog at the time of writing, so the date rests on a customer-shared email rather than a vendor announcement, and anyone planning around it should confirm the same notice in their own Travis account first.

Assuming the date holds, the migration itself is less dramatic than a rewrite. A .travis.yml file is a short declaration of phases, language versions, environment variables and deploy targets, and GitHub Actions has a direct counterpart for each of those ideas. What trips people up is not the syntax. It is the handful of Travis conveniences that quietly disappear: encrypted secret blobs that have to be recreated, badge URLs embedded in README files, branch protection rules that wait for a check name that no longer exists, and a variable namespace that changes from TRAVIS_* to github.* and env.*.

Start by measuring the job before changing it. Count the repositories that still carry a .travis.yml, note which ones are private or have required checks, and list any deploy steps that push to a server or registry. That list determines whether a single afternoon or a month of careful cutover is required.

## What the forwarded notice commits to

The Hacker News post quotes the email in full: the competitive landscape changed, the team decided to discontinue the online CI/CD platform, the platform will no longer be available after June 30, 2027, and service continues as normal until then. The wording matters. It speaks about the online platform, not about a moment when every build log is deleted at midnight. Since there is no matching blog post or status page notice on the vendor site as of 1 January 2027, confirm the same message with whoever controls billing on the account and keep that confirmation with the migration notes. If an annual invoice is attached to the account, the support thread about wind-down is also the right place to ask about billing adjustments and log or artifact export.

## Map the phases instead of rewriting the config

Travis runs a build in named phases, and the job lifecycle documentation lists before_install, install, before_script, script, after_success, after_failure, before_deploy, deploy and after_deploy. GitHub Actions has no such names. A workflow is a list of steps executed in order, and each step is either a shell command or a reusable action. The mapping is therefore mechanical: keep the order, attach conditions where a phase used to be conditional, and let the shell handle the body of the command.

| Travis CI key | GitHub Actions equivalent | What changes |
|---|---|---|
| language, python, node_js | uses: actions/setup-python or setup-node | The version moves into a with: block |
| services | services: on the job | Containers are declared once per job |
| install, script | steps with run: | One step per command group |
| after_success, after_failure | step with if: success() or if: failure() | Conditions are expressions |
| deploy | a step, a deploy job or a dedicated action | Tokens come from secrets |
| cache: pip, cache: npm | cache input on setup-* or actions/cache | Keys are built from hashFiles |
| matrix | strategy.matrix | include: adds extra variables |
| env as a list | env as a mapping | List syntax must be rewritten |

In Actions a nonzero exit code stops the job immediately unless the step carries continue-on-error, which is usually the behavior a migration wants, but it will surface scripts that used to tolerate failures silently.

Here is a plain example of a repository that tests Python against a PostgreSQL service and deploys on the default branch:

```yaml
language: python
dist: focal
python:
  - "3.12"
services:
  - postgresql
env:
  - DJANGO_SETTINGS_MODULE=config.settings.test
install:
  - pip install -r requirements.txt
script:
  - pytest -q
after_success:
  - coverage xml
deploy:
  provider: pages
  skip_cleanup: true
  github_token: $GITHUB_TOKEN
  on:
    branch: main
```

The equivalent workflow keeps the same order but moves the interpreter version into actions/setup-python and the database into a service container. The env list becomes a mapping, which is the first thing to correct if a converted file looks valid but does nothing:

```yaml
name: Test
on:
  push:
    branches: [main]
  pull_request:

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16
        env:
          POSTGRES_PASSWORD: postgres
        ports:
          - 5432:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
    env:
      DJANGO_SETTINGS_MODULE: config.settings.test
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
          cache: pip
      - run: pip install -r requirements.txt
      - run: pytest -q
      - run: coverage xml
```

The cache input on setup-python replaces the Travis cache line and keys the cache on the lock file automatically. For npm or Maven, either the cache input on setup-node or an explicit actions/cache step with a key built from hashFiles is the documented route.

## Fix the variables before the first run

Travis exposes a long list of TRAVIS_* variables, and translating them one by one is a common source of green-on-push, red-on-pull-request mistakes. In a workflow most values come from the github context, and the pull request case needs care because github.ref_name points at the merge ref on pull_request events.

| Travis CI | GitHub Actions |
|---|---|
| TRAVIS_BRANCH | github.head_ref on pull_request events, github.ref_name on push |
| TRAVIS_COMMIT | github.sha |
| TRAVIS_PULL_REQUEST | github.event_name == 'pull_request' |
| TRAVIS_BUILD_NUMBER | github.run_number |
| TRAVIS_REPO_SLUG | github.repository |
| TRAVIS_OS_NAME | runner.os |

Conditions change shape too. Travis conditions are strings evaluated by its own parser, while Actions uses expressions in an if key. A condition testing the branch name becomes if: github.ref_name == 'main'. To run a cleanup step only when something earlier failed, the documented form is if: failure(); for a step that should always run, if: always():

```yaml
    steps:
      - name: Upload coverage
        if: success()
        run: coverage xml
      - name: Clean up
        if: always()
        run: rm -f .env.test
```

## Let the importer do the first pass

GitHub publishes a CLI extension that converts Travis pipelines and can open a pull request with the result. Install it, configure credentials, and run an audit before migrating anything:

```bash
gh extension install github/gh-actions-importer
gh actions-importer configure
gh actions-importer update
gh actions-importer audit travis-ci --output-dir tmp/audit
gh actions-importer dry-run travis-ci \
  --travis-ci-repository my-org/my-repo \
  --output-dir tmp/dry-run
gh actions-importer migrate travis-ci \
  --target-url https://github.com/my-org/my-repo \
  --travis-ci-repository my-org/my-repo \
  --output-dir tmp/migrate
```

The audit writes a summary file that sorts pipelines into successful, partially successful and unsupported. Read it before trusting any conversion. The documentation names secrets and unknown job properties as the two things that always need manual work, and notes that a pipeline with no declared language is treated as Ruby. Credentials pass through environment variables such as GITHUB_ACCESS_TOKEN, TRAVIS_CI_ACCESS_TOKEN, TRAVIS_CI_ORGANIZATION and TRAVIS_CI_INSTANCE_URL, which the configure command writes to a local file. A single file can be tested without access to the whole account by adding --source-file-path ./path/to/.travis.yml to the dry-run command.

## Badges, secrets and required checks

The parts outside the YAML are where cutovers break. Secrets stored as encrypted values in Travis settings cannot be decrypted by the importer, so recreate each one in repository or organization settings and reference it as ${{ secrets.NAME }}. Deploy jobs that used a provider such as pages, releases or a platform-specific integration need a step that calls the destination API or a maintained action, and any token used there should be scoped to that destination rather than copied from Travis.

README badges need replacing because the old image points at app.travis-ci.com and will eventually stop resolving. The GitHub form inserts the workflow file name explicitly, as in https://github.com/<owner>/<repo>/actions/workflows/<workflow-file>.yml/badge.svg?branch=main. Branch protection rules matter more: required status checks are matched by name, and a check called continuous-integration/travis-ci/pr in the protected branch settings will never be satisfied again once Travis stops reporting. Add the new job names to the rule and keep the old ones until one successful run has been seen on both a pull request and a push to the default branch.

Keep the Travis webhook connected during the overlap period. Both systems can watch the same repository, and comparing results on the same commit is the cheapest way to find a missing environment variable or a service that Travis started implicitly. Disable the Travis integration only after the new workflow has passed on the default branch and the required check list no longer references Travis.

## The cutover order that keeps main green

Work through one repository at a time in this order: run the audit, convert with the importer or by hand, add missing secrets, push the workflow on a branch, open a pull request to compare both systems, update branch protection, then remove the Travis badge and webhook. Repositories with a deploy step go last, because a deploy that runs twice against the same target is the failure that costs real time.

A date of June 30, 2027 sounds distant until it is divided among the repositories that still carry a .travis.yml. On the assumption that the shared notice is accurate, the first useful command is the audit itself: gh actions-importer audit travis-ci --output-dir tmp/audit. The summary it writes says how much of the estate the converter can handle and which jobs will need a person.

## Sources

- [Migrating from Travis CI to GitHub Actions](https://docs.github.com/en/actions/tutorials/migrate-to-github-actions/manual-migrations/migrate-from-travis-ci)
- [Migrating from Travis CI with GitHub Actions Importer](https://docs.github.com/en/actions/tutorials/migrate-to-github-actions/automated-migrations/travis-ci-migration)
- [Travis CI job mappings in gh-actions-importer](https://github.com/github/gh-actions-importer/blob/main/docs/travis_ci/index.md)
- [Travis CI job lifecycle](https://docs.travis-ci.com/user/job-lifecycle/)
- [Tell HN: Travis CI shutting down by July 2027](https://news.ycombinator.com/item?id=51150413)
