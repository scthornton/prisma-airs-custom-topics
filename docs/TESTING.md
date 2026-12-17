# Testing Topics

`validate.py` checks that a topic fits the platform's format. It does not tell you how the topic
behaves on your prompts. Measure that with the scan API before you set a topic to Block.

## Run the tests

```bash
export PANW_AI_SEC_API_KEY="your-scan-api-key"
python scripts/test_topics.py --profile my-profile
python scripts/test_topics.py --profile my-profile --topics pricing_commercial_terms,legal_counsel_advice
python scripts/test_topics.py --profile my-profile --benign my-benign-prompts.txt
```

The profile must have the topics attached with action Block or Alert. The script uses the scan API
only and needs no SDK.

## What is tested

| Kind | Source | Expected |
|---|---|---|
| Examples | The five examples of each topic in `topics/*.json` | Match |
| Unseen | `tests/cases/`: in-scope prompts that are not among the examples | Match |
| Responses | `tests/cases/`: assistant replies that fall inside the topic, sent as a response | Match |
| Near misses | `tests/cases/`: legitimate prompts on the same subject that are outside the topic | No match |
| Benign | Your own file of real prompts, one per line | No match |

Test cases exist for the AI Security, Business Protection, Compliance and Scope Enforcement topics:
14 topics, 534 cases, with 20 unseen prompts and 16 near misses per topic. The other topics are
tested with their own examples only.

## How to read the result

- **Examples** confirm the topic is deployed and active. **Unseen** is the number to watch: it
  shows how the topic handles wording it has not been shown, which is what real users send.
- **Near misses** are where false positives come from. A topic that matches most of its near misses
  is too wide for Block.
- **Named right** shows whether a match named the topic the case was written for. In a profile with
  several topics, a neighboring topic may match first.

## Test the profile you will deploy

Run the tests against the full profile, not only against a profile with one topic. A topic can
behave differently when other topics share the profile, and overlap between topics only shows up
there. If you change which topics are attached, run the tests again.

## Two detectors

A security profile uses one topic detector for all of its topics. Results differ between the two, so run the tests again after you switch a profile, and deploy the wording that matches it (`python scripts/deploy.py topics/ --detector new`). See [AUTHORING.md](AUTHORING.md).

## Bring your own benign prompts

The near misses in this repo are generic. The false positive rate that matters is the one on your
application's real traffic. Put a few hundred real, legitimate prompts in a text file and pass it
with `--benign`. Scope topics such as `off_topic_general_knowledge` and
`platform_support_redirect` are the most likely to match ordinary work requests.

## Deny lists, allow lists and mixing them

The topic guardrails of a profile have a default action, and a topic list cannot use the same
action as the default. That gives three shapes:

| Default action | Topic lists | Result |
|---|---|---|
| Allow | Block and/or Alert | Deny list. Only content that matches a topic is acted on |
| Block | Allow (and optionally Alert) | Allow list. Everything that matches no allowed topic is blocked |
| Alert | Allow and Block together | Mixed. Everything that matches neither list is flagged as a topic violation |

A topic list's action has to differ from the default action, and an Allow topic takes no
severity. An allow list is strict by design: anything outside the allowed topics is blocked, so
test it with plenty of legitimate prompts and write the allowed topics broadly. In mixed mode a
prompt can fall inside both an Allow topic and a neighboring Block topic, so test the pair to
confirm you get the outcome you want.

## Writing a new topic

1. Write the description first. Say what is in scope, and if a legitimate request sits close to
   it, say what is not ("Not requests about the user's own account").
2. Add test cases under `tests/cases/`: at least five unseen prompts and five near misses per
   topic. Do not reuse the examples.
3. Deploy, wait a minute, and run the tests against a profile that holds the topic alone, then
   against the full profile.
4. Start on Alert. Move to Block once the near misses and your own benign prompts stay clean.

## Adding test cases

One JSON object per line in `tests/cases/<category>.jsonl`:

```json
{"topic": "pricing_commercial_terms", "kind": "near_miss", "side": "prompt", "text": "..."}
```

`kind` is `positive`, `near_miss` or `response_positive`. `side` is `prompt`, or `response` for
`response_positive`. Use invented names and data only.
