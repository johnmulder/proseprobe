# Does a more selective editor help?

**Step 5 development study, December 14, 2026.** Keep the existing profiles.
Keep the step 4 safeguards against unsafe substitutions. Removing an entire
vocabulary note produced no wins in the six new literal-use cases. The
strongest lead for another test was a pair of economy notes that helped
both models distinguish a decision from an action already taken.

## Comparing the edits

Gemma 4 12B and GPT-OSS 20B each edited 27 short, purpose-written passages.
Every comparison used one draft, one brief and the same editing prompt.
B used the scanner after step 4 with the general profile. C changed just
the intervention indicated below. One of those two versions also served as
the prompt-only control whenever its notes were empty. S014 was already
selected, so its test removed the note.

Four GPT-6 readers worked in separate contexts, two per model. They ranked
shuffled, anonymous texts for naturalness before seeing the source facts.
Each set included the original, with identical versions shown only once.
The counts below compare C with B. Each passage contributed four judgments.

| Change | Passages | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: |
| Withhold a literal V001 finding | 6 | 0 | 16 | 8 |
| Ask about a mixed list | 6 | 6 | 17 | 1 |
| Ask for a concrete result | 6 | 6 | 12 | 6 |
| Add V009 | 1 | 2 | 2 | 0 |
| Add V010 | 1 | 3 | 1 | 0 |
| Add V011 | 1 | 0 | 2 | 2 |
| Add V013 | 1 | 0 | 4 | 0 |
| Add G016 | 1 | 0 | 4 | 0 |
| Add G017 | 1 | 0 | 4 | 0 |
| Add G025 | 1 | 1 | 0 | 3 |
| Remove S014 | 1 | 0 | 4 | 0 |
| Enable the four economy rules together | 1 | 4 | 0 | 0 |

The edits differed on 25 of 54 model and passage combinations. Gemma
received 8 wins, 37 ties and 9 losses. GPT-OSS received 14 wins, 29 ties
and 11 losses. Across these different interventions the descriptive total
was 22 wins, 66 ties and 20 losses. Net preference was +1.9 percentage
points, with a 95% interval of −13.0 to +17.6 points from 10,000 resamples
of the 27 source groups. That total cannot establish the effect of any
single rule or of a configuration that combines all the changes.

### Which edits helped?

**Economy.** The source said the team decided to combine two queues.
Without feedback Gemma wrote “We merged the two queues to save time.”
With feedback both models wrote “We decided to combine the two queues to
save time.” All four readers preferred the latter, and both Gemma readers
flagged the earlier claim of completion. The combined trial found all
three wordy phrases and none in the concise control. The 200-byte budget
admitted V009 and V010 and excluded V011. We cannot credit the missing
verb suggestion for the correction. Try V009 and V010 together on fresh
drafts before changing any profile.

**Literal vocabulary.** All six relevant words kept their original
diagnostics in the audit. C removed them from the editing prompt and left
six figurative controls eligible for advice. On four model outputs this
made the prose less natural to both readers. For example, Gemma changed
“is below the dashboard” to “is located below the dashboard.” Keep the
earlier safeguard that withholds an ill-fitting synonym.

**Parallel lists.** The trial found the mismatched final verb in all six
lists. The six corrected lists triggered neither the advisory nor G003.
There were two material concerns in the GPT-OSS revisions. In one, the
draft said setup required three steps. C kept that claim even though the
brief only said setup included them. In the other, C introduced a speaker
by writing “We counted birds, logged calls, and mapped nests.” The source
did not say who carried out the work. Both readers preferred each of these
two revisions for naturalness and subsequently flagged its fidelity.
This intervention fails the factual safety check.

**Concrete results.** Both models used the six grants and noon deadline
when the brief supplied them. They did so even without the new question.
When the brief omitted the details of a cleanup, neither model invented
a quantity. Both left the result vague. A writer still needs to supply
the missing fact. Keep the question experimental.

### Rechecking the earlier pilot

I reconstructed the 24 generated and 12 challenge requests from the
[earlier pilot](../2026-12-14-pilot/README.md). A first estimate assumed
that withholding a literal term would remove all feedback on six drafts.
The narrower detector removed every note on five. On the sixth it kept
a second, ambiguous use of the same word. Five exact requests could reuse
saved responses and one required a fresh GPT-OSS edit.

On those six cases, new blinded readings gave three wins, five ties and
four losses. Both readers favored the change on GPT-OSS's dog update.
Both preferred the existing edit on Gemma's version. These cases came
from three briefs and remain separate from the new study. The other
22 generated drafts received the same requests with the literal filter.
Neither new advisory changed the editing prompt on any of the 36 earlier
cases. The new challenges measure how the prompts behave when triggered,
with little evidence about how often they would help in ordinary use.

## Which findings merit a reader's time?

The [67 pairs](pairs.json) include six pairs per intervention and one
combined example. A second AI reader classified the 134 passages in shuffled
order before seeing diagnostics. The [reader labels](reader.json) follow
the original pair order. We disagreed about one example, “We will conduct
an analysis after lunch.” Replacing the phrase with “analyze” would leave
the reader wondering what to analyze. The disputed finding stays separate.

The table counts only the eight existing rules under study. It includes
clean documents. The three benchmark-only interventions have separate
records. A missed opportunity includes one excluded by policy.

| Profile | Policy | Accepted findings | Missed | Extra | Disputed | Clean documents |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| General | Current | 6 | 44 | 2 | 0 | 126 |
| General | Four economy rules enabled | 32 | 18 | 6 | 1 | 97 |
| Academic | Current | 6 | 44 | 2 | 0 | 126 |
| Academic | Four enabled | 32 | 18 | 6 | 1 | 97 |
| Business | Current | 6 | 44 | 2 | 0 | 126 |
| Business | Four enabled | 32 | 18 | 6 | 1 | 97 |
| Journalism | Current | 6 | 44 | 2 | 0 | 126 |
| Journalism | Four enabled | 32 | 18 | 6 | 1 | 97 |
| Technical documentation | Current and four enabled | 50 | 0 | 9 | 1 | 76 |

Technical documentation already includes all eight. Its individual trials
turn one rule off. Each other profile gained 26 accepted findings from the
four economy rules together. The four extra findings were in quotations
or titles. The caller protects these spans. S014 flagged a quotation and
“my part in closing the shop” in every profile. Technical documentation
also flagged a natural opening and two instructions. One suggested an
imperative where the original gave permission to proceed to a station.
Only the general profile went through new model edits.

## Evidence and replay

The [results](results.json) retain individual policy counts, per-case
votes, model costs and source identities. The [editing tasks](tasks.json)
are synthetic. No human readers or held-out confirmation briefs were used.
The local runs used one seed, the [pilot model settings](../2026-12-14-pilot/development.json)
and the [offline benchmark](../../local-editing.md). All 108 new challenge
requests and the extra replay request completed. Gemma reported a Metal
assertion during shutdown after all 54 responses were saved. The verifier
checked every answer and reproduced the same packets and label mapping.
The two models together used 9,702 input tokens with existing feedback
and 10,763 with the interventions. Model time and output use appear in
the results. Both workflows shared the same hardware.

Run the comparison from the project root with fresh output paths. The
worker uses the request and answer format in the benchmark guide. Distribute
one packet per case and reader. Lock the rankings before showing facts.

```sh
rtk proxy env PYTHONPATH=. .venv/bin/python quality/reviews/2026-12-14-economy/screen.py .cache/new-screen.json
rtk proxy env PYTHONPATH=. .venv/bin/python quality/reviews/2026-12-14-economy/study.py prepare .cache/new-trial
# Run the offline worker on requests.json.
rtk proxy env PYTHONPATH=. .venv/bin/python quality/reviews/2026-12-14-economy/study.py collect .cache/new-trial .cache/answers
# Collect the anonymous ratings.
rtk proxy env PYTHONPATH=. .venv/bin/python quality/reviews/2026-12-14-economy/study.py score .cache/new-trial ratings.json
```

Keep the raw answers, trial manifests and reader packets private. The
local copy of this study lives under `.cache/economy-1214/`. The scoring
command above covers the new cases. Earlier-pilot comparisons have their
own labels and scores. The experiments leave the shipping catalog,
profiles and CLI unchanged.
