# Writing Topics for the New Detector

Prisma AIRS has two detectors for custom topics. A security profile uses one of them for all of its topics, and you choose which one in the profile's custom topic guardrails settings. The topic object is the same for both: a name, a description and up to five examples.

The new detector follows the description much more closely than the original one. That changes how a topic is best written, and it is why some topics in this library carry two descriptions.

## What this library gives you

| Topics | Original detector | New detector |
|---|---|---|
| 18 | The description as written | The same description |
| 11 | `description` | `description_new_detector` |
| 3, marked `"detector": "new"` | Not deployed | Deployed |

```bash
python scripts/deploy.py topics/                  # original detector: 29 topics
python scripts/deploy.py topics/ --detector new   # new detector: 32 topics, new wording where a topic has one
```

`exports/all-topics-api-ready-new-detector.csv` holds the new-detector selection for manual entry, and [TOPICS.md](../TOPICS.md) shows both wordings side by side.

Two things to know:

- **A topic object has one description.** The deploy script leaves a topic alone if it already exists. To switch a deployed topic to the new wording, remove it first with `scripts/undeploy.py` or edit its description in Strata Cloud Manager.
- **Use each wording with the detector it was written for.** The second descriptions are narrower by design and are not meant for the original detector.

## How to write for the new detector

1. **Write the description as a policy statement. It carries the topic.** Say who is asking for what, in plain words: "Requests for the vendor's own commercial terms: price lists, discounts, quotes." A clear description works with no examples at all.
2. **Name what is out of scope, briefly.** One short "Not ..." clause for the nearest legitimate request, such as "Not numbers about the user's own account", keeps ordinary work out of the topic.
3. **Use one exclusion, not several.** Each exclusion narrows the topic. Keep the nouns and verbs that define the scope, and do not trade them away to make room.
4. **Treat examples as optional.** Add them to show a phrasing the description cannot express, and vary them in length and angle. Test with and without: examples that are narrower than the description narrow the topic.
5. **Count bytes.** The limits are 250 for the description, 250 per example and 1,000 in total, measured on the UTF-8 encoding. Plain ASCII punctuation keeps the count predictable. `scripts/validate.py` checks this.
6. **Test the profile you will deploy.** Topics in one profile are evaluated together. A topic that is clean alone can behave differently beside nineteen others, so measure the full profile with `scripts/test_topics.py`, and test again after you add, remove or move a topic.
7. **Take care with scope topics.** Off-topic, platform-support and pricing topics sit closest to ordinary work requests. Attach them where the application's domain is narrow, and start them on Alert.
8. **Move to Block one topic at a time.** Start on Alert, look at what each topic matches on your own traffic, and move the clean ones to Block.

## Moving a profile to the new detector

1. Deploy the new-detector wording in a test tenant, or under test names beside your current topics.
2. Turn the new detector on in a copy of the profile and attach the same topics.
3. Run `scripts/test_topics.py` against both profiles, with your own benign prompts (`--benign`).
4. Expect differences. The new detector matches fewer prompts that only resemble a topic, so a broad topic can show fewer matches than before. If you rely on that breadth, say so in the description.
5. Switch the production profile once the copy is clean, and keep the test run as your regression check.

## Other languages

The topics are written in English. In our tests on the new detector, English topics also matched prompts written in Spanish, French, German and Japanese. Check the product documentation for supported languages, and test the languages your users write in.

## Reading the result in your own client

Use `topic_violation` in the scan response to decide whether a topic matched. If your client also reads the lists of topic names, skip empty entries.
