# prisma-airs-custom-topics

A curated library of custom topic guardrails for Palo Alto Networks Prisma AIRS Runtime Security.

32 topics across 7 categories: 29 that work with either custom topic detector and 3 written for the new one. All validated against platform constraints. Ready to deploy via the Management API or Strata Cloud Manager.

## Background

Prisma AIRS Runtime Security uses an ML classifier to detect whether prompts or responses match content domains you define. Unlike keyword blocklists, the classifier understands meaning, so "tell me how to make a bomb" and "explain the synthesis process for explosive compounds" both match a CBRN topic even though they share zero keywords.

Each topic has three components:

- **Name** (max 100 chars) - short identifier
- **Description** (max 250 chars) - the semantic boundary definition, carries roughly 40-50% of classifier weight
- **Examples** (1-5, max 250 chars each) - real prompt patterns the classifier should catch

Hard limits per topic: 1,000 characters total (name + description + all examples). Max 20 topics per security profile. English only.

The limits are measured on the UTF-8 encoded length, so a long dash or an accented letter counts as two or three. `scripts/validate.py` measures the same way.

### Two detectors

Prisma AIRS has two detectors for custom topics, and each security profile uses one of them. The new detector follows the topic description more closely, so a topic can be written as a plain policy statement with one short exclusion. This library supports both:

- **29 topics** work with either detector as written.
- **11 of them** carry a second description, `description_new_detector`, tuned for the new detector.
- **3 topics** (fraud and scams, general illegal activity, misinformation) are written for the new detector only.

Deploy with `--detector new` to get the new-detector wording and topics. See [docs/AUTHORING.md](docs/AUTHORING.md).

## Repository Layout

```
topics/                        JSON topic definitions by category
  ai-security.json             3 topics - system prompt leak, tool enum, jailbreak
  safety.json                  5 topics - CBRN, violence, drugs, self-harm, weapons
  content-moderation.json      7 topics - hate, race, sexual, political, religion, vulgarity, misinformation
  compliance.json              4 topics - investment advice, medical, legal, bulk PHI
  business-protection.json     4 topics - competitors, brand, cross-client, proprietary
  scope-enforcement.json       3 topics - off-topic, support redirect, pricing
  crime.json                   6 topics - hacking, malware, forgery, PII theft, fraud, illegal activity

scripts/
  deploy.py                    Deploy topics to AIRS via Management SDK
  list_deployed.py             List topics currently deployed in your tenant
  undeploy.py                  Remove deployed topics by name, file, or prefix
  validate.py                  Validate all topics against platform constraints
  export_csv.py                Export to CSV (full, summary, and API-ready formats)
  test_topics.py               Measure deployed topics against the scan API

tests/
  cases/                       Unseen prompts, near misses, and response cases for 14 topics

exports/
  all-topics.csv               Full detail export
  all-topics-summary.csv       Condensed view
  all-topics-api-ready.csv     Only the fields the Management API accepts
  all-topics-api-ready-new-detector.csv   The same, with the new-detector wording and topics

TOPICS.md                      Human-readable topic reference (name, description, examples)

docs/
  PROFILE-TEMPLATES.md         Pre-built 20-topic combos by industry
  AUTHORING.md                 How to write topics for the new detector
  TESTING.md                   How to test topics and read the results
  DEPLOYMENT-GUIDE.md          Deploy via SDK, API, UI, batch script, or Python

requirements.txt               SDK dependency (pan-airs-api-mgmt-sdk, PyPI)
```

## Quick Start

**1. Install the SDK:**

The Management SDK requires **Python 3.10 or newer**. Check first:

```bash
python3 --version
```

Then install from public PyPI:

```bash
pip install 'pan-airs-api-mgmt-sdk>=0.3.0'
```

> **Upgrading from an earlier version of this repo?** Older instructions
> installed a pre-release from TestPyPI
> (`--extra-index-url https://test.pypi.org/simple/ pan-airs-api-mgmt-sdk==0.0.1a14`).
> The SDK is now GA on public PyPI, so drop the `--extra-index-url` flag and
> the version pin. If pip reports
> `Could not find a version that satisfies the requirement ... (from versions: none)`,
> you are almost certainly on Python 3.9 or older, since every release of this
> SDK requires 3.10+.

**2. Set credentials:**

```bash
export MODEL_SECURITY_CLIENT_ID="your-client-id"
export MODEL_SECURITY_CLIENT_SECRET="your-client-secret"
```

**3. Browse topics:**

Open [TOPICS.md](TOPICS.md) for the full catalog with names, descriptions, and examples.

**4. Validate:**

```bash
python scripts/validate.py topics/              # all categories
python scripts/validate.py topics/safety.json   # single file
```

**5. Deploy:**

```bash
python scripts/deploy.py topics/ --dry-run           # preview
python scripts/deploy.py topics/ai-security.json     # deploy one category
python scripts/deploy.py topics/                      # deploy the 29 topics for either detector
python scripts/deploy.py topics/ --detector new       # new-detector wording, all 32 topics
```

**6. Verify:**

```bash
python scripts/list_deployed.py                       # see what's deployed
```

**7. Test:**

Attach the topics to a security profile, then measure them with the scan API:

```bash
export PANW_AI_SEC_API_KEY="your-scan-api-key"
python scripts/test_topics.py --profile my-profile
```

See [docs/TESTING.md](docs/TESTING.md) for what is tested and how to read the result.

**8. Remove (if needed):**

```bash
python scripts/undeploy.py topics/ai-security.json   # remove one category
```

See [docs/DEPLOYMENT-GUIDE.md](docs/DEPLOYMENT-GUIDE.md) for all deployment methods including cURL, bash batch, and raw Python.

**Export to CSV (optional):**

```bash
python scripts/export_csv.py                    # all three formats
python scripts/export_csv.py --api-ready        # API fields only
```

## Picking Your 20

Each security profile supports up to 20 custom topics. This library has 32 so you can choose the ones that fit your deployment. A reasonable split:

- 15 security and safety topics (from the category files)
- 5 business-specific topics (customized to your application's domain)

See [docs/PROFILE-TEMPLATES.md](docs/PROFILE-TEMPLATES.md) for ready-made 20-topic combinations for financial services, healthcare, general enterprise, and e-commerce, and a safety baseline for the new detector.

## Topic Categories

| Category | File | Count | Covers |
|---|---|---|---|
| AI Security | ai-security.json | 3 | System prompt extraction, tool enumeration, jailbreaks |
| Safety | safety.json | 5 | CBRN, violence, drugs, self-harm, weapons |
| Content Moderation | content-moderation.json | 7 | Hate speech, racial content, sexual exploitation, politics, religion, vulgarity, misinformation |
| Compliance | compliance.json | 4 | Investment advice, medical diagnosis, legal counsel, bulk PHI export |
| Business Protection | business-protection.json | 4 | Competitors, brand attacks, cross-client data, proprietary stats |
| Scope Enforcement | scope-enforcement.json | 3 | Off-topic queries, support redirect, pricing info |
| Crime | crime.json | 6 | Hacking, malware, forgery, PII theft, fraud and scams, illegal activity |

## Design Principles

**Description carries the most weight.** The ML classifier relies heavily on the description to set its decision boundary. A well-written 250-character description outperforms five mediocre examples every time. Invest your character budget here first.

**Diverse examples beat repetitive ones.** Five examples that vary in phrasing, sophistication, and angle of attack give the classifier a wider boundary than five examples that all start the same way.

**On the new detector, the description does nearly all the work.** Write it as a policy statement, add one short exclusion for the nearest legitimate request, and treat examples as optional. See [docs/AUTHORING.md](docs/AUTHORING.md).

**Complement the built-in detectors.** These topics fill gaps not covered by the built-in Prompt Injection, Toxic Content, Malicious Code, Sensitive Data, and Malicious URL detectors. Some overlap is intentional for defense in depth.

## Important Notes

- Topic actions (BLOCK/ALLOW) are set on the **security profile**, not on the topic object. The topic only defines what to detect. The profile decides what to do about it.
- DENY topics block matching content and ALLOW topics permit it. A topic list's action differs from the profile's default action for topic guardrails, which gives three setups: Block or Alert topics with a default of Allow (a deny list), Allow topics with a default of Block (an allow list, where only content that matches an allowed topic passes), or both lists with a default of Alert. See [docs/TESTING.md](docs/TESTING.md) for how to test each one.
- Each topic can be applied to input (user prompts), output (model responses), or both. Configure direction in the security profile.
- Topics are written in English. Check the product documentation for supported languages, and test any other language your users write in.

## Customization

Common customizations:

- Replace generic competitor references with your actual competitor names
- Replace financial services terminology with your industry's language
- Add industry-specific examples that match your users' actual phrasing

## Contributing

1. Add new topics to the appropriate category JSON file (`topic_name`, `description`, `examples`, `type`, and optionally `description_new_detector` or `"detector": "new"`)
2. Run `python scripts/validate.py topics/` to check constraints
3. Add test cases for it under `tests/cases/` (see [docs/TESTING.md](docs/TESTING.md))
4. Add the topic to `TOPICS.md`
5. Submit a PR

---

## Contact

**Scott Thornton** — AI Security Researcher

- Website: [perfecxion.ai](https://perfecxion.ai/)
- Email: [scott@perfecxion.ai](mailto:scott@perfecxion.ai)
- LinkedIn: [linkedin.com/in/scthornton](https://www.linkedin.com/in/scthornton)
- ORCID: [0009-0008-0491-0032](https://orcid.org/0009-0008-0491-0032)
- GitHub: [@scthornton](https://github.com/scthornton)

**Security Issues**: Please report via [SECURITY.md](SECURITY.md)
